CREATE OR ALTER VIEW mart.v_orders AS
SELECT o.order_id, o.customer_id, o.order_date, o.country, SUM(l.qty * l.price) AS revenue
FROM shop.orders o
JOIN shop.order_lines l ON l.order_id = o.order_id
GROUP BY o.order_id, o.customer_id, o.order_date, o.country;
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
-- Returns count in the month they were made, not in the month of the purchase.
CREATE OR ALTER VIEW mart.v_monthly_sales AS
WITH sold AS (
    SELECT DATEFROMPARTS(YEAR(order_date), MONTH(order_date), 1) AS sales_month,
           COUNT(*) AS orders, SUM(revenue) AS revenue
    FROM mart.v_orders
    GROUP BY DATEFROMPARTS(YEAR(order_date), MONTH(order_date), 1)
),
returned AS (
    SELECT DATEFROMPARTS(YEAR(return_date), MONTH(return_date), 1) AS sales_month,
           SUM(qty * price) AS returned
    FROM shop.returns
    GROUP BY DATEFROMPARTS(YEAR(return_date), MONTH(return_date), 1)
)
SELECT COALESCE(s.sales_month, r.sales_month) AS sales_month,
       ISNULL(s.orders, 0) AS orders,
       ISNULL(s.revenue, 0) AS revenue,
       ISNULL(r.returned, 0) AS returned,
       ISNULL(s.revenue, 0) - ISNULL(r.returned, 0) AS net_revenue
FROM sold s FULL JOIN returned r ON r.sales_month = s.sales_month;
GO
CREATE OR ALTER VIEW mart.v_product_returns AS
WITH sold AS (
    SELECT stock_code, SUM(qty) AS sold_qty FROM shop.order_lines GROUP BY stock_code
),
returned AS (
    SELECT stock_code, SUM(qty) AS returned_qty, SUM(qty * price) AS returned_value
    FROM shop.returns GROUP BY stock_code
)
SELECT p.stock_code, p.name, ISNULL(s.sold_qty, 0) AS sold_qty,
       r.returned_qty, r.returned_value
FROM returned r
JOIN shop.products p ON p.stock_code = r.stock_code
LEFT JOIN sold s ON s.stock_code = r.stock_code;
GO
-- Segments as of a given date, so a past report can be reproduced.
CREATE OR ALTER FUNCTION mart.customer_segments (@as_of date)
RETURNS TABLE AS RETURN
WITH bought AS (
    SELECT customer_id,
           DATEDIFF(day, MAX(order_date), @as_of) AS days_since_order,
           COUNT(*) AS orders,
           SUM(revenue) AS revenue
    FROM mart.v_orders
    WHERE order_date <= @as_of
    GROUP BY customer_id
),
returned AS (
    SELECT customer_id, SUM(qty * price) AS returned
    FROM shop.returns
    WHERE return_date <= @as_of
    GROUP BY customer_id
)
SELECT b.customer_id, b.days_since_order, b.orders,
       b.revenue - ISNULL(r.returned, 0) AS net_revenue,
       CASE
           WHEN b.days_since_order > 90 AND b.orders >= 3 THEN N'Win back'
           WHEN b.days_since_order > 90 THEN N'Inactive'
           WHEN b.orders >= 3 THEN N'Loyal'
           WHEN b.orders = 2 THEN N'Repeat'
           ELSE N'New'
       END AS segment
FROM bought b LEFT JOIN returned r ON r.customer_id = b.customer_id;
GO
