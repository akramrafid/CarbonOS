
from lab import *
from sklearn.ensemble import IsolationForest, HistGradientBoostingRegressor
from run1 import episodes
W=30   # hours of the past that a recursive rule is given before a fault
def trail(x,n): r,m=roll(x,n); return np.where(m>=max(2,n-1),r,np.nan)
def low(x,n): # the smallest of the last n known values: "n in a row"
    w=np.lib.stride_tricks.sliding_window_view(np.concatenate([np.full(n-1,np.nan),x]),n); m=(~np.isnan(w)).sum(1); return np.where(m>=max(2,n-1),np.nanmin(w,1),np.nan)
def cusum(z,k,forget=24):
    o=np.zeros(z.size); s=0.
    for i,x in enumerate(z):
        if x==x: s=max(0.,s*(1-1/forget)+x-k)
        o[i]=s
    return o
def ew(z,a):
    o=np.zeros(z.size); s=0.
    for i,x in enumerate(z):
        if x==x: s=(1-a)*s+a*x
        o[i]=s
    return o
def rules(v,e,sp,floor,typ):   # each returns a one-sided score (high); low is the same on the mirrored residual
    r=v-e; share=r/np.maximum(e,floor); z=r/np.maximum(np.maximum(sp,.05*e),floor*.3); mixd=r/np.maximum(.5*np.maximum(e,floor)+1.*sp,floor)
    return lambda sg:{'mean of 3, share':trail(sg*share,3),'3 in a row, share':low(sg*share,3),'mean of 3, spread':trail(sg*z,3),'mean of 4, spread':trail(sg*z,4),'mean of 3, share+spread':trail(sg*mixd,3),'mean of 4, share+spread':trail(sg*mixd,4),
        'MAD, 1 hour':sg*r/typ,'EWMA .4':ew(sg*mixd,.4),'CUSUM .5':cusum(sg*mixd,.5),'CUSUM .3':cusum(sg*mixd,.3)}
def hampel(v,n=24):
    w=np.lib.stride_tricks.sliding_window_view(np.concatenate([np.full(n,np.nan),v]),n)[:v.size]; m=np.nanmedian(w,1); s=1.4826*np.nanmedian(np.abs(w-m[:,None]),1); return (v-m)/np.maximum(s,.05*np.abs(m)+1e-9)
def change(v,n=4,b=12): # change point: mean of the last n against the b hours before, in spreads
    a,_=roll(v,n); p=shift(v,n); m,_=roll(p,b); q,_=roll(p*p,b); return (a-m)/np.sqrt(np.maximum(q-m*m,(.05*m)**2)+1e-9)
