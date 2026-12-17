import datetime
import sqlite3
from werkzeug.security import generate_password_hash
import config


def get_db():
    conn = sqlite3.connect(config.DB_NAME)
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

    # Тестовые пользователи
    if cur.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO users (username, password_hash, full_name, role) VALUES (?, ?, ?, ?)",
            [
                ("admin", generate_password_hash("admin123"), "Руководитель студии", "admin"),
                ("manager", generate_password_hash("manager123"), "Менеджер проектов", "manager"),
            ],
        )

    # Тестовые клиенты, заказы и задачи
    if cur.execute("SELECT COUNT(*) FROM clients").fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO clients (name, phone, email, notes) VALUES (?, ?, ?, ?)",
            [
                ("Кофейня «Бодрый день»", "+7 (900) 111-22-33", "coffee@example.ru", "Постоянный клиент, скидка 10%"),
                ("Барбершоп «Бритва»", "+7 (900) 444-55-66", "britva@example.ru", "Нужен упор на соцсети"),
                ("Автосервис «Мотор»", "+7 (900) 777-88-99", "motor@example.ru", "Оплата по безналу"),
                ("Фитнес-клуб «Импульс»", "+7 (900) 222-33-44", "impulse@example.ru", "Запуск нового зала"),
            ],
        )

        today = datetime.date.today().isoformat()
        cur.executemany(
            "INSERT INTO orders (client_id, title, amount, status, deadline, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            [
                (1, "Редизайн меню и тейбл-тентов", 25000, "Завершен", "2026-12-10", today),
                (2, "Лендинг для записи онлайн", 65000, "В работе", "2026-12-25", today),
                (3, "Настройка рекламы и логотип", 40000, "На проверке", "2026-12-20", today),
                (4, "Брендбук и оформление ВК", 55000, "Новый", "2026-12-30", today),
                (1, "Упаковка для стаканчиков", 18000, "Завершен", "2026-12-05", today),
            ],
        )

        cur.executemany(
            "INSERT INTO tasks (order_id, title, assignee, is_done) VALUES (?, ?, ?, ?)",
            [
                (2, "Собрать прототип в Figma", "Алексей", 1),
                (2, "Сверстать адаптив и подключить форму", "Мария", 0),
                (3, "Подготовить 3 варианта логотипа", "Алексей", 1),
                (3, "Отправить финальные исходники клиенту", "Дмитрий", 0),
                (4, "Составить мудборд и палитру", "Мария", 0),
            ],
        )

    conn.commit()
    conn.close()
