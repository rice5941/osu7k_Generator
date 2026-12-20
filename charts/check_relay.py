"""Verify the shipped Relay chart and evaluate the song and matched chorus clips."""
from collections import defaultdict
import json
import sys
from zipfile import ZipFile
import relay as s
from relay import ROOT, B, M, ms, WIDE, SPEED, DRUM, v6, v7
from check_trinity import overlap
from check_undertow import evaluate, patterns
sys.path.insert(0,str(ROOT/'tools'))
from ln_analyze import parse_notes, parse_header
from ln_runs import runs


def check(notes):
    audio=s.DEST.with_name('Nautical Star.mp3')
    with ZipFile(s.PACKAGE) as z:
        assert sorted(z.namelist())==sorted([audio.name,s.DEST.name])
        raw=z.read(s.DEST.name)
        assert raw==s.DEST.read_bytes()==s.render(notes)
        assert z.read(audio.name)==audio.read_bytes()
    for line in ('Mode: 3','CircleSize:7','AudioFilename: '+audio.name,'Version:Relay'):
        assert line in raw.decode('utf8').splitlines()
    parsed=parse_notes(parse_header(raw)[2])
    assert sorted((t,c,e or 0) for t,e,c in parsed)==[
        (ms(t),c-1,ms(t+d) if d else 0) for t,c,d in notes]
    prev={}
    rows=defaultdict(dict)
    waits=[]
    for t,c,d in notes:
        assert 1<=c<=7 and 0<=t<=t+d<=201*M
        assert all(t>=b or t+d<=a for a,b in v7.p.u.CUTS)
        if c in prev:
            a,h=prev[c]
            assert t-a>=8 and ms(t)>ms(a+h)
            if h:waits.append(ms(t)-ms(a+h))
        rows[t][c]=d
        prev[c]=t,d
    assert min(waits)>=41 and not runs(notes,step=8,minimum=4)
    prior=v7.compose()
    straight=v6.compose()
    assert v7.DEST.read_bytes()==v7.render(prior)
    assert v6.DEST.read_bytes()==v6.render(straight)
    def cut(ns,a,b):
        return [x for x in ns if a<=x[0]<b]
    for a,b in [(v7.p.START,v7.p.STOP),(SPEED-6,SPEED+72)]:
        assert cut(notes,a,b)==cut(prior,a,b)
    assert cut(notes,92*M,DRUM)==cut(straight,92*M,DRUM)
    for (t,c),d in v6.vocals().items():
        assert rows[t][c]==d
    for (t,c),(d,_) in v6.v.voices().items():
        if 92*M<=t<99*M:assert rows[t][c]==d
    # The three vocal pickups and the end of verse two keep their straight grid.
    for a,b in s.RESTORE:
        assert {t for t in rows if a<=t<b and not DRUM<=t<99*M}=={
            t for t,c,d in straight if a<=t<b and not DRUM<=t<99*M}
    assert {t for t,c,d in prior if not s.inside(t,s.RESTORE)}=={
        t for t in rows if not s.inside(t,s.RESTORE)}
    for i,b in enumerate(s.PIANO):
        a=b*M
        assert {t for t in rows if a<=t<a+M}==set(range(a,a+M,6))|set(range(a,a+M,8))
        for j,c in enumerate(v7.PIANO_LINE):
            t=a+j*8
            assert c in rows[t]
            if j%3==0:assert rows[t][c]==v7.PIANO_DURATIONS[i][j//3]
    chordjack=[set(rows[WIDE+B+8*j]) for j in range(6)]
    assert len(set(map(frozenset,chordjack)))==6 and all(len(x)==3 for x in chordjack)
    shared=[len(x&y) for x,y in zip(chordjack,chordjack[1:])]
    assert min(shared)>=1 and max(shared)==2
    replies=[]
    for a,seq in s.REPLIES.items():
        times=list(range(a,a+(48 if a==DRUM else 104),8))
        assert len(times)==len(seq.split()) and all(t in rows for t in times)
        assert all(rows[a][c]==d for c,d in s.TIES[a].items())
        shields=sum(not d and rows[t+8].get(c,0)>0 for t in times[:-1] for c,d in rows[t].items())
        jacks=[(ms(t),c) for t in times[:-2] for c in rows[t]
               if not rows[t][c] and rows[t+8].get(c)==0 and c in rows[t+16]]
        wide=sum(len(rows[t])>=4 for t in times)
        assert jacks and shields and wide
        replies.append(dict(start_ms=ms(a),last_attack_ms=ms(times[-1]),rows=len(times),
                            wide=wide,shields=shields,triples=jacks))
    def longest(ns,a,b,lane=None):
        return max(n for t,u,c,n in runs(cut(ns,a,b),minimum=1) if lane is None or lane==c)
    repeats=[]
    for a,b in s.REFRAINS:
        before,now=longest(prior,a,b,1),longest(notes,a,b,1)
        worst=longest(notes,a,b)
        assert now<=4 and worst<=5
        repeats.append(dict(start_ms=ms(a),end_ms=ms(b),lane1_previous=before,
                            lane1_current=now,any_lane_current=worst))
    return dict(replies=replies,chordjack=s.CHORDS,shared_keys=shared,eighth_runs=repeats,
                min_regrip_ms=min(waits),locks_147=overlap(notes))


if __name__=='__main__':
    notes=s.compose()
    report=check(notes) | evaluate(notes,s)
    report['patterns']=patterns(s)
    (ROOT/'analysis'/'nautical-v8.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(report['file_md5'],report['ln_dan_label'],report['ln_dan'],report['note_count'],report['ln_count'])
    print(report['replies'],report['eighth_runs'])
