# Retail Supply Chain Intelligence

A reproducible retail planning case study covering 8 stores, 100 SKUs and 365 days (292,000 demand observations). All data is synthetic; no employer data is used.

## Business problem
Balance availability and working capital by forecasting demand, calculating replenishment policies and identifying inventory redistribution opportunities.

## Architecture
Synthetic demand → lag features → temporal holdout → gradient boosting → inventory policy → transfer heuristic → SQLite / Streamlit.

## Quick start
```bash
pip install -r requirements.txt
python -m src.pipeline
python -m pytest -q
streamlit run app.py
```

## Results (seed 42)
| Metric | Result |
|---|---:|
| Seasonal naive WAPE | 32.94% |
| Gradient boosting WAPE | 21.19% |
| Relative error reduction | 35.66% |

The last 28 days are held out chronologically. This is rolling one-day-ahead evaluation with observed prior demand, not a 28-day forecast issued at once. Promotion flags are assumed known. WAPE = sum absolute errors / sum actual demand.

## Inventory methodology
A 28-day historical mean estimates daily demand. Safety stock = 1.645 × daily demand standard deviation × square root of fixed lead time. Reorder point = lead-time demand + safety stock. Order-up-to level includes an additional seven days. The policy uses a nominal 95% cycle service target under independent normal demand assumptions, not a measured fill rate. The transfer heuristic allocates excess above target to stores below reorder point, conserving donor stock. Transfers and purchase orders are separate candidate actions; reconcile before execution.

## Data model
- sales: store, SKU, date, synthetic unconstrained demand, promotion, product attributes.
- products: SKU, supplier, unit cost, assumed lead time, base demand.
- inventory: store/SKU snapshot, simulated on-hand, reorder policy, risk flag.
- transfers: SKU, source, destination, candidate quantity.

## Limitations and next steps
Synthetic demand does not establish real-world accuracy or savings. Inventory uses a historical mean rather than the ML forecast; the forecasting module is a benchmark for future integration. On-hand is simulated, on-order is zero, lead times are fixed. No actual supplier delivery events, purchase order history, DC capacity, transport costs, stockout classifier or inventory simulation are modeled. Transfer allocation is a heuristic, not a cost-optimal solver. Future work: recursive multi-horizon forecasts, stochastic lead times, inventory backtesting, constrained allocation, supplier OTIF and monitoring. Dashboard code is provided but browser rendering was not verified.

## Repository layout
`src/pipeline.py` — data generation, forecasting, planning, SQLite export

`sql/analysis.sql` — operational queries

`app.py` — interactive control tower

`tests/` — invariant and lag checks

`.github/workflows/ci.yml` — automated test workflow

Generated files are excluded from version control except small sample outputs.

## Visual analytics portfolio
![Control tower preview](visualizations/overview.png)

Five interactive dashboard tabs contain 19 Plotly charts. Run `streamlit run app.py` after generating the pipeline outputs. Store filters apply across the dashboard; transfer views include routes touching selected stores.

Standalone interactive HTML charts are in `visualizations/` (download and open in a browser; Plotly loads from a CDN). Regenerate them with `python -m src.visuals`.

- Overview: investment, inventory health, risk and excess value.
- Forecasting: daily trends, store WAPE, actual/predicted scatter and residuals.
- Inventory: risk heatmap, coverage, reorder scatter and excess SKU ranking.
- Replenishment: units, supplier purchase value, assumed lead time and safety stock.
- Transfers: origin/destination heatmap and inbound/outbound quantities.
