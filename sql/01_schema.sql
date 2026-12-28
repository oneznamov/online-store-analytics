IF SCHEMA_ID('shop') IS NULL EXEC('CREATE SCHEMA shop');
IF SCHEMA_ID('mart') IS NULL EXEC('CREATE SCHEMA mart');
GO
IF OBJECT_ID('shop.products') IS NULL
CREATE TABLE shop.products (
    stock_code varchar(20) PRIMARY KEY,
    name       nvarchar(100) NOT NULL
);
IF OBJECT_ID('shop.orders') IS NULL
CREATE TABLE shop.orders (
    order_id    varchar(10) PRIMARY KEY,
    customer_id int NOT NULL,
    order_date  date NOT NULL,
    country     nvarchar(50) NOT NULL,
    INDEX ix_customer (customer_id, order_date),
    INDEX ix_date (order_date)
);
-- An order can hold the same product at two prices, so price is part of the key.
IF OBJECT_ID('shop.order_lines') IS NULL
CREATE TABLE shop.order_lines (
    order_id   varchar(10) NOT NULL REFERENCES shop.orders(order_id),
    stock_code varchar(20) NOT NULL REFERENCES shop.products(stock_code),
    price      decimal(10,2) NOT NULL CHECK (price > 0),
    qty        int NOT NULL CHECK (qty > 0),
    PRIMARY KEY (order_id, stock_code, price)
);
-- The source does not say which order a return belongs to.
IF OBJECT_ID('shop.returns') IS NULL
CREATE TABLE shop.returns (
    return_id   varchar(10) NOT NULL,
    customer_id int NOT NULL,
    return_date date NOT NULL,
    stock_code  varchar(20) NOT NULL REFERENCES shop.products(stock_code),
    price       decimal(10,2) NOT NULL CHECK (price > 0),
    qty         int NOT NULL CHECK (qty > 0),
    PRIMARY KEY (return_id, stock_code, price),
    INDEX ix_customer (customer_id, return_date)
);
GO
