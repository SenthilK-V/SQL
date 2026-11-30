--Perform before and after indexing

CREATE TABLE orders (
  id serial PRIMARY KEY,
  customer_id int NOT NULL,
  amount numeric(10,2) NOT NULL,
  created_at timestamp NOT NULL DEFAULT now()
);

INSERT INTO orders (customer_id, amount, created_at)
SELECT (random()*10000)::int + 1,
       round((random()*500)::numeric, 2),
       now() - (random()*365 || ' days')::interval
FROM generate_series(1, 200000);
ANALYZE orders;

EXPLAIN ANALYZE SELECT * FROM orders WHERE customer_id = 4242;   -- before
CREATE INDEX idx_orders_customer_id ON orders(customer_id);
ANALYZE orders;
EXPLAIN ANALYZE SELECT * FROM orders WHERE customer_id = 4242;   -- after

