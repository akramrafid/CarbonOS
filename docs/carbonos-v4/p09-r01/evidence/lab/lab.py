# Laboratory: every predictor x every alarm rule on the development data. All predictions for hour t use readings up to t-GAP only.
import sys, json, warnings, datetime as dt, numpy as np
from concurrent.futures import ProcessPoolExecutor
warnings.filterwarnings('ignore')
N=__import__('os').environ['LAB']+'/anom/'
GAP=4; PAST=56; H=24
HOL={2016:['01-01','03-25','03-28','05-01','05-05','05-16','10-03','12-25','12-26'],2018:[],2013:[],2014:[]}
def load(name, step=1):
    z=np.load(N+name+'.npz',allow_pickle=True); q=z['q'][::step].astype('f8'); return str(z['start']), list(z['names'][::step]), q
def part(q):
    known=q[~np.isnan(q)]; return known.size>0 and known.mean()>=1 and (known==0).mean()<=0.01
def hours(q, drop, seed, least):
    r=np.random.default_rng(seed); q=q.copy()
    if drop: q[r.random(q.size)<drop]=np.nan
    m=q[:q.size//4*4].reshape(-1,4); n=(~np.isnan(m)).sum(1); return np.where(n>=least, np.nansum(m,1)/np.maximum(n,1), np.nan)
def shift(a,k):
    o=np.full_like(a,np.nan)
    if k<a.shape[-1]: o[...,k:]=a[...,:-k] if k else a
    return o
def roll(a,n,f='mean'):   # trailing window over the last n places, ignoring what is missing
    ok=~np.isnan(a); c=np.cumsum(np.where(ok,a,0),-1); k=np.cumsum(ok,-1)
    s=c-np.concatenate([np.zeros(a.shape[:-1]+(n,)),c[...,:-n]],-1); m=k-np.concatenate([np.zeros(a.shape[:-1]+(n,)),k[...,:-n]],-1)
    return (s/np.where(m>0,m,np.nan), m)
def off_days(start,T):
    d0=dt.date.fromisoformat(start); days=[d0+dt.timedelta(days=i) for i in range(T//24+1)]
    return np.array([d.weekday()>=5 or d.strftime('%m-%d') in HOL.get(d.year,[]) for d in days]), np.array([d.weekday() for d in days])
def profile(v,off,wd,weeks=6):                      # median and spread of the same hour on days of the same kind
    D=v.size//24; m=v[:D*24].reshape(D,24); c=np.full((D,24),np.nan); s=c.copy()
    kind=np.where(off[:D],np.where(wd[:D]>=5,wd[:D],6),0)
    for d in range(7,D):
        p=np.arange(max(0,d-7*weeks),d); p=p[kind[p]==kind[d]]
        if p.size>=4:
            x=m[p]; c[d]=np.nanmedian(x,0); s[d]=1.4826*np.nanmedian(np.abs(x-c[d]),0)
    return c.ravel(), s.ravel()
def level(v,c,n):                                   # how the last n known hours compare with the profile
    r=v/np.where(c>0,c,np.nan); T=r.size; o=np.ones(T)
    w=np.lib.stride_tricks.sliding_window_view(np.concatenate([np.full(n+GAP-1,np.nan),r]),n)[:T]
    med=np.nanmedian(w,1); return np.clip(np.where(np.isnan(med),1,med),.3,3)
def alike(v,kind,k=9,window=12,other=.5,scale=False):  # "days like today": past days whose last hours looked the same
    T=v.size; ks=np.arange(1,PAST+1)*24; big=np.nanmean(v)
    S=np.stack([shift(v,j) for j in ks]); d=np.abs(v-S); D,m=roll(shift(d,GAP),window); D=np.where(m>=window//2,D,np.nan)
    typical=roll(shift(v,GAP),window)[0]; day=np.arange(T)//24
    diff=np.stack([np.where(day-j//24>=0,kind[day]!=kind[np.maximum(day-j//24,0)],True) for j in ks]); D=D+other*typical*diff
    D=np.where(np.isnan(S)|np.isnan(D),np.inf,D); idx=np.argpartition(D,k,0)[:k]; near=np.take_along_axis(D,idx,0); val=np.take_along_axis(S,idx,0)
    val[~np.isfinite(near)]=np.nan
    if scale: 
        lv=np.stack([roll(shift(S_,GAP),window)[0] for S_ in S]); val=val*np.clip(typical/np.take_along_axis(lv,idx,0),.5,2)
    return np.where(np.isfinite(near).sum(0)>=4,np.nanmedian(val,0),np.nan)
def predictors(v,start):
    off,wd=off_days(start,v.size); kind=off.astype(int); c,s=profile(v,off,wd); e={}
    pad=lambda x: np.concatenate([x,np.full(v.size-x.size,np.nan)]); c,s=pad(c),pad(s)
    e['profile']=c; e['profile+level72']=c*level(v,c,72); e['profile+level12']=c*level(v,c,12); e['last4h']=roll(shift(v,GAP),4)[0]
    a=.15; w=(1-a)**np.arange(48); x=shift(v,GAP); ok=~np.isnan(x); num=np.convolve(np.where(ok,x,0),w)[:v.size]; den=np.convolve(ok,w)[:v.size]; e['ewma']=np.where(den>0,num/den,np.nan)
    e['yesterday']=shift(v,24); e['last week']=shift(v,168)
    e['alike']=alike(v,kind); e['alike scaled']=alike(v,kind,scale=True); e['alike24']=alike(v,kind,window=24)
    e['mix']=np.nanmedian(np.stack([e['alike'],e['profile+level72'],e['profile+level12'],e['alike24'],e['alike scaled']]),0)
    return e,s
