IF SCHEMA_ID('shop') IS NULL EXEC('CREATE SCHEMA shop');
IF SCHEMA_ID('mart') IS NULL EXEC('CREATE SCHEMA mart');
GO
IF OBJECT_ID('shop.orders') IS NULL
CREATE TABLE shop.orders (
    order_id    int PRIMARY KEY,
    customer_id int NOT NULL,
    order_date  date NOT NULL,
    source      nvarchar(30) NOT NULL,
    INDEX ix_customer (customer_id, order_date),
    INDEX ix_date (order_date)
);
IF OBJECT_ID('shop.order_lines') IS NULL
CREATE TABLE shop.order_lines (
    order_id     int NOT NULL REFERENCES shop.orders(order_id),
    line_no      int NOT NULL,
    category     nvarchar(50) NOT NULL,
    qty          int NOT NULL CHECK (qty > 0),
    returned_qty int NOT NULL DEFAULT 0,
    price        decimal(10,2) NOT NULL,
    PRIMARY KEY (order_id, line_no),
    CHECK (returned_qty BETWEEN 0 AND qty)
);
GO
