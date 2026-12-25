
from lab import *
def stat(v,e,floor,n=3):       # how far the last n known hours lie from their prediction, as a share of the prediction
    r=v-e; num,m=roll(r,n); den=roll(np.where(np.isnan(r),np.nan,e),n)[0]; return np.where(m>=max(2,n-1),num/np.maximum(den,floor),np.nan)
def episodes(x,quiet=12):      # exceedances less than `quiet` hours apart are one flag; returns the first hours
    i=np.flatnonzero(x); return i if i.size==0 else i[np.concatenate([[True],np.diff(i)>quiet])]
def one(job):
    name,q,start,first,drop,least=job
    if not part(q): return None
    v=hours(q,drop,1,least); T=v.size; pr,_=predictors(v,start); r=np.random.default_rng(7); places=r.integers(first,T-10,12); weeks=(T-first)/168; out={}
    for k,e in pr.items():
        floor=.1*np.nanmean(v[:first]); z=stat(v,e,floor); z[:first]=np.nan
        up,dn=[],[]                 # the largest value inside the fault, for each place
        for a in places:
            for f,l in ((1.5,up),(.5,dn)):
                w=v[a-3:a+4].copy(); w[3:]*=f; x=stat(w,e[a-3:a+4],floor)[3:]; x=x*(1 if f>1 else -1); l.append(np.nanmax(x) if np.isfinite(x).any() else -9)
        res=[]
        for t in np.arange(.1,1.01,.05):
            res.append((sum(episodes(np.nan_to_num(sg*z,nan=-9)>t).size for sg in (1,-1))/weeks, np.mean(np.array(up)>t), np.mean(np.array(dn)>t)))
        out[k]=np.array(res)
    return name,out
if __name__=='__main__':
    sets={'uci':(load('uci',4),365*24),'kit16':(load('kit16'),56*24),'steel':(load('steel'),56*24)}
    for ds,((start,names,q),first) in sets.items():
        for drop,least in ((0,4),(.2,4),(.2,2)):
            with ProcessPoolExecutor(9) as p: rows=[r for r in p.map(one,[(n,x,start,first,drop,least) for n,x in zip(names,q)]) if r]
            print(f'== {ds} drop {drop} least {least}: {len(rows)} meters. Found (high, low) at the threshold where the mean is 1 false flag a week; and with an own threshold for each meter')
            for k in rows[0][1]:
                m=np.mean([r[1][k] for r in rows],0); i=next((j for j in range(len(m)) if m[j,0]<=1),len(m)-1)
                own=np.mean([r[1][k][next((j for j in range(len(m)) if r[1][k][j,0]<=1),len(m)-1)] for r in rows],0)
                print(f'  {k:16s} t={.1+.05*i:.2f} false={m[i,0]:.2f} {m[i,1]*100:5.1f} {m[i,2]*100:5.1f}   own: {own[0]:.2f} {own[1]*100:5.1f} {own[2]*100:5.1f}')
