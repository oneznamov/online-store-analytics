# Online store analytics: repeat purchases and returns

Sector: B2C, online clothing and shoes. All data is synthetic.

The project answers three questions: how many customers buy again, whom to win back, and which categories are returned most. The calculations live in SQL Server, so Excel and Power BI show the same figures.

| Object | What it shows |
|---|---|
| `mart.v_orders` | orders with gross and net revenue (net excludes returns) |
| `mart.v_cohort_retention` | share of customers who bought again N months later |
| `mart.v_category_returns` | return rate by category and month |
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
- **Segments are calculated as of a date.** Last month's report can be reproduced. One exception: later returns also reduce revenue in past reports, because the data has no return date.
- **Full reload in one transaction.** At this volume it is simpler and safer than an incremental load. With millions of orders, load by modification date instead.

The last month in the data may be incomplete, so compare its retention with care.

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
