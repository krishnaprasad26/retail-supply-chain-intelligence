"""Shared interactive dashboard and static portfolio charts."""
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

ROOT=Path(__file__).resolve().parents[1]
def load():
    return tuple(pd.read_csv(ROOT/'outputs'/f'{n}.csv') for n in ('inventory','forecast','transfers'))

def charts(p,f,t):
    p=p.copy(); f=f.copy(); t=t.copy()
    p['store']=p.store.astype(str); f['store']=f.store.astype(str)
    p['supplier']=p.supplier.astype(str)
    p['status']='Healthy'; p.loc[p.excess>0,'status']='Excess'; p.loc[p.risk,'status']='At risk'
    p['stock_value']=p.on_hand*p.cost; p['order_value']=p.order_qty*p.cost
    p['days_cover']=p.on_hand/p['mean'].clip(lower=.01)
    f['error']=abs(f.demand-f.prediction); f['baseline_error']=abs(f.demand-f.baseline)
    s=p.groupby('store',as_index=False).agg(stock_value=('stock_value','sum'),excess_value=('excess_value','sum'),risk=('risk','sum'),order_qty=('order_qty','sum'))
    d=f.groupby('date',as_index=False)[['demand','prediction','baseline']].sum()
    w=f.groupby('store',as_index=False)[['error','baseline_error','demand']].sum(); w['Model']=100*w.error/w.demand; w['Baseline']=100*w.baseline_error/w.demand
    heat=p.pivot(index='store',columns='sku',values='risk').astype(int)
    sup=p.groupby('supplier',as_index=False).agg(order_value=('order_value','sum'),lead=('lead','mean'))
    top=p.groupby('sku',as_index=False).excess_value.sum().nlargest(15,'excess_value'); top['sku']=top.sku.astype(str)
    mat=t.pivot_table(index='from_store',columns='to_store',values='qty',aggfunc='sum',fill_value=0)
    out={
    'Overview': [px.bar(s,x='store',y='stock_value',title='Inventory investment by store'),px.pie(p,names='status',title='Inventory health mix',hole=.55),px.bar(s,x='store',y='risk',title='At-risk SKU locations'),px.bar(s,x='store',y='excess_value',title='Excess inventory value')],
    'Forecasting':[px.line(d,x='date',y=['demand','prediction','baseline'],title='Daily demand: actual vs predicted'),px.bar(w,x='store',y=['Model','Baseline'],barmode='group',title='Forecast WAPE by store (%)'),px.scatter(f.sample(min(3000,len(f)),random_state=42),x='demand',y='prediction',opacity=.35,title='Actual vs predicted demand'),px.histogram(f,x=f.prediction-f.demand,nbins=50,title='Forecast residual distribution',labels={'x':'Prediction minus actual'})],
    'Inventory':[px.imshow(heat,aspect='auto',title='Stockout risk matrix (1 = risk)',color_continuous_scale=['#e2e8f0','#dc2626']),px.histogram(p,x='days_cover',color='status',title='Days of inventory cover'),px.scatter(p,x='reorder_point',y='position',color='status',title='Inventory position vs reorder point'),px.bar(top,x='sku',y='excess_value',title='Top 15 excess-value SKUs')],
    'Replenishment':[px.bar(s,x='store',y='order_qty',title='Recommended replenishment units'),px.bar(sup,x='supplier',y='order_value',title='Proposed purchase value by supplier'),px.bar(sup,x='supplier',y='lead',title='Mean assumed supplier lead time (days)'),px.scatter(p,x='lead',y='safety_stock',color='status',title='Lead time vs safety stock')],
    'Transfers':[px.imshow(mat,aspect='auto',title='Candidate transfer units: source to destination',labels={'x':'Destination','y':'Source','color':'Units'}),px.bar(t.groupby('to_store',as_index=False).qty.sum(),x='to_store',y='qty',title='Candidate inbound transfers'),px.bar(t.groupby('from_store',as_index=False).qty.sum(),x='from_store',y='qty',title='Candidate outbound transfers')]}
    for figs in out.values():
        for fig in figs: fig.update_layout(template='plotly_white',font_family='Arial',margin=dict(l=55,r=25,t=65,b=55),colorway=['#126782','#e88d35','#64748b','#23967f','#d1495b'])
    return out

if __name__=='__main__':
    dest=ROOT/'visualizations'; dest.mkdir(exist_ok=True)
    for section,figs in charts(*load()).items():
        for i,fig in enumerate(figs,1):
            fig.write_html(dest/f'{section.lower()}-{i}.html',include_plotlyjs='cdn')
