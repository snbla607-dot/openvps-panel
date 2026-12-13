let me=null;
const $=id=>document.getElementById(id);
async function api(url,opts={}){let r=await fetch('/api'+url,{...opts,headers:{'Content-Type':'application/json',...(opts.headers||{})}});let d=await r.json().catch(()=>({detail:r.statusText}));if(!r.ok)throw Error(d.detail||'Request failed');return d}
function msg(id,t){$(id).textContent=t}
async function login(){try{me=(await api('/auth/login',{method:'POST',body:JSON.stringify({email:$('email').value,password:$('password').value})})).user;await boot()}catch(e){msg('loginmsg',e.message)}}
async function logout(){await api('/auth/logout',{method:'POST'});location.reload()}
async function boot(){ $('login').hidden=true;$('app').hidden=false;$('who').textContent=me.email;$('role').textContent=me.role;$('account-email').textContent=me.email;document.querySelectorAll('.admin-only').forEach(x=>x.hidden=me.role!=='admin');await applyStudio();await loadVps();await loadPlans();show('overview')}
function show(v){document.querySelectorAll('.view').forEach(x=>x.hidden=true);$(v).hidden=false;$('heading').textContent=v[0].toUpperCase()+v.slice(1);document.querySelectorAll('.nav').forEach(x=>x.classList.toggle('active',x.dataset.view===v));if(v==='admin'&&me?.role==='admin')loadNodeHealth()}
document.querySelectorAll('.nav').forEach(x=>x.addEventListener('click',()=>show(x.dataset.view)));
async function loadVps(){try{let xs=await api('/vps');$('count-vps').textContent=xs.length;$('vpslist').innerHTML=xs.length?'':'No VPS instances yet.';for(let v of xs){let el=document.createElement('div');el.className='instance';let left=document.createElement('div');let b=document.createElement('b');b.textContent=v.name;let sm=document.createElement('small');sm.textContent=`${v.virtualization.toUpperCase()} · ${v.hostname} · ID ${v.id}`;left.append(b,sm);let right=document.createElement('div');right.className='actions';let status=document.createElement('span');status.className='pill';status.textContent=v.status;right.append(status);for(let a of ['start','stop','reboot','console','stop console','pinggy','stop pinggy']){let bt=document.createElement('button');bt.textContent=a;if(v.virtualization!=='lxc'&&['console','stop console','pinggy','stop pinggy'].includes(a)){bt.disabled=true;bt.title='Available for LXC guests only'}bt.onclick=()=>a==='console'?sshx(v.id):a==='stop console'?stopTunnel(v.id,'sshx'):a==='pinggy'?pinggy(v.id):a==='stop pinggy'?stopTunnel(v.id,'pinggy'):action(v.id,a);right.append(bt)}el.append(left,right);$('vpslist').append(el)}}catch(e){msg('loginmsg',e.message)}}
async function action(id,a){try{await api(`/vps/${id}/action?action=${a}`,{method:'POST'});await loadVps()}catch(e){alert(e.message)}}
async function loadPlans(){try{let xs=await api('/plans');$('planlist').innerHTML='';for(let p of xs){let el=document.createElement('div');el.className='instance';let left=document.createElement('div');let b=document.createElement('b');b.textContent=p.name;let sm=document.createElement('small');sm.textContent=`${p.vcpu} vCPU · ${p.memory_mb} MB RAM · ${p.disk_gb} GB · ${p.virtualization}`;left.append(b,sm);let right=document.createElement('div');right.className='actions';let price=document.createElement('span');price.className='pill';price.textContent=p.kind==='free'?'FREE':`${p.price_monthly}/month`;let bt=document.createElement('button');bt.textContent='Request';bt.onclick=async()=>{try{let r=await api(`/orders?plan_id=${p.id}`,{method:'POST'});alert(r.message)}catch(e){alert(e.message)}};right.append(price,bt);el.append(left,right);$('planlist').append(el)}}catch(e){$('planlist').textContent=e.message}}
async function createVps(){try{let d={owner_id:+$('owner').value,node_id:+$('node').value,plan_id:+$('plan').value,name:$('vname').value,hostname:$('hostname').value,virtualization:$('virt').value,os_template:$('os').value};await api('/admin/vps',{method:'POST',body:JSON.stringify(d)});msg('adminmsg','VPS created.');await loadVps()}catch(e){msg('adminmsg',e.message)}}
async function addNode(){try{await api('/admin/nodes',{method:'POST',body:JSON.stringify({name:$('nname').value,address:$('naddr').value,token:$('ntoken').value,virtualization:$('nvirt').value})});msg('nodemsg','Node registered.')}catch(e){msg('nodemsg',e.message)}}
async function addPlan(){try{await api('/admin/plans',{method:'POST',body:JSON.stringify({name:$('pname').value,kind:$('pkind').value,virtualization:$('pvirt').value,vcpu:+$('pcpu').value,memory_mb:+$('pmem').value,disk_gb:+$('pdisk').value,price_monthly:+$('pprice').value})});msg('planmsg','Plan created.');await loadPlans()}catch(e){msg('planmsg',e.message)}}
async function addUser(){try{let x=await api('/admin/users',{method:'POST',body:JSON.stringify({email:$('uemail').value,password:$('upass').value,role:'customer'})});msg('usermsg',`Customer created. User ID: ${x.id}`)}catch(e){msg('usermsg',e.message)}}
api('/me').then(x=>{me=x;boot()}).catch(()=>{});

