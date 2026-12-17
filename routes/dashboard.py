from flask import Blueprint, render_template
from database.database import get_db
from routes.auth import login_required

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
@login_required
def index():
    conn = get_db()
    total_clients = conn.execute("SELECT COUNT(*) FROM clients").fetchone()[0]
    active_orders = conn.execute(
        "SELECT COUNT(*) FROM orders WHERE status NOT IN ('Завершен', 'Отменен')"
    ).fetchone()[0]
    completed_orders = conn.execute(
        "SELECT COUNT(*) FROM orders WHERE status = 'Завершен'"
    ).fetchone()[0]
    revenue = conn.execute(
        "SELECT SUM(amount) FROM orders WHERE status = 'Завершен'"
    ).fetchone()[0] or 0

    recent_orders = conn.execute("""
        SELECT o.*, c.name AS client_name
        FROM orders o
        JOIN clients c ON o.client_id = c.id
        ORDER BY o.id DESC LIMIT 5
    """).fetchall()

    open_tasks = conn.execute("""
        SELECT t.*, o.title AS order_title
        FROM tasks t
        JOIN orders o ON t.order_id = o.id
        WHERE t.is_done = 0
        ORDER BY t.id DESC LIMIT 5
    """).fetchall()
    conn.close()

    return render_template(
        "index.html",
        total_clients=total_clients,
        active_orders=active_orders,
        completed_orders=completed_orders,
        revenue=revenue,
        recent_orders=recent_orders,
        open_tasks=open_tasks,
    )
