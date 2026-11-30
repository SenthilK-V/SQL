# Task 3 – ORM, Migrations, Transactions
    pip install -r requirements.txt
    alembic upgrade head      # creates schema (migration 1) + phone column (migration 2)
    python demo_sql.py        # place_order + atomicity proof
    python demo_mongo.py      # MongoDB events + $group  (set MONGO_URI for a real server)
Set DATABASE_URL (e.g. postgresql+psycopg2://...) to run against PostgreSQL instead of SQLite.
