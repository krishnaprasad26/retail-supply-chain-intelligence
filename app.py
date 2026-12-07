from pathlib import Path
import streamlit as st
from src.visuals import load,charts
st.set_page_config(page_title='Supply Chain Control Tower',layout='wide')
st.title('Retail Supply Chain Control Tower')
st.caption('Synthetic retail network • Planning recommendations, not live inventory')
try: p,f,t=load()
except FileNotFoundError:
    st.error('Run python -m src.pipeline first'); st.stop()
stores=sorted(p.store.unique()); selected=st.sidebar.multiselect('Stores',stores,default=stores)
if not selected: st.warning('Select at least one store'); st.stop()
p=p[p.store.isin(selected)]; f=f[f.store.isin(selected)]; t=t[t.to_store.isin(selected)|t.from_store.isin(selected)]
a,b,c,d=st.columns(4); a.metric('At-risk locations',int(p.risk.sum())); b.metric('Excess value',f'${p.excess_value.sum():,.0f}'); c.metric('Recommended units',int(p.order_qty.sum())); d.metric('Forecast WAPE',f'{abs(f.demand-f.prediction).sum()/f.demand.sum():.1%}')
sections=charts(p,f,t)
for tab,(name,figs) in zip(st.tabs(list(sections)),sections.items()):
    with tab:
        if name=='Transfers': st.caption('Includes candidate routes touching selected stores; reconcile with purchase recommendations.')
        if name=='Replenishment': st.caption('Lead times are assumed, not measured supplier performance.')
        for i in range(0,len(figs),2):
            for col,fig in zip(st.columns(2),figs[i:i+2]):
                col.plotly_chart(fig,use_container_width=True)
        if name=='Replenishment': st.dataframe(p.sort_values('order_qty',ascending=False))
        if name=='Transfers': st.dataframe(t)
