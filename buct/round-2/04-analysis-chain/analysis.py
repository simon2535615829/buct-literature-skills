"""Run a specified analysis on a CSV or SELECT result, recording each dependency."""
from pathlib import Path
import sys, json, sqlite3, platform, hashlib, shutil
import pandas as pd
import numpy as np
import scipy
from scipy import stats
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt

def save(name,obj):
    text=json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False,default=lambda x:x.item())
    p=out/name
    tmp=p.with_suffix('.tmp'); tmp.write_text(text,encoding='utf8'); tmp.replace(p)
def summary(a):
    return dict(n=len(a),mean=float(a.mean()),sd=float(a.std(ddof=1)) if len(a)>1 else None,
        median=float(np.median(a)),quartiles=np.quantile(a,[.25,.75]).tolist(),minimum=float(a.min()),maximum=float(a.max()))
def test(method,groups,x,y,level):
    a,b=groups[:2] if len(groups)>=2 else (None,None)
    if method=='welch':
        if len(groups)!=2 or min(len(a),len(b))<2: raise ValueError('need exactly two independent groups with n>=2')
        v,w=[z.var(ddof=1)/len(z) for z in [a,b]]
        if v+w==0: raise ValueError('zero standard error')
        df=(v+w)**2/(v*v/(len(a)-1)+w*w/(len(b)-1))
        delta=a.mean()-b.mean(); se=np.sqrt(v+w); h=se*stats.t.ppf((1+level)/2,df)
        t,p=stats.ttest_ind(a,b,equal_var=False)
        assert np.isclose(t,delta/se)
        return dict(t=t,df=df,p=p,mean_difference_first_minus_second=delta,ci=[delta-h,delta+h],level=level)
    if method=='anova':
        if len(groups)<2 or min(map(len,groups))<2: raise ValueError('check groups')
        f,p=stats.f_oneway(*groups)
        all_y=np.concatenate(groups)
        between=sum(len(z)*(z.mean()-all_y.mean())**2 for z in groups)
        return dict(F=f,df=[len(groups)-1,len(y)-len(groups)],p=p,eta_squared=between/((all_y-all_y.mean())**2).sum())
    if method=='pearson':
        if x is None or len(x)<4: raise ValueError('provide >=4 pairs')
        r,p=stats.pearsonr(x,y)
        ci=np.tanh(np.arctanh(r)+np.array([-1,1])*stats.norm.ppf((1+level)/2)/np.sqrt(len(x)-3)) if abs(r)<1 else [float(r)]*2
        return dict(r=r,p=p,df=len(x)-2,fisher_ci=list(ci),level=level)
    if method=='describe': return {}
    raise ValueError('implement specified design before running')

