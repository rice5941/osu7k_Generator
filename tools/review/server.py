"""Local-only 7K review server. Run from any directory with Python 3.11+."""
from __future__ import annotations
import argparse
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import sys
import threading
import time
from urllib.parse import urlsplit
import urllib.request
import webbrowser

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from ln_analyze import AnalyzeError, DEFAULT_DLL, Engine, parse_notes
from measures import measure_scores
from skin import settings, load_skin
from playback import hit_events, samples, scroll_points, SKIN_SOUNDS

def chart(path):
    raw=path.read_bytes()
    lines=raw.decode('utf-8-sig',errors='replace').splitlines()
    fields={}
    timing=[]
    objects=[]
    section=''
    for line in lines:
        line=line.strip()
        if not line or line.startswith('//'):continue
        if line.startswith('['):
            section=line
        elif section in ('[General]','[Editor]','[Difficulty]','[Metadata]'):
            k,sep,v=line.partition(':')
            if sep:fields[k.strip()]=v.strip()
        elif section=='[TimingPoints]' and ',' in line:
            timing.append(line.split(','))
        elif section=='[HitObjects]':
            objects.append(line)
    if fields.get('Mode')!='3' or float(fields.get('CircleSize',0))!=7:return
    name=fields['AudioFilename'].strip('"')
    if Path(name).name!=name or ':' in name or Path(name).suffix.lower() not in ('.mp3','.ogg','.wav','.m4a'):return
    song=(path.parent/name).resolve()
    if song.parent!=path.parent.resolve() or not song.is_file():return
    notes=parse_notes(lines)
    if not notes:return
    info=dict(id=hashlib.md5(raw).hexdigest(),title=fields.get('TitleUnicode') or fields['Title'],
              artist=fields.get('ArtistUnicode') or fields.get('Artist',''),version=fields.get('Version',''),
              file=path.name)
    timing.sort(key=lambda row:float(row[0]))
    tempo,scroll=scroll_points(timing,max(b or a for a,b,_ in notes))
    detail=dict(**info,notes=notes,tempo=tempo,scroll=scroll,
                hits=hit_events(objects,timing,fields.get('SampleSet')),
                marks=[int(i) for i in fields.get('Bookmarks','').split(',') if i.strip().isdigit()])
    return info,detail,song

def valid(items):
    return (isinstance(items,list) and len(items)<=1000 and
            all(isinstance(x,dict) and set(x)=={'id','start_ms','end_ms','text'} and
                isinstance(x['id'],str) and 0<len(x['id'])<=80 and
                type(x['start_ms']) is int and type(x['end_ms']) is int and
                0<=x['start_ms']<=x['end_ms']<=86400000 and
                isinstance(x['text'],str) and 0<len(x['text'].strip())<=4000 for x in items)
            and len({x['id'] for x in items})==len(items))

