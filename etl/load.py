def replace_orders(conn, orders, lines):
    """Full reload in one transaction: readers never see half of the data."""
    with conn.cursor() as cur:
        cur.execute("SET XACT_ABORT ON; BEGIN TRANSACTION")
        try:
            cur.execute("DELETE shop.order_lines; DELETE shop.orders")
            cur.executemany("INSERT shop.orders (order_id, customer_id, order_date, source) "
                            "VALUES (%s,%s,%s,%s)", [tuple(r) for r in orders])
            cur.executemany("INSERT shop.order_lines "
                            "(order_id, line_no, category, qty, returned_qty, price) "
                            "VALUES (%s,%s,%s,%s,%s,%s)", [tuple(r) for r in lines])
            cur.execute("COMMIT")
        except Exception:
            cur.execute("IF @@TRANCOUNT > 0 ROLLBACK")
            raise
