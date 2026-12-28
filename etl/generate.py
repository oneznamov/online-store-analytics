"""Creates synthetic orders in data/. The seed is fixed, so output is stable."""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
# category: (price from, price to, chance that a line is returned)
CATEGORIES = {"Shoes": (1400, 4200, 0.18), "Clothing": (500, 2600, 0.12), "Accessories": (150, 900, 0.03)}
END = date(2026, 6, 30)


def main():
    rnd = random.Random(11)
    orders, lines = [], []
    for customer in range(1, 401):
        day = date(2026, 1, 1) + timedelta(days=rnd.randrange(180))
        while day <= END:
            orders.append([len(orders) + 1, customer, day.isoformat(),
                           rnd.choice(["Search", "Social", "Email", "Direct"])])
            for n in range(1, rnd.randint(1, 3) + 1):
                category = rnd.choice(list(CATEGORIES))
                low, high, returns = CATEGORIES[category]
                qty = rnd.choice([1, 1, 1, 2])
                lines.append([len(orders), n, category, qty,
                              int(rnd.random() < returns), f"{rnd.randrange(low, high, 50)}.00"])
            if rnd.random() > 0.45:
                break
            day += timedelta(days=rnd.randint(10, 70))
    DATA.mkdir(exist_ok=True)
    for name, header, rows in (
        ("orders.csv", ["order_id", "customer_id", "order_date", "source"], orders),
        ("order_lines.csv", ["order_id", "line_no", "category", "qty", "returned_qty", "price"], lines),
    ):
        with open(DATA / name, "w", newline="", encoding="utf-8") as f:
            csv.writer(f, lineterminator="\n").writerows([header, *rows])


if __name__ == "__main__":
    main()
