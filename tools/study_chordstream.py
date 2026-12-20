"""Compare long holds with chord streams across the user collection."""
from statistics import median
import csv
from study import ROOT, corpus
from chordstream import analyze

def main():
    results = []
    examples = []
    for m, notes in corpus():
        if m['creator']=='Codex' and m['version']=='Guiding Light':
            continue
        stats, runs = analyze(notes)
        results.append(m | stats)
        if m['creator'].lower() in ('pengdoll','ruka'):
            for a,b,c,x,y in runs:
                examples.append(dict(md5=m['md5'],creator=m['creator'],title=m['title'],
                                     version=m['version'],start=a,end=b,lane=c+1,first=x,last=y))
    assert len(results)==330
    out = ROOT/'analysis'/'patterns'
    for rows,name in ((results,'chordstream'),(examples,'chordstream_examples')):
        with (out/(name+'.csv')).open('w', newline='',encoding='utf-8-sig') as f:
            w=csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    for name in ('Pengdoll','ruka','all'):
        group=[r for r in results if name=='all' or r['creator']==name]
        pos=[r for r in group if r['qualifying_anchors']]
        print(name,len(group),len(pos),sum(r['qualifying_anchors'] for r in group))
        for k in stats:
            pop=group if k in ('qualifying_anchors','total_anchors','qualifying_per_min','run_row_share') else pos
            print(k,round(median(r[k] for r in pop),4))
        if name!='all':
            print([(r['version'],r['qualifying_anchors']) for r in sorted(group,key=lambda r:-r['qualifying_per_min'])[:6]])

if __name__=='__main__':
    main()
