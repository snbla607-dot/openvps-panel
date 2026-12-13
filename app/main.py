import os, secrets, socket, re, time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from dotenv import load_dotenv
load_dotenv()
from fastapi import FastAPI, Depends, Request, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware
from sqlmodel import Session, select
from pydantic import BaseModel, Field as PField
from .db import init_db, get_session, engine
from .models import User, Node, Plan, VPS, Order, Audit, Setting
from .security import hash_password, verify_password, token_hash, new_token, current_user, admin_user
from .agent_client import call_node

BRAND = os.getenv("BRAND_NAME", "My VPS Panel")
app = FastAPI(title=BRAND)
SECRET_KEY = os.getenv("SECRET_KEY", "")
if len(SECRET_KEY) < 32 or "REPLACE" in SECRET_KEY:
    raise RuntimeError("SECRET_KEY must be set to a random value of at least 32 characters. Generate one with: openssl rand -hex 48")
app.add_middleware(SessionMiddleware, secret_key=SECRET_KEY, same_site="lax", https_only=os.getenv("COOKIE_SECURE","false").lower()=="true", max_age=60*60*12)
app.mount("/static", StaticFiles(directory="app/static"), name="static")

@app.on_event("startup")
def startup():
    init_db()
    with Session(engine) as s:
        if not s.exec(select(User).where(User.role=="admin")).first():
            email=os.getenv("BOOTSTRAP_ADMIN_EMAIL","admin@example.com")
            password=os.getenv("BOOTSTRAP_ADMIN_PASSWORD", "")
            if len(password) < 12 or "REPLACE" in password:
                raise RuntimeError("Set a unique BOOTSTRAP_ADMIN_PASSWORD (at least 12 characters) before first startup.")
            s.add(User(email=email.lower(),password_hash=hash_password(password),role="admin"))
            s.commit()

def audit(s, actor, action, detail=""):
    s.add(Audit(actor_id=actor["id"], action=action, detail=detail[:500])); s.commit()

class Login(BaseModel):
    email: str
    password: str
class PasswordChange(BaseModel):
    current_password: str
    new_password: str = PField(min_length=12, max_length=256)
class UserIn(BaseModel):
    email: str
    password: str = PField(min_length=12)
    role: str = "customer"
class NodeIn(BaseModel):
    name: str
    address: str
    agent_port: int = 9090
    token: str = PField(min_length=32)
    virtualization: str = "both"
class PlanIn(BaseModel):
    name: str
    kind: str = "free"
    virtualization: str = "both"
    vcpu: int = PField(ge=1, le=128)
    memory_mb: int = PField(ge=256, le=1048576)
    disk_gb: int = PField(ge=1, le=100000)
    price_monthly: float = PField(ge=0)
class VPSIn(BaseModel):
    owner_id: int
    node_id: int
    plan_id: int
    name: str
    hostname: str
    virtualization: str
    os_template: str = "ubuntu:24.04"

@app.get("/", response_class=HTMLResponse)
def home():
    return Path("app/static/index.html").read_text().replace("{{BRAND}}", BRAND)

LOGIN_FAILURES={}
@app.post("/api/auth/login")
def login(data: Login, request: Request, s: Session=Depends(get_session)):
    client=request.client.host if request.client else "unknown"
    now=time.time()
    attempts=[stamp for stamp in LOGIN_FAILURES.get(client,[]) if now-stamp<300]
    if len(attempts)>=10:
        raise HTTPException(429,"Too many sign-in attempts. Try again in five minutes.")
    user=s.exec(select(User).where(User.email==data.email.lower())).first()
    if not user or not user.is_active or not verify_password(data.password,user.password_hash):
        attempts.append(now); LOGIN_FAILURES[client]=attempts
        raise HTTPException(401,"Invalid email or password")
    LOGIN_FAILURES.pop(client,None)
    request.session.clear()
    request.session["user"]={"id":user.id,"email":user.email,"role":user.role}
    return {"ok":True,"user":request.session["user"]}

@app.post("/api/auth/logout")
def logout(request: Request):
    request.session.clear(); return {"ok":True}

@app.get("/api/me")
def me(request: Request): return current_user(request)

@app.get("/api/plans")
def plans(s: Session=Depends(get_session)):
    return s.exec(select(Plan).where(Plan.enabled==True)).all()

@app.get("/api/vps")
def my_vps(request: Request, s: Session=Depends(get_session)):
    u=current_user(request)
    q=select(VPS)
    if u["role"]!="admin": q=q.where(VPS.owner_id==u["id"])
    return s.exec(q).all()

@app.post("/api/orders")
def order(plan_id: int, request: Request, s: Session=Depends(get_session)):
    u=current_user(request); p=s.get(Plan,plan_id)
    if not p or not p.enabled: raise HTTPException(404,"Plan not found")
    o=Order(user_id=u["id"],plan_id=p.id,status="pending")
    s.add(o); s.commit(); s.refresh(o)
    return {"order_id":o.id,"status":o.status,"message":"Request submitted for administrator review" if p.kind=="free" else "Payment/approval required"}

