'use strict';
const $=id=>document.getElementById(id);
const clamp=(x,a,b)=>Math.min(b,Math.max(a,x));
const icons={
 play:'M7 4v16l13-8z',pause:'M7 5h3v14H7zM15 5h3v14h-3z',
 prev:'M5 5v14M19 5 8 12l11 7z',next:'M19 5v14M5 5l11 7-11 7z',
 settings:'M4 6h4m4 0h8M4 12h10m4 0h2M4 18h2m4 0h10M8 4h4v4H8zM14 10h4v4h-4zM6 16h4v4H6z',
 loop:'M4 11V9a3 3 0 0 1 3-3h13m-4-4 4 4-4 4m4 3v2a3 3 0 0 1-3 3H4m4 4-4-4 4-4',
 plus:'M12 4v16M4 12h16',close:'M5 5l14 14M5 19 19 5',
 expand:'M3 9V3h6m6 0h6v6M3 15v6h6m6 0h6v-6',
 volume:'M3 9h4l5-4v14l-5-4H3zM15 8q4 4 0 8M18 5q7 7 0 14',
 muted:'M3 9h4l5-4v14l-5-4H3zM16 9l6 6m0-6-6 6',
 download:'M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5',
 edit:'M4 16 16 4l4 4L8 20H4zM13 7l4 4',
 trash:'M3 6h18M9 3h6M6 6l1 15h10l1-15M10 10v7m4-7v7',
 note:'M4 4h16v13H9l-5 4zM8 9h8M8 13h5'
};
function icon(name){
 const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
 svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('aria-hidden','true');
 svg.innerHTML='<path fill="'+(['play','pause'].includes(name)?'currentColor':'none')+'" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" d="'+icons[name]+'"/>';
 return svg;
}
document.querySelectorAll('[data-icon]').forEach(b=>b.prepend(icon(b.dataset.icon)));
let lib,map,doc,dur=0,peaks=[],skin={},img={},start=null,end=null,editing=null,loop=false,writing=false;
let ready=false,toastId,skinLoad=0,drag=null;
function fmt(t,ms=true){
 t=Math.max(0,Math.round(t));
 return Math.floor(t/60000)+':'+String(Math.floor(t/1000)%60).padStart(2,'0')+(ms?'.'+String(t%1000).padStart(3,'0'):'');
}
function parse(str){
 const m=str.trim().match(/^(?:(\d+):)?(\d+(?:\.\d{1,3})?)$/);
 return m?Math.round(((+m[1]||0)*60+Number(m[2]))*1000):NaN;
}
function notify(msg){
 clearTimeout(toastId);$('toast').textContent=msg;$('toast').hidden=false;
 toastId=setTimeout(()=>$('toast').hidden=true,3800);
}
async function json(url,opts){
 const res=await fetch(url,opts);
 if(!res.ok)throw Error(res.status===409?'別の画面で更新されました。入力内容をコピーしてから再読み込みしてください。':'読み書きできません。レビューを再起動してください。');
 return res.json();
}
function fill(el){el.style.setProperty('--fill',100*el.value/el.max+'%')}
// First entry at or after a time, or strictly after it for segment lookups.
function timeIndex(rows,t,after=false){
 let lo=0,hi=rows.length;
 while(lo<hi){
  const mid=(lo+hi)>>>1;
  const ms=rows[mid][0]??rows[mid].start;
  if(ms<t||(after&&ms===t))lo=mid+1;
  else hi=mid;
 }
 return lo
}
function segment(rows,t){return rows[Math.max(0,timeIndex(rows,t,true)-1)]}
function distance(rows,t){
 const [base,units,rate]=segment(rows,t);
 return units+(t-base)*rate
}

