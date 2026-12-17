import datetime
import io
from openpyxl import Workbook
from database.database import get_db


def build_orders_report(status_filter="", date_from="", date_to=""):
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
    ws.append(["ID", "Клиент", "Проект / Заказ", "Статус", "Сумма (₽)", "Дедлайн", "Дата создания"])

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
    return output, filename
