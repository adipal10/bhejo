"""SQLite helpers. Stdlib only -- no ORM, no extra installs."""

import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "bhejo.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS sellers (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    business_name TEXT NOT NULL,
    owner_name    TEXT,
    phone         TEXT,
    city          TEXT,
    pickup_address TEXT,
    pickup_pincode TEXT
);

CREATE TABLE IF NOT EXISTS orders (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    seller_id       INTEGER NOT NULL,
    customer_name   TEXT,
    customer_phone  TEXT,
    drop_address    TEXT,
    drop_pincode    TEXT,
    item_desc       TEXT,
    distance_km     REAL DEFAULT 5,
    weight_kg       REAL DEFAULT 1,
    cod_amount      REAL DEFAULT 0,
    status          TEXT DEFAULT 'draft',
    courier         TEXT,
    delivery_fee    REAL DEFAULT 0,
    cod_fee         REAL DEFAULT 0,
    platform_fee    REAL DEFAULT 0,
    tracking_id     TEXT,
    remittance_status TEXT DEFAULT 'na',   -- na | pending | collected | remitted
    created_at      TEXT,
    FOREIGN KEY (seller_id) REFERENCES sellers(id)
);
"""

# Order lifecycle
STATUS_FLOW = ["draft", "booked", "picked_up", "in_transit", "delivered"]
TERMINAL = {"delivered", "cancelled", "rto"}


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    conn.executescript(SCHEMA)
    # seed a demo seller if none
    cur = conn.execute("SELECT COUNT(*) AS n FROM sellers")
    if cur.fetchone()["n"] == 0:
        conn.execute(
            "INSERT INTO sellers (business_name, owner_name, phone, city, pickup_address, pickup_pincode)"
            " VALUES (?,?,?,?,?,?)",
            ("Priya's Closet", "Priya", "9876500000", "Mumbai",
             "Shop 12, Linking Road, Bandra West", "400050"),
        )
    conn.commit()
    conn.close()


def now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")
