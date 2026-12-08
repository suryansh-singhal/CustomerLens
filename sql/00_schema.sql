-- CustomerLens schema (PostgreSQL). Re-runnable: drops and recreates all tables.
DROP TABLE IF EXISTS rfm_scores  CASCADE;
DROP TABLE IF EXISTS order_items CASCADE;
DROP TABLE IF EXISTS orders      CASCADE;
DROP TABLE IF EXISTS products    CASCADE;
DROP TABLE IF EXISTS customers   CASCADE;

CREATE TABLE customers (
    customer_id   INTEGER PRIMARY KEY,
    country       VARCHAR(60) NOT NULL,
    first_order_date TIMESTAMP NOT NULL
);

CREATE TABLE products (
    product_id    VARCHAR(20) PRIMARY KEY,
    description   VARCHAR(200) NOT NULL,
    category      VARCHAR(60)  NOT NULL
);

CREATE TABLE orders (
    order_id      VARCHAR(20) PRIMARY KEY,
    customer_id   INTEGER   NOT NULL REFERENCES customers(customer_id),
    order_date    TIMESTAMP NOT NULL,
    country       VARCHAR(60) NOT NULL
);

CREATE TABLE order_items (
    item_id       SERIAL PRIMARY KEY,
    order_id      VARCHAR(20) NOT NULL REFERENCES orders(order_id),
    product_id    VARCHAR(20) NOT NULL REFERENCES products(product_id),
    quantity      INTEGER        NOT NULL CHECK (quantity > 0),
    unit_price    NUMERIC(10, 2) NOT NULL CHECK (unit_price > 0),
    revenue       NUMERIC(12, 2) NOT NULL
);

CREATE TABLE rfm_scores (
    customer_id   INTEGER PRIMARY KEY REFERENCES customers(customer_id),
    recency_days  INTEGER        NOT NULL,
    frequency     INTEGER        NOT NULL,
    monetary      NUMERIC(14, 2) NOT NULL,
    r_score       SMALLINT NOT NULL CHECK (r_score BETWEEN 1 AND 5),
    f_score       SMALLINT NOT NULL CHECK (f_score BETWEEN 1 AND 5),
    m_score       SMALLINT NOT NULL CHECK (m_score BETWEEN 1 AND 5),
    rfm_score     VARCHAR(3)  NOT NULL,
    segment       VARCHAR(40) NOT NULL,
    kmeans_cluster SMALLINT
);

CREATE INDEX idx_orders_customer   ON orders(customer_id);
CREATE INDEX idx_orders_date       ON orders(order_date);
CREATE INDEX idx_orders_country    ON orders(country);
CREATE INDEX idx_items_order       ON order_items(order_id);
CREATE INDEX idx_items_product     ON order_items(product_id);
CREATE INDEX idx_products_category ON products(category);
CREATE INDEX idx_rfm_segment       ON rfm_scores(segment);
