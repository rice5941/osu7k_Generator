"""Optional integration test. Start 7K Review first, then run with Playwright and Chrome."""
import os
from pathlib import Path

from playwright.sync_api import sync_playwright


# Count whether each animation frame gets a lane update, independently of
# the browser's actual refresh rate. Ignore isolated long main-thread stalls.
MOTION = """async () => {
 const original=lanes, steps=[];
 let last, drawn, misses=0;
 lanes=t=>{drawn=t;original(t)};
 try{
  for(let i=0;i<60;i++){
   const stamp=await new Promise(requestAnimationFrame);
   if(drawn===undefined){misses++;continue}
   if(last){
    const dt=stamp-last.stamp;
    if(dt>0 && dt<100)steps.push(Math.abs((drawn-last.t)/playing.rate-dt))
   }
   last={stamp,t:drawn}; drawn=undefined
  }
  return {misses,steps:steps.length,maxError:Math.max(...steps)}
 }finally{lanes=original}
}"""


# Put the reference transients on the left and generated hits on the right.
# Simulate a busy UI by refilling the queue only every 800 ms of rendered audio.
RENDER = """async () => {
 const result = [], hz = 48000;
 for (const looped of [false, true]) {
  for (let i=0; i<$('rate').options.length; i++) {
   const offline=context=new OfflineAudioContext(2,hz*4,hz);
   musicBus=offline.createGain(); hitBus=offline.createGain();
   musicBus.connect(offline.destination); hitBus.connect(offline.destination);
   music=offline.createBuffer(2,hz*8,hz); dur=8000;
   const hit=offline.createBuffer(2,48,hz);
   hit.getChannelData(1)[0]=1;
   const times=[110,171,260,290,...Array.from({length:60},(_,n)=>354+100*n)];
   for(const t of times)music.getChannelData(0)[48*t]=1;
   mapHits=new Map([['sample',hit]]);
   map.hits=times.map(t=>[t,'',100,'sample']);
   start=110; end=290; loop=looped;
   $('rate').selectedIndex=i;
   playAt(110);
   const speed=playing.rate;
   for (const t of [.8,1.6,2.4,3.2]) {
    offline.suspend(t).then(()=>{scheduleHits();offline.resume()})
   }
   const output=await offline.startRendering();
   const impulses=channel=>{
    const wave=output.getChannelData(channel), peaks=[];
    for(let j=1;j<wave.length-1;j++){
     if(wave[j]>.05 && wave[j]>=wave[j-1] && wave[j]>wave[j+1])peaks.push(j)
    }
    return peaks
   };
   const song=impulses(0),hits=impulses(1);
   result.push({looped,speed,song:song.length,hits:hits.length,
                error:Math.max(...song.map((t,j)=>Math.abs(t-hits[j])))});
   stopPlayback()
  }
 }
 return result
}"""


def main():
    errors = []
    chrome = Path(os.environ.get('ProgramFiles', 'C:/Program Files')) / 'Google/Chrome/Application/chrome.exe'
    with sync_playwright() as pl:
        browser = pl.chromium.launch(executable_path=str(chrome) if chrome.exists() else None,
                                     args=['--mute-audio'])
        page = browser.new_page()
        page.on('pageerror', lambda exc: errors.append(str(exc)))
        page.goto('http://127.0.0.1:17809/')
        page.wait_for_function('()=>ready && !!music')
        page.evaluate('()=>seek(dur/2)')
        page.locator('#play').click()
        page.wait_for_function('()=>playing && clock()>dur/2+100')
        motion = page.evaluate(MOTION)
        assert motion['misses'] == 0 and motion['steps'] > 0 and motion['maxError'] < 2, motion
        print('Frame timing (ms):', motion)
        page.evaluate('()=>{window.prior=playing.source;window.pending=[...voices]}')
        page.locator('#prev').click()
        assert page.evaluate('()=>playing.source!==prior && pending.every(s=>!voices.has(s))')
        page.locator('#play').click()
        assert page.evaluate('()=>!playing && !voices.size')
        results = page.evaluate(RENDER)
        assert not errors, errors
        for row in results:
            assert row['song'] == row['hits'] > 0 and row['error'] <= 1, row
        print(len(results), 'playback cases, max error in samples:', max(r['error'] for r in results))
        browser.close()


if __name__ == '__main__':
    main()
