from datetime import datetime

from etl.prepare import build

DAY = datetime(2011, 3, 1, 10, 30)


def test_sample_keeps_products_and_splits_returns():
    orders, sold, returned, names = build([
        ("500", "85123A", " WHITE  LAMP", 2, DAY, 2.55, 40, "Spain"),
        ("500", "85123a", "WHITE LAMP", 1, DAY, 2.55, 40, "Spain"),
        ("C501", "85123A", "WHITE LAMP", -1, DAY, 2.55, 40, "Spain"),
        ("502", "POST", "POSTAGE", 1, DAY, 18, 40, "Spain"),
        ("503", "85123A", "WHITE LAMP", 1, DAY, 0, 40, "Spain"),
        ("504", "85123A", "WHITE LAMP", 1, DAY, 2.55, None, "Spain"),
        ("505", "85123A", "WHITE LAMP", 1, DAY, 2.55, 41, "Spain"),
    ])
    assert list(orders) == ["500"]
    assert list(sold.values()) == [3]
    assert list(returned.values()) == [1]
    assert names == {"85123A": "WHITE LAMP"}
