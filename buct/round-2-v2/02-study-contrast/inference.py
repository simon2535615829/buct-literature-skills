"""Numerical checks for independent groups, and simple bivariate regression."""
import numpy as np
from scipy import stats
from itertools import combinations
import math

def numerical_check(names,groups,method,level,x=None,y=None,posthoc=False):
    if not 0<level<1: raise ValueError('invalid confidence level')
    rows=[]
    for name,a in zip(names,groups):
        s={'group':name,'n':len(a)}
        if len(a)>1:
            delta=stats.t.ppf((1+level)/2,len(a)-1)*a.std(ddof=1)/np.sqrt(len(a))
            s['mean_t_interval']=[a.mean()-delta,a.mean()+delta]
        if 3<=len(a)<=5000 and np.ptp(a)>0:
            w,p=stats.shapiro(a)
            s['shapiro']={'W':w,'p':p}
        else:s['shapiro_skipped']='need 3 to 5000 nonconstant observations'
        rows.append(s)
    report={'level':level,'groups':rows,'limitations':'The design determines independence. Diagnostics do not select a model automatically.'}
    if len(groups)>1 and min(map(len,groups))>=2:
        residuals=[np.abs(a-np.median(a)) for a in groups]
        if any(np.ptp(v)>0 for v in residuals):
            f,p=stats.levene(*groups,center='median')
            report['brown_forsythe']={'F':f,'p':p}
    if posthoc:
        tests=[]
        for j,k in combinations(range(len(names)),2):
            a,b=groups[j],groups[k]
            if min(len(a),len(b))<2 or a.var()+b.var()==0: raise ValueError('pair has no estimable variance')
            v,w=a.var(ddof=1)/len(a),b.var(ddof=1)/len(b)
            df=(v+w)**2/(v**2/(len(a)-1)+w**2/(len(b)-1))
            diff=a.mean()-b.mean()
            t=diff/np.sqrt(v+w)
            p=2*stats.t.sf(abs(t),df)
            # Independent verification using the SciPy implementation
            np.testing.assert_allclose(stats.ttest_ind(a,b,equal_var=False).pvalue,p,rtol=1e-7,atol=1e-14)
            margin=stats.t.ppf((1+level)/2,df)*np.sqrt(v+w)
            tests.append(dict(first=names[j],second=names[k],delta=diff,df=df,t=t,p=p,
                              unadjusted_ci=[diff-margin,diff+margin]))
        if not tests: raise ValueError('no groups to compare')
        prev=0.
        for rank,d in enumerate(sorted(tests,key=lambda d:d['p'])):
            prev=max(prev,min(1.,(len(tests)-rank)*d['p']))
            d['holm_p']=prev
        report['pairwise_welch']=tests
    if method=='pearson':
        slope,intercept,r,p,se=stats.linregress(x,y)
        h=se*stats.t.ppf((1+level)/2,len(x)-2)
        report['linear_fit']={'slope':slope,'intercept':intercept,'R2':r*r,
              'slope_t_interval':[slope-h,slope+h],'slope_se':se,'p':p}
    return report

def welch_anova(groups):
    n=np.array([len(a) for a in groups],dtype=float)
    k=len(groups)
    if k<2 or min(n)<2: raise ValueError('need >=2 independent groups with >=2 observations')
    var=np.array([a.var(ddof=1) for a in groups])
    if min(var)<=0: raise ValueError('zero within-group variance')
    wt=n/var
    mu=np.array([a.mean() for a in groups])
    mean=np.average(mu,weights=wt)
    c=np.sum((1-wt/wt.sum())**2/(n-1))/(k*k-1)
    f=np.sum(wt*(mu-mean)**2)/(k-1)/(1+2*(k-2)*c)
    df2=1/(3*c)
    return dict(F=f,df=[k-1,df2],p=stats.f.sf(f,k-1,df2),weighted_mean=mean)
