import datetime
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, send_file
import config
from database.database import get_db
from routes.auth import login_required
from services.reports import build_orders_report

orders_bp = Blueprint("orders", __name__)


@orders_bp.route("/orders", methods=["GET", "POST"])
@login_required
def orders():
    conn = get_db()
    if request.method == "POST":
        client_id = request.form.get("client_id")
        title = request.form.get("title", "").strip()
        amount = float(request.form.get("amount") or 0)
        status = request.form.get("status", "Новый")
        deadline = request.form.get("deadline", "")
        created_at = datetime.date.today().isoformat()
        if client_id and title:
            conn.execute(
                "INSERT INTO orders (client_id, title, amount, status, deadline, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (client_id, title, amount, status, deadline, created_at),
            )
            conn.commit()
            flash("Заказ создан", "success")
        conn.close()
        return redirect(url_for("orders.orders"))

    status_filter = request.args.get("status", "").strip()
    search_q = request.args.get("q", "").strip()
    date_from = request.args.get("date_from", "").strip()
    date_to = request.args.get("date_to", "").strip()

    query = """
        SELECT o.*, c.name AS client_name
        FROM orders o
        JOIN clients c ON o.client_id = c.id
        WHERE 1=1
    """
    params = []
    if status_filter:
        query += " AND o.status = ?"
        params.append(status_filter)
    if search_q:
        query += " AND (o.title LIKE ? OR c.name LIKE ?)"
        like_val = f"%{search_q}%"
        params.extend([like_val, like_val])
    if date_from:
        query += " AND o.deadline >= ?"
        params.append(date_from)
    if date_to:
        query += " AND o.deadline <= ?"
        params.append(date_to)

    all_orders = conn.execute(query + " ORDER BY o.id DESC", params).fetchall()
    all_clients = conn.execute("SELECT id, name FROM clients ORDER BY name").fetchall()
    conn.close()

    return render_template(
        "orders.html",
        orders=all_orders,
        clients=all_clients,
        statuses=config.STATUSES,
        status_filter=status_filter,
        search_q=search_q,
        date_from=date_from,
        date_to=date_to,
    )


@orders_bp.route("/orders/edit/<int:order_id>", methods=["POST"])
@login_required
def edit_order(order_id):
    client_id = request.form.get("client_id")
    title = request.form.get("title", "").strip()
    amount = float(request.form.get("amount") or 0)
    status = request.form.get("status", "Новый")
    deadline = request.form.get("deadline", "")

    if client_id and title and status in config.STATUSES:
        conn = get_db()
        conn.execute(
            "UPDATE orders SET client_id = ?, title = ?, amount = ?, status = ?, deadline = ? WHERE id = ?",
            (client_id, title, amount, status, deadline, order_id),
        )
        conn.commit()
        conn.close()
        flash("Заказ обновлен", "success")
    return redirect(url_for("orders.orders"))


@orders_bp.route("/orders/status/<int:order_id>", methods=["POST"])
@login_required
def update_order_status(order_id):
    new_status = request.form.get("status")
    if new_status in config.STATUSES:
        conn = get_db()
        conn.execute("UPDATE orders SET status = ? WHERE id = ?", (new_status, order_id))
        conn.commit()
        conn.close()
    return redirect(request.referrer or url_for("orders.orders"))


@orders_bp.route("/orders/delete/<int:order_id>", methods=["POST"])
@login_required
def delete_order(order_id):
    if session.get("role") != "admin":
        flash("Удалять заказы может только администратор", "warning")
        return redirect(url_for("orders.orders"))

    conn = get_db()
    conn.execute("DELETE FROM orders WHERE id = ?", (order_id,))
    conn.commit()
    conn.close()
    flash("Заказ удален", "info")
    return redirect(url_for("orders.orders"))


@orders_bp.route("/export")
@login_required
def export_report():
    output, filename = build_orders_report(
        status_filter=request.args.get("status", "").strip(),
        date_from=request.args.get("date_from", "").strip(),
        date_to=request.args.get("date_to", "").strip(),
    )
    return send_file(
        output,
        as_attachment=True,
        download_name=filename,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
