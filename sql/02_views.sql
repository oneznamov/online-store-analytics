-- One row per order. Net revenue excludes returned items.
CREATE OR ALTER VIEW mart.v_orders AS
SELECT o.order_id, o.customer_id, o.order_date, o.source,
       SUM(l.qty * l.price) AS gross_revenue,
       SUM((l.qty - l.returned_qty) * l.price) AS net_revenue
FROM shop.orders o
JOIN shop.order_lines l ON l.order_id = o.order_id
GROUP BY o.order_id, o.customer_id, o.order_date, o.source;
GO
-- Share of each first-order month that bought again N months later.
CREATE OR ALTER VIEW mart.v_cohort_retention AS
WITH firsts AS (
    SELECT customer_id,
           DATEFROMPARTS(YEAR(MIN(order_date)), MONTH(MIN(order_date)), 1) AS cohort_month
    FROM shop.orders GROUP BY customer_id
),
sizes AS (
    SELECT cohort_month, COUNT(*) AS cohort_size FROM firsts GROUP BY cohort_month
),
activity AS (
    SELECT f.cohort_month, DATEDIFF(month, f.cohort_month, o.order_date) AS month_no,
           COUNT(DISTINCT o.customer_id) AS customers
    FROM firsts f JOIN shop.orders o ON o.customer_id = f.customer_id
    GROUP BY f.cohort_month, DATEDIFF(month, f.cohort_month, o.order_date)
),
-- Months without repeat orders are kept as zero. Dropping them would overstate the average.
last_month AS (SELECT MAX(order_date) AS last_date FROM shop.orders),
numbers AS (
    SELECT TOP (120) ROW_NUMBER() OVER (ORDER BY (SELECT NULL)) - 1 AS month_no
    FROM sys.all_objects
)
SELECT s.cohort_month, n.month_no, s.cohort_size, ISNULL(a.customers, 0) AS customers,
       CAST(1.0 * ISNULL(a.customers, 0) / s.cohort_size AS decimal(6,4)) AS retention
FROM sizes s
CROSS JOIN last_month l
JOIN numbers n ON n.month_no <= DATEDIFF(month, s.cohort_month, l.last_date)
LEFT JOIN activity a ON a.cohort_month = s.cohort_month AND a.month_no = n.month_no;
GO
CREATE OR ALTER VIEW mart.v_category_returns AS
SELECT DATEFROMPARTS(YEAR(o.order_date), MONTH(o.order_date), 1) AS order_month,
       l.category,
       SUM(l.qty) AS sold_qty,
       SUM(l.returned_qty) AS returned_qty,
       CAST(1.0 * SUM(l.returned_qty) / SUM(l.qty) AS decimal(6,4)) AS return_rate
FROM shop.orders o
JOIN shop.order_lines l ON l.order_id = o.order_id
GROUP BY DATEFROMPARTS(YEAR(o.order_date), MONTH(o.order_date), 1), l.category;
GO
-- Segments as of a given date, so a past report can be reproduced.
CREATE OR ALTER FUNCTION mart.customer_segments (@as_of date)
RETURNS TABLE AS RETURN
WITH totals AS (
    SELECT customer_id,
           DATEDIFF(day, MAX(order_date), @as_of) AS days_since_order,
           COUNT(*) AS orders,
           SUM(net_revenue) AS net_revenue
    FROM mart.v_orders
    WHERE order_date <= @as_of
    GROUP BY customer_id
)
SELECT *,
       CASE
           WHEN days_since_order > 90 AND orders >= 3 THEN N'Повернути'
           WHEN days_since_order > 90 THEN N'Неактивні'
           WHEN orders >= 3 THEN N'Постійні'
           WHEN orders = 2 THEN N'Повторні'
           ELSE N'Нові'
       END AS segment
FROM totals;
GO