@app.post("/api/admin/users")
def create_user(data: UserIn, request: Request, s: Session=Depends(get_session)):
    a=admin_user(request)
    if data.role not in ("customer","admin"): raise HTTPException(400,"Invalid role")
    if s.exec(select(User).where(User.email==data.email.lower())).first(): raise HTTPException(409,"Email exists")
    u=User(email=data.email.lower(),password_hash=hash_password(data.password),role=data.role)
    s.add(u); s.commit(); s.refresh(u); audit(s,a,"user.create",u.email)
    return {"id":u.id,"email":u.email,"role":u.role}

@app.get("/api/admin/users")
def users(request: Request, s: Session=Depends(get_session)):
    admin_user(request); return s.exec(select(User)).all()

@app.post("/api/admin/nodes")
def add_node(data: NodeIn, request: Request, s: Session=Depends(get_session)):
    a=admin_user(request)
    if data.virtualization not in ("lxc","kvm","both"): raise HTTPException(400,"Invalid virtualization")
    n=Node(name=data.name,address=data.address,agent_port=data.agent_port,token=data.token,token_hash=token_hash(data.token),virtualization=data.virtualization)
    s.add(n); s.commit(); s.refresh(n); audit(s,a,"node.create",n.name)
    return {"id":n.id,"name":n.name,"status":"registered"}

@app.get("/api/admin/nodes")
def nodes(request: Request, s: Session=Depends(get_session)):
    admin_user(request)
    return [{"id":n.id,"name":n.name,"address":n.address,"agent_port":n.agent_port,
             "virtualization":n.virtualization,"enabled":n.enabled,"created_at":n.created_at}
            for n in s.exec(select(Node)).all()]

class PanelSettings(BaseModel):
    brand_name: str = PField(min_length=1, max_length=48)
    tagline: str = PField(default="Infrastructure, under control", max_length=90)
    accent: str = PField(default="#55d6e8", pattern=r"^#[0-9a-fA-F]{6}$")
    logo_mark: str = PField(default="◈", min_length=1, max_length=4)
    appearance: str = PField(default="midnight", pattern=r"^(midnight|graphite|light)$")

@app.get("/api/panel-settings")
def panel_settings(s: Session=Depends(get_session)):
    defaults={"brand_name":BRAND,"tagline":"Infrastructure, under control","accent":"#55d6e8","logo_mark":"◈","appearance":"midnight"}
    for item in s.exec(select(Setting)).all():
        if item.key in defaults: defaults[item.key]=item.value
    return defaults

@app.put("/api/admin/panel-settings")
def save_panel_settings(data: PanelSettings, request: Request, s: Session=Depends(get_session)):
    actor=admin_user(request)
    for key,value in data.model_dump().items():
        item=s.get(Setting,key)
        if item: item.value=value
        else: s.add(Setting(key=key,value=value))
    s.commit()
    audit(s,actor,"panel.settings.update","Panel Studio settings updated")
    return {"ok":True,"settings":data.model_dump()}

@app.post("/api/admin/plans")
def add_plan(data: PlanIn, request: Request, s: Session=Depends(get_session)):
    a=admin_user(request)
    if data.kind not in ("free","paid") or data.virtualization not in ("lxc","kvm","both"): raise HTTPException(400,"Invalid plan type")
    p=Plan(**data.model_dump()); s.add(p); s.commit(); s.refresh(p); audit(s,a,"plan.create",p.name)
    return p

@app.post("/api/admin/vps")
def create_vps(data: VPSIn, request: Request, s: Session=Depends(get_session)):
    a=admin_user(request)
    user=s.get(User,data.owner_id); node=s.get(Node,data.node_id); plan=s.get(Plan,data.plan_id)
    if not user or not node or not plan or not plan.enabled: raise HTTPException(404,"User, node or enabled plan not found")
    if not node.enabled: raise HTTPException(400,"Node is disabled")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{1,30}",data.name):
        raise HTTPException(400,"Instance name must be 2-31 safe characters.")
    if len(data.hostname)>253 or not re.fullmatch(r"[A-Za-z0-9.-]+",data.hostname):
        raise HTTPException(400,"Invalid hostname.")
    if data.virtualization not in ("lxc","kvm"): raise HTTPException(400,"Virtualization must be lxc or kvm")
    if node.virtualization not in (data.virtualization,"both") or plan.virtualization not in (data.virtualization,"both"):
        raise HTTPException(400,"Node or plan does not support this virtualization")
    guest_id=f"ovp-{secrets.token_hex(5)}"
    payload={"id":guest_id,"name":data.name,"hostname":data.hostname,"virtualization":data.virtualization,"vcpu":plan.vcpu,"memory_mb":plan.memory_mb,"disk_gb":plan.disk_gb,"os_template":data.os_template}
    result=call_node(s,node.id,"/v1/instances",payload)
    v=VPS(owner_id=user.id,node_id=node.id,plan_id=plan.id,name=data.name,hostname=data.hostname,virtualization=data.virtualization,guest_id=guest_id,status=result.get("status","running"))
    s.add(v); s.commit(); s.refresh(v); audit(s,a,"vps.create",f"{v.id}:{v.name}")
    return v

