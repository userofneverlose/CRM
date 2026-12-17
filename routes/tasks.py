from flask import Blueprint, render_template, request, redirect, url_for, flash
from database.database import get_db
from routes.auth import login_required

tasks_bp = Blueprint("tasks", __name__)


@tasks_bp.route("/tasks", methods=["GET", "POST"])
@login_required
def tasks():
    conn = get_db()
    if request.method == "POST":
        order_id = request.form.get("order_id")
        title = request.form.get("title", "").strip()
        assignee = request.form.get("assignee", "").strip()
        if order_id and title:
            conn.execute(
                "INSERT INTO tasks (order_id, title, assignee) VALUES (?, ?, ?)",
                (order_id, title, assignee),
            )
            conn.commit()
            flash("Задача добавлена", "success")
        conn.close()
        return redirect(url_for("tasks.tasks"))

    state_filter = request.args.get("state", "all")
    search_q = request.args.get("q", "").strip()

    query = """
        SELECT t.*, o.title AS order_title, c.name AS client_name
        FROM tasks t
        JOIN orders o ON t.order_id = o.id
        JOIN clients c ON o.client_id = c.id
        WHERE 1=1
    """
    params = []
    if state_filter == "open":
        query += " AND t.is_done = 0"
    elif state_filter == "done":
        query += " AND t.is_done = 1"
    if search_q:
        query += " AND (t.title LIKE ? OR t.assignee LIKE ? OR o.title LIKE ?)"
        like_val = f"%{search_q}%"
        params.extend([like_val, like_val, like_val])

    all_tasks = conn.execute(query + " ORDER BY t.is_done ASC, t.id DESC", params).fetchall()
    all_orders = conn.execute("""
        SELECT o.id, o.title, c.name AS client_name
        FROM orders o
        JOIN clients c ON o.client_id = c.id
        ORDER BY o.id DESC
    """).fetchall()
    conn.close()

    return render_template(
        "tasks.html",
        tasks=all_tasks,
        orders=all_orders,
        state_filter=state_filter,
        search_q=search_q,
    )


@tasks_bp.route("/tasks/toggle/<int:task_id>", methods=["POST"])
@login_required
def toggle_task(task_id):
    conn = get_db()
    conn.execute("UPDATE tasks SET is_done = 1 - is_done WHERE id = ?", (task_id,))
    conn.commit()
    conn.close()
    return redirect(request.referrer or url_for("tasks.tasks"))


@tasks_bp.route("/tasks/delete/<int:task_id>", methods=["POST"])
@login_required
def delete_task(task_id):
    conn = get_db()
    conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("tasks.tasks"))