// Decode before play, including intentional empty samples in silent skins.
async function decodeHits(sounds={}){
 const buffers=new Map(),decoder=new OfflineAudioContext(2,1,44100);
 await Promise.all(Object.entries(sounds).map(async ([name,data])=>{
  if(data.length<=60){buffers.set(name,null);return}
  try{
   const bytes=Uint8Array.from(atob(data),c=>c.charCodeAt(0));
   buffers.set(name,await decoder.decodeAudioData(bytes.buffer))
  }catch{} // Missing or unreadable samples fall through to the next bank.
 }));
 return buffers
}
let skinHits=new Map(),mapHits=new Map(),context,hitBus;
const voices=new Set(),fallback=new Map();
function clickSound(name){
 if(fallback.has(name))return fallback.get(name);
 const kind=name.split('-hit')[1];
 const hz={normal:860,whistle:2100,finish:390,clap:1450}[kind];
 const buffer=context.createBuffer(1,Math.ceil(.09*context.sampleRate),context.sampleRate);
 const channel=buffer.getChannelData(0);
 for(let i=0;i<channel.length;i++){
  const t=i/buffer.sampleRate;
  const wave=kind==='clap'?Math.random()*2-1:Math.sin(2*Math.PI*hz*t);
  channel[i]=.6*wave*Math.exp(-t*(kind==='normal'?145:70))
 }
 fallback.set(name,buffer);return buffer
}
function mixHits(){
 fill($('hitVolume'));$('hitLevel').textContent=$('hitVolume').value+'%';
 $('hitVolume').disabled=!$('hits').checked;
 if(musicBus)musicBus.gain.value=audio.muted?0:audio.volume;
 if(hitBus)hitBus.gain.value=audio.muted||!$('hits').checked?0:audio.volume*+$('hitVolume').value/100
}
// Times on the chart are ms. Only AudioContext time (seconds) drives playback.
// Each restart fixes one origin for the song, future hits and loop boundaries.
let music,playing=null,position=0,musicBus,hitTime=0,cursor=0;
const audio={volume:1,muted:false,pause(){
 if(!playing)return;
 position=positionAt(context.currentTime);
 stopPlayback()
}};
function positionAt(when){
 if(!playing)return position;
 const {offset,epoch,rate,from,to}=playing;
 const t=offset+Math.max(0,when-epoch)*1000*rate;
 if(from!==null&&t>=to)return from+(t-to)%(to-from);
 return Math.min(t,to)
}
function clock(){
 return Math.round(playing?positionAt(context.currentTime):position)
}
// Web Audio time advances in blocks. Map the animation timestamp onto that
// clock, smoothing only the difference between clocks, never the note position.
// Each playAt() gets a fresh estimate, including seeks and rate changes.
function framePosition(stamp){
 const now=context.currentTime;
 if(context.state!=='running'){
  playing.frameStamp=undefined;
  return positionAt(now)
 }
 const observed=now*1000-performance.now();
 const dt=stamp-playing.frameStamp;
 if(!(dt>=0&&dt<100)||Math.abs(observed-playing.phase)>40){
  playing.phase=observed
 }else{
  const correction=(observed-playing.phase)*(1-Math.exp(-dt/350));
  playing.phase+=clamp(correction,-dt*.02,dt*.02)
 }
 playing.frameStamp=stamp;
 return positionAt((stamp+playing.phase)/1000)
}
function sampleTime(seconds){
 return Math.round(seconds*context.sampleRate)/context.sampleRate
}
function stopHits(){
 for(const source of voices)source.stop();
 voices.clear()
}
function resetHits(){
 stopHits();
 if(!playing)return;
 const now=Math.max(context.currentTime,playing.epoch);
 const ms=positionAt(now);
 cursor=timeIndex(map.hits,ms);
 hitTime=now-ms/(1000*playing.rate);
 scheduleHits()
}
function scheduleHits(){
 if(!playing)return;
 const {rate,from,to}=playing,events=map.hits;
 const now=context.currentTime,until=now+1.5;
 const scale=1000*rate;
 // The timer only fills the queue. Its wakeup time never sets a hit's timestamp.
 if(from!==null&&hitTime+to/scale<=now){
  const length=(to-from)/scale;
  hitTime+=length*(1+Math.floor((now-hitTime-to/scale)/length));
  cursor=timeIndex(events,from)
 }
 while(true){
  const boundary=hitTime+to/scale;
  if(cursor>=events.length||events[cursor][0]>=to){
   if(from===null||boundary>=until)return;
   hitTime+=(to-from)/scale;
   cursor=timeIndex(events,from);
   continue
  }
  const [ms,base,volume,custom]=events[cursor];
  const when=hitTime+ms/scale;
  if(when>=until)return;
  cursor++;
  if(when<now-.003||!volume)continue;
  const buffer=mapHits.has(custom)?mapHits.get(custom):skinHits.has(base)?skinHits.get(base):clickSound(base);
  if(!buffer)continue;
  const source=context.createBufferSource(),gain=context.createGain();
  source.buffer=buffer;gain.gain.value=volume/100;
  source.connect(gain).connect(hitBus);
  voices.add(source);source.onended=()=>voices.delete(source);
  source.start(sampleTime(when));
  if(when+buffer.duration>boundary)source.stop(boundary)
 }
}
function enableAudio(){
 if(!context){
  context=new AudioContext({latencyHint:'interactive'});
  musicBus=context.createGain();musicBus.connect(context.destination);
  hitBus=context.createGain();hitBus.connect(context.destination);mixHits();
  setInterval(scheduleHits,100)
 }
 if(context.state==='suspended')context.resume().catch(()=>{audio.pause();notify('音声を開始できませんでした')})
}
function playback(){
 $('play').replaceChildren(icon(playing?'pause':'play'));
 $('play').ariaLabel=playing?'一時停止':'再生'
}
function stopPlayback(){
 if(!playing)return;
 playing.source.onended=null;
 playing.source.stop();
 playing=null;
 stopHits();playback()
}
function playAt(ms){
 stopPlayback();
 const source=context.createBufferSource();
 source.buffer=music;
 source.playbackRate.value=parseFloat($('rate').value);
 const rate=source.playbackRate.value; // use the AudioParam's actual float precision
 source.connect(musicBus);
 if(loop){
  source.loop=true;source.loopStart=start/1000;source.loopEnd=end/1000;
  if(ms<start||ms>=end)ms=start
 }
 const epoch=sampleTime(context.currentTime+.025);
 playing={source,epoch,offset:ms,rate,from:loop?start:null,to:loop?end:dur};
 source.onended=()=>{
  if(playing?.source!==source)return;
  position=dur;playing=null;stopHits();playback();draw()
 };
 source.start(epoch,ms/1000);
 resetHits();playback()
}
function seek(ms){
 if(!ready)return;
 const t=clamp(ms,0,dur);
 if(loop&&(t<start||t>=end))loopIndicator(false);
 if(playing)playAt(t);
 else position=t;
 draw()
}
function toggle(){
 if(!ready)return;
 if(playing)return audio.pause();
 enableAudio();
 playAt(position>=dur-5?0:position)
}
function loopIndicator(on){
 loop=on;$('loop').setAttribute('aria-pressed',String(on))
}
function setLoop(on){
 if(on&&(!(end>start)||start===null||end-start<80)){notify('80ms 以上の区間を選択してください');return}
 if(on===loop)return;
 loopIndicator(on);
 if(loop){seek(start);if(!playing)toggle()}
 else if(playing)playAt(positionAt(context.currentTime))
}
function jump(dir){
 if(!ready)return;
 const t=clock(),marks=map.marks;
 seek(dir>0?marks.find(x=>x>t+100)??dur:[...marks].reverse().find(x=>x<t-350)??0);
}
$('prev').onclick=()=>jump(-1);$('next').onclick=()=>jump(1);
$('play').onclick=$('lanes').onclick=toggle;
$('seek').oninput=e=>seek(+e.target.value);
$('rate').onchange=()=>{if(playing)playAt(positionAt(context.currentTime))};
$('loop').onclick=()=>setLoop(!loop);
function volume(){
 audio.volume=$('volume').value/100;fill($('volume'));
 mixHits();
 $('mute').replaceChildren(icon(audio.volume&&!audio.muted?'volume':'muted'));
 localStorage.volume7k=audio.volume;
}
$('volume').oninput=()=>{audio.muted=false;volume()};
$('mute').onclick=()=>{audio.muted=!audio.muted;volume()};
$('volume').value=(localStorage.volume7k??.65)*100;volume();

