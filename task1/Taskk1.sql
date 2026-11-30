
-- analysis.sql  


--create tables --------------------------------
--DROP TABLE IF EXISTS orders;
--DROP TABLE IF EXISTS customers;
--DROP TABLE IF EXISTS products;

CREATE TABLE customers (
    id   INT PRIMARY KEY,
    name VARCHAR(50),
    city VARCHAR(50)
);

CREATE TABLE orders (
    id          INT PRIMARY KEY,
    customer_id INT REFERENCES customers(id),
    amount      NUMERIC(10,2),
    ordered_at  DATE
);

CREATE TABLE products (
    id    INT PRIMARY KEY,
    name  VARCHAR(50),
    attrs JSONB
);

-- 0. SETUP: insert data (101-103 given, 104-109 added) -----
INSERT INTO customers VALUES
 (1,'Arun','Chennai'), (2,'Priya','Mumbai'),
 (3,'Rahul','Chennai'), (4,'Divya','Bangalore');

INSERT INTO orders VALUES
 (101,1,700,'2026-01-05'),
 (102,1,600,'2026-02-10'),
 (103,2,300,'2026-01-20'),
 (104,2,500,'2026-02-15'),  -- added
 (105,2,450,'2026-03-01'),  -- added
 (106,3,900,'2026-02-18'),  -- added
 (107,3,250,'2026-03-12'),  -- added
 (108,1,800,'2026-03-20'),  -- added
 (109,2,200,'2026-03-25');  -- added

INSERT INTO products VALUES
 (1,'Laptop A','{"brand":"Dell","ram":16}'),
 (2,'Laptop B','{"brand":"HP","ram":8}');

-- 1. Total sales per customer 
SELECT c.id, c.name, SUM(o.amount) AS total_sales
FROM customers c
JOIN orders o ON o.customer_id = c.id
GROUP BY c.id, c.name
HAVING SUM(o.amount) > 1000
ORDER BY total_sales DESC;

-- 2. Customers who have never ordered 
SELECT c.id, c.name, c.city
FROM customers c
LEFT JOIN orders o ON o.customer_id = c.id
WHERE o.id IS NULL;

-- 3. Top customer per city (CTE)
WITH customer_totals AS (
    SELECT c.id, c.name, c.city, SUM(o.amount) AS total_sales
    FROM customers c
    JOIN orders o ON o.customer_id = c.id
    GROUP BY c.id, c.name, c.city
),
ranked AS (
    SELECT *, RANK() OVER (PARTITION BY city ORDER BY total_sales DESC) AS rnk
    FROM customer_totals
)
SELECT city, name AS top_customer, total_sales
FROM ranked
WHERE rnk = 1
ORDER BY city;

-- 4. ROW_NUMBER() ranks orders 
SELECT customer_id,
       id AS order_id,
       ordered_at,
       amount,
       ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY amount DESC) AS amount_rank,
       LAG(amount) OVER (PARTITION BY customer_id ORDER BY ordered_at)   AS prev_order_amount
FROM orders
ORDER BY customer_id, ordered_at;

-- 5. JSONB: Dell products (@>) and RAM extraction (->>)
SELECT id, name, attrs ->> 'brand' AS brand, attrs ->> 'ram' AS ram
FROM products
WHERE attrs @> '{"brand": "Dell"}';