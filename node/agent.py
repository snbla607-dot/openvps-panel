import os, subprocess, secrets, re, pty, select, time, shutil, tempfile, threading, ipaddress, socket
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
app=FastAPI(title="OpenVPS Node Agent")
SSHX_SESSIONS={}
SSHX_LOCK=threading.Lock()
TOKEN=os.environ.get("NODE_TOKEN","")
def auth(value):
    if not TOKEN or not value or not secrets.compare_digest(value, f"Bearer {TOKEN}"):
        raise HTTPException(401,"Unauthorized")

def cleanup_tunnels(gid):
    with SSHX_LOCK:
        item=SSHX_SESSIONS.pop(gid,None)
        if item:
            proc=item["proc"]
            if proc.poll() is None:
                proc.terminate()
                try: proc.wait(timeout=2)
                except subprocess.TimeoutExpired: proc.kill()
            try: os.close(item["master"])
            except OSError: pass
            try: os.unlink(item["wrapper"])
            except OSError: pass
    with PINGGY_LOCK:
        proc=PINGGY_SESSIONS.pop(gid,None)
        if proc and proc.poll() is None:
            proc.terminate()
            try: proc.wait(timeout=2)
            except subprocess.TimeoutExpired: proc.kill()
def run(args, timeout=180):
    p=subprocess.run(args,capture_output=True,text=True,timeout=timeout)
    if p.returncode: raise HTTPException(400,(p.stderr or p.stdout)[-1200:])
    return p.stdout.strip()
def safe(s):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,62}",s): raise HTTPException(400,"Invalid guest identifier")
    return s
class Instance(BaseModel):
    id:str; name:str; hostname:str
    virtualization:str
    vcpu:int=Field(ge=1,le=128)
    memory_mb:int=Field(ge=256,le=1048576)
    disk_gb:int=Field(ge=1,le=100000)
    os_template:str="ubuntu:24.04"

@app.get("/health")
def health():
    mem={}
    try:
        with open("/proc/meminfo",encoding="utf-8") as handle:
            for line in handle:
                key,value,*_=line.split()
                if key in ("MemTotal:","MemAvailable:"):
                    mem[key.rstrip(":").lower()+"_kb"]=int(value)
    except (OSError,ValueError):
        pass
    try:
        load=list(os.getloadavg())
    except (AttributeError,OSError):
        load=[]
    disk=shutil.disk_usage("/")
    return {"ok":True,"hostname":os.uname().nodename,"load_average":load,
            "memory":mem,"disk":{"total_bytes":disk.total,"used_bytes":disk.used,"free_bytes":disk.free},
            "agent_version":"0.3.0"}
@app.post("/v1/instances")
def create(data:Instance,authorization:str|None=Header(default=None)):
    auth(authorization); gid=safe(data.id); name=safe(data.name)
    if data.virtualization=="lxc":
        # Template format is constrained; no arbitrary command string is accepted.
        if not re.fullmatch(r"(ubuntu|debian):[0-9.]+",data.os_template): raise HTTPException(400,"Unsupported LXC template")
        run(["lxc-create","-n",gid,"-t","download","--","-d",data.os_template.split(":")[0],"-r",data.os_template.split(":")[1],"-a","amd64"])
        # Configure cgroup v2 limits in the guest config before first boot.
        cfg=f"/var/lib/lxc/{gid}/config"
        if os.path.isfile(cfg):
            with open(cfg,"a",encoding="utf-8") as handle:
                handle.write(f"\nlxc.cgroup2.memory.max = {data.memory_mb * 1024 * 1024}\n")
                handle.write(f"lxc.cgroup2.cpu.max = {data.vcpu * 100000} 100000\n")
        run(["lxc-start","-n",gid])
    elif data.virtualization=="kvm":
        if not re.fullmatch(r"(ubuntu|debian):[0-9.]+",data.os_template): raise HTTPException(400,"Unsupported KVM template")
        # KVM image provisioning requires a prebuilt cloud image at this configured path.
        image_root=os.environ.get("KVM_IMAGE_ROOT","/var/lib/libvirt/images/templates")
        image=os.path.join(image_root,data.os_template.replace(":","-")+".qcow2")
        if not os.path.isfile(image): raise HTTPException(400,f"Missing cloud image: {image}")
        disk=f"/var/lib/libvirt/images/{gid}.qcow2"
        run(["qemu-img","create","-f","qcow2","-F","qcow2","-b",image,disk,f"{data.disk_gb}G"])
        run(["virt-install","--name",gid,"--memory",str(data.memory_mb),"--vcpus",str(data.vcpu),"--disk",f"path={disk},format=qcow2","--import","--noautoconsole","--os-variant","generic"])
    else: raise HTTPException(400,"Virtualization must be lxc or kvm")
    return {"id":gid,"status":"running"}
