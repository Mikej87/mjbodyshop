// Body Shop App — application logic
const STAGES=["Booked in","Awaiting approval","Awaiting parts","In repair","Paint","Quality check","Ready to collect","Collected"];
const KEY="bodyShopAppV1"; let uid=()=>Date.now().toString(36)+Math.random().toString(36).slice(2,7);
let dstr=n=>{let d=new Date();d.setDate(d.getDate()+n);return d.toISOString().slice(0,10)};
function seed(){let c1=uid(),c2=uid(),c3=uid(),c4=uid(),v1=uid(),v2=uid(),v3=uid(),v4=uid(),t1=uid(),t2=uid();
return{customers:[{id:c1,name:"Alex Example (DEMO)",phone:"",email:""},{id:c2,name:"Jordan Sample (DEMO)",phone:"",email:""},{id:c3,name:"Taylor Demo (DEMO)",phone:"",email:""},{id:c4,name:"Morgan Test (DEMO)",phone:"",email:""}],
vehicles:[{id:v1,customerId:c1,reg:"AB12CDE",make:"Ford",model:"Focus",colour:"Blue (DEMO)",colourCode:"DEMO-BLUE",vin:"",year:""},{id:v2,customerId:c2,reg:"XY34ZAB",make:"Volkswagen",model:"Golf",colour:"Grey (DEMO)",colourCode:"DEMO-GREY",vin:"",year:""},{id:v3,customerId:c3,reg:"CD56EFG",make:"Toyota",model:"Yaris",colour:"Red (DEMO)",colourCode:"DEMO-RED",vin:"",year:""},{id:v4,customerId:c4,reg:"GH78JKL",make:"Nissan",model:"Qashqai",colour:"White (DEMO)",colourCode:"DEMO-WHITE",vin:"",year:""}],
techs:[{id:t1,name:"Sam Panel (DEMO)",role:"Panel"},{id:t2,name:"Priya Paint (DEMO)",role:"Paint"},{id:uid(),name:"Parts Department (DEMO)",role:"Parts"}],
jobs:[
{id:uid(),customerId:c1,vehicleId:v1,techId:t1,stage:"Booked in",priority:"Normal",due:dstr(4),insurer:"",claim:"DEMO-AB12CDE",damage:"Fictional demo: front bumper and wing damage.",notes:""},
{id:uid(),customerId:c2,vehicleId:v2,techId:t1,stage:"Awaiting parts",priority:"High",due:dstr(1),insurer:"",claim:"DEMO-XY34ZAB",damage:"Fictional demo: rear quarter damage, awaiting panel.",notes:""},
{id:uid(),customerId:c3,vehicleId:v3,techId:t2,stage:"Paint",priority:"Normal",due:dstr(0),insurer:"",claim:"DEMO-CD56EFG",damage:"Fictional demo: door repair in paint.",notes:""},
{id:uid(),customerId:c4,vehicleId:v4,techId:t2,stage:"Ready to collect",priority:"Low",due:dstr(-1),insurer:"",claim:"DEMO-GH78JKL",damage:"Fictional demo: bumper repair complete.",notes:""}],
orders:[],catalogueParts:[],updates:[{id:uid(),ts:Date.now(),type:"job",title:"Welcome to the updated Body Shop App (DEMO)",
body:"Parts orders, colour codes and Sikkens Autowave variants now pop up here for every employee. Pick your name at the top and tap Seen.",by:"",seenBy:[]}],
settings:{partsEmail:"",autoOrder:false,popNotes:true},currentUserId:""}}
let S; try{S=JSON.parse(localStorage.getItem(KEY))||seed()}catch(e){S=seed()}
function migrate(){S.customers=S.customers||[];S.vehicles=S.vehicles||[];S.techs=S.techs||[];S.jobs=S.jobs||[];
S.orders=S.orders||[];S.catalogueParts=S.catalogueParts||[];S.updates=S.updates||[];S.settings=Object.assign({partsEmail:"",autoOrder:false,popNotes:true},S.settings||{});
S.currentUserId=S.currentUserId||"";S.vehicles.forEach(v=>{v.colourCode=v.colourCode||"";v.vin=v.vin||""});
S.jobs.forEach(j=>{j.paint=Object.assign({colourCode:"",colourName:"",variant:"",sprayOut:"Not done yet",groundcoat:"",notes:"",codeSource:"",mixitFormula:"",mixitVariant:"",mixitCheckedDate:"",mixitCheckedBy:""},j.paint||{})});
S.updates.forEach(u=>u.seenBy=u.seenBy||[])}
migrate();
let _bc=null;try{_bc=new BroadcastChannel("bodyShopApp")}catch(e){}
function save(){try{localStorage.setItem(KEY,JSON.stringify(S))}catch(e){toast("Could not save — browser storage unavailable")}}
function saveAndSync(){save();try{_bc&&_bc.postMessage("changed")}catch(e){}}
if(_bc)_bc.onmessage=()=>{try{let d=JSON.parse(localStorage.getItem(KEY));if(d){S=d;migrate();render();checkNewPops()}}catch(e){}};
window.addEventListener("storage",e=>{if(e.key==KEY&&e.newValue){try{S=JSON.parse(e.newValue);migrate();render();checkNewPops()}catch(x){}}});
function esc(s){return String(s||"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]))}
function toast(m){let t=document.getElementById("toast");t.textContent=m;t.style.display="block";setTimeout(()=>t.style.display="none",2600)}
let cust=id=>S.customers.find(x=>x.id==id)||{name:"—"}, veh=id=>S.vehicles.find(x=>x.id==id)||{reg:"—"}, tech=id=>S.techs.find(x=>x.id==id);
let me=()=>tech(S.currentUserId), meName=()=>me()?me().name:"Someone";
function setCurrentUser(id){S.currentUserId=id;saveAndSync();render();toast(id?"Hello "+meName():"Pick your name at the top")}
function fmtTime(ts){try{return new Date(ts).toLocaleString("en-GB",{day:"numeric",month:"short",hour:"2-digit",minute:"2-digit"})}catch(e){return""}}
let _popped=new Set(JSON.parse(sessionStorage.getItem("bsPopped")||"[]"));
function rememberPop(id){_popped.add(id);try{sessionStorage.setItem("bsPopped",JSON.stringify([..._popped].slice(-200)))}catch(e){}}
function notify(type,title,body,jobId){let u={id:uid(),ts:Date.now(),type,title,body,jobId:jobId||"",by:meName(),
seenBy:S.currentUserId?[S.currentUserId]:[]};S.updates.unshift(u);S.updates=S.updates.slice(0,300);
rememberPop(u.id);showPop(u);return u}
function showPop(u){if(!S.settings.popNotes)return;let box=document.getElementById("popNotes");if(!box)return;
let el=document.createElement("div");el.className="pop";el.id="pop-"+u.id;
let icon=u.type=="parts"?"🧰":u.type=="paint"?"🎨":"🔔";
el.innerHTML="<b>"+icon+" "+esc(u.title)+"</b><p>"+esc(u.body)+"</p><p style='font-size:12px;color:#94a3b8'>"+
esc(u.by||"")+" • "+fmtTime(u.ts)+"</p>"+
'<button onclick="markSeen(\''+u.id+'\');dismissPop(\''+u.id+'\')">✓ Seen</button>'+
'<button onclick="dismissPop(\''+u.id+'\')">Later</button>'+
(u.jobId?'<button onclick="dismissPop(\''+u.id+'\');openJob(\''+u.jobId+'\')">Open job</button>':"");
box.appendChild(el);while(box.children.length>4)box.firstChild.remove();
setTimeout(()=>dismissPop(u.id),30000)}
function dismissPop(id){let el=document.getElementById("pop-"+id);if(el)el.remove()}
function checkNewPops(){S.updates.slice(0,10).forEach(u=>{if(!_popped.has(u.id)&&!(S.currentUserId&&u.seenBy.includes(S.currentUserId))){
rememberPop(u.id);showPop(u)}})}
function markSeen(id){let u=S.updates.find(x=>x.id==id);if(!u)return;
if(!S.currentUserId)return toast("Pick your name at the top first");
if(!u.seenBy.includes(S.currentUserId))u.seenBy.push(S.currentUserId);saveAndSync();render()}
function markAllSeen(){if(!S.currentUserId)return toast("Pick your name at the top first");
S.updates.forEach(u=>{if(!u.seenBy.includes(S.currentUserId))u.seenBy.push(S.currentUserId)});
saveAndSync();render();toast("All updates marked seen")}
function unreadCount(){return S.currentUserId?S.updates.filter(u=>!u.seenBy.includes(S.currentUserId)).length:S.updates.length}
function jobPaint(j){let v=veh(j.vehicleId);return{code:(j.paint&&j.paint.colourCode)||v.colourCode||"",
name:(j.paint&&j.paint.colourName)||v.colour||"",variant:(j.paint&&j.paint.variant)||"",
mixitFormula:(j.paint&&j.paint.mixitFormula)||"",mixitVariant:(j.paint&&j.paint.mixitVariant)||"",
mixitCheckedDate:(j.paint&&j.paint.mixitCheckedDate)||"",mixitCheckedBy:(j.paint&&j.paint.mixitCheckedBy)||""}}
/* ---- Sikkens MIXIT linking (link out only; MIXIT needs its own login/licence) ---- */
function copyText(txt,label){function fallback(){try{let ta=document.createElement("textarea");ta.value=txt;
ta.style.position="fixed";ta.style.opacity="0";document.body.appendChild(ta);ta.focus();ta.select();
let ok=document.execCommand("copy");ta.remove();if(ok)return toast(label+" copied — paste it into MIXIT search")}catch(e){}
window.prompt("Copy this and paste it into MIXIT search:",txt)}
if(navigator.clipboard&&navigator.clipboard.writeText)
navigator.clipboard.writeText(txt).then(()=>toast(label+" copied — paste it into MIXIT search")).catch(fallback);
else fallback()}
function mixitCopyString(v,code,name,variant){return [v.make,v.model,v.year,code,name,variant].filter(Boolean).join(" ").trim()}
function copyMixitForPaint(){let j=S.jobs.find(x=>x.id==document.getElementById("paintJob").value);
if(!j)return toast("Add a job first");let v=veh(j.vehicleId),p=jobPaint(j);
let code=(pCode.value.trim()||p.code).toUpperCase();if(!code)return toast("Enter the colour code first, then copy it for MIXIT");
copyText(mixitCopyString(v,code,pName.value.trim()||p.name,
document.getElementById("mVariant").value.trim()||p.mixitVariant||p.variant),"Colour code")}
function copyMixitForJobDialog(){let v=veh(jVehicle.value);
let code=jColourCode.value.trim().toUpperCase();if(!code)return toast("Enter the colour code first, then copy it for MIXIT");
copyText(mixitCopyString(v,code,jColourName.value.trim(),jMixitVariant.value.trim()||jVariant.value),"Colour code")}
function copyMixitForJob(id){let j=S.jobs.find(x=>x.id==id);if(!j)return;let v=veh(j.vehicleId),p=jobPaint(j);
if(!p.code)return toast("No colour code saved on this job yet");
copyText(mixitCopyString(v,p.code,p.name,p.mixitVariant||p.variant),"Colour code")}
function saveMixit(){let j=S.jobs.find(x=>x.id==document.getElementById("paintJob").value);
if(!j)return toast("Add a job first");
let formula=document.getElementById("mFormula").value.trim(),
variant=document.getElementById("mVariant").value.trim(),
date=document.getElementById("mCheckedDate").value,
by=document.getElementById("mCheckedBy").value.trim()||meName();
if(!formula&&!variant)return toast("Enter the MIXIT formula or variant first");
j.paint=Object.assign({},j.paint,{colourCode:pCode.value.trim().toUpperCase()||j.paint.colourCode,
colourName:pName.value.trim()||j.paint.colourName,mixitFormula:formula,mixitVariant:variant,
mixitCheckedDate:date||dstr(0),mixitCheckedBy:by});
let v=veh(j.vehicleId);if(j.paint.colourCode&&!v.colourCode)v.colourCode=j.paint.colourCode;
notify("paint","🎨 MIXIT checked — "+v.reg,
((j.paint.colourName||v.colour||"")+" • Code "+(j.paint.colourCode||"not recorded")+
(formula?" • MIXIT formula: "+formula:"")+(variant?" • MIXIT variant: "+variant:"")+
" • Checked "+(j.paint.mixitCheckedDate||"")+" by "+by+" • Confirm with spray-out before painting"),j.id);
saveAndSync();render();loadPaintJob();toast("MIXIT details saved — staff notified")}
function jobOrders(jobId){return S.orders.filter(o=>o.jobId==jobId&&o.status!="Cancelled")}
function partsPill(j){let os=jobOrders(j.id);if(!os.length)return"";
let lines=os.flatMap(o=>o.lines),got=lines.filter(l=>l.status=="Received"||l.status=="Fitted").length;
if(lines.length&&got==lines.length)return' <span class="pill ok">🧰 Parts received '+got+"/"+lines.length+'</span>';
if(os.some(o=>o.status=="New — to order"))return' <span class="pill parts">🧰 Parts TO ORDER ('+lines.length+')</span>';
return' <span class="pill parts">🧰 Parts '+got+"/"+lines.length+' received</span>'}
document.querySelectorAll("nav button").forEach(b=>b.onclick=()=>{
document.querySelectorAll("nav button").forEach(x=>x.classList.remove("on"));b.classList.add("on");
["board","damage","catalogue","parts","paint","updates","people","help"].forEach(t=>document.getElementById("tab-"+t).classList.toggle("hidden",t!=b.dataset.tab));render()});
function showTab(t){document.querySelectorAll("nav button").forEach(x=>x.classList.toggle("on",x.dataset.tab==t));
["board","damage","catalogue","parts","paint","updates","people","help"].forEach(x=>document.getElementById("tab-"+x).classList.toggle("hidden",x!=t));render()}
function dueInfo(j){if(!j.due||j.stage=="Collected")return"";let t=dstr(0);
if(j.due<t)return' <span class="pill over">OVERDUE '+esc(j.due)+'</span>';
if(j.due==t)return' <span class="pill today">Due today</span>';return' <span class="pill">Due '+esc(j.due)+'</span>'}
function render(){save();
let sf=document.getElementById("stageFilter");
if(sf.options.length<2)STAGES.forEach(s=>sf.innerHTML+='<option>'+s+'</option>');
let q=(document.getElementById("search").value||"").toLowerCase(), f=sf.value;
let open=S.jobs.filter(j=>j.stage!="Collected");
document.getElementById("stats").innerHTML=
'<div class="stat"><b>'+open.length+'</b><span>Open jobs</span></div>'+
'<div class="stat"><b>'+open.filter(j=>j.due&&j.due<dstr(0)).length+'</b><span>Overdue</span></div>'+
'<div class="stat"><b>'+open.filter(j=>j.due==dstr(0)).length+'</b><span>Due today</span></div>'+
'<div class="stat"><b>'+S.jobs.filter(j=>j.stage=="Ready to collect").length+'</b><span>Ready to collect</span></div>'+
'<div class="stat"><b>'+S.orders.filter(o=>o.status=="New — to order").length+'</b><span>🧰 Parts orders to place</span></div>'+
'<div class="stat"><b>'+unreadCount()+'</b><span>🔔 Updates unread by me</span></div>';
document.getElementById("board").innerHTML=STAGES.map(st=>{
let js=S.jobs.filter(j=>j.stage==st&&(!f||f==st)).filter(j=>{
let v=veh(j.vehicleId),c=cust(j.customerId);
return !q||(v.reg+" "+v.make+" "+v.model+" "+c.name+" "+j.claim+" "+j.damage+" "+jobPaint(j).code+" "+jobPaint(j).variant).toLowerCase().includes(q)});
return '<div class="col"><h3>'+st+' <span>'+js.length+'</span></h3>'+(js.map(j=>{let v=veh(j.vehicleId),c=cust(j.customerId),t=tech(j.techId);
let cls=j.due&&j.due<dstr(0)&&j.stage!="Collected"?"over":(j.due==dstr(0)?"today":"");
let p=jobPaint(j);
return '<div class="job '+cls+'" onclick="openJob(\''+j.id+'\')"><span class="reg">'+esc(v.reg)+'</span> <span class="pill '+j.priority.toLowerCase()+'">'+esc(j.priority)+'</span>'+
'<div class="meta"><b>'+esc(v.make+" "+v.model)+'</b>'+(p.name?" • "+esc(p.name):"")+'<br>'+esc(c.name)+(t?"<br>👤 "+esc(t.name):"")+
(j.damage?"<br>"+esc(j.damage):"")+'<br>'+dueInfo(j)+(j.claim?' <span class="pill">'+esc(j.claim)+'</span>':"")+
(p.code?'<br><span class="pill paint">🎨 Code '+esc(p.code)+(p.variant?" • "+esc(p.variant):" • variant not chosen")+'</span>':'<br><span class="pill paint">🎨 Colour code needed</span>')+
partsPill(j)+'</div></div>'}).join("")||'<p class="small">No jobs</p>')+'</div>'}).join("");
renderPeople();renderCatalogue();renderParts();renderPaint();renderUpdates();renderChrome()}
function opts(list,label,sel){return list.map(x=>'<option value="'+x.id+'"'+(x.id==sel?" selected":"")+'>'+esc(label(x))+'</option>').join("")}
function renderPeople(){
document.getElementById("customers").innerHTML=S.customers.map(c=>'<div class="listitem"><b>'+esc(c.name)+'</b><div class="meta">'+esc([c.phone,c.email].filter(Boolean).join(" • "))+'</div></div>').join("")||'<p class="small">None yet</p>';
document.getElementById("vehicles").innerHTML=S.vehicles.map(v=>'<div class="listitem"><span class="reg">'+esc(v.reg)+'</span> <b>'+esc(v.make+" "+v.model)+'</b><div class="meta">'+esc([v.colour,v.colourCode?"Code "+v.colourCode:"",v.year,cust(v.customerId).name].filter(Boolean).join(" • "))+'</div></div>').join("")||'<p class="small">None yet</p>';
document.getElementById("techs").innerHTML=S.techs.map(t=>'<div class="listitem"><b>'+esc(t.name)+'</b> <span class="pill">'+esc(t.role||"Technician")+'</span><div class="meta">'+S.jobs.filter(j=>j.techId==t.id&&j.stage!="Collected").length+' open job(s)</div></div>').join("")||'<p class="small">None yet</p>';
document.getElementById("vCustomer").innerHTML=opts(S.customers,c=>c.name)}
function addCustomer(){let n=cName.value.trim();if(!n)return toast("Enter a customer name");
S.customers.push({id:uid(),name:n,phone:cPhone.value.trim(),email:cEmail.value.trim()});cName.value=cPhone.value=cEmail.value="";render();toast("Customer added")}
function addVehicle(){let r=vReg.value.trim().toUpperCase().replace(/\s/g,"");if(!r)return toast("Enter a registration");
if(S.vehicles.some(v=>v.reg==r))return toast("That registration already exists");
let nv={id:uid(),customerId:vCustomer.value,reg:r,make:vMake.value.trim(),model:vModel.value.trim(),colour:vColour.value.trim(),
colourCode:vColourCode.value.trim().toUpperCase(),vin:vVin.value.trim().toUpperCase(),year:vYear.value};
S.vehicles.push(nv);
if(nv.colourCode)notify("paint","Colour code added — "+r,(nv.make+" "+nv.model+" • "+(nv.colour||"")+" • Code "+nv.colourCode).trim());
vReg.value=vMake.value=vModel.value=vColour.value=vYear.value=vColourCode.value=vVin.value="";saveAndSync();render();toast("Vehicle added")}
function addTech(){let n=tName.value.trim();if(!n)return toast("Enter a technician name");
let nt={id:uid(),name:n,role:tRole.value.trim()};S.techs.push(nt);
notify("job","New employee added",n+(nt.role?" — "+nt.role:"")+". They can now pick their name at the top to see pop-up notes.");
tName.value=tRole.value="";saveAndSync();render();toast("Employee added")}
function openJob(id){let j=S.jobs.find(x=>x.id==id);
jCustomer.innerHTML=opts(S.customers,c=>c.name,j&&j.customerId);
jVehicle.innerHTML=opts(S.vehicles,v=>v.reg+" — "+v.make+" "+v.model,j&&j.vehicleId);
jTech.innerHTML='<option value="">Unassigned</option>'+opts(S.techs,t=>t.name+(t.role?" ("+t.role+")":""),j&&j.techId);
jStage.innerHTML=STAGES.map(s=>'<option'+(j&&j.stage==s?" selected":"")+'>'+s+'</option>').join("");
jobTitle.textContent=j?"Edit job — "+veh(j.vehicleId).reg:"Add job";jId.value=j?j.id:"";
jPriority.value=j?j.priority:"Normal";jDue.value=j?j.due||"":"";jInsurer.value=j?j.insurer||"":"";
jClaim.value=j?j.claim||"":"";jDamage.value=j?j.damage||"":"";jNotes.value=j?j.notes||"":"";
let p=j?jobPaint(j):{code:"",name:"",variant:""};
jColourCode.value=p.code;jColourName.value=p.name;jVariant.value=p.variant||"";
jSprayOut.value=j&&j.paint?j.paint.sprayOut||"Not done yet":"Not done yet";
jGroundcoat.value=j&&j.paint?j.paint.groundcoat||"":"";jPaintNotes.value=j&&j.paint?j.paint.notes||"":"";
jMixitFormula.value=p.mixitFormula||"";jMixitVariant.value=p.mixitVariant||"";
jMixitCheckedDate.value=p.mixitCheckedDate||"";jMixitCheckedBy.value=p.mixitCheckedBy||"";
delJob.classList.toggle("hidden",!j);jobDlg.showModal()}
function saveJob(e){e.preventDefault();
let old=jId.value?S.jobs.find(x=>x.id==jId.value):null;
let data={customerId:jCustomer.value,vehicleId:jVehicle.value,techId:jTech.value,stage:jStage.value,priority:jPriority.value,
due:jDue.value,insurer:jInsurer.value.trim(),claim:jClaim.value.trim(),damage:jDamage.value.trim(),notes:jNotes.value.trim(),
paint:{colourCode:jColourCode.value.trim().toUpperCase(),colourName:jColourName.value.trim(),variant:jVariant.value,
sprayOut:jSprayOut.value,groundcoat:jGroundcoat.value.trim(),notes:jPaintNotes.value.trim(),
codeSource:old&&old.paint?old.paint.codeSource||"":"",
mixitFormula:jMixitFormula.value.trim(),mixitVariant:jMixitVariant.value.trim(),
mixitCheckedDate:jMixitCheckedDate.value,mixitCheckedBy:jMixitCheckedBy.value.trim()}};
let prevStage=old?old.stage:"",prevPaint=old?JSON.stringify(old.paint||{}):"";
let job;if(old){Object.assign(old,data);job=old}else{job=Object.assign({id:uid()},data);S.jobs.push(job)}
let v=veh(job.vehicleId);
if(data.paint.colourCode&&!v.colourCode)v.colourCode=data.paint.colourCode;
if(!old)notify("job","New job booked in — "+v.reg,(v.make+" "+v.model+" • "+cust(job.customerId).name+" • "+job.stage+(data.damage?" • "+data.damage:"")),job.id);
else if(prevStage&&prevStage!==data.stage)
notify("job","Job moved — "+v.reg,prevStage+" → "+data.stage,job.id);
if((data.paint.colourCode||data.paint.variant||data.paint.mixitFormula||data.paint.mixitVariant)&&(!old||prevPaint!==JSON.stringify(data.paint)))
notify("paint","Paint info — "+v.reg,((data.paint.colourName||v.colour||"")+" • Code "+(data.paint.colourCode||"not recorded")+
" • Sikkens Autowave 2.0: "+(data.paint.variant||"variant not chosen yet")+" • Spray-out: "+data.paint.sprayOut+
(data.paint.groundcoat?" • Groundcoat: "+data.paint.groundcoat:"")+
(data.paint.mixitFormula?" • MIXIT formula: "+data.paint.mixitFormula:"")+
(data.paint.mixitVariant?" • MIXIT variant: "+data.paint.mixitVariant:"")+
(data.paint.mixitCheckedBy?" • MIXIT checked by "+data.paint.mixitCheckedBy+(data.paint.mixitCheckedDate?" on "+data.paint.mixitCheckedDate:""):"")+
(data.paint.notes?" • "+data.paint.notes:"")),job.id);
jobDlg.close();saveAndSync();render();toast("Job saved");return false}
function deleteJob(){if(!confirm("Delete this job?"))return;S.jobs=S.jobs.filter(x=>x.id!=jId.value);jobDlg.close();render();toast("Job deleted")}
function exportData(){let a=document.createElement("a");a.href=URL.createObjectURL(new Blob([JSON.stringify(S,null,2)],{type:"application/json"}));
a.download="body-shop-backup.json";a.click();toast("Backup downloaded")}
function importData(e){let f=e.target.files[0];if(!f)return;f.text().then(t=>{let d=JSON.parse(t);
if(!d.jobs||!d.customers)throw 0;S=d;migrate();saveAndSync();render();toast("Backup imported")}).catch(()=>toast("That file is not a valid backup"))}
function resetDemo(){if(confirm("Replace current data with demo jobs?")){S=seed();migrate();saveAndSync();render();toast("Demo jobs restored")}}
function clearAll(){if(confirm("Delete ALL customers, vehicles, employees, jobs, parts orders and updates?")){
S={customers:[],vehicles:[],techs:[],jobs:[],orders:[],catalogueParts:[],updates:[],settings:{partsEmail:"",autoOrder:false,popNotes:true},currentUserId:""};
saveAndSync();render();toast("All data deleted")}}
function saveSettings(){S.settings.partsEmail=setPartsEmail.value.trim();
S.settings.autoOrder=setAutoOrder.checked;S.settings.popNotes=setPopNotes.checked;
saveAndSync();toast("Settings saved")}
function renderChrome(){let cu=document.getElementById("currentUser");if(!cu)return;
cu.innerHTML='<option value="">— pick your name —</option>'+opts(S.techs,t=>t.name+(t.role?" ("+t.role+")":""),S.currentUserId);
let pb=document.getElementById("partsBadge"),n=S.orders.filter(o=>o.status=="New — to order").length;
pb.textContent=n;pb.classList.toggle("hidden",!n);
let ub=document.getElementById("updatesBadge"),u=unreadCount();
ub.textContent=u;ub.classList.toggle("hidden",!u);
if(document.activeElement!==setPartsEmail)setPartsEmail.value=S.settings.partsEmail||"";
setAutoOrder.checked=!!S.settings.autoOrder;setPopNotes.checked=S.settings.popNotes!==false}
/* ---- Parts department ---- */
function orderStatus(o){if(o.status=="Cancelled")return"Cancelled";
let got=o.lines.filter(l=>l.status=="Received"||l.status=="Fitted").length;
if(o.lines.length&&got==o.lines.length)return"All received";
if(got>0)return"Part received";
if(o.lines.some(l=>l.status=="Ordered"||l.status=="On back order"))return"Ordered";
return"New — to order"}
function refreshOrder(o){o.status=orderStatus(o);return o.status}
function createOrder(jobId,lines,source){let job=S.jobs.find(x=>x.id==jobId);if(!job||!lines.length)return null;
let clean=lines.map(l=>typeof l=="string"?{part:l,qty:1,level:"",why:""}:l)
.filter(l=>l.part&&l.part.trim()).map(l=>({id:uid(),part:l.part.trim(),qty:l.qty||1,level:l.level||"",
why:l.why||"",partNo:l.partNo||"",price:l.price||"",supplier:l.supplier||"",diagramRef:l.diagramRef||"",
diagramUrl:l.diagramUrl||"",area:l.area||"",vehicleDesc:l.vehicleDesc||"",notes:l.notes||"",
diagramImage:l.diagramImage||"",catalogueId:l.catalogueId||"",status:"To order"}));
if(!clean.length)return null;
let o={id:uid(),jobId,ts:Date.now(),source:source||"Manual",supplier:(clean.find(l=>l.supplier)||{}).supplier||"",eta:job.due||"",status:"New — to order",
requestedBy:meName(),lines:clean};
S.orders.unshift(o);let v=veh(job.vehicleId);
notify("parts","🧰 Parts order sent to Parts Dept — "+v.reg,
clean.length+" part(s): "+clean.slice(0,5).map(l=>l.part).join("; ")+(clean.length>5?" …":"")+
" • Source: "+o.source+" • Requested by "+o.requestedBy,jobId);
return o}
function renderParts(){let box=document.getElementById("orders");if(!box)return;
S.orders.forEach(refreshOrder);
let q=(document.getElementById("partsSearch").value||"").toLowerCase(),
f=document.getElementById("partsFilter").value;
document.getElementById("partsStats").innerHTML=
'<div class="stat"><b>'+S.orders.filter(o=>o.status=="New — to order").length+'</b><span>New — to order</span></div>'+
'<div class="stat"><b>'+S.orders.filter(o=>o.status=="Ordered").length+'</b><span>Ordered / awaiting</span></div>'+
'<div class="stat"><b>'+S.orders.filter(o=>o.status=="Part received").length+'</b><span>Part received</span></div>'+
'<div class="stat"><b>'+S.orders.filter(o=>o.status=="All received").length+'</b><span>All received</span></div>';
let mj=document.getElementById("manualJob");
mj.innerHTML=S.jobs.filter(j=>j.stage!="Collected").map(j=>'<option value="'+j.id+'">'+
esc(veh(j.vehicleId).reg+" — "+cust(j.customerId).name+" ("+j.stage+")")+'</option>').join("")||'<option value="">No open jobs</option>';
let list=S.orders.filter(o=>!f||o.status==f).filter(o=>{let j=S.jobs.find(x=>x.id==o.jobId);
let v=j?veh(j.vehicleId):{reg:"?"};
return !q||(v.reg+" "+(j?cust(j.customerId).name:"")+" "+o.lines.map(l=>l.part).join(" ")).toLowerCase().includes(q)});
box.innerHTML=list.map(o=>{let j=S.jobs.find(x=>x.id==o.jobId),v=j?veh(j.vehicleId):{reg:"—",make:"",model:""};
let cls=o.status=="New — to order"?"new":o.status=="All received"?"received":"ordered";
return '<div class="order '+cls+'"><span class="reg">'+esc(v.reg)+'</span> <b>'+esc(v.make+" "+v.model)+'</b> '+
'<span class="pill '+(o.status=="New — to order"?"urgent":o.status=="All received"?"ok":"today")+'">'+esc(o.status)+'</span>'+
'<div class="meta">'+(j?esc(cust(j.customerId).name)+" • "+esc(j.stage):"Job deleted")+
" • "+esc(o.source)+" • Requested by "+esc(o.requestedBy||"—")+" • "+fmtTime(o.ts)+
(o.eta?" • Needed by "+esc(o.eta):"")+'</div>'+
o.lines.map(l=>'<div class="line"><div><b>'+esc(l.part)+'</b>'+
(l.level?' <span class="pill">'+esc(l.level)+'</span>':"")+
(l.why?'<div class="meta">'+esc(l.why)+'</div>':"")+
(l.partNo?'<div class="meta">Part no: <span class="partno">'+esc(l.partNo)+'</span>'+(l.price?' • £'+esc(l.price)+' each':"")+'</div>':(l.price?'<div class="meta">£'+esc(l.price)+' each</div>':""))+
(l.area||l.diagramRef?'<div class="meta">'+esc([l.area,l.diagramRef?"Diagram "+l.diagramRef:""].filter(Boolean).join(" • "))+'</div>':"")+
(l.notes?'<div class="meta">'+esc(l.notes)+'</div>':"")+
(l.diagramUrl?'<div class="meta"><a href="'+esc(l.diagramUrl)+'" target="_blank" rel="noopener">Open diagram link</a></div>':"")+
(l.diagramImage?'<img class="diagthumb" alt="Diagram screenshot for '+esc(l.part)+'" src="'+l.diagramImage+'">':"")+
'<input placeholder="Part number (optional)" value="'+esc(l.partNo||"")+'" onchange="setPartNo(\''+o.id+'\',\''+l.id+'\',this.value)" style="margin-top:5px"></div>'+
'<input type="number" min="1" value="'+esc(l.qty)+'" onchange="setQty(\''+o.id+'\',\''+l.id+'\',this.value)" aria-label="Quantity">'+
'<select onchange="setLineStatus(\''+o.id+'\',\''+l.id+'\',this.value)">'+
["To order","Ordered","On back order","Received","Fitted","Not needed"].map(s=>'<option'+(l.status==s?" selected":"")+'>'+s+'</option>').join("")+
'</select></div>').join("")+
'<div class="row"><div><label>Supplier</label><input value="'+esc(o.supplier||"")+'" placeholder="Dealer / factor" onchange="setOrderField(\''+o.id+'\',\'supplier\',this.value)"></div>'+
'<div><label>Needed by / ETA</label><input type="date" value="'+esc(o.eta||"")+'" onchange="setOrderField(\''+o.id+'\',\'eta\',this.value)"></div></div>'+
'<div class="toolbar" style="margin-top:12px">'+
'<button class="btn primary" onclick="markAllOrdered(\''+o.id+'\')">Mark all ordered</button>'+
'<button class="btn good" onclick="markAllReceived(\''+o.id+'\')">Mark all received</button>'+
'<button class="btn" onclick="emailOrder(\''+o.id+'\')">✉ Email parts dept</button>'+
'<button class="btn" onclick="copyOrder(\''+o.id+'\')">📋 Copy order</button>'+
'<button class="btn" onclick="printOrder(\''+o.id+'\')">🖨 Print</button>'+
(j?'<button class="btn" onclick="openJob(\''+j.id+'\')">Open job</button>':"")+
'<button class="btn warn" onclick="cancelOrder(\''+o.id+'\')">Cancel order</button></div></div>'}).join("")||
'<p class="small">No parts orders yet. Run the Damage checker and tap “Auto-order to Parts Dept”, or add one manually below.</p>'}
function findLine(oid,lid){let o=S.orders.find(x=>x.id==oid);return[o,o&&o.lines.find(x=>x.id==lid)]}
function setQty(oid,lid,val){let[o,l]=findLine(oid,lid);if(l)l.qty=Math.max(1,parseInt(val)||1);saveAndSync();render()}
function setPartNo(oid,lid,val){let[o,l]=findLine(oid,lid);if(l)l.partNo=val.trim();saveAndSync()}
function setOrderField(oid,f,val){let o=S.orders.find(x=>x.id==oid);if(o)o[f]=val;saveAndSync();render()}
function setLineStatus(oid,lid,val){let[o,l]=findLine(oid,lid);if(!o||!l)return;l.status=val;refreshOrder(o);
let j=S.jobs.find(x=>x.id==o.jobId),v=j?veh(j.vehicleId):{reg:"—"};
notify("parts","Parts update — "+v.reg,l.part+" is now: "+val+" • Order status: "+o.status,o.jobId);
saveAndSync();render()}
function markAllOrdered(oid){let o=S.orders.find(x=>x.id==oid);if(!o)return;
o.lines.forEach(l=>{if(l.status=="To order")l.status="Ordered"});refreshOrder(o);
let j=S.jobs.find(x=>x.id==o.jobId);
notify("parts","Parts ordered — "+(j?veh(j.vehicleId).reg:""),o.lines.length+" part(s) marked ordered"+(o.supplier?" from "+o.supplier:"")+".",o.jobId);
saveAndSync();render()}
function markAllReceived(oid){let o=S.orders.find(x=>x.id==oid);if(!o)return;
o.lines.forEach(l=>{if(l.status!="Not needed"&&l.status!="Fitted")l.status="Received"});refreshOrder(o);
let j=S.jobs.find(x=>x.id==o.jobId);
notify("parts","✅ Parts received — "+(j?veh(j.vehicleId).reg:""),"All parts on this order are in. Job can move forward.",o.jobId);
saveAndSync();render()}
function cancelOrder(oid){if(!confirm("Cancel this parts order?"))return;
let o=S.orders.find(x=>x.id==oid);if(o){o.status="Cancelled";
notify("parts","Parts order cancelled",o.lines.map(l=>l.part).join("; "),o.jobId)}
saveAndSync();render()}
function manualOrder(){let jobId=document.getElementById("manualJob").value;
let lines=document.getElementById("manualParts").value.split("\n").map(s=>s.trim()).filter(Boolean)
.map(s=>{let m=s.match(/^(.*?)\s+x\s*(\d+)$/i);return m?{part:m[1],qty:parseInt(m[2])}:{part:s,qty:1}});
if(!jobId)return toast("Add a job first");if(!lines.length)return toast("Type at least one part");
let o=createOrder(jobId,lines,"Manual order");
if(o){o.supplier=manualSupplier.value.trim();if(manualEta.value)o.eta=manualEta.value}
manualParts.value="";saveAndSync();render();toast("Sent to Parts Department")}
function orderText(o){let j=S.jobs.find(x=>x.id==o.jobId),v=j?veh(j.vehicleId):{reg:"—"};
return "PARTS ORDER — "+v.reg+"\nVehicle: "+(v.make||"")+" "+(v.model||"")+
"\nCustomer: "+(j?cust(j.customerId).name:"")+"\nClaim ref: "+(j?j.claim||"—":"—")+
"\nStage: "+(j?j.stage:"")+"\nNeeded by: "+(o.eta||"—")+"\nRequested by: "+(o.requestedBy||"—")+
"\nSource: "+o.source+"\n\nParts:\n"+o.lines.map(l=>"• "+l.part+" x"+l.qty+
(l.partNo?"  [Part no: "+l.partNo+"]":"")+(l.price?"  [£"+l.price+" each]":"")+
(l.diagramRef?"  [Diagram "+l.diagramRef+"]":"")+(l.area?"  ["+l.area+"]":"")+
(l.notes?"  ["+l.notes+"]":"")+(l.level?"  ("+l.level+")":"")+"  — "+l.status).join("\n")+
(o.lines.some(l=>l.diagramUrl)?"\n\nDiagram links:\n"+o.lines.filter(l=>l.diagramUrl).map(l=>"• "+l.part+": "+l.diagramUrl).join("\n"):"")}
function emailOrder(oid){let o=S.orders.find(x=>x.id==oid);if(!o)return;
let j=S.jobs.find(x=>x.id==o.jobId),v=j?veh(j.vehicleId):{reg:""};
let to=S.settings.partsEmail||"";
if(!to)toast("Tip: add the parts dept email in Help & backup settings");
location.href="mailto:"+encodeURIComponent(to)+"?subject="+
encodeURIComponent("Parts order — "+v.reg)+"&body="+encodeURIComponent(orderText(o))}
function copyOrder(oid){let o=S.orders.find(x=>x.id==oid);if(!o)return;let t=orderText(o);
if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(t).then(()=>toast("Order copied")).catch(()=>prompt("Copy order:",t));
else prompt("Copy order:",t)}
function printOrder(oid){let o=S.orders.find(x=>x.id==oid);if(!o)return;
let w=window.open("","_blank");if(!w)return toast("Pop-ups blocked — use Copy instead");
w.document.write("<title>Parts order</title><pre style='font:16px system-ui;white-space:pre-wrap'>"+esc(orderText(o))+"</pre>");
w.document.close();w.focus();w.print()}
function exportOrdersCsv(){let rows=[["Reg","Customer","Stage","Order status","Part","Qty","Part number","Price each","Area","Diagram ref","Notes","Line status","Supplier","Needed by","Requested by","Source"]];
S.orders.forEach(o=>{let j=S.jobs.find(x=>x.id==o.jobId),v=j?veh(j.vehicleId):{reg:""};
o.lines.forEach(l=>rows.push([v.reg,j?cust(j.customerId).name:"",j?j.stage:"",o.status,l.part,l.qty,l.partNo||"",l.price||"",l.area||"",l.diagramRef||"",l.notes||"",l.status,l.supplier||o.supplier||"",o.eta||"",o.requestedBy||"",o.source]))});
let csv=rows.map(r=>r.map(c=>'"'+String(c).replace(/"/g,'""')+'"').join(",")).join("\n");
let a=document.createElement("a");a.href=URL.createObjectURL(new Blob([csv],{type:"text/csv"}));
a.download="parts-orders.csv";a.click();toast("Parts orders CSV downloaded")}

/* ---- Parts catalogue lookup ---- */
let _catImageData="";
function catVehicleDesc(){return [catYear.value.trim(),catMake.value.trim(),catModel.value.trim(),catTrim.value.trim()].filter(Boolean).join(" ")}
function catalogueLinks(){
let make=catMake.value.trim(),model=catModel.value.trim(),year=catYear.value.trim(),trim=catTrim.value.trim(),
area=catArea.value,side=catSide.value,vin=catVin.value.trim().toUpperCase(),reg=catReg.value.trim().toUpperCase();
let car=[year,make,model,trim].filter(Boolean).join(" ")||"car";
let q=encodeURIComponent(car+" "+area+(side?" "+side:"")+" parts diagram exploded view part number");
let qVin=encodeURIComponent((vin||car)+" "+area+" OEM part number diagram");
let links=[
{name:"🔎 Search diagrams for this car & area",url:"https://www.google.com/search?q="+q,note:car+" — "+area+(side?", "+side:"")},
{name:"🔎 Search by VIN / exact part number",url:"https://www.google.com/search?q="+qVin,note:vin?"VIN "+vin:"Add the VIN above for a sharper search"},
{name:"📐 7zap — exploded diagrams, many makes",url:"https://7zap.com/en/",note:"Pick make/model or search VIN on the site"},
{name:"📐 Partsouq — OEM catalogues by VIN",url:"https://partsouq.com/",note:"Strong for Toyota, Nissan, Mitsubishi, Hyundai/Kia and more"},
{name:"📐 Catcar — OEM diagrams, many makes",url:"https://www.catcar.info/en/",note:"Pick the make, then model/year"}];
let m=make.toLowerCase();
if(/bmw|mini/.test(m))links.push({name:"📐 RealOEM — BMW / Mini diagrams",url:"https://www.realoem.com/bmw/enUS/select",note:"Enter the last 7 of the VIN on the site"});
if(/volkswagen|audi|seat|skoda|škoda|cupra|porsche/.test(m))links.push({name:"📐 Search ETKA diagrams — VW Group",url:"https://www.google.com/search?q="+encodeURIComponent(car+" ETKA "+area+" diagram part number"),note:"VW, Audi, Seat, Škoda, Cupra — ETKA-style exploded diagrams"});
links.push({name:"🏭 PartsLink24 — manufacturer catalogues (trade login)",url:"https://www.partslink24.com/",note:"Official OEM catalogues for many European makes; needs a trade account"});
links.push({name:"🛒 Autodoc — aftermarket parts & OE numbers",url:"https://www.autodoc.co.uk/",note:"Useful cross-check for OE part numbers; confirm fitment by reg/VIN"});
if(reg)links.push({name:"🚗 Check vehicle details by reg (GOV.UK MOT history)",url:"https://www.check-mot.service.gov.uk/",note:"Confirm make/model/year for "+reg+" before ordering"});
return links}
function renderCatalogueLinks(){let box=document.getElementById("catLinks");if(!box)return;
box.innerHTML='<div class="catlinks">'+catalogueLinks().map(l=>
'<a href="'+esc(l.url)+'" target="_blank" rel="noopener">'+esc(l.name)+'<span>'+esc(l.note)+'</span></a>').join("")+"</div>"}
function renderCatalogue(){let sel=document.getElementById("catJob");if(!sel)return;
let cur=sel.value,open=S.jobs.filter(j=>j.stage!="Collected");
sel.innerHTML='<option value="">— no job / look up only —</option>'+open.map(j=>{let v=veh(j.vehicleId);
return '<option value="'+j.id+'">'+esc(v.reg+" — "+v.make+" "+v.model+" ("+j.stage+")")+'</option>'}).join("");
if(cur&&open.some(j=>j.id==cur))sel.value=cur;
renderCatalogueLinks();
let box=document.getElementById("catSaved");
box.innerHTML=(S.catalogueParts||[]).map(p=>{let j=S.jobs.find(x=>x.id==p.jobId),v=j?veh(j.vehicleId):null;
return '<div class="listitem"><b>'+esc(p.part)+'</b> x'+esc(p.qty)+
(p.partNo?' <span class="partno">'+esc(p.partNo)+'</span>':"")+
'<div class="meta">'+esc([p.vehicleDesc,p.reg,v?"Job: "+v.reg:"",p.area,p.diagramRef?"Diagram "+p.diagramRef:"",
p.price?"£"+p.price+" each":"",p.supplier,p.sentToParts?"Sent to Parts Dept":"Catalogue list only"].filter(Boolean).join(" • "))+
(p.notes?"<br>"+esc(p.notes):"")+
(p.diagramUrl?'<br><a href="'+esc(p.diagramUrl)+'" target="_blank" rel="noopener">Open diagram link</a>':"")+
'</div>'+(p.diagramImage?'<img class="diagthumb" alt="Diagram screenshot for '+esc(p.part)+'" src="'+p.diagramImage+'">':"")+
'<div class="toolbar" style="margin-top:8px">'+
(p.jobId&&!p.sentToParts?'<button class="btn primary" onclick="sendCataloguePart(\''+p.id+'\')">Send to Parts Department</button>':"")+
'<button class="btn warn" onclick="deleteCataloguePart(\''+p.id+'\')">Delete</button></div></div>'}).join("")||
'<p class="small">No catalogue parts saved yet. Look the car up above, open a diagram, then save the exact part.</p>'}
function loadCatalogueJob(){let j=S.jobs.find(x=>x.id==document.getElementById("catJob").value);if(!j){renderCatalogueLinks();return}
let v=veh(j.vehicleId);
catReg.value=v.reg||"";catVin.value=v.vin||"";catMake.value=v.make||"";catModel.value=v.model||"";
catYear.value=v.year||"";catTrim.value=v.trim||"";
renderCatalogueLinks();toast("Vehicle loaded from job "+(v.reg||""))}
function catalogueImageChosen(e){let f=e.target.files[0];_catImageData="";
document.getElementById("catImagePreview").innerHTML="";if(!f)return;
if(f.size>12*1024*1024)return toast("That photo is very large — pick a smaller screenshot");
let img=new Image(),url=URL.createObjectURL(f);
img.onload=()=>{let scale=Math.min(1,1200/Math.max(img.width,img.height));
let c=document.createElement("canvas");c.width=Math.round(img.width*scale);c.height=Math.round(img.height*scale);
c.getContext("2d").drawImage(img,0,0,c.width,c.height);URL.revokeObjectURL(url);
_catImageData=c.toDataURL("image/jpeg",0.8);
if(_catImageData.length>1500000){_catImageData="";return toast("Diagram photo still too large to save safely — crop it and try again")}
document.getElementById("catImagePreview").innerHTML='<img class="diagthumb" alt="Diagram screenshot preview" src="'+_catImageData+'"><p class="small">Diagram photo ready to save with the part.</p>'};
img.onerror=()=>toast("Could not read that image");img.src=url}
function cataloguePartFromForm(){return{id:uid(),ts:Date.now(),jobId:document.getElementById("catJob").value,
reg:catReg.value.trim().toUpperCase(),vin:catVin.value.trim().toUpperCase(),vehicleDesc:catVehicleDesc(),
area:catArea.value+(catSide.value?" — "+catSide.value:""),part:catPart.value.trim(),
partNo:catPartNo.value.trim().toUpperCase(),qty:Math.max(1,parseInt(catQty.value)||1),
price:catPrice.value.trim(),supplier:catSupplier.value.trim(),diagramRef:catDiagramRef.value.trim(),
diagramUrl:catDiagramUrl.value.trim(),notes:catNotes.value.trim(),diagramImage:_catImageData,sentToParts:false}}
function sendCataloguePart(id){let p=(S.catalogueParts||[]).find(x=>x.id==id);if(!p)return;
if(!p.jobId)return toast("Choose a job for this part first");
let o=createOrder(p.jobId,[{part:p.part,qty:p.qty,partNo:p.partNo,price:p.price,supplier:p.supplier,
diagramRef:p.diagramRef,diagramUrl:p.diagramUrl,area:p.area,vehicleDesc:p.vehicleDesc,notes:p.notes,
diagramImage:p.diagramImage,catalogueId:p.id,level:"Exact catalogue part",
why:"Part number confirmed from diagram"+(p.vin?" against VIN "+p.vin:"")+" — re-check before ordering"}],
"Parts catalogue ("+(p.vehicleDesc||p.reg||"vehicle")+")");
if(o){p.sentToParts=true;saveAndSync();render();toast("Sent to Parts Department with part number");showTab("parts")}}
function saveCataloguePart(send){let p=cataloguePartFromForm();
if(!p.part)return toast("Enter the part name from the diagram");
if(!p.partNo&&!confirm("No part number entered. Save anyway? The whole point is the exact number — check the diagram first if you can."))return;
if(send&&!p.jobId)return toast("Choose a job at the top, or save to the catalogue list only");
S.catalogueParts.unshift(p);
let j=S.jobs.find(x=>x.id==p.jobId);
if(j){let v=S.vehicles.find(x=>x.id==j.vehicleId);
if(v){if(p.vin)v.vin=p.vin;if(catYear.value.trim())v.year=catYear.value.trim();if(catTrim.value.trim())v.trim=catTrim.value.trim()}}
catPart.value=catPartNo.value=catPrice.value=catDiagramRef.value=catDiagramUrl.value=catNotes.value="";
catQty.value=1;catImage.value="";_catImageData="";document.getElementById("catImagePreview").innerHTML="";
if(send){saveAndSync();sendCataloguePart(p.id)}
else{saveAndSync();render();toast("Saved to catalogue list")}}
function deleteCataloguePart(id){if(!confirm("Delete this saved catalogue part? Parts already sent to the queue stay there."))return;
S.catalogueParts=S.catalogueParts.filter(x=>x.id!=id);saveAndSync();render()}

/* ---- Paint / Sikkens Autowave ---- */
function renderPaint(){let box=document.getElementById("paintList");if(!box)return;
let open=S.jobs.filter(j=>j.stage!="Collected");
box.innerHTML=open.map(j=>{let v=veh(j.vehicleId),p=jobPaint(j);
return '<div class="listitem"><span class="reg">'+esc(v.reg)+'</span> <b>'+esc(v.make+" "+v.model)+'</b> '+
'<span class="pill">'+esc(j.stage)+'</span><div class="meta">'+
(p.name?esc(p.name)+" • ":"")+(p.code?"<b>Code "+esc(p.code)+"</b>":"<b>Colour code needed</b>")+
"<br>Sikkens Autowave 2.0: "+(p.variant?"<b>"+esc(p.variant)+"</b>":"variant not chosen yet")+
" • Spray-out: "+esc(j.paint.sprayOut||"Not done yet")+
(j.paint.groundcoat?"<br>Groundcoat: "+esc(j.paint.groundcoat):"")+
(p.mixitFormula||p.mixitVariant?"<br>MIXIT: <b>"+esc(p.mixitFormula||"formula not recorded")+"</b>"+
(p.mixitVariant?" • Variant: <b>"+esc(p.mixitVariant)+"</b>":"")+
(p.mixitCheckedBy?" • Checked by "+esc(p.mixitCheckedBy)+(p.mixitCheckedDate?" on "+esc(p.mixitCheckedDate):""):""):"")+
(j.paint.notes?"<br>"+esc(j.paint.notes):"")+'</div>'+
'<div class="toolbar" style="margin-top:8px"><button class="btn" onclick="pickPaintJob(\''+j.id+'\')">Check variant</button>'+
'<button class="btn" onclick="openJob(\''+j.id+'\')">Open job</button>'+
'<a class="btn primary btnlink" href="https://app.mixitcloud.com" target="_blank" rel="noopener">Open MIXIT ↗</a>'+
'<button class="btn" onclick="copyMixitForJob(\''+j.id+'\')">📋 Copy code for MIXIT</button></div></div>'}).join("")||
'<p class="small">No open jobs.</p>';
let sel=document.getElementById("paintJob"),cur=sel.value;
sel.innerHTML=open.map(j=>'<option value="'+j.id+'">'+esc(veh(j.vehicleId).reg+" — "+veh(j.vehicleId).make+" "+veh(j.vehicleId).model)+'</option>').join("")||'<option value="">No open jobs</option>';
if(cur&&open.some(j=>j.id==cur))sel.value=cur}
function pickPaintJob(id){document.getElementById("paintJob").value=id;loadPaintJob();
document.getElementById("pCode").scrollIntoView({behavior:"smooth"})}
function loadPaintJob(){let j=S.jobs.find(x=>x.id==document.getElementById("paintJob").value);if(!j)return;
let p=jobPaint(j);pCode.value=p.code;pName.value=p.name;
document.getElementById("mFormula").value=p.mixitFormula||"";
document.getElementById("mVariant").value=p.mixitVariant||"";
document.getElementById("mCheckedDate").value=p.mixitCheckedDate||dstr(0);
document.getElementById("mCheckedBy").value=p.mixitCheckedBy||(me()?meName():"");
if(j.paint.codeSource)pCodeSource.value=j.paint.codeSource;
document.getElementById("variantResult").innerHTML=p.variant?
'<p class="small">Currently saved: <b>'+esc(p.variant)+'</b> • Spray-out: '+esc(j.paint.sprayOut||"Not done yet")+'</p>':""}
function recommendVariant(){let j=S.jobs.find(x=>x.id==document.getElementById("paintJob").value);
if(!j)return toast("Add a job first");
let code=pCode.value.trim().toUpperCase(),name=pName.value.trim();
if(!code)return toast("Enter the colour code from the VIN / door label first");
let bits=[],variant="";
if(pLight.value=="lighter"){bits.push("lighter");variant="Lighter variant"}
if(pLight.value=="darker"){bits.push("darker");variant="Darker variant"}
let cast={redder:"Redder variant",yellower:"Yellower variant",bluer:"Bluer variant",greener:"Greener variant",
cleaner:"Cleaner / brighter variant",dirtier:"Dirtier / greyer variant"};
if(pCast.value){bits.push(pCast.value);if(!variant)variant=cast[pCast.value]}
let flake={coarser:"Coarser flake variant",finer:"Finer flake variant"};
if(flake[pFlake.value]){bits.push(pFlake.value+" flake");if(!variant)variant=flake[pFlake.value]}
if(pFlake.value=="face"||pFlake.value=="flop")bits.push(pFlake.value+" effect difference — check flop on spray-out at an angle");
if(!variant)variant="Standard variant";
let extra=bits.length>1?" You noted more than one difference ("+bits.join(", ")+
") — start with the variant above, spray out, then tint toward the other difference(s) if needed.":"";
let tri=pFinish.value.includes("Tri-coat")||pFinish.value.includes("Special");
if(tri)variant="Special / tri-coat — see notes";
let steps=["Look up code <b>"+esc(code)+"</b> in Sikkens MIXIT (Autowave 2.0) — use the Copy colour code for MIXIT button below — and check the variant deck / colour tools for the "+esc(variant.toLowerCase())+".",
"Spray a test card with the recommended groundcoat shade from the formula, same gun set-up and number of coats as the job.",
"Compare the card to the car in daylight and under booth light, face-on and at flop angle, next to an adjacent panel.",
"If it is close but not invisible, plan to blend into the adjacent panel rather than edge-to-edge.",
tri?"Tri-coat/special finish: do a let-down panel with different groundcoat/pearl coats before painting the car.":
"Record the final variant and any tinting on the job so the next painter can repeat it."];
document.getElementById("variantResult").innerHTML=
'<div style="background:#ede9fe;border-radius:12px;padding:14px"><b>🎨 Best variant to start with: '+esc(variant)+'</b>'+
'<p class="small" style="color:#4c1d95">'+esc(veh(j.vehicleId).reg)+" • "+esc(name||jobPaint(j).name||"")+
" • Code "+esc(code)+" ("+esc(pCodeSource.value)+") • "+esc(pFinish.value)+extra+'</p>'+
'<ol style="margin:8px 0;padding-left:20px">'+steps.map(s=>"<li>"+s+"</li>").join("")+'</ol>'+
'<p class="small">This is a starting point from your observations, not a formula. Confirm with a spray-out card before painting.</p>'+
'<button class="btn primary" onclick="saveVariant(\''+j.id+'\',\''+esc(variant).replace(/'/g,"\\'")+'\')">Save to job &amp; pop note to staff</button></div>';
window._variant={jobId:j.id,code,name,variant,source:pCodeSource.value,finish:pFinish.value,bits}}
function saveVariant(jobId,variant){let j=S.jobs.find(x=>x.id==jobId);if(!j)return;
let w=window._variant||{};
j.paint=Object.assign({},j.paint,{colourCode:w.code||j.paint.colourCode,colourName:w.name||j.paint.colourName,
variant,codeSource:w.source||j.paint.codeSource||"",
notes:((j.paint.notes?j.paint.notes+" • ":"")+"Autowave 2.0 "+(w.finish||"")+
(w.bits&&w.bits.length?" • Car vs standard: "+w.bits.join(", "):" • Matches standard")).trim()});
let v=veh(j.vehicleId);if(j.paint.colourCode&&!v.colourCode)v.colourCode=j.paint.colourCode;
if(j.paint.colourName&&!v.colour)v.colour=j.paint.colourName;
notify("paint","🎨 Paint variant chosen — "+v.reg,
(j.paint.colourName||v.colour||"")+" • Code "+j.paint.colourCode+" • Sikkens Autowave 2.0: "+variant+
" • Spray-out still to confirm",j.id);
saveAndSync();render();toast("Variant saved — staff notified")}
/* ---- Updates ---- */
function renderUpdates(){let box=document.getElementById("updatesList");if(!box)return;
let f=document.getElementById("updatesFilter").value;
let list=S.updates.filter(u=>!f||(f=="unread"?!u.seenBy.includes(S.currentUserId):u.type==f));
box.innerHTML=list.map(u=>{let seen=S.currentUserId&&u.seenBy.includes(S.currentUserId);
let names=u.seenBy.map(id=>{let t=tech(id);return t?t.name:""}).filter(Boolean);
return '<div class="update '+(seen?"":"unread")+'"><b>'+(u.type=="parts"?"🧰":u.type=="paint"?"🎨":"🔔")+" "+esc(u.title)+'</b>'+
'<div class="meta">'+esc(u.body)+'</div><div class="meta">'+esc(u.by||"")+" • "+fmtTime(u.ts)+
" • Seen by: "+(names.length?esc(names.join(", ")):"nobody yet")+'</div>'+
'<div class="toolbar" style="margin-top:8px">'+(seen?'<span class="pill ok">✓ Seen by you</span>':
'<button class="btn primary" onclick="markSeen(\''+u.id+'\')">✓ Seen</button>')+
(u.jobId&&S.jobs.some(j=>j.id==u.jobId)?'<button class="btn" onclick="openJob(\''+u.jobId+'\')">Open job</button>':"")+
'</div></div>'}).join("")||'<p class="small">No updates here.</p>'}
/* ---- Damage checker ---- */
const AREAS=[["front","⬆ Front centre"],["frontL","↖ Front left corner"],["frontR","↗ Front right corner"],
["rear","⬇ Rear centre"],["rearL","↙ Rear left corner"],["rearR","↘ Rear right corner"],
["left","⬅ Left side"],["right","➡ Right side"],["roof","Roof / rollover"],["under","Underbody / kerb strike"]];
let area="frontR";
const SIGNS=[["bumper","Bumper cracked / displaced"],["lamp","Lamp cracked, loose or misaligned"],
["gaps","Panel gaps uneven / panels pushed in"],["shut","Bonnet, boot or door won't shut properly"],
["wheel","Wheel / tyre damaged"],["steering","Steering off-centre or pulling"],
["leak","Fluid leak (coolant / oil / washer)"],["airbag","Airbag deployed or SRS warning light"],
["adas","Parking sensor / camera / ADAS fault"],["glass","Glass cracked"],["ride","Ride height uneven / suspension noise"]];
document.getElementById("areas").innerHTML=AREAS.map(a=>'<button type="button" class="btn areaBtn" data-a="'+a[0]+'" onclick="pickArea(\''+a[0]+'\')">'+a[1]+'</button>').join("");
document.getElementById("signs").innerHTML=SIGNS.map(s=>'<label style="font-weight:500"><input type="checkbox" class="sign" value="'+s[0]+'" style="width:auto"> '+s[1]+'</label>').join("");
function pickArea(a){area=a;document.querySelectorAll(".areaBtn").forEach(b=>b.style.background=b.dataset.a==a?"#f59e0b":"#e2e8f0")}
pickArea(area);
const L={likely:3,possible:2,check:1};
function predict(){let sev=document.getElementById("severity").value;
let signs=[...document.querySelectorAll(".sign:checked")].map(x=>x.value);
let P={},W=[],N=[];let add=(part,level,why)=>{if(!P[part]||L[level]>L[P[part].level])P[part]={part,level,why}};
let front=area.startsWith("front"),rear=area.startsWith("rear"),side=area=="left"||area=="right";
let corner=["frontL","frontR","rearL","rearR"].includes(area);
let sName=area.includes("L")||area=="left"?"left":area.includes("R")||area=="right"?"right":"";
if(front){add("Front bumper cover + lower grille","likely","First point of contact; tabs and lower edge often split behind the visible scuff");
add("Bumper reinforcer / crash bar","possible","Absorbs the load behind the cover — check for bend or cracked mounts");
add("Bumper brackets, clips & fixings","likely","Sacrificial clips shear even in light hits");
add("Energy absorber (foam)","possible","Crushes once and does not recover");
add("Headlamp mounting tabs / brackets","possible","Lamps crack at hidden rear mounts");
add("Front panel / slam panel","check","Check alignment with bonnet and lamp gaps");
add("Radiator / condenser pack mounts","check","Pushed-back packs crack plastic end tanks and mounts");
add("Wheel-arch liner & undertray","possible","Often torn at fixing points behind the bumper");
add("Parking sensors, wiring & washer jets","check","Sensors sit in the bumper; looms get pinched")}
if(corner&&front){add(sName+" front wing + liner","possible","Corner load travels into the wing and A-post area");
add(sName+" headlamp unit","possible","Corner hits load the lamp body and adjusters");
add("Washer bottle / pump (if that side)","check","Commonly mounted behind a front corner");
add("Fog lamp / DRL + bracket","possible","Low corner parts take direct load")}
if(rear){add("Rear bumper cover + brackets/clips","likely","Cover and side brackets usually go together");
add("Rear reinforcer / crash bar","possible","Check for bend behind the cover");
add("Boot floor / rear panel","check","Rear panel creases hide under trim and spare wheel");
add("Rear lamp mounting tabs","possible","Hidden rear mounts crack");
add("Parking sensors / rear camera & loom","check","Sensors and camera sit in the impact zone");
add("Exhaust rear section / hangers","check","Rear hits push the exhaust forward on its rubbers");
add("Boot seal & latch alignment","check","Water leaks follow rear panel movement")}
if(corner&&rear){add(sName+" rear quarter panel","possible","Corner load creases the quarter around the lamp and arch");
add(sName+" rear lamp unit","possible","Direct corner load");
add("Fuel filler / EV charge flap area (if that side)","check","Check flap shut lines and inner neck")}
if(side){add(sName+" door skin / door shell","likely","Side load dents skin and can bend the intrusion beam");
add("Door hinges, check strap & latch","check","Doors drop or bind after side hits");
add("Sill / rocker panel","possible","Check inner sill and jacking point, not just the outer skin");
add("B-pillar / A-pillar alignment","check","Pillar movement changes door gaps top to bottom");
add("Mirror, handle, window regulator & door loom","possible","Fitted parts in the door take the shock");
add("Side airbag / curtain & seatbelt pretensioner","check","Side impacts can fire or damage SRS parts — scan it");
add("Wheel-arch liner & side trim clips","likely","Trim clips are one-use in practice")}
if(area=="roof"){add("Roof skin & roof rails","likely","Direct load path");
add("Windscreen / rear screen bonding","check","Glass can be stressed without visible cracks");
add("Pillars (A/B/C) & cant rails","check","Measure before assuming cosmetic");
add("Curtain airbags & headlining","possible","Check SRS deployment and trim damage");
add("Sunroof frame / drains (if fitted)","check","Frames distort and leak")}
if(area=="under"){add("Undertray / sump guard","likely","First contact underneath");
add("Suspension arms, subframe & mounts","possible","Kerb strikes bend arms and shift subframes");
add("Steering rack / track rods","check","Check toe and rack gaiters");
add("Exhaust, fuel/brake lines & floor pan","check","Inspect full length on a ramp");
add("Wheel bearing & hub","possible","Impact noise often appears later")}
if(sev=="light"){Object.values(P).forEach(p=>{if(p.level=="likely"&&!/clips|brackets|cover|trim|undertray/i.test(p.part))p.level="possible"})}
if(sev=="heavy"||sev=="severe"){add("Inner structural panel / chassis leg end","possible","Heavy load travels past bolt-on parts into the structure");
add("Panel alignment / jig & measuring check","likely","Gaps and shut lines need measuring, not eyeballing");
W.push("Heavy hit: do not order final parts until stripped and measured — hidden structural damage changes the estimate.");
N.push("Strip and photograph hidden damage before ordering; send supplementary estimate if structure is involved.")}
if(sev=="severe"){add("SRS components (airbags, pretensioners, control unit)","possible","Severe impacts commonly fire or lock SRS parts");
W.push("⚠️ Severe damage: check manufacturer repair method, high-voltage isolation on EV/hybrid, and whether the vehicle is repairable at all before stripping further.")}
if(signs.includes("bumper"))add("Bumper brackets, clips & fixings","likely","Displaced bumpers have usually broken their mounts");
if(signs.includes("lamp")){add("Lamp unit (complete)","likely","Cracked/misaligned lamps rarely reseal or re-aim");
add("Lamp wiring connector & adjuster motors","check","Connectors crack and motors stall after impact");
N.push("Headlamp aim check after repair.")}
if(signs.includes("gaps")||signs.includes("shut")){add("Hinges, latch & striker adjustment/replacement","possible","Shut-line problems point to hinge or aperture movement");
add("Inner aperture / pillar alignment check","likely","Uneven gaps mean something behind has moved");
N.push("Measure apertures and compare side-to-side before paint.")}
if(signs.includes("wheel")||signs.includes("steering")||signs.includes("ride")){
add("Suspension arm(s), hub & wheel bearing","possible","Wheel load bends arms and damages bearings");
add("Track rod end / steering rack gaiter","check","Bent track rods hide behind gaiters");
add("Wheel alignment (4-wheel) + tyre inspection","likely","Any wheel/steering symptom needs geometry checked");
W.push("⚠️ Steering/suspension symptoms: do not road-test at speed until inspected on a ramp.");
N.push("Book 4-wheel alignment after suspension work; check tyre sidewall inside and out.")}
if(signs.includes("leak")){add("Radiator / condenser / intercooler (as fitted)","possible","Leaks after a hit usually mean a cracked core or end tank");
add("Coolant hoses, clips & washer bottle/pump","check","Trace the leak — washer fluid is often mistaken for coolant");
W.push("⚠️ Fluid leak: identify it before running the engine; coolant loss overheats fast.")}
if(signs.includes("airbag")){add("Airbag(s), pretensioners & SRS control unit","likely","Deployed SRS parts are single-use; units often need replacing/resetting per manufacturer method");
add("Crash sensors & SRS wiring","check","Sensors in the impact zone may be damaged");
W.push("⚠️ SRS deployed/lit: follow manufacturer method exactly; scan with suitable diagnostic kit before and after.");
N.push("Diagnostic scan (pre- and post-repair) and record fault codes.")}
if(signs.includes("adas")){add("ADAS sensor / radar / camera + bracket","possible","Brackets bend millimetres and throw calibration out");
add("Sensor wiring & connectors","check","Pinched looms cause intermittent faults");
N.push("ADAS recalibration after repair (static/dynamic as manufacturer specifies) — book it before handover.")}
if(signs.includes("glass")){add("Glass + bonding kit / seals","likely","Cracked glass is replaced, not repaired, in structural apertures");
add("Window regulator, channels & door membrane","check","Glass runs get bent in side hits");
N.push("If a camera sits behind the windscreen, it will need recalibration after glass replacement.")}
if(front)N.push("Check cooling fan operation and air-con performance before handover.");
if(rear)N.push("Water-test boot/rear lamps after repair; check spare wheel well for creasing.");
N.push("Road test, wash, and final quality check against the estimate before marking Ready to collect.");
let order=["likely","possible","check"],labels={likely:"🔴 Likely needed",possible:"🟠 Possible — order/inspect",check:"🔵 Check on strip"};
let areaName=AREAS.find(a=>a[0]==area)[1];
let html="<h3>"+esc(areaName)+" • "+esc(sev)+"</h3>";
order.forEach(lv=>{let items=Object.values(P).filter(p=>p.level==lv);if(!items.length)return;
html+="<h4>"+labels[lv]+" ("+items.length+")</h4>"+items.map(p=>
'<label style="font-weight:500;border-top:1px solid #e2e8f0;padding:8px 0"><input type="checkbox" class="partTick" style="width:auto" value="'+esc(p.part)+'"> <b>'+esc(p.part)+'</b><div class="meta">'+esc(p.why)+'</div></label>').join("")});
if(W.length)html+='<div style="background:#fee2e2;border-radius:10px;padding:12px;margin:12px 0">'+W.map(esc).join("<br>")+'</div>';
html+="<h4>Next steps</h4><ul>"+[...new Set(N)].map(n=>"<li>"+esc(n)+"</li>").join("")+"</ul>";
html+='<label>Save this prediction onto a job</label><select id="saveToJob"><option value="">— choose job —</option>'+
opts(S.jobs,j=>veh(j.vehicleId).reg+" — "+cust(j.customerId).name)+'</select>'+
'<div class="toolbar" style="margin-top:12px"><button class="btn primary" onclick="autoOrder()">🧰 Auto-order to Parts Dept</button>'+
'<button class="btn" onclick="copyParts()">📋 Copy parts list</button>'+
'<button class="btn good" onclick="savePrediction()">Save to job</button></div>'+
'<p class="small">Auto-order sends ticked parts to the Parts Department queue and pops a note to all staff. If nothing is ticked, it sends the likely + possible parts (not check-on-strip). Tick parts off as you strip.</p>';
document.getElementById("prediction").innerHTML=html;
window._pred={areaName,sev,parts:Object.values(P),warnings:W,next:[...new Set(N)]};
document.getElementById("prediction").scrollIntoView({behavior:"smooth"})}
function predText(){let p=window._pred;if(!p)return"";
let ticked=[...document.querySelectorAll(".partTick:checked")].map(x=>x.value);
let parts=ticked.length?p.parts.filter(x=>ticked.includes(x.part)):p.parts;
return "Damage prediction — "+p.areaName+" ("+p.sev+")\n"+
["likely","possible","check"].map(lv=>{let i=parts.filter(x=>x.level==lv);
return i.length?lv.toUpperCase()+":\n"+i.map(x=>"• "+x.part+" — "+x.why).join("\n"):""}).filter(Boolean).join("\n")+
(p.warnings.length?"\nWarnings: "+p.warnings.join(" "):"")+"\nNext steps: "+p.next.join(" ")}
function copyParts(){let t=predText();if(!t)return;
if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(t).then(()=>toast("Parts list copied")).catch(()=>prompt("Copy your parts list:",t));
else prompt("Copy your parts list:",t)}
function chosenParts(){let p=window._pred;if(!p)return[];
let ticked=[...document.querySelectorAll(".partTick:checked")].map(x=>x.value);
return ticked.length?p.parts.filter(x=>ticked.includes(x.part))
:p.parts.filter(x=>x.level=="likely"||x.level=="possible")}
function autoOrder(){let id=document.getElementById("saveToJob").value;
if(!id)return toast("Choose a job first, then auto-order");
let parts=chosenParts();if(!parts.length)return toast("No parts to order — run Predict first");
let o=createOrder(id,parts.map(x=>({part:x.part,qty:1,level:x.level,why:x.why})),
"Damage checker ("+(window._pred?window._pred.areaName+", "+window._pred.sev:"")+")");
let j=S.jobs.find(x=>x.id==id);
if(j&&j.stage=="Booked in")j.stage="Awaiting parts";
saveAndSync();render();toast("Sent to Parts Department — "+parts.length+" part(s)");
showTab("parts")}
function savePrediction(){let id=document.getElementById("saveToJob").value;
if(!id)return toast("Choose a job first");let j=S.jobs.find(x=>x.id==id);
j.notes=((j.notes?j.notes+"\n\n":"")+predText()).trim();
notify("job","Damage prediction saved — "+veh(j.vehicleId).reg,
(window._pred?window._pred.areaName+" ("+window._pred.sev+"), "+window._pred.parts.length+" predicted part(s).":""),j.id);
if(S.settings.autoOrder){let parts=chosenParts();
if(parts.length)createOrder(id,parts.map(x=>({part:x.part,qty:1,level:x.level,why:x.why})),
"Auto-order on save ("+(window._pred?window._pred.areaName:"")+")")}
saveAndSync();render();toast("Prediction saved to "+veh(j.vehicleId).reg)}
render();loadPaintJob();checkNewPops();
