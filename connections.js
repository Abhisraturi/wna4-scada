const online=location.protocol==='http:'&&location.hostname==='127.0.0.1';
const headers={'X-K8':'__GATEWAY_TOKEN__','Content-Type':'application/json'};
let config=/*DEFAULTS*/,generation=-1,states={},serial=0,writingEnabled=false,requestBusy=false;
const orderOptions=['','ABCD','BADC','CDAB','DCBA'].map(o=>'<option value="'+o+'">'+(o||'Select')+'</option>').join('');
function connections(){
 $('message').textContent='';
 $('armed').checked=writingEnabled;
 $('endpoints').replaceChildren();
 for(const [k,d] of Object.entries(config)){

  const row=$('endpoints').insertRow();
  row.innerHTML='<td><input type="checkbox" id="'+k+'enabled"></td><td>'+d.name+'<br><small>Modbus TCP</small></td>'+
   '<td><input required size="15" id="'+k+'ip"></td><td><input type="number" required min="1" max="65535" id="'+k+'port"></td>'+
   '<td><input required type="number" min="0" max="255" id="'+k+'unit"></td><td><select id="'+k+'plain">'+orderOptions+'</select></td>'+
   '<td id="'+k+'status"></td>';
  if(k==='plc')$('plcplain').parentElement.textContent='Coils only';
  for(const [field,value] of Object.entries(d)){
   const input=$(k+field);
   if(!input)continue;
   input.setAttribute('aria-label',d.name+' '+field);
   if(field==='enabled')input.checked=value;else input.value=value??'';
  }
  $(k+'status').textContent=states[k]||'Stopped';
 }
 $('connections').showModal();
}
function formConfig(){
 const result=structuredClone(config);
 for(const [k,d] of Object.entries(result)){
  for(const field of Object.keys(d)){
   const input=$(k+field);
   if(!input)continue;
   d[field]=field==='enabled'?input.checked:input.type==='number'?(input.value===''?null:input.valueAsNumber):input.value.trim();
  }
 }
 return result;
}
function clearFeed(){
 feed={};writable={};stamp=0;paint();
}
async function request(settings){
 if(!settings&&requestBusy)return;
 requestBusy=true;
 const id=++serial;
 try{
  const response=await fetch(settings?'/config':'/state',{headers,signal:AbortSignal.timeout(3000),
     ...(settings?{method:'POST',body:JSON.stringify(settings)}:{})});
  if(response.status===403&&!settings&&!sending&&!document.querySelector('dialog[open]')){
   if(!sessionStorage.getItem('k8Reload')){
    sessionStorage.setItem('k8Reload','1');
    location.reload();
    return;
   }
  }
  if(!response.ok)throw Error('Gateway unavailable');
  sessionStorage.removeItem('k8Reload');
  const data=await response.json();
  if(id!==serial)return;
  if(data.error){$('message').textContent=data.error;return}
  writable=data.writable||{};revision=data.revision;generation=data.generation;config=data.config;states=data.states;feed=data.tags;
  for(const k in states)if($(k+'status'))$(k+'status').textContent=states[k];
  if(data.lastMaintenance===true){
   lastServer=[config.server.ip,config.server.port,config.server.unit].join('/');
   lastMaintenance=true;
  }
  stamp=Object.keys(feed).length?Date.now():0;
  writingEnabled=data.armed;
  $('mode').dataset.state=data.armed?'armed':data.active?'live':'';
  $('mode').textContent=data.armed?'Writes enabled':data.active?'Read only · Polling':'Read only · Stopped';
  notice(data.active?Object.keys(feed).length+' / '+data.total+' tags available':'Open Connections to configure devices');
  if(settings)$('armed').checked=data.armed;
  if(settings)$('message').textContent='Settings saved. Polling continues automatically.';
  paint();

 }catch{
  if(id!==serial)return;
  states=Object.fromEntries(Object.keys(config).map(k=>[k,'Disconnected']));
  writingEnabled=false;
  $('mode').dataset.state='';
  clearFeed();$('mode').textContent='DISCONNECTED';notice('Gateway offline · Retrying automatically');
  for(const k in config)if($(k+'status'))$(k+'status').textContent='Disconnected';
 }finally{if(id===serial)requestBusy=false}
}
$('devices').onsubmit=e=>{
 e.preventDefault();
 const data=formConfig();
 if(!Object.values(data).some(d=>d.enabled)){$('message').textContent='Select at least one device.';return}
 request({config:data,active:true,armed:$('armed').checked});
};
$('save').onclick=()=>{
 if(!$('devices').reportValidity())return;
 const data=formConfig();
 if(online)return;
 const a=document.createElement('a');
 a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));
 a.download='wna4-connections.json';a.click();
 setTimeout(()=>URL.revokeObjectURL(a.href),1000);
};

draw('main menu');
if(online){
 request().then(()=>{if(location.hash==='#connections')connections()});setInterval(()=>request(),1000);

}else{
 $('intro').textContent='Open Start Live.cmd in the project folder to save settings and connect. This file preview can export settings only.';
 $('start').hidden=true;$('save').hidden=false;$('save').textContent='Export settings';
 notice('Run Start Live.cmd to connect');
}
</script></html>

