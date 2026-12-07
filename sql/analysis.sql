-- Execute against outputs/retail.db
SELECT store, SUM(risk) AS at_risk, SUM(excess_value) AS excess_value, SUM(order_qty) AS order_units FROM inventory GROUP BY store;
SELECT supplier, COUNT(*) AS store_skus, SUM(risk) AS at_risk, AVG(lead) AS assumed_lead_days FROM inventory GROUP BY supplier ORDER BY at_risk DESC;
SELECT sku, SUM(demand) AS annual_units, SUM(demand*cost) AS annual_cost FROM sales GROUP BY sku ORDER BY annual_cost DESC;
SELECT from_store,to_store,SUM(qty) AS transfer_units FROM transfers GROUP BY from_store,to_store;
