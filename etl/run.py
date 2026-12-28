"""Loads data/ and prints the main figures."""
import csv

from .db import connect, create_database, run_scripts
from .load import TABLES, replace_all
from .prepare import DATA


def read(name):
    with open(DATA / name, newline="", encoding="utf-8") as f:
        return list(csv.reader(f))[1:]


def main():
    create_database()
    with connect() as conn, conn.cursor() as cur:
        run_scripts(conn)
        replace_all(conn, {table: read(f"{table}.csv") for table in TABLES})
        for title, sql in (
            ("Retention after one month", "SELECT cohort_month, cohort_size, retention "
             "FROM mart.v_cohort_retention WHERE month_no = 1 ORDER BY cohort_month"),
            ("Segments as of 2011-12-09", "SELECT segment, COUNT(*), SUM(net_revenue) "
             "FROM mart.customer_segments('2011-12-09') GROUP BY segment ORDER BY 3 DESC"),
            ("Most returned products", "SELECT TOP 5 name, sold_qty, returned_qty, returned_value "
             "FROM mart.v_product_returns ORDER BY returned_value DESC"),
        ):
            print(title)
            cur.execute(sql)
            for row in cur.fetchall():
                print("  ", *row)


if __name__ == "__main__":
    main()
