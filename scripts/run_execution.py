from app.sql_executor import execute_sql

sql = """
SELECT
    p.category,
    SUM(oi.quantity * oi.unit_price * (1 - oi.discount)) AS total_revenue
FROM order_items oi
JOIN products p ON oi.product_id = p.product_id
JOIN orders o ON oi.order_id = o.order_id
WHERE o.order_status = 'Completed'
GROUP BY p.category
ORDER BY total_revenue DESC
LIMIT 5
"""

df = execute_sql(sql)

print(df.to_string(index=False))