@app.post("/v1/instances/{gid}/{action}")
def action(gid:str,action:str,authorization:str|None=Header(default=None)):
    auth(authorization); gid=safe(gid)
    if action not in ("start","stop","reboot","status","reinstall"): raise HTTPException(400,"Invalid action")
    # Reinstall is intentionally not implemented until image/cloud-init policy is configured.
    if action=="reinstall": raise HTTPException(501,"Reinstall requires a configured image and reset policy")
    if action=="status":
        if os.system("command -v virsh >/dev/null 2>&1")==0:
            p=subprocess.run(["virsh","domstate",gid],capture_output=True,text=True)
            if p.returncode==0:return {"status":p.stdout.strip().lower()}
        p=subprocess.run(["lxc-info","-n",gid,"-s"],capture_output=True,text=True)
        return {"status":"running" if "RUNNING" in p.stdout else "stopped"}
    if action in ("stop","reboot"):
        cleanup_tunnels(gid)
    if action=="start":
        p=subprocess.run(["virsh","start",gid],capture_output=True,text=True)
        if p.returncode: run(["lxc-start","-n",gid])
    elif action=="stop":
        p=subprocess.run(["virsh","shutdown",gid],capture_output=True,text=True)
        if p.returncode: run(["lxc-stop","-n",gid])
    elif action=="reboot":
        p=subprocess.run(["virsh","reboot",gid],capture_output=True,text=True)
        if p.returncode: run(["lxc-stop","-n",gid]);run(["lxc-start","-n",gid])
    return {"status":"running" if action!="stop" else "stopped"}
@app.delete("/v1/instances/{gid}")
def delete(gid:str,authorization:str|None=Header(default=None)):
    auth(authorization); gid=safe(gid)
    cleanup_tunnels(gid)
    p=subprocess.run(["virsh","destroy",gid],capture_output=True,text=True)
    subprocess.run(["virsh","undefine",gid,"--remove-all-storage"],capture_output=True,text=True)
    subprocess.run(["lxc-stop","-n",gid],capture_output=True,text=True)
    subprocess.run(["lxc-destroy","-n",gid],capture_output=True,text=True)
    return {"ok":True}


@app.post("/v1/instances/{gid}/sshx")
def start_sshx(gid:str,authorization:str|None=Header(default=None)):
    auth(authorization); gid=safe(gid)
    if not shutil.which("lxc-attach") or not shutil.which("sshx"):
        raise HTTPException(501,"SSHX or LXC tools are missing on this node")
    check=subprocess.run(["lxc-info","-n",gid],capture_output=True,text=True)
    if check.returncode:
        raise HTTPException(400,"SSHX currently supports LXC guests only")
    with SSHX_LOCK:
        old=SSHX_SESSIONS.get(gid)
        if old and old["proc"].poll() is None:
            raise HTTPException(409,"An SSHX session is already active for this VPS")
        wrapper=f"/run/openvps-sshx-{gid}.sh"
        lxc_attach=shutil.which("lxc-attach")
        with open(wrapper,"w",encoding="utf-8") as handle:
            handle.write(f"#!/bin/sh\nexec {lxc_attach} -n {gid} -- /bin/bash -l\n")
        os.chmod(wrapper,0o700)
        master,slave=pty.openpty()
        env=os.environ.copy()
        env["SHELL"]=wrapper
        env["PATH"]=env.get("PATH","")+":/root/.local/bin:/root/.cargo/bin:/usr/local/bin"
        try:
            proc=subprocess.Popen(["sshx"],stdin=slave,stdout=slave,stderr=slave,env=env,close_fds=True)
        except Exception as exc:
            os.close(master); os.close(slave)
            try: os.unlink(wrapper)
            except OSError: pass
            raise HTTPException(500,f"Could not start SSHX: {str(exc)[:160]}")
        os.close(slave)
        output=b""; deadline=time.time()+20
        while time.time()<deadline and proc.poll() is None:
            ready,_,_=select.select([master],[],[],0.4)
            if ready:
                try: output+=os.read(master,4096)
                except OSError: break
                match=re.search(rb"https://[^\s\x1b]+",output)
                if match:
                    url=match.group(0).decode("utf-8","ignore").rstrip(".,)")
                    SSHX_SESSIONS[gid]={"proc":proc,"master":master,"wrapper":wrapper}
                    return {"url":url,"status":"active","provider":"sshx",
                            "warning":"Treat this URL as a credential. Anyone holding it may access the shared terminal."}
        proc.terminate()
        try: proc.wait(timeout=3)
        except subprocess.TimeoutExpired: proc.kill()
        os.close(master)
        try: os.unlink(wrapper)
        except OSError: pass
        raise HTTPException(502,"SSHX did not return a session URL. Check outbound connectivity and the SSHX installation.")

