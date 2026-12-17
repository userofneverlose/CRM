import datetime
import io
import sqlite3
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, send_file, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from openpyxl import Workbook

app = Flask(__name__)
app.secret_key = "studio_crm_secret_key_change_me"
DB_NAME = "crm.db"

STATUSES = ["Новый", "В работе", "На проверке", "Завершен", "Отменен"]


def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS clients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT,
            email TEXT,
            notes TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            amount REAL DEFAULT 0,
            status TEXT DEFAULT 'Новый',
            deadline TEXT,
            created_at TEXT,
            FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE CASCADE
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            assignee TEXT,
            is_done INTEGER DEFAULT 0,
            FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE
        )
    """)

    # Создаем тестовых пользователей, если таблица пустая
    cur.execute("SELECT COUNT(*) FROM users")
    if cur.fetchone()[0] == 0:
        users_data = [
            ("admin", generate_password_hash("admin123"), "Руководитель студии", "admin"),
            ("manager", generate_password_hash("manager123"), "Менеджер проектов", "manager"),
        ]
        cur.executemany(
            "INSERT INTO users (username, password_hash, full_name, role) VALUES (?, ?, ?, ?)",
            users_data,
        )

    # Наполняем тестовыми данными при первом запуске
    cur.execute("SELECT COUNT(*) FROM clients")
    if cur.fetchone()[0] == 0:
        clients_data = [
            ("Кофейня «Бодрый день»", "+7 (900) 111-22-33", "coffee@example.ru", "Постоянный клиент, скидка 10%"),
            ("Барбершоп «Бритва»", "+7 (900) 444-55-66", "britva@example.ru", "Нужен упор на соцсети"),
            ("Автосервис «Мотор»", "+7 (900) 777-88-99", "motor@example.ru", "Оплата по безналу"),
            ("Фитнес-клуб «Импульс»", "+7 (900) 222-33-44", "impulse@example.ru", "Запуск нового зала в следующем месяце"),
        ]
        cur.executemany(
            "INSERT INTO clients (name, phone, email, notes) VALUES (?, ?, ?, ?)",
            clients_data,
        )

        today = datetime.date.today().isoformat()
        orders_data = [
            (1, "Редизайн меню и тейбл-тентов", 25000, "Завершен", "2026-12-10", today),
            (2, "Лендинг для записи онлайн", 65000, "В работе", "2026-12-25", today),
            (3, "Настройка рекламы и логотип", 40000, "На проверке", "2026-12-20", today),
            (4, "Брендбук и оформление ВК", 55000, "Новый", "2026-12-30", today),
            (1, "Упаковка для стаканчиков", 18000, "Завершен", "2026-12-05", today),
        ]
        cur.executemany(
            "INSERT INTO orders (client_id, title, amount, status, deadline, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            orders_data,
        )

        tasks_data = [
            (2, "Собрать прототип в Figma", "Алексей", 1),
            (2, "Сверстать адаптив и подключить форму", "Мария", 0),
            (3, "Подготовить 3 варианта логотипа", "Алексей", 1),
            (3, "Отправить финальные исходники клиенту", "Дмитрий", 0),
            (4, "Составить мудборд и палитру", "Мария", 0),
        ]
        cur.executemany(
            "INSERT INTO tasks (order_id, title, assignee, is_done) VALUES (?, ?, ?, ?)",
            tasks_data,
        )

    conn.commit()
    conn.close()


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        conn.close()

        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["full_name"] = user["full_name"]
            session["role"] = user["role"]
            return redirect(url_for("index"))
        else:
            flash("Неверный логин или пароль", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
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
    revenue = (
        conn.execute(
            "SELECT SUM(amount) FROM orders WHERE status = 'Завершен'"
        ).fetchone()[0]
        or 0
    )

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


@app.route("/clients", methods=["GET", "POST"])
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
        return redirect(url_for("clients"))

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


@app.route("/clients/edit/<int:client_id>", methods=["POST"])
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
    return redirect(url_for("clients"))


@app.route("/clients/delete/<int:client_id>", methods=["POST"])
@login_required
def delete_client(client_id):
    if session.get("role") != "admin":
        flash("Удалять клиентов может только администратор", "warning")
        return redirect(url_for("clients"))

    conn = get_db()
    conn.execute("DELETE FROM clients WHERE id = ?", (client_id,))
    conn.commit()
    conn.close()
    flash("Клиент удален", "info")
    return redirect(url_for("clients"))


@app.route("/orders", methods=["GET", "POST"])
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
        return redirect(url_for("orders"))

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

    query += " ORDER BY o.id DESC"

    all_orders = conn.execute(query, params).fetchall()
    all_clients = conn.execute("SELECT id, name FROM clients ORDER BY name").fetchall()
    conn.close()
    return render_template(
        "orders.html",
        orders=all_orders,
        clients=all_clients,
        statuses=STATUSES,
        status_filter=status_filter,
        search_q=search_q,
        date_from=date_from,
        date_to=date_to,
    )


@app.route("/orders/edit/<int:order_id>", methods=["POST"])
@login_required
def edit_order(order_id):
    client_id = request.form.get("client_id")
    title = request.form.get("title", "").strip()
    amount = float(request.form.get("amount") or 0)
    status = request.form.get("status", "Новый")
    deadline = request.form.get("deadline", "")

    if client_id and title and status in STATUSES:
        conn = get_db()
        conn.execute(
            "UPDATE orders SET client_id = ?, title = ?, amount = ?, status = ?, deadline = ? WHERE id = ?",
            (client_id, title, amount, status, deadline, order_id),
        )
        conn.commit()
        conn.close()
        flash("Заказ обновлен", "success")
    return redirect(url_for("orders"))


@app.route("/orders/status/<int:order_id>", methods=["POST"])
@login_required
def update_order_status(order_id):
    new_status = request.form.get("status")
    if new_status in STATUSES:
        conn = get_db()
        conn.execute("UPDATE orders SET status = ? WHERE id = ?", (new_status, order_id))
        conn.commit()
        conn.close()
    return redirect(request.referrer or url_for("orders"))


@app.route("/orders/delete/<int:order_id>", methods=["POST"])
@login_required
def delete_order(order_id):
    if session.get("role") != "admin":
        flash("Удалять заказы может только администратор", "warning")
        return redirect(url_for("orders"))

    conn = get_db()
    conn.execute("DELETE FROM orders WHERE id = ?", (order_id,))
    conn.commit()
    conn.close()
    flash("Заказ удален", "info")
    return redirect(url_for("orders"))


@app.route("/tasks", methods=["GET", "POST"])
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
        return redirect(url_for("tasks"))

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

    query += " ORDER BY t.is_done ASC, t.id DESC"

    all_tasks = conn.execute(query, params).fetchall()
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


@app.route("/tasks/toggle/<int:task_id>", methods=["POST"])
@login_required
def toggle_task(task_id):
    conn = get_db()
    conn.execute("UPDATE tasks SET is_done = 1 - is_done WHERE id = ?", (task_id,))
    conn.commit()
    conn.close()
    return redirect(request.referrer or url_for("tasks"))


@app.route("/tasks/delete/<int:task_id>", methods=["POST"])
@login_required
def delete_task(task_id):
    conn = get_db()
    conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("tasks"))


@app.route("/export")
@login_required
def export_report():
    status_filter = request.args.get("status", "").strip()
    date_from = request.args.get("date_from", "").strip()
    date_to = request.args.get("date_to", "").strip()

    query = """
        SELECT o.id, c.name, o.title, o.status, o.amount, o.deadline, o.created_at
        FROM orders o
        JOIN clients c ON o.client_id = c.id
        WHERE 1=1
    """
    params = []

    if status_filter:
        query += " AND o.status = ?"
        params.append(status_filter)
    if date_from:
        query += " AND o.deadline >= ?"
        params.append(date_from)
    if date_to:
        query += " AND o.deadline <= ?"
        params.append(date_to)

    query += " ORDER BY o.id ASC"

    conn = get_db()
    rows = conn.execute(query, params).fetchall()
    conn.close()

    wb = Workbook()
    ws = wb.active
    ws.title = "Отчет по заказам"

    headers = ["ID", "Клиент", "Проект / Заказ", "Статус", "Сумма (₽)", "Дедлайн", "Дата создания"]
    ws.append(headers)

    total_sum = 0
    total_completed = 0
    for r in rows:
        ws.append([r["id"], r["name"], r["title"], r["status"], r["amount"], r["deadline"], r["created_at"]])
        total_sum += r["amount"]
        if r["status"] == "Завершен":
            total_completed += r["amount"]

    ws.append([])
    ws.append(["", "", "", "Общая сумма по выборке:", total_sum])
    ws.append(["", "", "", "Итого по завершенным:", total_completed])

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    filename = f"studio_crm_report_{datetime.date.today().isoformat()}.xlsx"
    return send_file(
        output,
        as_attachment=True,
        download_name=filename,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
