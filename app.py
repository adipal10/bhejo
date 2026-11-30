"""
Bhejo -- courier aggregation for social-commerce sellers.

MVP: single demo seller. Paste a WhatsApp order -> compare courier rates ->
book the cheapest -> track COD cash owed back to the seller.

Run:
    pip install flask
    python app.py
    open http://127.0.0.1:5059
"""

import os
import random
import string
from flask import Flask, render_template, request, redirect, url_for, flash

import db
import couriers
import ai_extract
from parser import parse_order

app = Flask(__name__)
app.secret_key = "bhejo-dev-secret"
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024  # 8 MB cap for screenshots

SELLER_ID = 1  # single-seller MVP


@app.context_processor
def inject_ai_status():
    """Make AI availability visible to every template (badge + photo gating)."""
    return {"ai_enabled": ai_extract.ai_enabled(),
            "ai_provider": ai_extract.provider_name()}


# --- helpers ----------------------------------------------------------------
def get_seller():
    conn = db.get_conn()
    s = conn.execute("SELECT * FROM sellers WHERE id=?", (SELLER_ID,)).fetchone()
    conn.close()
    return s


def gen_tracking() -> str:
    return "BHJ" + "".join(random.choices(string.ascii_uppercase + string.digits, k=7))


def kpis(orders) -> dict:
    active = [o for o in orders if o["status"] not in db.TERMINAL]
    delivered = [o for o in orders if o["status"] == "delivered"]
    cod_pending = sum(
        o["cod_amount"] for o in orders
        if o["cod_amount"] and o["remittance_status"] in ("pending", "collected")
    )
    saved = 0  # placeholder for "you saved vs going direct" once real rates land
    return {
        "active": len(active),
        "delivered": len(delivered),
        "cod_pending": round(cod_pending),
        "total_orders": len(orders),
    }


# --- routes -----------------------------------------------------------------
@app.route("/")
def dashboard():
    conn = db.get_conn()
    orders = conn.execute(
        "SELECT * FROM orders WHERE seller_id=? ORDER BY id DESC", (SELLER_ID,)
    ).fetchall()
    conn.close()
    return render_template("dashboard.html", orders=orders, kpi=kpis(orders),
                           seller=get_seller())


