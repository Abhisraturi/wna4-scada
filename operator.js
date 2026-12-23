let writable={},revision=0,pending=null,sending=false;
function editControl(i){
 const tag=i.tag||i.links.value;
 const rule=writable[tag];
 if(!rule||sending)return;
 const device=config[rule.device], numeric=rule.kind==='number',pulse=rule.kind==='pulse';
 const expected={[tag]:feed[tag]};
 if(rule.kind==='mode'){
  for(const key of ['Stack_Flow_Meter_Validation_Bit','Stack_Flow_Measure_Mode'])expected[key]=feed[key];
 }
 pending={tag,expected,generation,revision,value:pulse?true:!feed[tag],kind:rule.kind,feedback:i.links?.upColor};
 $('changeTitle').textContent=numeric?'Edit '+tag:i.label;
 $('destination').textContent=device.name+' • '+device.ip+':'+device.port+' • Unit '+device.unit+' • '+(numeric?'Register ':'Coil ')+rule.address;
 $('numberLine').hidden=!numeric;
 $('entry').disabled=!numeric;
 $('entry').value=numeric?feed[tag].toFixed(i.digits):'';
 $('changeInfo').textContent=numeric?'Current value '+$('entry').value+' • '+device.plain:
   pulse?tag+' • '+device.pulseMs+' ms pulse. '+(pending.feedback?'Feedback: '+pending.feedback:'No separate feedback is mapped.'):
   tag+' • '+(feed[tag]?'ON → OFF':'OFF → ON')+(rule.kind==='mode'?'. The other flow mode will be cleared.':'');
 $('sendResult').textContent='';
 $('send').hidden=false;
 $('cancel').textContent='Cancel';
 $('change').showModal();
 if(numeric)$('entry').select();else $('cancel').focus();
}
$('change').oncancel=e=>{if(sending)e.preventDefault()};
$('cancel').onclick=()=>$('change').close();
$('changeForm').onsubmit=async e=>{
 e.preventDefault();
 if(!pending||sending||$('send').hidden)return;
 const op=pending;
 if(op.kind==='number')op.value=$('entry').valueAsNumber;
 sending=true;
 $('send').disabled=$('cancel').disabled=true;
 $('entry').disabled=true;
 $('sendResult').textContent='Waiting for device response…';
 try{
  const response=await fetch('/write',{headers,method:'POST',body:JSON.stringify(op),signal:AbortSignal.timeout(20000)});
  const data=await response.json();
  if(!data.ok)throw Error(data.error||'No acknowledgement');
  $('sendResult').textContent=op.kind==='pulse'?'Pulse acknowledged and released. '+(op.feedback?'Check the feedback indicator for process status.':'Mode is unconfirmed.'):'Write verified by device readback.';
 }catch(err){
  $('sendResult').textContent=err.name==='Error'?err.message:'Result unknown. Check device state before retrying.';
 }finally{
  $('send').hidden=true;
  $('cancel').textContent='Close';
  $('send').disabled=$('cancel').disabled=false;
  sending=false;pending=null;
  request();
 }
};

