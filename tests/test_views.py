from datetime import date

import pytest

from etl.db import connect, create_database, run_scripts
from etl.load import replace_all

# Customers 1 and 2 start in January; only customer 1 returns in February.
DATA = {
    "products": [("A", "Mug"), ("B", "Lamp")],
    "orders": [
        ("1", 1, "2011-01-05", "Spain"), ("2", 1, "2011-02-10", "Spain"), ("3", 1, "2011-02-20", "Spain"),
        ("4", 2, "2011-01-31", "France"), ("5", 3, "2011-02-01", "France"),
    ],
    "order_lines": [
        ("1", "A", "100.00", 2), ("1", "B", "500.00", 1), ("2", "A", "300.00", 1),
        ("3", "A", "200.00", 1), ("4", "B", "900.00", 1), ("5", "A", "50.00", 1),
    ],
    "returns": [("C1", 1, "2011-02-15", "A", "100.00", 1), ("C2", 2, "2011-03-01", "B", "900.00", 1)],
}


@pytest.fixture(scope="module")
def conn():
    create_database()
    with connect() as c:
        run_scripts(c)
        replace_all(c, DATA)
        yield c


def fetch(conn, sql):
    with conn.cursor() as cur:
        cur.execute(sql)
        return cur.fetchall()


def test_returns_count_in_their_own_month(conn):
    rows = fetch(conn, "SELECT sales_month, orders, revenue, returned, net_revenue "
                       "FROM mart.v_monthly_sales ORDER BY sales_month")
    assert [(r[0].month, r[1], *map(float, r[2:])) for r in rows] == [
        (1, 2, 1600, 0, 1600), (2, 3, 550, 100, 450), (3, 0, 0, 900, -900)]


def test_two_orders_in_a_month_count_one_customer(conn):
    rows = fetch(conn, "SELECT cohort_month, month_no, customers, retention "
                       "FROM mart.v_cohort_retention ORDER BY 1, 2")
    assert [(r[0], r[1], r[2], float(r[3])) for r in rows] == [
        (date(2011, 1, 1), 0, 2, 1.0), (date(2011, 1, 1), 1, 1, 0.5), (date(2011, 2, 1), 0, 1, 1.0)]


def test_cohort_without_repeat_orders_is_zero(conn):
    replace_all(conn, {**DATA, "orders": DATA["orders"] + [("6", 4, "2011-03-15", "Spain")]})
    try:
        rows = fetch(conn, "SELECT customers, cohort_size FROM mart.v_cohort_retention "
                           "WHERE cohort_month='2011-02-01' AND month_no=1")
        assert rows == [(0, 1)]
    finally:
        replace_all(conn, DATA)


def test_product_returns(conn):
    rows = fetch(conn, "SELECT name, sold_qty, returned_qty FROM mart.v_product_returns ORDER BY name")
    assert rows == [("Lamp", 2, 1), ("Mug", 5, 1)]


@pytest.mark.parametrize("as_of, expected", [
    ("2011-02-12", {1: ("Repeat", 1000), 2: ("New", 900), 3: ("New", 50)}),
    ("2011-02-28", {1: ("Loyal", 1100), 2: ("New", 900), 3: ("New", 50)}),
    ("2011-06-30", {1: ("Win back", 1100), 2: ("Inactive", 0), 3: ("Inactive", 50)}),
])
def test_segments_as_of_date(conn, as_of, expected):
    rows = fetch(conn, f"SELECT customer_id, segment, net_revenue FROM mart.customer_segments('{as_of}')")
    assert {c: (s, float(v)) for c, s, v in rows} == expected


def test_failed_reload_keeps_old_data(conn):
    with pytest.raises(Exception, match="CHECK constraint"):
        replace_all(conn, {**DATA, "order_lines": [("1", "A", "100.00", 0)]})
    assert fetch(conn, "SELECT COUNT(*) FROM shop.order_lines") == [(6,)]
