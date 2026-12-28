"""Builds data/ from the source workbook: python -m etl.prepare online_retail_II.xlsx

Source: https://doi.org/10.24432/C5CG6D (UCI Machine Learning Repository, CC BY 4.0).
Keeps every 20th customer with the full purchase history, so cohorts stay complete.
Both sheets contain 1-9 December 2010; those days are read from the second one only.
Rows without a customer, with a zero price or with a service code (postage, fees,
manual corrections) are left out.
"""
import csv
import re
import sys
from collections import defaultdict
from datetime import datetime
from decimal import Decimal
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
SECOND_SHEET_FROM = datetime(2010, 12, 1)
SAMPLE = 20


def read(source):
    from openpyxl import load_workbook  # needed only to rebuild the sample

    for n, sheet in enumerate(load_workbook(source, read_only=True).worksheets):
        for row in sheet.iter_rows(min_row=2, values_only=True):
            if (row[4] >= SECOND_SHEET_FROM) == (n == 1):
                yield row


def build(rows):
    orders, sold, returned, names = {}, defaultdict(int), defaultdict(int), {}
    for invoice, code, name, qty, moment, price, customer, country in rows:
        code, price = str(code).upper(), Decimal(str(price))
        if not customer or int(customer) % SAMPLE or price <= 0 or not re.match(r"\d{5}", code):
            continue
        names[code] = " ".join(str(name).split())
        key = (str(invoice), int(customer), moment.date().isoformat(), code, price)
        if str(invoice).startswith("C"):
            returned[key] -= qty
        else:
            orders[str(invoice)] = [invoice, int(customer), moment.date().isoformat(), country]
            sold[key] += qty
    return orders, sold, returned, names


def write(name, header, rows):
    with open(DATA / name, "w", newline="", encoding="utf-8") as f:
        csv.writer(f, lineterminator="\n").writerows([header, *rows])


def main(source):
    orders, sold, returned, names = build(read(source))
    DATA.mkdir(exist_ok=True)
    write("products.csv", ["stock_code", "name"], sorted(names.items()))
    write("orders.csv", ["order_id", "customer_id", "order_date", "country"],
          sorted(orders.values(), key=lambda o: (o[2], str(o[0]))))
    write("order_lines.csv", ["order_id", "stock_code", "price", "qty"],
          [[k[0], k[3], k[4], q] for k, q in sorted(sold.items())])
    write("returns.csv", ["return_id", "customer_id", "return_date", "stock_code", "price", "qty"],
          [[*k, q] for k, q in sorted(returned.items())])


if __name__ == "__main__":
    main(sys.argv[1])
