let writable={},revision=0,sending=false,editing=null;
let lastMaintenance=null,lastServer='',messageTimer;
function result(text,kind){
 clearTimeout(messageTimer);
 const el=$('sendResult');
 el.hidden=false;el.dataset.kind=kind;el.textContent=text;
 if(kind==='ok')messageTimer=setTimeout(()=>{el.hidden=true},6500);
}
function prepare(i){
 const tag=i.tag||i.links.value,rule=writable[tag];
 if(!rule||sending)return null;
 const expected={[tag]:feed[tag]};
 if(rule.kind==='mode'){
  for(const key of ['Stack_Flow_Meter_Validation_Bit','Stack_Flow_Measure_Mode'])expected[key]=feed[key];
 }
 return {tag,expected,generation,revision,value:rule.kind==='toggle'?!feed[tag]:true,kind:rule.kind,feedback:i.links?.upColor,label:i.label||tag};
}
function bindField(el){
 el.inputMode='decimal';
 el.onfocus=()=>{
  const op=prepare(el.item);
  if(!op)return;
  editing={el,op,initial:el.value};el.select();
 };
 el.onblur=()=>{if(editing?.el===el){editing=null;paint()}};
 el.onkeydown=e=>{
  if(e.key==='Escape'){el.blur();return}
  if(e.key!=='Enter'||e.repeat||editing?.el!==el)return;
  e.preventDefault();
  const {op,initial}=editing;
  const raw=el.value.trim();
  if(!/^[+-]?(?:\d+(?:\.\d{0,2})?|\.\d{1,2})$/.test(raw)){
   result('Enter a number with up to two decimal places.','error');return;
  }
  op.value=Number(raw);
  el.blur();
  if(Number(initial)!==op.value)sendCommand(op);
 };
}
function editControl(i){sendCommand(prepare(i))}
async function sendCommand(op){
 if(!op||sending)return;
 if(!writable[op.tag]||op.generation!==generation||op.revision!==revision||
    Object.keys(op.expected).some(k=>feed[k]!==op.expected[k])){
  result('Reading changed or connection lost. No command sent.','error');return;
 }
 sending=true;paint();
 result('Sending · '+op.label,'waiting');
 try{
  const response=await fetch('/write',{headers,method:'POST',body:JSON.stringify(op),signal:AbortSignal.timeout(25000)});
  const data=await response.json();
  if(!data.ok)throw Error(data.error||'No acknowledgement');
  result(op.label+' · '+(op.kind==='pulse'?'Pulse released. '+(op.feedback?'Check device feedback.':'No mode feedback available.'):'Device readback verified.'),'ok');
 }catch(err){
  result(op.label+' · '+(err.name==='Error'?err.message:'Result unknown. Check the device before retrying.'),'error');
 }finally{
  writable={};sending=false;paint();request();
 }
}
function quality(key){
 const status=states[key]||(online?'Connecting':'Preview');
 if(/^\d+ read$/.test(status))return ['good','Connected'];
 if(['Connecting','Disabled','Preview','Set float order'].includes(status)||status.includes('unavailable'))return ['bad',status];
 return ['lost',status];
}
function paintAlerts(){
 const device=config.server,source=[device.ip,device.port,device.unit].join('/');
 if(lastServer!==source){lastMaintenance=null;lastServer=source}
 const current=feed.Maintaince_2;
 if(typeof current==='boolean')lastMaintenance=current;
 const alert=$('maintenanceAlert');
 const uncertain=current==null&&lastMaintenance===true;
 alert.hidden=!(current===true||uncertain);
 document.body.classList.toggle('maintaining',!alert.hidden);
 alert.classList.toggle('uncertain',uncertain);
 const title=uncertain?'Maintenance last seen active':'Maintenance mode active';
 if($('maintenanceTitle').textContent!==title)$('maintenanceTitle').textContent=title;
 $('maintenanceDetail').textContent=uncertain?'Outlet feedback lost · Verify device state':'Stack outlet · Maintenance feedback ON';
 const bad=[],lost=[];
 for(const [key,d] of Object.entries(config)){
  const [level,label]=quality(key);
  if(level!=='good')(level==='lost'?lost:bad).push(d.name+' — '+label);
 }
 const panel=$('connectionAlert'),issues=[...lost,...bad];
 panel.dataset.level=lost.length?'lost':bad.length?'bad':'good';
 const headline=lost.length?'Connection fault':bad.length?'Connections incomplete':'All devices connected';
 const details=issues.join('   •   ');
 if($('connectionTitle').textContent!==headline)$('connectionTitle').textContent=headline;
 if($('connectionDetail').textContent!==details)$('connectionDetail').textContent=details;
 $('connectionIcon').textContent=issues.length?'!':'✓';
}
