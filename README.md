# Online store analytics: repeat purchases and returns

Sector: B2C and small wholesale, online gift store. Real transactions of a UK retailer, December 2009 to December 2011.

The project answers three questions: how many customers buy again, whom to win back, and which products are returned most. The calculations live in SQL Server, so Excel and Power BI show the same figures.

| Object | What it shows |
|---|---|
| `mart.v_orders` | orders with revenue |
| `mart.v_monthly_sales` | revenue, returns and net revenue by month |
| `mart.v_cohort_retention` | share of customers who bought again N months later |
| `mart.v_product_returns` | sold and returned quantity by product |
| `mart.customer_segments(@as_of)` | each customer's segment on a given date |

## Segments

| Segment | Rule |
|---|---|
| New | 1 order, within the last 90 days |
| Repeat | 2 orders, the latest within 90 days |
| Loyal | 3 or more orders, the latest within 90 days |
| Win back | 3 or more orders, none for over 90 days |
| Inactive | 1–2 orders, none for over 90 days |

## Design decisions

- **Formulas live in SQL.** Every report shares one definition of revenue and returns, and it can be tested.
- **Cohorts without repeat orders are shown as 0.** Dropping those rows would overstate average retention.
- **Segments are calculated as of a date.** Only orders and returns up to that date count, so a past report can be reproduced.
- **Returns count in the month they were made.** The source does not link a return to its order, so guessing the original month would be misleading.
- **Full reload in one transaction.** At this volume it is simpler and safer than an incremental load. With millions of orders, load by modification date instead.

Two limits of the data: the first cohorts include people who were customers before December 2009, and December 2011 ends on the 9th.

## Running it

Requires Python 3.9+ and SQL Server 2016 SP1 or later.

```bash
pip install -r requirements.txt
export MSSQL_PASSWORD='...'   # also MSSQL_HOST, MSSQL_PORT, MSSQL_USER, MSSQL_DB
python -m etl.run
python -m pytest
```

Use a separate database: both the load and the tests replace the order tables completely. GitHub Actions runs the tests on SQL Server 2022.

`powerbi/measures.dax` contains measures for Power BI. The repository does not include a `.pbix` file.

## Data

Chen, D. (2012). [Online Retail II](https://doi.org/10.24432/C5CG6D). UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Changes: the sample keeps every 20th customer with the full history. Rows without a customer, zero prices and service codes such as postage are left out. `python -m etl.prepare online_retail_II.xlsx` rebuilds `data/`.
