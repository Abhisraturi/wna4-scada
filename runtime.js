const paths={
 overview:'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
 values:'M3 6h4m4 0h10M3 12h10m4 0h4M3 18h4m4 0h10 M7 4h4v4H7z M13 10h4v4h-4z M7 16h4v4H7z',
 validation:'M9 3H5v18h14V3h-4M9 2h6v4H9z M8 13l3 3 5-6',
 wind:'M3 8h12a3 3 0 1 0-3-3 M2 12h17a2.5 2.5 0 1 1-2.5 2.5 M4 16h7a3 3 0 1 1-3 3',
 connect:'M8 2v5m8-5v5M5 7h14v3a7 7 0 0 1-14 0zM12 17v5',
 full:'M3 9V3h6m6 0h6v6m0 6v6h-6M9 21H3v-6',
 lock:'M5 10h14v11H5zM8 10V7a4 4 0 0 1 8 0v3M12 14v3',
 tool:'M14 5a6 6 0 0 0-2 6L3 19l2 2 9-8a6 6 0 0 0 7-8l-4 4-3-3 3-4q-2 0-3 3z',
 network:'M9 3h6v5H9z M3 16h6v5H3z M15 16h6v5h-6z M12 8v4M6 16v-4h12v4',
 plc:'M5 5h14v14H5z M9 9h6v6H9z M9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3',
 server:'M3 3h18v7H3z M3 14h18v7H3z M7 6.5h1M7 17.5h1',
 meter:'M3 18a10 10 0 1 1 18 0H3zM12 15l5-6M6 13h1m5-7v1m5 6h1',
 atom:'M9 7a3 3 0 1 1-6 0 3 3 0 1 1 6 0M21 7a3 3 0 1 1-6 0 3 3 0 1 1 6 0M15 18a3 3 0 1 1-6 0 3 3 0 1 1 6 0M7 10l4 5m2 0 4-5M9 7h6',
 gas:'M4 18a4 4 0 1 1 2-7 5 5 0 1 1 10-2 4.5 4.5 0 1 1 3 9z M4 5h1m15-1h1',
 flask:'M8 3h8M10 3v7l-6 9q-1 2 2 2h12q3 0 2-2l-6-9V3M8 14h8',
 clock:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M12 6v6l4 2'
};
function icon(key,size=19){
 return '<svg aria-hidden="true" width="'+size+'" height="'+size+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="'+paths[key]+'"/></svg>';
}
const sections=[
 ['main menu','Overview','overview','Stack overview'],
 ['values','Values','values','Reference values'],
 ['validation','Validation','validation','Analyser validation'],
 ['drift validation','Flow drift','wind','Flow meter drift']
];
function foldMenu(folded){
 document.body.classList.toggle('folded',folded);
 $('fold').setAttribute('aria-expanded',String(!folded));
 $('fold').title=folded?'Expand navigation':'Collapse navigation';
 $('fold').setAttribute('aria-label',$('fold').title);
}
foldMenu(innerWidth<=1050);
$('fold').onclick=()=>foldMenu(!document.body.classList.contains('folded'));
for(const [id,label,key] of sections){
 const btn=document.createElement('button');
 btn.innerHTML=icon(key)+'<span>'+label+'</span>';btn.title=label;btn.setAttribute('aria-label',label);btn.dataset.page=id;
 btn.onclick=()=>{draw(id);if(innerWidth<=760)foldMenu(true)};
 document.querySelector('nav').append(btn);
}
$('source').innerHTML=icon('connect')+'<span>Connections</span>';
$('expand').innerHTML=icon('full')+'<span>Full screen</span>';
$('expand').onclick=async()=>{try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen()}catch{notice('Full screen unavailable in this browser')}};
$('security').innerHTML=icon('lock',15)+'Auto-calibration disabled';
function tick(){$('clock').innerHTML=icon('clock',15)+new Date().toLocaleString('en-GB',{day:'2-digit',month:'short',year:'numeric',hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false})}
tick();setInterval(tick,1000);
const measurements=[
 ['N₂O','Nitrous oxide','mg/m³','atom','#047b74','#def5f0'],
 ['NO','Nitric oxide','ppm','flask','#326ac8','#e8f0ff'],
 ['NO₂','Nitrogen dioxide','ppm','gas','#7650b9','#f0e9ff'],
 ['Flow','Stack gas flow','kg/hr','wind','#b26806','#fff2d9']
];
const labels={
 Maintaince_2:'Outlet maintenance',VALIDATION_MODE_BIT:'Validation mode',PRB1_MEAS_BIT:'Measure mode',
 ZERO_CAL_HMI:'Zero · N₂',LOW_POINT_VALIDATION_HMI:'Low · N₂O 20–30%',MID_POINT_VALIDATION_HMI:'Mid · N₂O 50–60%',HIGH_POINT_VALIDATION_HMI:'High · N₂O 80–100%',
 Stack_Flow_Meter_Validation_Bit:'Validation mode',Stack_Flow_Measure_Mode:'Measure mode',
 ZERO_DRIFT_CYCLE_CMD:'Start zero drift check',MID_DRIFT_CYCLE_CMD:'Start mid-span drift check',SPAN_DRIFT_CYCLE_CMD:'Start span drift check',DRIFT_CHECK_CYCLE_CMD:'Start full drift cycle'
};
const symbol=(key,size=22)=>'<span class="symbol">'+icon(key,size)+'</span>';
const heading=(key,title)=>'<div class="title">'+icon(key,21)+'<h2>'+title+'</h2></div>';
const valuesRows=['NO cylinder','N₂O low · 20–30%','N₂O mid · 50–60%','N₂O span · 80–100%'];
function draw(name){
 editing=null;
 page=name;
 document.title=$('pageTitle').textContent=name.toUpperCase();
 $('heading').textContent=sections.find(s=>s[0]===name)[3];
 for(const btn of document.querySelectorAll('nav button')){
  if(btn.dataset.page===name)btn.setAttribute('aria-current','page');else btn.removeAttribute('aria-current');
 }
 const items=pages[name].items;
 const controls=items.filter(i=>i.links?.value).sort((a,b)=>Object.keys(labels).indexOf(a.links.value)-Object.keys(labels).indexOf(b.links.value));
 const fields=items.filter(i=>i.tag);
 if(name==='main menu'){
  screenEl.innerHTML='<div class="tiles">'+measurements.map(([short,long,unit,key,tone,pale],idx)=>
   '<article class="tile" style="--tone:'+tone+';--pale:'+pale+'"><div class="tileTop"><div><h2>'+short+'</h2><small>'+long+'</small></div>'+symbol(key,25)+'</div><div class="mainValue"><input readonly tabindex="-1" aria-label="'+channels[idx]+'"><span>'+unit+'</span></div></article>').join('')+
   '</div><div class="split"><section class="panel"><div class="sectionTitle">'+heading('network','Device status')+'<small>Modbus TCP</small></div>'+
   Object.keys(config).map(k=>'<div class="device" data-id="'+k+'">'+symbol(k==='flow'?'meter':k==='analyser'?'gas':k,18)+'<h3>'+config[k].name+'</h3><span class="ip"></span><span class="status"></span></div>').join('')+
   '</section><section class="panel maintenance"><div class="sectionTitle">'+heading('tool','Maintenance')+'</div><div class="line"><div><h3>Stack outlet</h3><small>Maintenance mode</small></div><span class="status"></span></div><button data-command></button></section></div>';
 }else if(name==='values'){
  fields.sort((a,b)=>Math.abs(a.y-b.y)<20?a.x-b.x:a.y-b.y);
  screenEl.innerHTML='<section class="panel"><div class="sectionTitle">'+heading('values','Cylinder and span settings')+'</div><div class="settings">'+
   ['Reference','Minimum','Maximum','Expected','Unit'].map(t=>'<span class="caption">'+t+'</span>').join('')+
   valuesRows.map((label,row)=>'<div><span class="rowLabel">'+label+'</span>'+['Minimum','Maximum','Expected'].map((t,col)=>'<label data-caption="'+t+'"><input readonly aria-label="'+fields[row*3+col].tag+'"></label>').join('')+'<small>'+(row?'mg/m³':'ppm')+'</small></div>').join('')+
   '</div><p class="hint">When writes are enabled, type a value and press Enter to send it directly. Escape cancels the edit.</p></section>';
 }else{
  const drift=name==='drift validation';
  screenEl.innerHTML='<section class="panel">'+heading(drift?'wind':'validation',drift?'FT-5101 · Drift checks':'WNA-4 · Validation controls')+
   '<div class="controlGrid">'+controls.map((i,j)=>'<button class="control" data-command aria-label="'+labels[i.links.value]+'">'+symbol(j===0?'validation':j===1?'meter':drift?'wind':'flask')+'<span class="detail">'+labels[i.links.value]+'<small>'+(i.links.value==='VALIDATION_MODE_BIT'?'Coil 43 readback':i.links.upColor?'Device feedback':'No feedback mapped')+'</small></span><span class="status"></span></button>').join('')+
   '</div><p class="hint">'+(drift?'Validation enables drift checks. Measure clears validation. Set the flow pulse in Connections. All cycle signals must be idle.':'Validation holds coil 43 ON and unlocks Zero, Low, Mid and High. Measure clears it. Set the PLC pulse in Connections first.')+'</p></section>';
 }
 for(const el of screenEl.querySelectorAll('input')){
  el.item=fields.find(i=>i.tag===el.getAttribute('aria-label'));
  el.title=el.item.tag;
  if(name==='values')bindField(el);
 }
 screenEl.querySelectorAll('[data-command]').forEach((el,j)=>{
  const i=controls[j];el.item={...i,label:labels[i.links.value]};
  el.title=[i.links.value,i.links.upColor].filter(Boolean).join(' / ');
  el.onclick=e=>{if(e.detail<2)editControl(el.item)};
  el.onkeydown=e=>{if(e.repeat)e.preventDefault()};
 });
 paint();
}
function badge(el,text,style=''){
 el.textContent=text;el.className='status '+style;
}
function paint(){
 paintAlerts();
 for(const line of screenEl.querySelectorAll('.device')){
  const key=line.dataset.id,d=config[key],status=states[key]||'Stopped';
  line.querySelector('.ip').textContent=d.ip+':'+d.port;
  const [level,label]=quality(key);
  line.dataset.level=level;
  badge(line.querySelector('.status'),label,level);
  line.title=status;
 }
 for(const el of screenEl.querySelectorAll('input')){
  const i=el.item,num=feed[i.tag];
  const editable=page==='values'&&!!writable[i.tag]&&!sending;
  if(editing?.el===el&&(!editable||editing.op.generation!==generation)){
   editing=null;result('Edit cancelled because the connection changed.','error');
  }
  el.readOnly=!editable;
  if(editing?.el!==el)el.value=Number.isFinite(num)?num.toFixed(i.digits):'—';
  el.tabIndex=editable?0:-1;
  if(page==='main menu'){
   el.style.width=Math.max(1.1,el.value.length*.64)+'em';
   el.style.fontSize=el.value.length>3?'min(40px,'+(116/el.value.length)+'cqi)':'';
  }
 }
 for(const btn of screenEl.querySelectorAll('[data-command]')){
  const l=btn.item.links,on=feed[l.upColor],maintenance=page==='main menu';
  btn.disabled=sending||!writable[l.value]||!!feed[l.disabled];
  const target=maintenance?screenEl.querySelector('.maintenance .status'):btn.querySelector('.status');
  badge(target,!l.upColor?'Command':on==null?'Unavailable':on?'Active':maintenance?'Off':'Idle',on?'good':'');
  if(on!=null)btn.setAttribute('aria-pressed',String(on));else btn.removeAttribute('aria-pressed');
  if(maintenance)btn.innerHTML=icon(btn.disabled?'lock':'tool',17)+(on==null?'Outlet maintenance':on?'Exit maintenance':'Enter maintenance');
 }
}