@app.route("/orders/new", methods=["GET", "POST"])
def new_order():
    seller = get_seller()
    if request.method == "POST":
        f = request.form
        cod = float(f.get("cod_amount") or 0)
        conn = db.get_conn()
        cur = conn.execute(
            """INSERT INTO orders
               (seller_id, customer_name, customer_phone, drop_address, drop_pincode,
                item_desc, distance_km, weight_kg, cod_amount, status,
                remittance_status, created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (SELLER_ID, f.get("customer_name"), f.get("customer_phone"),
             f.get("drop_address"), f.get("drop_pincode"), f.get("item_desc"),
             float(f.get("distance_km") or 5), float(f.get("weight_kg") or 1),
             cod, "draft", "pending" if cod > 0 else "na", db.now()),
        )
        conn.commit()
        oid = cur.lastrowid
        conn.close()
        return redirect(url_for("order_detail", oid=oid))

    # GET: optionally pre-fill from a pasted WhatsApp message (AI if a key is set,
    # else the offline regex parser — both go through ai_extract).
    draft = None
    capture = None
    if request.args.get("paste"):
        draft = ai_extract.extract_order(request.args.get("paste"))
        capture = {"source": "text", "engine": draft.get("_engine", "rules")}
    return render_template("new_order.html", seller=seller, draft=draft, capture=capture)


@app.route("/parse", methods=["POST"])
def parse_paste():
    text = request.form.get("wa_text", "")
    return redirect(url_for("new_order", paste=text))


@app.route("/capture", methods=["POST"])
def capture():
    """Quick capture: a spoken/forwarded order (voice-transcribed text) or an
    uploaded screenshot -> structured draft. Renders the order form pre-filled."""
    seller = get_seller()
    text = (request.form.get("wa_text") or "").strip()
    img = request.files.get("order_image")
    draft, capture_info = None, None

    if img and img.filename:
        if not ai_extract.ai_enabled():
            flash("Photo capture needs an AI key. Using text/voice instead for now.")
        else:
            try:
                data = img.read()
                draft = ai_extract.extract_order_from_image(
                    data, img.mimetype or "image/png")
                capture_info = {"source": "photo", "engine": draft.get("_engine")}
            except Exception as e:
                flash(f"Could not read that image ({str(e)[:80]}). Try voice or paste.")

    if draft is None and text:
        draft = ai_extract.extract_order(text)
        capture_info = {"source": "voice/text", "engine": draft.get("_engine", "rules")}

    if draft is None:
        flash("Nothing to capture — speak, paste, or upload a screenshot.")
        return redirect(url_for("new_order"))

    return render_template("new_order.html", seller=seller, draft=draft,
                           capture=capture_info)


@app.route("/orders/<int:oid>")
def order_detail(oid):
    conn = db.get_conn()
    o = conn.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
    conn.close()
    if not o:
        flash("Order not found")
        return redirect(url_for("dashboard"))
    quotes = None
    if o["status"] == "draft":
        quotes = couriers.get_quotes(o["distance_km"], o["weight_kg"], o["cod_amount"])
    return render_template("order_detail.html", o=o, quotes=quotes,
                           flow=db.STATUS_FLOW)


@app.route("/orders/<int:oid>/book", methods=["POST"])
def book_order(oid):
    courier = request.form["courier"]
    conn = db.get_conn()
    o = conn.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
    quotes = couriers.get_quotes(o["distance_km"], o["weight_kg"], o["cod_amount"])
    chosen = next((q for q in quotes if q["courier"] == courier and q["supported"]), None)
    if not chosen:
        conn.close()
        flash("That courier can't take this order.")
        return redirect(url_for("order_detail", oid=oid))
    conn.execute(
        """UPDATE orders SET status='booked', courier=?, delivery_fee=?, cod_fee=?,
           platform_fee=?, tracking_id=? WHERE id=?""",
        (chosen["courier"], chosen["delivery_fee"], chosen["cod_fee"],
         chosen["platform_fee"], gen_tracking(), oid),
    )
    conn.commit()
    conn.close()
    flash(f"Booked with {courier}.")
    return redirect(url_for("order_detail", oid=oid))


@app.route("/orders/<int:oid>/advance", methods=["POST"])
def advance_status(oid):
    """Move the order to the next lifecycle stage (simulates courier webhooks)."""
    conn = db.get_conn()
    o = conn.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
    flow = db.STATUS_FLOW
    if o["status"] in flow and o["status"] != flow[-1]:
        nxt = flow[flow.index(o["status"]) + 1]
        remit = o["remittance_status"]
        # when delivered, a COD order's cash is now collected by the courier
        if nxt == "delivered" and o["cod_amount"] and o["cod_amount"] > 0:
            remit = "collected"
        conn.execute("UPDATE orders SET status=?, remittance_status=? WHERE id=?",
                     (nxt, remit, oid))
        conn.commit()
    conn.close()
    return redirect(url_for("order_detail", oid=oid))


@app.route("/reconciliation")
def reconciliation():
    conn = db.get_conn()
    orders = conn.execute(
        "SELECT * FROM orders WHERE seller_id=? AND cod_amount>0 ORDER BY id DESC",
        (SELLER_ID,),
    ).fetchall()
    conn.close()

    def bucket(status):
        return [o for o in orders if o["remittance_status"] == status]

    collected = bucket("collected")   # courier has the cash, owes seller
    remitted = bucket("remitted")     # settled to seller
    pending = bucket("pending")       # in transit, not yet collected

    summary = {
        "in_transit": round(sum(o["cod_amount"] for o in pending)),
        "to_remit": round(sum(o["cod_amount"] - o["cod_fee"] for o in collected)),
        "remitted": round(sum(o["cod_amount"] - o["cod_fee"] for o in remitted)),
    }
    return render_template("reconciliation.html", collected=collected,
                           remitted=remitted, pending=pending, summary=summary)


@app.route("/reconciliation/<int:oid>/settle", methods=["POST"])
def settle(oid):
    conn = db.get_conn()
    conn.execute("UPDATE orders SET remittance_status='remitted' WHERE id=?", (oid,))
    conn.commit()
    conn.close()
    flash("Marked as remitted to seller.")
    return redirect(url_for("reconciliation"))


@app.template_filter("rupee")
def rupee(v):
    if v is None:
        return "-"
    return "₹" + f"{round(v):,}"


# --- boot: init DB and seed a demo so the live/hosted app is never empty ------
# Runs on import too (e.g. under gunicorn on Render), not only via __main__.
_DEMO = [
    # name, phone, item, addr, pincode, dist, wt, cod, target_status
    ("Priya Sharma", "9876543210", "2 cotton kurtis", "Flat 3B, Sunshine Apt, Andheri West", "400058", 7, 1.0, 1400, "delivered"),
    ("Rahul Mehta", "9812345678", "1 candle hamper", "402, Green Meadows, Powai", "400076", 12, 2.0, 0, "in_transit"),
    ("Sneha Iyer", "9900112233", "3 handmade earrings", "12 Rose Villa, Bandra", "400050", 4, 0.5, 850, "delivered"),
    ("Amit Verma", "9765432109", "1 cake box 1kg", "Shop 5, Market Rd, Dadar", "400014", 9, 1.5, 1200, "booked"),
]


def seed_if_empty():
    db.init_db()
    conn = db.get_conn()
    if conn.execute("SELECT COUNT(*) AS n FROM orders").fetchone()["n"] > 0:
        conn.close()
        return
    for (name, phone, item, addr, pin, dist, wt, cod, target) in _DEMO:
        remit = "pending" if cod > 0 else "na"
        cur = conn.execute(
            """INSERT INTO orders (seller_id, customer_name, customer_phone, drop_address,
               drop_pincode, item_desc, distance_km, weight_kg, cod_amount, status,
               remittance_status, created_at) VALUES (1,?,?,?,?,?,?,?,?,'draft',?,?)""",
            (name, phone, addr, pin, item, dist, wt, cod, remit, db.now()),
        )
        oid = cur.lastrowid
        q = couriers.cheapest(dist, wt, cod)
        if q and target != "draft":
            conn.execute(
                """UPDATE orders SET status='booked', courier=?, delivery_fee=?, cod_fee=?,
                   platform_fee=?, tracking_id=? WHERE id=?""",
                (q["courier"], q["delivery_fee"], q["cod_fee"], q["platform_fee"],
                 gen_tracking(), oid),
            )
            final_remit = "collected" if (target == "delivered" and cod > 0) else remit
            conn.execute("UPDATE orders SET status=?, remittance_status=? WHERE id=?",
                         (target, final_remit, oid))
    conn.commit()
    conn.close()


seed_if_empty()  # runs on import (gunicorn/Render) and when run locally


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5059)), debug=False)