function bounds(){
 $('start').value=fmt(start??clock());$('end').value=fmt(end??start??clock());
 $('hint').textContent=start===null?'I と O で現在位置を指定':end>start?'選択区間　'+((end-start)/1000).toFixed(3)+' 秒':'時刻コメント　終了は任意';
 $('loop').disabled=!(end>start&&start!==null&&end-start>=80);
 if(loop&&$('loop').disabled)setLoop(false);
 else if(loop&&playing&&(start!==playing.from||end!==playing.to))playAt(positionAt(context.currentTime));
}
function mark(first,t=clock()){
 if(!ready)return;
 if(!Number.isFinite(t)||t<0||t>dur){notify('曲の範囲内の時刻を指定してください');bounds();return}
 if(first){start=t;if(end!==null&&end<t)end=null}
 else{if(start===null)start=0;if(t<start){notify('終了は開始より後にしてください');bounds();return}end=t}
 bounds();draw();
}
for(const k of ['start','end']){
 $(k).onfocus=e=>e.target.select();
 $(k).onchange=e=>mark(k==='start',parse(e.target.value));
 $(k).onkeydown=e=>{if(e.key==='Enter')e.target.blur()};
}
$('in').onclick=()=>mark(true);$('out').onclick=()=>mark(false);
function reset(){
 editing=null;start=end=null;$('text').value='';setLoop(false);
 $('composer').textContent='区間コメント';$('save').replaceChildren(icon('plus'),'コメントを保存');bounds();
}
$('clear').onclick=reset;
function dirty(){return Boolean(editing||$('text').value.trim())}
window.onbeforeunload=e=>{if(dirty()||writing){e.preventDefault();e.returnValue=''}};
$('text').onfocus=()=>{if(start===null&&ready)mark(true)};
function openEntry(x,edit){
 if(dirty()&&!confirm('入力中の内容を破棄しますか？'))return;
 reset();start=x.start_ms;end=x.end_ms;bounds();seek(start);
 if(edit){
  audio.pause();editing=x.id;$('text').value=x.text;$('text').focus();
  $('composer').textContent='コメントを編集';$('save').replaceChildren(icon('edit'),'変更を保存');
 }
}
function list(){
 const el=$('list');el.replaceChildren();$('count').textContent=doc.comments.length;
 $('export').disabled=!doc.comments.length;
 if(!doc.comments.length){
  const empty=document.createElement('div');empty.className='empty';
  empty.append(icon('note'),'まだコメントはありません');el.append(empty);
 }
 for(const x of doc.comments){
  const row=document.createElement('div');row.className='entry';
  const stamp=document.createElement('span');
  stamp.textContent=fmt(x.start_ms)+(x.end_ms>x.start_ms?' – '+fmt(x.end_ms):'');
  function button(title,fn,...children){
   const b=document.createElement('button');b.className='plain';b.title=title;b.ariaLabel=title;
   b.onclick=fn;b.append(...children);row.append(b);return b;
  }
  button('区間へ移動',()=>openEntry(x,false),stamp,x.text).classList.add('jump');
  button('編集',()=>openEntry(x,true),icon('edit'));
  button('削除',()=>{if(confirm(fmt(x.start_ms)+' のコメントを削除しますか？'))persist(doc.comments.filter(y=>x.id!==y.id),editing===x.id,'削除しました')},icon('trash'));
  el.append(row);
 }
}
async function persist(comments,clear,msg){
 if(writing)return;
 writing=true;$('maps').disabled=true;$('save').disabled=true;
 document.querySelector('.desk').inert=true;
 try{
  doc=await json('/review/'+map.id,{method:'POST',headers:{'X-Review':lib.token,'Content-Type':'application/json'},body:JSON.stringify({revision:doc.revision,comments})});
  if(clear)reset();list();notify(msg);
 }catch(e){notify(e.message)}
 finally{writing=false;$('maps').disabled=false;$('save').disabled=false;document.querySelector('.desk').inert=false}
}
$('save').onclick=()=>{
 if(!ready||writing)return;
 const text=$('text').value.trim();
 if(!text){$('text').focus();notify('コメントを入力してください');return}
 const a=start??clock();
 const x={id:editing??crypto.randomUUID(),start_ms:a,end_ms:end??a,text};
 persist([...doc.comments.filter(y=>y.id!==x.id),x],true,'コメントを保存しました');
};
$('export').onclick=()=>{
 const a=document.createElement('a');
 a.href=URL.createObjectURL(new Blob([JSON.stringify(doc,null,2)],{type:'application/json'}));
 a.download=map.title+' ['+map.version+'] review.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000)
};