def one(job):
    name,q,start,first,drop=job
    if not part(q): return None
    v=hours(q,drop,1,2); T=v.size; pr,sp=predictors(v,start); r=np.random.default_rng(7); places=r.integers(first,T-10,12); weeks=(T-first)/168; floor=.1*np.nanmean(v[:first]); out={}
    e=pr['mix']; sp1=np.where(np.isnan(sp),np.nanmedian(sp),sp); typ=np.maximum(shift(trail(np.abs(v-e),168),GAP),floor*.3)
    off,wd=off_days(start,T); D=np.arange(T); feats=np.stack([D%24,off[D//24]*1.,wd[D//24]*1.,pr['profile'],pr['profile+level12'],pr['alike'],pr['alike24'],pr['last4h'],pr['yesterday'],pr['last week'],pr['ewma'],pr['profile+level72'],sp1],1)
    g=np.full(T,np.nan)                      # boosted trees: learned anew every 8 weeks on this meter's past only
    for a in range(first,T,24*56):
        ok=~np.isnan(v[:a])&(D[:a]>=24*14)
        if ok.sum()>400: g[a:a+24*56]=HistGradientBoostingRegressor(loss='absolute_error',max_iter=80,max_leaf_nodes=15,min_samples_leaf=40).fit(feats[:a][ok],v[:a][ok]).predict(feats[a:a+24*56])
    def score(fn,key,ds):                     # fn(v)->score for both directions, on clean data and in every fault
        clean={s:fn(v,s) for s in (1,-1)}; hit={1:[],-1:[]}
        for a in places:
            lo=max(0,a-W*2)
            for f,s in ((1.5,1),(.5,-1)):
                w=v[lo:a+5].copy(); w[a-lo:a-lo+4]*=f; x=fn(w,s,lo)[a-lo:a-lo+4]; hit[s].append(np.nanmax(x) if np.isfinite(x).any() else -9e9)
        z={s:np.where(np.arange(T)>=first,np.nan_to_num(clean[s],nan=-9e9),-9e9) for s in clean}; top=np.concatenate([z[1][first:],z[-1][first:]]); grid=np.unique(np.quantile(top[top>0],1-np.geomspace(.3,.0005,40))) if (top>0).any() else np.array([0.])
        rel=[]
        for t in grid: rel.append((sum(episodes(z[s]>t).size for s in z)/weeks,np.mean(np.array(hit[1])>t),np.mean(np.array(hit[-1])>t),t))
        out[key]=np.array(rel)
    for label,ex in (('',e),('trees: ',g)):
        for k in rules(v[:10],ex[:10],sp1[:10],floor,typ[:10])(1):
            if label and k not in('mean of 3, share','mean of 3, share+spread','mean of 4, share+spread'): continue
            score(lambda w,s,lo=0,k=k,ex=ex: rules(w,ex[lo:lo+w.size],sp1[lo:lo+w.size],floor,typ[lo:lo+w.size])(s)[k],label+k,None)
    score(lambda w,s,lo=0: s*hampel(w),'Hampel 24',None); score(lambda w,s,lo=0: s*change(w),'change point 4/12',None)
    X=lambda w,lo: np.stack([(w-e[lo:lo+w.size])/np.maximum(e[lo:lo+w.size],floor),trail((w-e[lo:lo+w.size])/np.maximum(e[lo:lo+w.size],floor),3),w/np.maximum(pr['last4h'][lo:lo+w.size],floor),D[lo:lo+w.size]%24,off[D[lo:lo+w.size]//24]],1)
    base=X(v,0); ok=np.isfinite(base[:first]).all(1); 
    if ok.sum()>100:
        F=IsolationForest(n_estimators=80,random_state=1).fit(base[:first][ok])
        def iso(w,s,lo=0):
            x=X(w,lo); o=np.isfinite(x).all(1); z=np.full(w.size,np.nan); z[o]=-F.score_samples(x[o]); return np.where(s*x[:,1]>0,z,np.nan)
        score(iso,'Isolation Forest',None)
    return name,out
if __name__=='__main__':
    ds,drop,step=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]); start,names,q=load(ds,step); first=365*24 if ds=='uci' else 56*24
    with ProcessPoolExecutor(int(sys.argv[4])) as p: rows=[r for r in p.map(one,[(n,x,start,first,drop) for n,x in zip(names,q)]) if r]
    print(f'== {ds} missing {drop}: {len(rows)} meters, threshold of each meter where it has at most 1 false flag a week (chosen with hindsight)')
    for k in rows[0][1]:
        own=[r[1][k][min(np.searchsorted(-r[1][k][:,0],-1),len(r[1][k])-1)] for r in rows if k in r[1]]; a=np.array(own)
        print(f'  {k:32s} false {a[:,0].mean():.2f}  high {a[:,1].mean()*100:5.1f}  low {a[:,2].mean()*100:5.1f}  meters with both >=90%: {np.mean((a[:,1]>=.9)&(a[:,2]>=.9))*100:.0f}%')
    np.save(N+f'r2-{ds}-{drop}.npy',np.array(rows,dtype=object),allow_pickle=True)
