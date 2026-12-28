from datetime import date

import pymssql
import pytest

from etl.db import connect, create_database, run_scripts
from etl.load import replace_orders

# Customers 1 and 2 start in January; only customer 1 returns in February.
ORDERS = [
    (1, 1, "2026-01-05", "Email"), (2, 1, "2026-02-10", "Email"), (3, 1, "2026-02-20", "Email"),
    (4, 2, "2026-01-31", "Search"), (5, 3, "2026-02-01", "Search"),
]
LINES = [
    (1, 1, "Clothing", 2, 1, 100), (1, 2, "Shoes", 1, 0, 500), (2, 1, "Clothing", 1, 0, 300),
    (3, 1, "Clothing", 1, 0, 200), (4, 1, "Shoes", 1, 1, 900), (5, 1, "Clothing", 1, 0, 50),
]


@pytest.fixture(scope="module")
def conn():
    create_database()
    with connect() as c:
        run_scripts(c)
        replace_orders(c, ORDERS, LINES)
        yield c


def fetch(conn, sql):
    with conn.cursor() as cur:
        cur.execute(sql)
        return cur.fetchall()


def test_net_revenue_excludes_returns(conn):
    rows = fetch(conn, "SELECT gross_revenue, net_revenue FROM mart.v_orders "
                       "WHERE order_id IN (1, 4) ORDER BY order_id")
    assert [tuple(map(float, r)) for r in rows] == [(700, 600), (900, 0)]


def test_two_orders_in_a_month_count_one_customer(conn):
    rows = fetch(conn, "SELECT cohort_month, month_no, customers, retention "
                       "FROM mart.v_cohort_retention ORDER BY 1, 2")
    assert [(r[0], r[1], r[2], float(r[3])) for r in rows] == [
        (date(2026, 1, 1), 0, 2, 1.0), (date(2026, 1, 1), 1, 1, 0.5), (date(2026, 2, 1), 0, 1, 1.0)]


def test_cohort_without_repeat_orders_is_zero(conn):
    replace_orders(conn, ORDERS + [(6, 4, "2026-03-15", "Search")], LINES + [(6, 1, "Clothing", 1, 0, 10)])
    try:
        rows = fetch(conn, "SELECT customers, cohort_size FROM mart.v_cohort_retention "
                           "WHERE cohort_month='2026-02-01' AND month_no=1")
        assert rows == [(0, 1)]
    finally:
        replace_orders(conn, ORDERS, LINES)


def test_return_rate(conn):
    rows = fetch(conn, "SELECT return_rate FROM mart.v_category_returns "
                       "WHERE order_month='2026-01-01' ORDER BY sold_qty, category")
    assert sorted(float(r[0]) for r in rows) == [0.5, 0.5]


@pytest.mark.parametrize("as_of, expected", [
    ("2026-02-28", {1: "Loyal", 2: "New", 3: "New"}),
    ("2026-02-15", {1: "Repeat", 2: "New", 3: "New"}),
    ("2026-06-30", {1: "Win back", 2: "Inactive", 3: "Inactive"}),
])
def test_segments_as_of_date(conn, as_of, expected):
    assert dict(fetch(conn, "SELECT customer_id, segment "
                            f"FROM mart.customer_segments('{as_of}')")) == expected


def test_failed_reload_keeps_old_data(conn):
    with pytest.raises(pymssql.Error):
        replace_orders(conn, ORDERS[:1], [(1, 1, "Clothing", 1, 5, 100)])
    assert fetch(conn, "SELECT COUNT(*) FROM shop.orders") == [(5,)]