function waveTime(e){
 const r=$('wave').getBoundingClientRect();
 return Math.round(dur*clamp((e.clientX-r.left)/r.width,0,1));
}
$('wave').onpointerdown=e=>{
 if(!ready||e.button!==0)return;
 $('wave').setPointerCapture(e.pointerId);
 const t=waveTime(e);
 drag={t,x:e.clientX,handle:null};
 if(start!=null&&end>start){
  const slop=dur*7/$('wave').clientWidth;
  if(Math.min(Math.abs(t-start),Math.abs(t-end))<slop){
   drag.handle=Math.abs(t-start)<Math.abs(t-end)?'start':'end';
   drag.t=drag.handle==='start'?end:start;
  }
 }
};
$('wave').onpointermove=e=>{
 if(!drag||(!drag.moved&&Math.abs(e.clientX-drag.x)<3))return;
 drag.moved=true;audio.pause();setLoop(false);
 const t=waveTime(e);start=Math.min(t,drag.t);end=Math.max(t,drag.t);bounds();
};
$('wave').onpointerup=e=>{
 if(!drag)return;
 seek(drag.moved?start:waveTime(e));drag=null;
};
$('wave').onpointercancel=()=>drag=null;
function canvas(el,width,height){
 const ratio=window.devicePixelRatio||1,w=Math.round(width*ratio),h=Math.round(height*ratio);
 if(el.width!==w||el.height!==h){el.width=w;el.height=h}
 const ctx=el.getContext('2d');ctx.setTransform(ratio,0,0,ratio,0,0);
 ctx.clearRect(0,0,width,height);return ctx;
}
function wave(t){
 const el=$('wave'),w=el.clientWidth,h=el.clientHeight;
 if(!w||!h)return;
 const g=canvas(el,w,h),x=ms=>ms/dur*w,y=(h-17)/2;
 g.font='11px Consolas,monospace';g.textBaseline='bottom';
 for(let s=0;s<dur;s+=dur>220000?30000:15000){
  g.fillStyle='#282d35';g.fillRect(x(s),0,1,h-19);g.fillStyle='#929baa';g.fillText(fmt(s,false),x(s)+3,h-2)
 }
 for(const m of map.marks){g.fillStyle='#505963';g.fillRect(x(m),0,1,7)}
 for(let i=0;i<w;i+=3){
  let a=0;for(let j=Math.floor(i/w*peaks.length);j<(i+3)/w*peaks.length&&j<peaks.length;j++)a=Math.max(a,peaks[j]);
  const height=Math.max(1,a*(y-9));
  g.fillStyle=i<x(t)?'#57cdbb':'#687486';g.fillRect(i,y-height,2,height*2)
 }
 for(const c of doc.comments){
  g.fillStyle='#ffbc69';g.fillRect(x(c.start_ms),h-22,Math.max(4,x(c.end_ms-c.start_ms)),4)
 }
 if(start!=null){
  g.fillStyle='#3fe6c52b';g.fillRect(x(start),0,x((end??start)-start),h-18);
  for(const p of [start,end])if(p!=null){
   g.fillStyle='#65ead0';g.fillRect(x(p)-1,0,2,h-18);g.fillRect(x(p)-4,0,8,9)
  }
 }
 g.fillStyle='#fff';g.fillRect(x(t),0,2,h-17);
}
const flags=['speed','offset','cover','glow','grid','skins','sv','hits','hitVolume'];
// A normal-resolution skin pixel in the 480-high playfield.
const skinUnit=480/768;
let density={},scoreOverlap=0;
function unit(key){return skinUnit/(density[key]||1)}