def execute():
    cfg=json.loads(plan.read_text('utf-8-sig'))
    meta={'sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'file':src.name,
          'versions':[platform.python_version(),pd.__version__,np.__version__,scipy.__version__,mpl.__version__]}
    if cfg.get('sql'):
        db=sqlite3.connect(src.resolve().as_uri()+'?mode=ro',uri=True)
        try:
            db.execute('PRAGMA query_only=ON')
            meta['schema']=db.execute("SELECT name,sql FROM sqlite_master WHERE type IN ('table','view')").fetchall()
            data=pd.read_sql_query(cfg['sql'],db,params=cfg.get('params',[]))
        finally: db.close()
    else:
        data=pd.read_csv(src,encoding=cfg.get('encoding','utf-8-sig'),sep=cfg.get('sep',','),dtype=str,keep_default_na=False)
    if data.empty or data.columns.has_duplicates or '_row' in data: raise ValueError('check input shape')
    meta.update(columns=list(data),rows=len(data),exact_repeats=int(data.duplicated().sum()))
    data.insert(0,'_row',np.arange(1,len(data)+1))
    data.to_csv(out/'snapshot.csv',index=False)
    save('01-load.json',meta)
    y=cfg['y']; x=cfg.get('x'); g=cfg.get('group')
    keys=[k for k in (x,y,g) if k]
    z=data.copy()
    for k in keys:
        z[k]=z[k].replace(cfg.get('missing',['']),np.nan)
    for k in [y]+([x] if x else []):
        z[k]=pd.to_numeric(z[k],errors='coerce').replace([np.inf,-np.inf],np.nan)
    bad=z[keys].isna().any(axis=1)
    repeated=z.duplicated(subset=cfg.get('dedup_keys') or list(data)[1:])
    keep=~bad
    if cfg.get('drop_duplicates'):
        if cfg.get('dedup_keys') and (repeated & ~data.duplicated(subset=list(data)[1:])).any():
            raise ValueError('resolve conflicting keys before deduplication')
        keep &= ~repeated
    audit=pd.DataFrame({'_row':z._row,'missing_or_invalid':bad,'repeat':repeated,'included':keep})
    audit.to_csv(out/'decisions.csv',index=False)
    invalid=z[keys].isna().sum().to_dict()
    z=z[keep]
    if z.empty: raise ValueError('no usable rows')
    z.to_csv(out/'analysis.csv',index=False)
    save('02-select.json',dict(used=len(z),excluded=len(data)-len(z),invalid_by_column=invalid,repeated=int(repeated.sum())))
    pairs=list(z.groupby(g,sort=False,observed=True)) if g else [('All',z)]
    if 'order' in cfg:
        order=list(map(str,cfg['order'])); lookup={str(k):v for k,v in pairs}
        if set(order)!=set(lookup) or len(order)!=len(pairs): raise ValueError('group mismatch')
        pairs=[(k,lookup[k]) for k in order]
    names=[str(k) for k,v in pairs]; arrays=[v[y].to_numpy(float) for k,v in pairs]
    method=cfg.get('method','describe')
    info={'order':names,'groups':[summary(a) for a in arrays],'method':method,
          'test':test(method,arrays,z[x].to_numpy(float) if x else None,z[y].to_numpy(float),cfg.get('level',.95))}
    save('03-results.json',info)
    if cfg.get('plot'):
        mpl.rcParams.update({'pdf.fonttype':42,'svg.fonttype':'none','axes.spines.top':False,'axes.spines.right':False})
        if cfg.get('font'): mpl.rcParams['font.family']=cfg['font']
        fig,ax=plt.subplots(figsize=cfg.get('inches',[6.6,4.4]),layout='constrained')
        palette=['#006D77','#BC4B19','#4756A5','#842565','#3D6823','#885C00']
        coords=[]
        for i,((name,frame),a) in enumerate(zip(pairs,arrays)):
            color=palette[i%len(palette)]
            if cfg['plot']=='scatter':
                xx=frame[x].to_numpy(float)
                art=ax.scatter(xx,a,s=22,alpha=.74,color=color,marker='os^DPX'[i%6],label=str(name))
                actual=np.asarray(art.get_offsets())
                np.testing.assert_allclose(actual,np.column_stack([xx,a]))
                coords.extend(dict(row=int(r),group=str(name),x=pt[0],y=pt[1]) for r,pt in zip(frame._row,actual))
            elif cfg['plot']=='mean_sd':
                if len(a)<2: raise ValueError('SD requires replication')
                m=a.mean(); sd=a.std(ddof=1)
                art=ax.errorbar(i,m,yerr=sd,fmt='o',capsize=5,color=color)
                ends=art.lines[2][0].get_segments()[0][:,1]
                np.testing.assert_allclose(ends,[m-sd,m+sd])
                coords.append(dict(rows=list(frame._row),group=str(name),mean=m,endpoints=ends.tolist()))
            else: raise ValueError('choose scatter or mean_sd, or implement requested plot')
        if cfg['plot']=='mean_sd': ax.set_xticks(range(len(names)),names)
        else:
            ax.set_xlabel(cfg.get('xlabel',x))
            if g: ax.legend(title=g)
        ax.set_ylabel(cfg.get('ylabel',y))
        ax.grid(axis='y',alpha=.18); ax.set_axisbelow(True)
        for ext in cfg.get('formats',['png','pdf']): fig.savefig(out/('figure.'+ext),dpi=cfg.get('dpi',300))
        plt.close(fig)
        save('04-marks.json',coords)
    result=json.loads((out/'03-results.json').read_text('utf8'))
    report=['# '+cfg.get('title',y),f"Included {len(z)} of {len(data)} records. Response: {cfg.get('ylabel',y)}.",
            'See decisions.csv for exclusions and plan.json for scope.']
    if cfg.get('plot'): report.append('One mark per record.' if cfg['plot']=='scatter' else 'Points show means. Bars show ±1 sample SD.')
    for name,s in zip(names,result['groups']): report.append(f"{name} (n={s['n']}) mean {s['mean']:.8g}, median {s['median']:.8g}, SD {s['sd']}.")
    report.extend([method,json.dumps(result['test'],ensure_ascii=False),cfg.get('interpretation_limit','Check independence and design before inference.')])
    (out/'report.md').write_text('\n\n'.join(report),encoding='utf8')
    for path,name in [(Path(__file__),'analysis.py'),(plan,'plan.json')]:
        if path.resolve()!=(out/name).resolve(): shutil.copyfile(path,out/name)
    save('05-complete.json',{'included':len(z),'stages':sorted(p.name for p in out.iterdir())})
    print(len(z),method,info['test'])
if __name__=='__main__':
    src,plan,out=map(Path,sys.argv[1:])
    out.mkdir(exist_ok=True,parents=True)
    if any(out.iterdir()): raise ValueError('use a fresh output directory for each run')
    try: execute()
    except Exception as e:
        save('failure.json',dict(error=str(e),completed=sorted(p.name for p in out.glob('0*.json'))))
        raise
