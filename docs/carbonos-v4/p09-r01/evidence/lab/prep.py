# quarters of all development data -> npz; one file each, quarter values in kW, NaN = not there
import sys, datetime as dt, numpy as np, pandas as pd
N=__import__('os').environ['LAB']+'/'
def save(name, start, names, m): np.savez_compressed(N+f'anom/{name}.npz', start=start, names=np.array(names), q=m.astype('f4')); print(name, m.shape)
if sys.argv[1]=='uci':
    d=pd.read_csv(N+'uci/x/LD2011_2014.txt',sep=';',decimal=',',index_col=0,parse_dates=True)
    d.index=pd.to_datetime(d.index)-pd.Timedelta(minutes=15); d=d['2013-01-01':'2014-12-31 23:59']
    i=d.index; ch=(i.weekday==6)&(i.day>=25)&i.month.isin([3,10])&(i.hour<3); m=d.to_numpy('f8').copy(); m[ch]=np.nan
    save('uci','2013-01-01',list(d.columns),m.T)
if sys.argv[1]=='kit':
    d=pd.read_csv(N+'kit/LoadProfile_20IPs_2016.csv',sep=';',skiprows=1); d=d[~d.iloc[:,0].str.endswith('b')]; d.iloc[:,0]=d.iloc[:,0].str.replace(' a','',regex=False); t=pd.to_datetime(d.iloc[:,0],format='%d.%m.%Y %H:%M:%S')-pd.Timedelta(minutes=15)
    print(t.iloc[0],t.iloc[-1],t.diff().value_counts().head(3).to_dict(), d.isna().sum().sum())
    d=d.iloc[:,1:].apply(pd.to_numeric,errors='coerce'); d.index=t; d=d[~d.index.duplicated()].asfreq('15min'); save('kit16','2016-01-01',list(d.columns),d.to_numpy('f8').T)
if sys.argv[1]=='steel':
    d=pd.read_csv(N+'uci/x/Steel_industry_data.csv',encoding='utf-8-sig'); save('steel','2018-01-01',['steel'],(d['Usage_kWh'].to_numpy()*4)[None])