// Long stable textures start at the release end and are clipped, not
// squeezed into the hold. Keep transparent rows in the source rectangle.
function drawBody(g,body,key,x,top,w,bottom){
 const length=bottom-top;
 if(length<=0)return;
 const scale=unit(key);
 if(body.height*scale>=length&&body.height>8192){
  // Only read the part intersecting the canvas, even for 32768px PNGs.
  const skip=Math.max(0,-top);
  if(skip>=length)return;
  g.drawImage(body,0,skip/scale,body.width,(length-skip)/scale,
              x,top+skip,w,length-skip);
 }else{
  g.drawImage(body,x,top,w,length);
 }
}

function accuracy(g,width){
 const y=clamp(+skin.scoreposition||265,14,466);
 g.save();
 g.translate(width/2,y);
 // Stable's custom score digits can have deliberate empty margins.
 // The Nakuru set also supplies blank decimal and percent glyphs.
 const zero=img['score-0'],one=img['score-1'];
 if(zero&&one&&zero.height/zero.width>5&&img['score-percent']&&img['score-dot']){
  const scale=17.5/(zero.height*unit('score-0')*49/280);
  let x=-49;
  for(const glyph of ['1','0','0','dot','0','0','percent']){
   const k='score-'+glyph,p=img[k],size=scale*unit(k);
   g.drawImage(p,x,6.5-p.height*size,p.width*size,p.height*size);
   x+=p.width*size-scoreOverlap*scale*skinUnit;
  }
 }else if(skin.keyimage0?.includes('mania-key_167pix')){
  // Compatibility with an already running server without score sprites.
  g.strokeStyle='rgba(255,255,255,.59)';g.lineWidth=1.4;g.lineCap='round';
  for(const [i,x] of [-47.5,-33.5,-21.5,-5.3,6.7].entries()){
   g.beginPath();
   if(i){
    for(const a of [-9.3,5.2]){g.moveTo(x+1,a);g.lineTo(x+8,a)}
    g.moveTo(x,-8);g.lineTo(x,-3);g.moveTo(x,-1);g.lineTo(x,4)
   }
   g.moveTo(x+9,-8);g.lineTo(x+9,-3);g.moveTo(x+9,-1);g.lineTo(x+9,4);g.stroke()
  }
 }else{
  g.fillStyle='rgba(255,255,255,.72)';g.textAlign='center';g.textBaseline='middle';
  g.font='15px Consolas,monospace';g.fillText('100.00%',0,0)
 }
 g.restore()
}
function remember(){
 const values={};for(const key of flags)values[key]=$(key).type==='checkbox'?$(key).checked:$(key).value;
 localStorage.reviewSettings=JSON.stringify(values)
}
function preferences(reset=false){
 const pref=reset?{}:JSON.parse(localStorage.reviewSettings||'{}');
 const current=Object.keys(lib.skins).find(k=>lib.skins[k]===lib.settings.skin);
 $('skins').value=pref.skins===''||lib.skins[pref.skins]?pref.skins:current||'';
 $('speed').value=pref.speed??lib.settings.speed;
 $('offset').value=pref.offset??lib.settings.offset;
 for(const k of ['cover','glow','grid','hits','sv'])$(k).checked=pref[k]??(k!=='grid');
 $('hitVolume').value=pref.hitVolume??100;mixHits();
 if(reset)remember();
 return getSkin();
}
async function getSkin(){
 const id=++skinLoad,k=$('skins').value;
 $('status').textContent='読み込み中…';
 const data=k?await json('/skin/'+k):{config:{},images:{}};
 const sounds=await decodeHits(data.sounds);
 const cache=new Map(),images={};
 await Promise.all(Object.entries(data.images).map(async ([key,url])=>{
  if(!cache.has(url)){
   cache.set(url,(async()=>{
    const pic=new Image();pic.src=url;
    try{await pic.decode()}catch{return null}
    return pic
   })())
  }
  images[key]=await cache.get(url)
 }));
 if(id!==skinLoad)return;
 skinHits=sounds;resetHits();
 skin=data.config;img=images;density=data.density||{};scoreOverlap=data.scoreOverlap||0;
 lastFrame='';
 $('skinName').textContent=lib.skins[k]||'標準表示';
 $('status').textContent=k?(skin.keys?'7K 設定を適用':'共通画像を使用')+'　'+Object.values(img).filter(Boolean).length+' 画像':'内蔵のノーツを使用';
}
for(const k of flags)$(k).onchange=()=>{
 if($(k).type==='number')$(k).value=clamp(Math.round(+$(k).value),+$(k).min,+$(k).max);
 if(k==='hits')mixHits();
 remember();if(k==='skins')getSkin().catch(e=>notify(e.message))
};
$('hitVolume').oninput=()=>{mixHits();remember()};
$('prefs').onclick=()=>$('config').showModal();
$('close').onclick=()=>$('config').close();
$('resetPrefs').onclick=()=>preferences(true);
$('expand').onclick=()=>document.body.classList.toggle('expanded');
function lanes(time){
 const el=$('lanes'),parent=$('field'),height=parent.clientHeight;
 if(!height)return;
 const columns=(skin.columnwidth||'34').split(',').map(Number);
 const widths=Array.from({length:7},(_,i)=>clamp(columns[i]||columns[0]||34,10,100));
 const spacing=(skin.columnspacing||'0').split(',').map(Number);
 const left=[];let width=0;
 widths.forEach((v,i)=>{left.push(width);width+=v+(i===6?0:clamp(spacing[i]||0,0,30))});
 const edge=12,total=width+2*edge,scale=Math.min(height/480,parent.clientWidth/total);
 const w=Math.round(scale*total);
 if(el.style.width!==w+'px')el.style.width=w+'px';
 const g=canvas(el,w,height);
 g.scale(scale,height/480);g.translate(edge,0);
 if(skin.upsidedown==='1'){g.translate(0,480);g.scale(1,-1)}
 const hit=clamp(+skin.hitposition||400,180,465),speed=clamp(+$('speed').value,1,50);
 const v=speed*.035;
 const t=time+(+$('offset').value||0);
 const sv=$('sv').checked,scroll=map.scroll;
 const label='SPEED '+speed+(sv?'  ×'+segment(scroll,t)[2].toFixed(2):'  固定');
 if($('scrollLabel').textContent!==label)$('scrollLabel').textContent=label;
 // Project both LN endpoints independently through all intervening SV changes.
 const position=sv?distance(scroll,t):t;
 const at=m=>hit+(position-(sv?distance(scroll,m):m))*v;
 g.fillStyle='#040507';g.fillRect(0,0,width,480);
 for(let i=0;i<7;i++){
  const col=skin['colour'+(i+1)];
  g.fillStyle=col?'rgb('+col.split(',').slice(0,3).join(',')+')':i%2?'#10131b':'#090c12';
  g.fillRect(left[i],0,widths[i],480);
 }
 if(img.stageleft)g.drawImage(img.stageleft,-edge,0,edge,480);
 if(img.stageright)g.drawImage(img.stageright,width,0,edge,480);
 if($('grid').checked){
  let budget=1000;
  for(let i=Math.max(0,timeIndex(map.tempo,t,true)-1);i<map.tempo.length&&budget;i++){
   const [base,beat,meter]=map.tempo[i],stop=map.tempo[i+1]?.[0]??Infinity;
   if(i>0&&at(base)<0)break;
   const first=Math.ceil((t-base)/beat);
   for(let k=i?Math.max(0,first):first;budget>0;k++,budget--){
    const ms=base+k*beat,y=at(ms);
    if(ms>=stop||y<0)break;
    g.fillStyle=k%meter?'#ffffff17':'#ffffff45';g.fillRect(0,y,width,.6)
   }
  }
 }
 if(start!==null){
  for(const p of [start,end])if(p!==null&&p>t){
   g.fillStyle='#5af0d5';g.fillRect(-5,at(p),width+10,1)
  }
 }
 const down=Array(7).fill(false);
 function keys(){
  for(let c=0;c<7;c++){
   const base='keyimage'+c;
   const keyName=down[c]&&img[base+'d']?base+'d':base;
   const key=img[keyName];
   if(key){
    const kh=key.height*unit(keyName);
    g.drawImage(key,left[c],480-kh,widths[c]+.15,kh);
   }
   else{
    g.fillStyle=down[c]?'#428e85':'#242b38';g.fillRect(left[c]+.5,hit,widths[c]-1,480-hit);
    g.fillStyle='#bec6d3';g.font='8px sans-serif';g.textAlign='center';
    g.fillText(lib.settings.keys[c],left[c]+widths[c]/2,hit+18)
   }
  }
  if(skin.judgementline!=='0'){
   if(img.stagehint)g.drawImage(img.stagehint,0,hit-9,width,18);
   else{g.fillStyle='#67efd6';g.fillRect(0,hit,width,1.5)}
  }
 }
 const visible=[];
 // Prefix maxima include long holds crossing a seek and the 65 ms key flash.
 let lo=0,hi=map.activeUntil.length;
 while(lo<hi){
  const mid=(lo+hi)>>>1;
  if(map.activeUntil[mid]<t)lo=mid+1;else hi=mid
 }
 for(let i=lo;i<map.notes.length;i++){
  const n=map.notes[i];
  const [a,b,c]=n;
  if(a>t&&at(a)<-50)break;
  if(a<=t&&t<(b??a+65))down[c]=true;
  if((b??a)>=t)visible.push(n);
 }
 if(skin.keysundernotes==='1')keys();
 g.save();g.beginPath();g.rect(0,0,width,hit+.5);g.clip();
 if($('glow').checked)for(let c=0;c<7;c++)if(down[c]){
  if(img.stagelight){
   const h=img.stagelight.height*unit('stagelight')*hit/480;
   // Keep the same fade start when the key sprite overlaps the hit line.
   const key=img['keyimage'+c];
   const overlap=key?hit-(480-key.height*unit('keyimage'+c)):0;
   const extra=clamp(overlap/7,0,3);
   g.drawImage(img.stagelight,left[c],hit-h-4*extra,widths[c],h+5*extra)
  }else{
   g.fillStyle='#ffffff52';g.fillRect(left[c],hit-3,widths[c],3)
  }
 }
 for(const [a,b,c] of visible){
  const x=left[c],cw=widths[c],key='noteimage'+c;
  const head=img[key+(b?'h':'')]||img[key];
  const h=head?clamp((+skin.widthfornoteheightscale||cw)*head.height/head.width,1,48):10;
  const y=Math.min(at(a),hit),color=c===3?'#65ecd1':c%2?'#879aff':'#ebeff8';
  if(b){
   const top=at(b)-h/2,body=img[key+'l'],tail=img[key+'t'];
   if(body)drawBody(g,body,key+'l',x,top,cw,y-h/2);
   else{g.fillStyle=color+'88';g.fillRect(x+1,top,cw-2,y-h/2-top)}
   if(tail&&tail.width>1)g.drawImage(tail,x,top-h,cw,h)
  }
  if(head)g.drawImage(head,x,y-h,cw,h);
  else{g.fillStyle=color;g.fillRect(x+.7,y-h,cw-1.4,h)}
 }
 g.restore();
 if(skin.keysundernotes!=='1')keys();
 if(img.stagebottom&&$('cover').checked){
  const w=480*img.stagebottom.width/img.stagebottom.height;
  g.drawImage(img.stagebottom,(width-w)/2,0,w,480)
 }
 accuracy(g,width)
}
function timing(t){
 return segment(map.tempo,t)
}
function draw(t=clock()){
 if(!ready)return;
 lanes(t);
 drawTimeline(Math.round(t))
}
function drawTimeline(t){
 $('now').textContent=fmt(t);$('seek').value=t;fill($('seek'));
 if(start===null&&!['start','end'].includes(document.activeElement.id)){
  $('start').value=$('end').value=fmt(t)
 }
 wave(t);difficulty.paint(t)
}
let lastFrame='',lastTimeline=-Infinity;
function frame(stamp){
 if(ready&&playing){
  const t=framePosition(stamp);
  lanes(t);
  // The timeline and text controls do not need to run at monitor refresh rate.
  if(stamp-lastTimeline>=1000/60){
   drawTimeline(Math.round(t));lastTimeline=stamp
  }
  lastFrame='';
  requestAnimationFrame(frame);
  return
 }
 // Paused lanes only need painting when a control or viewport changes.
 const state=[clock(),start,end,skinLoad,doc?.revision,map?.id,ready,
  innerWidth,innerHeight,devicePixelRatio,document.body.className,
  ...flags.map(k=>$(k).type==='checkbox'?$(k).checked:$(k).value)].join('|');
 if(state!==lastFrame){lastFrame=state;draw()}
 requestAnimationFrame(frame)
}
document.addEventListener('keydown',e=>{
 if(!ready||e.isComposing||$('config').open||$('barDialog').open||writing)return;
 if(e.ctrlKey&&e.key==='Enter'){$('save').click();return}
 if(['TEXTAREA','SELECT'].includes(e.target.tagName)||(e.target.tagName==='INPUT'&&e.target.type!=='range'))return;
 if(e.ctrlKey||e.metaKey)return;
 const k=e.key.toLowerCase();
 if(k===' '){if(!e.repeat)toggle()}
 else if(k==='arrowleft'||k==='arrowright'){
  const [,beat,meter]=timing(clock());seek(clock()+(k==='arrowleft'?-1:1)*beat*(e.shiftKey?meter:e.altKey ? .25 : 1))
 }else if(k==='i')mark(true);
 else if(k==='o')mark(false);
 else if(k==='l')setLoop(!loop);
 else if(k==='f'||(k==='escape'&&document.body.classList.contains('expanded')))$('expand').click();
 else return;
 e.preventDefault()
});
for(const el of [$('maps'),$('rate')])el.addEventListener('change',()=>el.blur());
async function load(id){
 difficulty.clear();
 ready=false;stopPlayback();position=0;music=null;$('maps').disabled=true;
 $('title').textContent='読み込み中…';
 try{
  const [next,res]=await Promise.all([json('/chart/'+id),fetch('/audio/'+id)]);
  if(!next.scroll){
   $('title').textContent='旧版のサーバーです';
   $('artist').textContent='7K Review.cmd から開き直してください。';
   return
  }
  if(!res.ok)throw Error('音源を読み込めません');
  const bytes=await res.arrayBuffer();
  // A 48 kHz buffer gives every millisecond boundary an exact sample index.
  const decoder=new OfflineAudioContext(2,1,48000);
  const [pcm,sounds]=await Promise.all([decoder.decodeAudioData(bytes),decodeHits(next.sounds)]);
  music=pcm;dur=Math.floor(pcm.duration*1000);
  const samples=pcm.getChannelData(0);
  peaks=[];
  for(let i=0;i<3600;i++){
   let sum=0;const from=Math.floor(i*samples.length/3600),to=Math.floor((i+1)*samples.length/3600);
   for(let j=from;j<to;j++)sum+=samples[j]*samples[j];
   peaks.push(Math.sqrt(sum/Math.max(1,to-from)))
  }
  const max=Math.max(...peaks,.001);peaks=peaks.map(x=>x/max);
  map=next;doc=map.review;mapHits=sounds;delete map.sounds;
  let latest=-Infinity;
  map.activeUntil=Float64Array.from(map.notes,([a,b])=>latest=Math.max(latest,b??a+65));
  $('seek').max=dur;$('duration').textContent=fmt(Math.round(dur/1000)*1000,false);
  $('title').textContent=map.title;$('artist').textContent=map.artist+'   /   '+map.version;
  $('stats').textContent=Math.round(60000/map.tempo[0][1]*100)/100+' BPM\n'+map.notes.length.toLocaleString()+' NOTES    '+map.notes.filter(n=>n[1]).length.toLocaleString()+' LN';
  $('maps').value=id;document.title=map.title+' • 7K Review';
  localStorage.last7k=id;
  ready=true;reset();list();draw();difficulty.load(id)
 }catch(e){$('title').textContent='読み込み失敗';notify(e.message)}
 finally{$('maps').disabled=false}
}
$('maps').onchange=()=>{
 if(dirty()&&!confirm('入力中のコメントを破棄して譜面を切り替えますか？')){$('maps').value=map.id;return}
 load($('maps').value)
};
async function init(){
 lib=await json('/library');
 for(const m of lib.maps)$('maps').add(new Option(m.title+'   ['+m.version+']',m.id));
 $('skins').add(new Option('標準表示',''));
 for(const [id,name] of Object.entries(lib.skins))$('skins').add(new Option(name,id));
 if(!lib.maps.length){$('title').textContent='songs に 7K 譜面と音源を置いてください';return}
 const query=new URLSearchParams(location.search);
 const linked=lib.maps.find(x=>x.id===query.get('map'));
 const id=linked?.id||lib.maps.find(x=>x.id===localStorage.last7k)?.id||lib.maps.find(x=>x.title==='Predatory')?.id||lib.maps[0].id;
 await Promise.all([preferences(),load(id)]);
 const position=parse(query.get('t')||'');
 if(linked&&Number.isFinite(position))seek(position);
 requestAnimationFrame(frame);
 setInterval(()=>fetch('/ping').catch(()=>{}),60000);
}
const difficulty=createDifficulty();
init().catch(e=>notify(e.message));
