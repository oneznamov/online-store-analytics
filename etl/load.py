TABLES = {
    "products": ("stock_code", "name"),
    "orders": ("order_id", "customer_id", "order_date", "country"),
    "order_lines": ("order_id", "stock_code", "price", "qty"),
    "returns": ("return_id", "customer_id", "return_date", "stock_code", "price", "qty"),
}


def replace_all(conn, data):
    """Full reload in one transaction: readers never see half of the data."""
    with conn.cursor() as cur:
        cur.execute("SET XACT_ABORT ON; BEGIN TRANSACTION")
        try:
            for table in reversed(TABLES):
                cur.execute(f"DELETE shop.{table}")
            for table, columns in TABLES.items():
                cur.executemany(
                    f"INSERT shop.{table} ({', '.join(columns)}) VALUES ({', '.join(['%s'] * len(columns))})",
                    [tuple(r) for r in data[table]], batch_size=500)
            cur.execute("COMMIT")
        except Exception:
            cur.execute("IF @@TRANCOUNT > 0 ROLLBACK")
            raise