@app.delete("/v1/instances/{gid}/sshx")
def stop_sshx(gid:str,authorization:str|None=Header(default=None)):
    auth(authorization); gid=safe(gid)
    with SSHX_LOCK:
        item=SSHX_SESSIONS.pop(gid,None)
        if not item: return {"ok":True,"message":"No active SSHX session"}
        proc=item["proc"]
        if proc.poll() is None:
            proc.terminate()
            try: proc.wait(timeout=3)
            except subprocess.TimeoutExpired: proc.kill()
        try: os.close(item["master"])
        except OSError: pass
        try: os.unlink(item["wrapper"])
        except OSError: pass
    return {"ok":True,"message":"SSHX session stopped"}


@app.post("/v1/instances/{gid}/pinggy")
def start_pinggy(gid:str,authorization:str|None=Header(default=None)):
    auth(authorization); gid=safe(gid)
    if not shutil.which("ssh"):
        raise HTTPException(501,"OpenSSH client is not installed on this node")
    check=subprocess.run(["lxc-info","-n",gid,"-iH"],capture_output=True,text=True)
    if check.returncode or not check.stdout.strip():
        raise HTTPException(400,"Pinggy SSH access currently requires a running LXC guest with an IP address")
    guest_ip=check.stdout.strip().splitlines()[0]
    try: ipaddress.ip_address(guest_ip)
    except ValueError: raise HTTPException(400,"The guest did not report a valid IP address")
    try:
        with socket.create_connection((guest_ip,22),timeout=2):
            pass
    except OSError:
        raise HTTPException(400,"The guest SSH service is not reachable on TCP port 22. Pinggy requires SSH to be running inside the guest.")
    with PINGGY_LOCK:
        old=PINGGY_SESSIONS.get(gid)
        if old and old.poll() is None:
            raise HTTPException(409,"A Pinggy tunnel is already active for this VPS")
        command=["ssh","-o","StrictHostKeyChecking=accept-new","-o","ServerAliveInterval=30",
                 "-o","ExitOnForwardFailure=yes","-p","443","-R",f"0:{guest_ip}:22","tcp@free.pinggy.io"]
        proc=subprocess.Popen(command,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT,text=True,bufsize=1)
        output=""; deadline=time.time()+25
        while time.time()<deadline and proc.poll() is None:
            ready,_,_=select.select([proc.stdout],[],[],0.5)
            if ready:
                line=proc.stdout.readline()
                output+=line
                match=re.search(r"tcp://([A-Za-z0-9.-]+):(\d+)",output)
                if match:
                    PINGGY_SESSIONS[gid]=proc
                    return {"status":"active","provider":"pinggy","host":match.group(1),
                            "port":int(match.group(2)),"command":f"ssh -p {match.group(2)} <guest-user>@{match.group(1)}",
                            "warning":"This publishes the guest SSH service to the internet. Ensure SSH keys and guest access controls are configured."}
        proc.terminate()
        try: proc.wait(timeout=3)
        except subprocess.TimeoutExpired: proc.kill()
        raise HTTPException(502,"Pinggy did not return a TCP endpoint. Check outbound connectivity and guest SSH service. "+output[-300:])

@app.delete("/v1/instances/{gid}/pinggy")
def stop_pinggy(gid:str,authorization:str|None=Header(default=None)):
    auth(authorization); gid=safe(gid)
    with PINGGY_LOCK:
        proc=PINGGY_SESSIONS.pop(gid,None)
        if proc and proc.poll() is None:
            proc.terminate()
            try: proc.wait(timeout=4)
            except subprocess.TimeoutExpired: proc.kill()
    return {"ok":True,"message":"Pinggy tunnel stopped"}
