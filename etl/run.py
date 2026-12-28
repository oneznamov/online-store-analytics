"""Loads data/ and prints the main figures."""
import csv

from .db import connect, create_database, run_scripts
from .generate import DATA
from .load import replace_orders


def read(name):
    with open(DATA / name, newline="", encoding="utf-8") as f:
        return list(csv.reader(f))[1:]


def main():
    create_database()
    with connect() as conn:
        run_scripts(conn)
        replace_orders(conn, read("orders.csv"), read("order_lines.csv"))
        with conn.cursor() as cur:
            for title, sql in (
                ("Retention after one month", "SELECT cohort_month, cohort_size, retention "
                 "FROM mart.v_cohort_retention WHERE month_no = 1 ORDER BY cohort_month"),
                ("Segments as of 2026-06-30", "SELECT segment, COUNT(*), SUM(net_revenue) "
                 "FROM mart.customer_segments('2026-06-30') GROUP BY segment ORDER BY 3 DESC"),
            ):
                print(title)
                cur.execute(sql)
                for row in cur.fetchall():
                    print("  ", *row)


if __name__ == "__main__":
    main()