class Library:
    def __init__(self,osu,songs,reviews):
        self.osu,self.songs,self.reviews=osu,songs,reviews
        self.lock=threading.RLock()
        self.score_lock=threading.Lock()
        self.scores={}
        self.engine=None
        self.refresh()

    def difficulty(self,key):
        # Keep the native calculation off the audio and comment request paths.
        with self.score_lock:
            if key in self.scores:return self.scores[key]
            info,detail,_=self.maps[key]
            if self.engine is None:
                self.engine=Engine(Path(os.getenv('NAKURU_7K_DLL') or DEFAULT_DLL))
            path=(self.songs/info['file']).resolve()
            if path.parent!=self.songs.resolve():raise ValueError()
            raw=path.read_bytes()
            if hashlib.md5(raw).hexdigest()!=key:raise ValueError()
            data=measure_scores(self.engine,raw,detail)
            if len(self.scores)>=32:self.scores.pop(next(iter(self.scores)))
            self.scores[key]=data
            return data

    def refresh(self):
        maps={}
        for p in sorted(self.songs.glob('*.osu'),key=lambda p:p.stat().st_mtime,reverse=True):
            if p.resolve().parent!=self.songs.resolve():continue
            try:
                entry=chart(p)
                if entry:maps[entry[0]['id']]=entry
            except (ValueError,KeyError,IndexError,OSError):continue
        root=(self.osu/'Skins').resolve()
        skins=[p for p in root.iterdir() if p.is_dir() and p.resolve().parent==root] if root.is_dir() else []
        with self.lock:
            self.maps=maps
            self.skins={hashlib.sha256(p.name.encode()).hexdigest()[:20]:p for p in skins}
        return dict(maps=[x[0] for x in maps.values()],settings=settings(self.osu),
                    skins={k:v.name for k,v in sorted(self.skins.items(),key=lambda x:x[1].name.lower())})

    def read(self,key):
        with self.lock:
            f=self.reviews/(key+'.json')
            if not f.exists():return dict(**self.maps[key][0],revision=0,comments=[])
            doc=json.loads(f.read_text(encoding='utf-8-sig'))
            if doc['id']!=key or not valid(doc['comments']):raise ValueError('invalid review')
            return doc

    def save(self,key,data):
        if not isinstance(data,dict) or not valid(data.get('comments')):raise ValueError()
        with self.lock:
            doc=self.read(key)
            if doc['revision']!=data.get('revision'):return None
            doc.update(comments=sorted(data['comments'],key=lambda x:x['start_ms']),revision=doc['revision']+1)
            self.reviews.mkdir(parents=True,exist_ok=True)
            dest=self.reviews/(key+'.json')
            tmp=dest.with_suffix('.tmp')
            tmp.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
            os.replace(tmp,dest)
            return doc

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def reply(self,payload,mime='application/json; charset=utf-8',status=200):
        body=payload if isinstance(payload,bytes) else json.dumps(payload,ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; frame-ancestors 'none'; object-src 'none'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; media-src blob:")
        self.end_headers()
        self.wfile.write(body)

    def local(self):
        return ('http://'+self.headers.get('Host','')==self.server.url and
                self.headers.get('Origin',self.server.url)==self.server.url and
                (self.headers.get('Sec-Fetch-Site')!='cross-site' or
                 (self.path=='/' and self.command=='GET' and self.headers.get('Sec-Fetch-Mode')=='navigate')))

    def do_GET(self):
        if not self.local():return self.send_error(403)
        path=urlsplit(self.path).path
        lib=self.server.lib
        try:
            if path=='/ping':
                self.server.last=time.monotonic()
                return self.reply('7k-review-v2')
            if path=='/':path='/index.html'
            if path in ['/index.html','/app.js','/difficulty.js','/style.css']:
                mime={'html':'text/html','js':'text/javascript','css':'text/css'}[path.split('.')[-1]]
                return self.reply((HERE/path[1:]).read_bytes(),mime+'; charset=utf-8')
            if path=='/library':
                return self.reply(dict(**lib.refresh(),token=self.server.token))
            prefix,_,key=path.rpartition('/')
            if prefix=='/skin' and key in lib.skins:
                folder=lib.skins[key]
                return self.reply(dict(**load_skin(folder),sounds=samples(folder,SKIN_SOUNDS)))
            if key in lib.maps:
                info,detail,song=lib.maps[key]
                if prefix=='/chart':
                    sounds=samples(song.parent,(h[3] for h in detail['hits'] if h[3]))
                    return self.reply(dict(**detail,sounds=sounds,review=lib.read(key)))
                if prefix=='/audio':return self.reply(song.read_bytes(),'application/octet-stream')
                if prefix=='/difficulty':
                    try:return self.reply(lib.difficulty(key))
                    except (OSError,AttributeError,RuntimeError):
                        return self.reply({'error':'NakuruTool の推定器を読み込めません'})
                    except (AnalyzeError,ValueError,OverflowError):
                        return self.reply({'error':'小節を解析できません。譜面を確認して再読み込みしてください'})
                if prefix=='/review':return self.reply(lib.read(key))
            self.send_error(404)
        except (BrokenPipeError,ConnectionResetError):pass
        except (ValueError,KeyError,OSError):self.send_error(500)

    def do_POST(self):
        prefix,_,key=self.path.rpartition('/')
        if not self.local() or self.headers.get('X-Review')!=self.server.token:return self.send_error(403)
        if prefix!='/review' or key not in self.server.lib.maps:return self.send_error(404)
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=16000000:raise ValueError()
            result=self.server.lib.save(key,json.loads(self.rfile.read(size)))
            return self.reply(result,status=200 if result else 409)
        except (TypeError,ValueError,KeyError):self.send_error(400)
        except OSError:self.send_error(500)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--port',type=int,default=17809)
    parser.add_argument('--osu',type=Path,default=Path(os.getenv('OSU_DIR',r'E:\osu')))
    parser.add_argument('--no-open',action='store_true')
    parser.add_argument('--reviews',type=Path,default=ROOT/'data'/'reviews')
    args=parser.parse_args()
    host='127.0.0.1'
    url=f'http://{host}:{args.port}'
    try:
        with urllib.request.urlopen(url+'/ping',timeout=1) as r:
            if json.load(r)=='7k-review-v2':
                if not args.no_open:webbrowser.open(url)
                return
    except (OSError,ValueError):pass
    with ThreadingHTTPServer((host,args.port),Handler) as server:
        server.url=url
        server.lib=Library(args.osu,ROOT/'songs',args.reviews)
        server.token=secrets.token_urlsafe()
        server.timeout=2
        server.last=time.monotonic()
        if not args.no_open:webbrowser.open(url)
        if sys.stdout:print(url,flush=True)
        while time.monotonic()-server.last<1800:server.handle_request()

if __name__=='__main__':main()