@app.post("/api/vps/{vps_id}/action")
def vps_action(vps_id: int, action: str, request: Request, s: Session=Depends(get_session)):
    u=current_user(request); v=s.get(VPS,vps_id)
    if not v or (u["role"]!="admin" and v.owner_id!=u["id"]): raise HTTPException(404,"VPS not found")
    if action not in ("start","stop","reboot","reinstall","status"): raise HTTPException(400,"Unsupported action")
    result=call_node(s,v.node_id,f"/v1/instances/{v.guest_id}/{action}",{})
    if action=="stop": v.status="stopped"
    elif action in ("start","reboot","reinstall"): v.status=result.get("status","running")
    elif action=="status": v.status=result.get("status",v.status)
    s.add(v); s.commit()
    if u["role"]=="admin": audit(s,u,f"vps.{action}",str(v.id))
    return {"ok":True,"result":result}

@app.delete("/api/admin/vps/{vps_id}")
def delete_vps(vps_id: int, request: Request, s: Session=Depends(get_session)):
    a=admin_user(request); v=s.get(VPS,vps_id)
    if not v: raise HTTPException(404,"VPS not found")
    call_node(s,v.node_id,f"/v1/instances/{v.guest_id}",{},method="DELETE")
    audit(s,a,"vps.delete",f"{v.id}:{v.name}"); s.delete(v); s.commit()
    return {"ok":True}

@app.get("/api/admin/orders")
def orders(request: Request,s:Session=Depends(get_session)):
    admin_user(request); return s.exec(select(Order)).all()

@app.post("/api/admin/orders/{order_id}/approve")
def approve(order_id:int,request:Request,s:Session=Depends(get_session)):
    a=admin_user(request); o=s.get(Order,order_id)
    if not o: raise HTTPException(404,"Order not found")
    o.status="approved"; s.add(o); s.commit(); audit(s,a,"order.approve",str(order_id))
    return {"ok":True}

@app.get("/api/admin/audit")
def audit_list(request:Request,s:Session=Depends(get_session)):
    admin_user(request); return s.exec(select(Audit).order_by(Audit.id.desc()).limit(200)).all()


@app.post("/api/vps/{vps_id}/sshx")
def start_vps_sshx(vps_id:int,request:Request,s:Session=Depends(get_session)):
    u=current_user(request); v=s.get(VPS,vps_id)
    if not v or (u["role"]!="admin" and v.owner_id!=u["id"]): raise HTTPException(404,"VPS not found")
    result=call_node(s,v.node_id,f"/v1/instances/{v.guest_id}/sshx",{})
    if u["role"]=="admin": audit(s,u,"vps.sshx.start",str(v.id))
    return result

@app.delete("/api/vps/{vps_id}/sshx")
def stop_vps_sshx(vps_id:int,request:Request,s:Session=Depends(get_session)):
    u=current_user(request); v=s.get(VPS,vps_id)
    if not v or (u["role"]!="admin" and v.owner_id!=u["id"]): raise HTTPException(404,"VPS not found")
    result=call_node(s,v.node_id,f"/v1/instances/{v.guest_id}/sshx",{},method="DELETE")
    if u["role"]=="admin": audit(s,u,"vps.sshx.stop",str(v.id))
    return result


@app.post("/api/vps/{vps_id}/pinggy")
def start_vps_pinggy(vps_id:int,request:Request,s:Session=Depends(get_session)):
    u=current_user(request); v=s.get(VPS,vps_id)
    if not v or (u["role"]!="admin" and v.owner_id!=u["id"]): raise HTTPException(404,"VPS not found")
    result=call_node(s,v.node_id,f"/v1/instances/{v.guest_id}/pinggy",{})
    if u["role"]=="admin": audit(s,u,"vps.pinggy.start",str(v.id))
    return result

@app.delete("/api/vps/{vps_id}/pinggy")
def stop_vps_pinggy(vps_id:int,request:Request,s:Session=Depends(get_session)):
    u=current_user(request); v=s.get(VPS,vps_id)
    if not v or (u["role"]!="admin" and v.owner_id!=u["id"]): raise HTTPException(404,"VPS not found")
    result=call_node(s,v.node_id,f"/v1/instances/{v.guest_id}/pinggy",{},method="DELETE")
    if u["role"]=="admin": audit(s,u,"vps.pinggy.stop",str(v.id))
    return result


@app.get("/api/admin/nodes/health")
def node_health(request:Request,s:Session=Depends(get_session)):
    admin_user(request)
    result=[]
    for node in s.exec(select(Node).where(Node.enabled==True)).all():
        try:
            health=call_node(s,node.id,"/health",{},method="GET")
            result.append({"id":node.id,"name":node.name,"online":True,"metrics":health})
        except HTTPException as exc:
            result.append({"id":node.id,"name":node.name,"online":False,"error":exc.detail})
    return result
