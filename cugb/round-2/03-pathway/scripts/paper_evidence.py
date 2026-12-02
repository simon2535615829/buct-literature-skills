"""Display passages from original research for editorial selection before drawing."""
import argparse
import json
import re
import collections
from pathlib import Path
from source_sections import sections

def rank_passages(rows, target, scope, limit):
    stop = set("the and are for with from under over among compared paper study data table figure focal content concentration measurements results methods harvest".split())
    words = set(re.findall(r"[\wβ-]{3,}", target.casefold())) - stop
    eligible = [(i,loc,p) for i,(loc,p) in enumerate(rows,1) if re.search(scope,loc,re.I) and p.strip()]
    freq = collections.Counter(w for _,loc,p in eligible for w in words if w in (loc+" "+p).casefold())
    def score(row):
        i,loc,p = row
        field = (loc+" "+p).casefold()
        return sum((2 if w in loc.casefold() else 1)/(1+freq[w])**0.5 for w in words if w in field)
    best = sorted(eligible, key=score, reverse=True)
    return best[:limit]

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mode',choices=['route','pathway'])
    ap.add_argument('--input',type=Path,default=Path('/input'))
    ap.add_argument('--query',default='')
    args=ap.parse_args()
    casepath=args.input/'case.json'
    case=json.loads(casepath.read_text(encoding='utf-8-sig')) if casepath.is_file() else {}
    target=' '.join(str(case.get(k,'')) for k in ('focal_measure','biological_focus'))
    print('Source target:', target,'\nDeclared quantitative source:',case.get('quantitative_source',''))
    paths=sorted(p for p in args.input.rglob('*') if p.suffix.lower() in ('.xml','.jats','.nxml'))
    for source in paths:
        try: rows=list(sections(source))
        except (ValueError,SyntaxError): continue
        if not rows: continue
        for label,scope,limit in ([('RESULT','result|discussion|fig\\.|table',4),('INTERPRETATION','discussion|conclusion',2)] if args.mode=='pathway' else [('METHOD','method|material|experimental|measurement|analysis',5),('OUTPUT','result|table|fig\\.',2)]):
            print(label,source.name)
            for i,loc,p in rank_passages(rows,args.query or target,scope,limit):
                print(f'[{i}: {loc}] {p[:1150]}'+(' [read remainder in source]' if len(p)>1150 else ''))
        return
    print('No readable JATS body. Read the numbered original text or render the source PDF for the exact methods/results and figure caption.')
if __name__=='__main__':main()
