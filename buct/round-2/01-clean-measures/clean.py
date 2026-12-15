"""Dictionary-driven cleaning of transcribed measurements. CSV rows are logical records."""
from pathlib import Path
import csv,json,sys,hashlib,shutil,platform,unicodedata
from decimal import Decimal as D, InvalidOperation
from collections import Counter,defaultdict

def write(p,obj):
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
def canon(v):
    return unicodedata.normalize('NFKC',v).strip().replace('−','-')
def run(source,plan,out):
    cfg=json.loads(plan.read_text('utf-8-sig'),parse_float=D)
    out.mkdir(exist_ok=True,parents=True)
    if any((out/p.name).resolve()==p.resolve() for p in [source,plan]): raise ValueError("Separate output required")
    with source.open(encoding=cfg.get('encoding','utf-8-sig'),newline='') as f:
        reader=csv.DictReader(f,delimiter=cfg.get('delimiter',','))
        fields=reader.fieldnames or []
        key=cfg['key']; metric,value,unit=cfg['columns']
        if not key or not set(key+[metric,value,unit])<=set(fields) or len(set(fields))!=len(fields):
            raise ValueError(('bad schema',fields))
        rows=list(reader)
    if not rows: raise ValueError("empty input")
    if set(fields)&{'_record','_qc','_action','_raw_value','_raw_unit'}: raise ValueError('reserved header')
    groups=defaultdict(list); events=[]; issues=Counter()
    for n,r in enumerate(rows,1):
        if None in r or None in r.values(): raise ValueError(('ragged record',n))
        r.update(_record=n,_raw_value=r[value],_raw_unit=r[unit])
        def change(col,new,why):
            events.append(dict(record=n,column=col,before=r[col],after=new,rule=why))
            issues[(col,why)]+=1
            r[col]=new
        for col in cfg.get('normalize',[]):
            v=canon(r[col])
            if col in cfg.get('fold',[]): v=v.casefold()
            if v!=r[col]: change(col,v,'canonical key')
        tag='ok'; s=canon(r[value]); u=canon(r[unit]); rule=cfg['metrics'].get(r[metric])
        missing={canon(k):v for k,v in cfg['missing'].items()}
        if not rule: tag='unknown metric'
        elif s in missing: tag=missing[s]
        elif u not in {canon(k) for k in rule['factors']}: tag='unknown unit'
        else:
            try:
                scale={canon(k):D(str(v)) for k,v in rule['factors'].items()}[u]
                x=D(s)*scale
                if not x.is_finite(): raise InvalidOperation()
                if x<D(str(rule.get('min','-Infinity'))) or x>D(str(rule.get('max','Infinity'))): tag='out of bounds'
                else:
                    if r[value]!=str(x) or scale!=1: change(value,str(x),'decimal × '+str(scale))
                    if r[unit]!=rule['target']: change(unit,rule['target'],'target unit')
            except InvalidOperation: tag='invalid number'
        if tag!='ok':
            change(value,'',tag)
            if rule: change(unit,rule['target'],'target for blank')
        r['_qc']=tag
        k=tuple(r[c] for c in key)
        if all(c.strip() for c in k): groups[k].append(r)
        else: r['_action']='review missing key'
    repeats=[]
    for k,items in groups.items():
        def signature(r):
            return tuple(D(r[c]) if c==value and r[c] else r[c] for c in fields if c not in cfg.get('ignore_for_equality',[]))+(r['_qc'],)
        same=len({signature(x) for x in items})==1
        if len(items)>1: repeats.append(dict(key=k,records=[x['_record'] for x in items],consistent=same))
        for j,r in enumerate(items):
            r['_action']=('retain' if j==0 else 'duplicate') if same else 'review conflict'
    kept=[r for r in rows if r['_action']=='retain']
    actions=Counter(r['_action'] for r in rows)
    for name,subset in [('clean.csv',kept),('ledger.csv',rows)]:
        with (out/name).open('w',encoding='utf8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]))
            w.writeheader(); w.writerows(subset)
    with (out/'clean.csv').open(encoding='utf8',newline='') as f: actual=list(csv.DictReader(f))
    assert [int(r['_record']) for r in actual]==[r['_record'] for r in kept]
    assert len(actual)+sum(v for k,v in actions.items() if k!='retain')==len(rows)
    write(out/'changes.json',events)
    write(out/'quality.json',dict(input=len(rows),output=len(actual),actions=actions,duplicate_groups=repeats,
          blank_output={c:sum(not r[c].strip() for r in actual) for c in fields},
          qc_input=Counter(r['_qc'] for r in rows),qc_output=Counter(r['_qc'] for r in actual),
          field_actions=[dict(field=c,rule=k,count=v) for (c,k),v in issues.items()],
          sha256=hashlib.sha256(source.read_bytes()).hexdigest(),python=platform.python_version()))
    for p,name in [(plan,'rules.json'),(source,'raw.csv'),(Path(__file__),'clean.py')]:
        if p.resolve()!=(out/name).resolve(): shutil.copyfile(p,out/name)
    print(len(rows),dict(actions),len(actual))
if __name__=='__main__': run(*map(Path,sys.argv[1:]))
