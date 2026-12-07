from src.pipeline import generate,features,plan,transfers

def test_lags_and_inventory():
    d,products=generate(); f=features(d); r=f.iloc[0]; prior=d[(d.store==r.store)&(d.sku==r.sku)&(d.date<r.date)].sort_values('date'); assert r.lag1==prior.iloc[-1].demand
    p=plan(d,products); assert (p.order_qty>=0).all(); assert (p.target>=p.reorder_point).all()
    t=transfers(p); used=t.groupby(['from_store','sku']).qty.sum(); excess=p.set_index(['store','sku']).excess; assert (used<=excess.reindex(used.index)).all()
    assert (t.from_store!=t.to_store).all()
