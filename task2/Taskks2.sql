--Create table with constraints
CREATE TABLE customers (
  id    serial PRIMARY KEY,
  name  text NOT NULL,
  email text NOT NULL UNIQUE
);
CREATE TABLE products (
  id          serial PRIMARY KEY,
  customer_id int NOT NULL REFERENCES customers(id),
  price       numeric(10,2) NOT NULL CHECK (price > 0)
);