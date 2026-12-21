'use strict';

// Shared time scale with the audio waveform, independent of the visual SV.
function createDifficulty(){
 const graph=$('histogram'),metric=$('metric'),tip=$('barTip'),dialog=$('barDialog');
 const saved=localStorage.measureMetric;
 if(['ln','overall','dan'].includes(saved))metric.value=saved;
 let bars=[],hover=-1,active=-1,version=0,last='',max=0,peak=-1,tableRows=[];
 const value=x=>Number.isFinite(x)?x.toFixed(1):'—';
 function index(ms){
  const i=timeIndex(bars,ms,true)-1;
  return i>=0&&ms<bars[i].end?i:-1;
 }
 function clear(){
  version++;bars=[];hover=active=-1;last='';tableRows=[];
  $('barRows').replaceChildren();
  $('measures').disabled=metric.disabled=true;
  $('barValue').textContent='推定中…';$('fullDan').textContent='';$('fullDan').title='';
  tip.hidden=true;
  graph.getContext('2d').clearRect(0,0,graph.width,graph.height)
 }
 async function load(id){
  const token=version;
  try{
   const data=await json('/difficulty/'+id);
   if(token!==version)return;
   if(!data.bars?.length){$('barValue').textContent=data.error||'小節データなし';return}
   bars=data.bars.map((b,i)=>({...b,num:i+1}));
   $('fullDan').textContent='全曲 LN '+value(data.full);
   $('fullDan').title=data.label;
   $('barSummary').textContent=bars.length+' 小節　'+$('fullDan').textContent+'　'+data.label;
   $('measures').disabled=metric.disabled=false;
   chooseMetric()
  }catch{
   if(token===version)$('barValue').textContent='推定できません。サーバーの再起動を確認してください'
  }
 }
 function chooseMetric(){
  const key=metric.value;
  peak=-1;max=-1;
  bars.forEach((b,i)=>{
   if(Number.isFinite(b[key])&&b[key]>max){peak=i;max=b[key]}
  });
  max=Math.max(1,max);
  last='';paint(clock())
 }
 metric.onchange=()=>{localStorage.measureMetric=metric.value;chooseMetric();metric.blur()};
 function paint(t){
  if(!bars.length)return;
  const i=index(t),width=graph.clientWidth,height=graph.clientHeight;
  if(i!==active&&dialog.open){
   tableRows[active]?.classList.remove('current');
   tableRows[i]?.classList.add('current')
  }
  active=i;
  const state=[i,hover,width,height,devicePixelRatio].join(',');
  if(last===state||!width||!height)return;
  last=state;
  const j=hover<0?i:hover,key=metric.value;
  $('barValue').textContent=j<0?'—':(key==='dan'&&j+7<bars.length?
    '第'+(j+1)+'〜'+(j+8)+'小節':'第'+(j+1)+'小節')+'　'+value(bars[j][key]);
  const g=canvas(graph,width,height),x=ms=>ms*width/dur;
  for(const [k,b] of bars.entries()){
   const left=x(b.start),w=x(b.end)-left,v=b[key];
   const h=Number.isFinite(v)?Math.max(2,v/max*(height-5)):1;
   const color=k===i?'#66ecd1':k===hover?'#ffffff':k===peak?'#ffbc69':'#818fe1';
   g.fillStyle=color;
   g.fillRect(left,height-h,Math.max(.7,w-(w>2?1:0)),h);
   if(k===i||k===hover||k===peak)g.fillRect(left,0,Math.max(2,w-1),2)
  }
 }
 function pointed(e){
  const r=graph.getBoundingClientRect();
  return index((e.clientX-r.left)*dur/r.width)
 }
 graph.onpointermove=e=>{
  hover=pointed(e);paint(clock());
  tip.hidden=hover<0;
  if(hover<0)return;
  const b=bars[hover];
  tip.textContent='第'+b.num+'小節　'+fmt(b.start)+' – '+fmt(b.end)+
    '\nPRISM LN '+value(b.ln)+'　総合 '+value(b.overall)+
    '\n8小節 LN段位 '+value(b.dan)+'　持越 '+b.carry+'本';
  tip.style.left=clamp(e.clientX-graph.getBoundingClientRect().left-tip.offsetWidth/2,0,graph.clientWidth-tip.offsetWidth)+'px'
 };
 graph.onpointerleave=()=>{hover=-1;tip.hidden=true;paint(clock())};
 graph.onclick=e=>{const b=bars[pointed(e)];if(b)seek(b.start)};
 function jumpTo(b,select){
  dialog.close();
  if(select){
   audio.pause();setLoop(false);
   start=clamp(b.start,0,dur);end=clamp(b.end,start,dur);bounds()
  }
  seek(b.start)
 }
 function populate(){
  const key=$('barOrder').value,ordered=[...bars];
  if(key!=='time')ordered.sort((a,b)=>(b[key]??-1)-(a[key]??-1));
  const body=$('barRows');
  body.replaceChildren();
  for(const b of ordered){
   const row=body.insertRow();tableRows[b.num-1]=row;
   row.classList.toggle('current',active===b.num-1);
   row.insertCell().textContent=b.num;
   const go=document.createElement('button');
   go.className='plain';go.textContent=fmt(b.start);go.title='小節の先頭へ移動';
   row.insertCell().append(go);
   for(const field of ['ln','overall','dan']){
    const cell=row.insertCell();cell.textContent=value(b[field]);
    if(key===field)cell.className='ranked'
   }
   row.insertCell().textContent=b.holds+' / '+b.notes;
   row.insertCell().textContent=b.carry;
   const select=document.createElement('button');
   select.textContent='選択';select.title='この小節をコメント・ループの対象にする';
   select.ariaLabel='第'+b.num+'小節を選択';
   row.insertCell().append(select);
   row.onclick=e=>jumpTo(b,select.contains(e.target))
  }
  $('barScroll').scrollTop=0;
  if(key==='time'&&active>=0)tableRows[active].scrollIntoView({block:'center'})
 }
 $('measures').onclick=()=>{dialog.showModal();populate()};
 $('barOrder').onchange=populate;
 $('barClose').onclick=()=>dialog.close();
 return {clear,load,paint}
}