async function sshx(id){try{let r=await api(`/vps/${id}/sshx`,{method:'POST'});let choice=confirm('SSHX browser console created. This URL grants terminal access.\\n\\nOpen console now?');if(choice)window.open(r.url,'_blank','noopener');}catch(e){alert(e.message)}}


let studioSettings=null;
async function applyStudio(){
 try{
  studioSettings=await api('/panel-settings');
  $('s-brand').value=studioSettings.brand_name;$('s-tagline').value=studioSettings.tagline;
  $('s-logo').value=studioSettings.logo_mark;$('s-accent').value=studioSettings.accent;
  $('s-appearance').value=studioSettings.appearance;
  document.documentElement.style.setProperty('--cyan',studioSettings.accent);
  $('brand').textContent=studioSettings.brand_name;$('studio-preview').textContent=studioSettings.tagline;
  $('brand').parentElement.querySelector('.mark').textContent=studioSettings.logo_mark;
  document.title=studioSettings.brand_name;
  document.body.dataset.appearance=studioSettings.appearance;
 }catch(e){console.warn('Panel settings unavailable',e)}
}
async function saveStudio(){
 try{
  let data={brand_name:$('s-brand').value.trim(),tagline:$('s-tagline').value.trim(),
   logo_mark:$('s-logo').value.trim(),accent:$('s-accent').value,appearance:$('s-appearance').value};
  await api('/admin/panel-settings',{method:'PUT',body:JSON.stringify(data)});
  msg('studiomsg','Design saved.');await applyStudio();
 }catch(e){msg('studiomsg',e.message)}
}
async function pinggy(id){
 try{
  let r=await api(`/vps/${id}/pinggy`,{method:'POST'});
  alert(`Pinggy TCP tunnel is active.\\nHost: ${r.host}\\nPort: ${r.port}\\n\\nConnect with:\\n${r.command}\\n\\n${r.warning}`);
 }catch(e){alert(e.message)}
}
async function stopTunnel(id,provider){
 try{await api(`/vps/${id}/${provider}`,{method:'DELETE'});alert(`${provider} tunnel stopped.`)}
 catch(e){alert(e.message)}
}

async function loadNodeHealth(){
 try{
  const xs=await api('/admin/nodes/health');const host=$('nodehealth');host.textContent='';
  if(!xs.length){host.textContent='No enabled nodes registered.';return}
  for(const n of xs){
   const row=document.createElement('div');row.className='instance';
   const left=document.createElement('div');const b=document.createElement('b');b.textContent=n.name;
   const small=document.createElement('small');
   small.textContent=n.online?`Online · Load ${Array.isArray(n.metrics.load_average)?n.metrics.load_average.map(x=>Number(x).toFixed(2)).join(' / '):'n/a'} · Free disk ${Math.round((n.metrics.disk?.free_bytes||0)/1024**3)} GB`:`Offline · ${n.error||'No response'}`;
   left.append(b,small);const status=document.createElement('span');status.className='pill';status.textContent=n.online?'ONLINE':'OFFLINE';row.append(left,status);host.append(row);
  }
 }catch(e){$('nodehealth').textContent=e.message}
}

async function changePassword(){
 try{
  await api('/account/password',{method:'POST',body:JSON.stringify({current_password:$('current-password').value,new_password:$('new-password').value})});
  $('current-password').value='';$('new-password').value='';msg('passwordmsg','Password updated successfully.');
 }catch(e){msg('passwordmsg',e.message)}
}
