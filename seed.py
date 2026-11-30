"""Seed demo orders so the dashboard and COD ledger have something to show.

    python seed.py
"""
import db
import couriers
from app import gen_tracking

DEMO = [
    # name, phone, item, addr, pincode, dist, wt, cod, target_status
    ("Priya Sharma", "9876543210", "2 cotton kurtis", "Flat 3B, Sunshine Apt, Andheri West", "400058", 7, 1.0, 1400, "delivered"),
    ("Rahul Mehta", "9812345678", "1 candle hamper", "402, Green Meadows, Powai", "400076", 12, 2.0, 0, "in_transit"),
    ("Sneha Iyer", "9900112233", "3 handmade earrings", "12 Rose Villa, Bandra", "400050", 4, 0.5, 850, "delivered"),
    ("Amit Verma", "9765432109", "1 cake box 1kg", "Shop 5, Market Rd, Dadar", "400014", 9, 1.5, 1200, "booked"),
]


def run():
    db.init_db()
    conn = db.get_conn()
    conn.execute("DELETE FROM orders")
    for (name, phone, item, addr, pin, dist, wt, cod, target) in DEMO:
        remit = "pending" if cod > 0 else "na"
        cur = conn.execute(
            """INSERT INTO orders (seller_id, customer_name, customer_phone, drop_address,
               drop_pincode, item_desc, distance_km, weight_kg, cod_amount, status,
               remittance_status, created_at) VALUES (1,?,?,?,?,?,?,?,?,'draft',?,?)""",
            (name, phone, addr, pin, item, dist, wt, cod, remit, db.now()),
        )
        oid = cur.lastrowid
        # book cheapest + walk status forward to the target
        q = couriers.cheapest(dist, wt, cod)
        if q and target != "draft":
            conn.execute(
                """UPDATE orders SET status='booked', courier=?, delivery_fee=?, cod_fee=?,
                   platform_fee=?, tracking_id=? WHERE id=?""",
                (q["courier"], q["delivery_fee"], q["cod_fee"], q["platform_fee"],
                 gen_tracking(), oid),
            )
            flow = db.STATUS_FLOW
            if target in flow:
                # advance to target; collect COD on delivery
                idx = flow.index(target)
                final_remit = remit
                if target == "delivered" and cod > 0:
                    final_remit = "collected"
                conn.execute("UPDATE orders SET status=?, remittance_status=? WHERE id=?",
                             (flow[idx], final_remit, oid))
    conn.commit()
    conn.close()
    print("Seeded", len(DEMO), "orders.")


if __name__ == "__main__":
    run()
