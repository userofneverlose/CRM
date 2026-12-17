from flask import Flask
import config
from database.database import init_db
from routes.auth import auth_bp
from routes.dashboard import dashboard_bp
from routes.clients import clients_bp
from routes.orders import orders_bp
from routes.tasks import tasks_bp


def create_app():
    app = Flask(__name__)
    app.secret_key = config.SECRET_KEY

    # Регистрация модулей (Blueprints)
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(clients_bp)
    app.register_blueprint(orders_bp)
    app.register_blueprint(tasks_bp)

    return app


app = create_app()

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
