from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from database.database import get_db
from routes.auth import login_required

clients_bp = Blueprint("clients", __name__)


@clients_bp.route("/clients", methods=["GET", "POST"])
@login_required
def clients():
    conn = get_db()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip()
        notes = request.form.get("notes", "").strip()
        if name:
            conn.execute(
                "INSERT INTO clients (name, phone, email, notes) VALUES (?, ?, ?, ?)",
                (name, phone, email, notes),
            )
            conn.commit()
            flash("Клиент добавлен", "success")
        conn.close()
        return redirect(url_for("clients.clients"))

    search_q = request.args.get("q", "").strip()
    query = """
        SELECT c.*, COUNT(o.id) AS orders_count
        FROM clients c
        LEFT JOIN orders o ON c.id = o.client_id
    """
    params = []
    if search_q:
        query += " WHERE c.name LIKE ? OR c.phone LIKE ? OR c.email LIKE ? OR c.notes LIKE ?"
        like_val = f"%{search_q}%"
        params.extend([like_val, like_val, like_val, like_val])

    query += " GROUP BY c.id ORDER BY c.id DESC"
    all_clients = conn.execute(query, params).fetchall()
    conn.close()
    return render_template("clients.html", clients=all_clients, search_q=search_q)


@clients_bp.route("/clients/edit/<int:client_id>", methods=["POST"])
@login_required
def edit_client(client_id):
    name = request.form.get("name", "").strip()
    phone = request.form.get("phone", "").strip()
    email = request.form.get("email", "").strip()
    notes = request.form.get("notes", "").strip()
    if name:
        conn = get_db()
        conn.execute(
            "UPDATE clients SET name = ?, phone = ?, email = ?, notes = ? WHERE id = ?",
            (name, phone, email, notes, client_id),
        )
        conn.commit()
        conn.close()
        flash("Данные клиента обновлены", "success")
    return redirect(url_for("clients.clients"))


@clients_bp.route("/clients/delete/<int:client_id>", methods=["POST"])
@login_required
def delete_client(client_id):
    if session.get("role") != "admin":
        flash("Удалять клиентов может только администратор", "warning")
        return redirect(url_for("clients.clients"))

    conn = get_db()
    conn.execute("DELETE FROM clients WHERE id = ?", (client_id,))
    conn.commit()
    conn.close()
    flash("Клиент удален", "info")
    return redirect(url_for("clients.clients"))
