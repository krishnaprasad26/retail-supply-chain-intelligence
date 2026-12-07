"""Reproducible synthetic retail planning case study."""
from pathlib import Path
import sqlite3
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
ROOT=Path(__file__).resolve().parents[1]

def generate(seed=42):
    rng=np.random.default_rng(seed)
    dates=pd.date_range('2024-01-01',periods=365)
    products=pd.DataFrame({'sku':range(100),'base':rng.uniform(2,25,100),'cost':rng.uniform(5,100,100),'lead':rng.integers(3,15,100),'supplier':rng.integers(0,10,100)})
    d=pd.MultiIndex.from_product([range(8),range(100),dates],names=['store','sku','date']).to_frame(index=False).merge(products,on='sku')
    d['promo']=rng.binomial(1,.08,len(d)); d['dow']=d.date.dt.dayofweek; d['month']=d.date.dt.month
    rate=d.base*(.7+d.store*.08)*(1+.25*np.sin(d.date.dt.dayofyear*2*np.pi/365))*(1+.3*(d.dow>=5))*(1+.6*d.promo)
    d['demand']=rng.poisson(rate)
    return d,products

def features(d):
    d=d.sort_values(['store','sku','date']).copy(); g=d.groupby(['store','sku']).demand
    for lag in [1,7,14,28]: d[f'lag{lag}']=g.shift(lag)
    d['mean28']=g.transform(lambda x:x.shift(1).rolling(28).mean())
    return d.dropna()

FEATURES=['store','sku','dow','month','promo','lag1','lag7','lag14','lag28','mean28']
def forecast(d):
    f=features(d); cutoff=f.date.max()-pd.Timedelta(days=27); train=f[f.date<cutoff]; test=f[f.date>=cutoff].copy()
    model=HistGradientBoostingRegressor(max_iter=80,random_state=42).fit(train[FEATURES],train.demand)
    test['prediction']=model.predict(test[FEATURES]).clip(0); test['baseline']=test.lag7
    metrics={k:float((test.demand-test[k]).abs().sum()/test.demand.sum()) for k in ['prediction','baseline']}
    return test,metrics

def plan(d,products,seed=42):
    rng=np.random.default_rng(seed); recent=d[d.date>d.date.max()-pd.Timedelta(days=28)]
    p=recent.groupby(['store','sku']).demand.agg(['mean','std']).reset_index().merge(products,on='sku')
    p['on_hand']=rng.poisson(p['mean']*p.lead*rng.uniform(.3,2.2,len(p))); p['on_order']=0
    p['safety_stock']=np.ceil(1.645*p['std']*np.sqrt(p.lead)).astype(int)
    p['reorder_point']=np.ceil(p['mean']*p.lead+p.safety_stock).astype(int)
    p['target']=np.ceil(p['mean']*(p.lead+7)+p.safety_stock).astype(int)
    p['position']=p.on_hand+p.on_order
    p['order_qty']=np.where(p.position<=p.reorder_point,(p.target-p.position).clip(lower=0),0)
    p['risk']=p.position<p['mean']*p.lead
    p['excess']=(p.on_hand-p.target).clip(lower=0); p['excess_value']=p.excess*p.cost
    return p

def transfers(p):
    rows=[]
    for sku,g in p.groupby('sku'):
        donors=[[int(r.store),int(r.excess)] for r in g.itertuples() if r.excess>0]
        for r in g.sort_values('position').itertuples():
            need=int(max(0,r.reorder_point-r.position))
            for donor in donors:
                if donor[0]==r.store: continue
                qty=min(need,donor[1]); need-=qty; donor[1]-=qty
                if qty: rows.append((sku,donor[0],r.store,qty))
    return pd.DataFrame(rows,columns=['sku','from_store','to_store','qty'])

def run():
    d,products=generate(); pred,metrics=forecast(d); p=plan(d,products); t=transfers(p)
    out=ROOT/'outputs'; out.mkdir(exist_ok=True)
    for name,frame in [('forecast',pred),('inventory',p),('transfers',t),('metrics',pd.DataFrame([metrics]))]: frame.to_csv(out/f'{name}.csv',index=False)
    with sqlite3.connect(out/'retail.db') as db:
        for name,frame in [('sales',d),('products',products),('inventory',p),('transfers',t)]: frame.to_sql(name,db,index=False,if_exists='replace')
    print(metrics)
if __name__=='__main__': run()
