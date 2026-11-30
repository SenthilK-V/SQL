import psycopg2
conn = psycopg2.connect(host="localhost", dbname="task2", user="dev", password="dev")

def get_orders(customer_id):
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, customer_id, amount FROM orders WHERE customer_id = %s",
                (customer_id,),          # value sent separately from the SQL text
            )
            return cur.fetchall()
    except psycopg2.errors.InvalidTextRepresentation:
        conn.rollback()                  # "1 OR 1=1" is not an integer -> no match
        return []