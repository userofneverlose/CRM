import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SECRET_KEY = "studio_crm_secret_key_change_me"
DB_NAME = os.path.join(BASE_DIR, "crm.db")

STATUSES = ["Новый", "В работе", "На проверке", "Завершен", "Отменен"]
