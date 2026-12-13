import logging

from flask import Flask
from flask_cors import CORS

from config.settings import load_settings
from database import db
from middlewares.error_handler import register_error_handlers
from routes.category_routes import category_bp
from routes.report_routes import report_bp
from routes.system_routes import system_bp
from routes.task_routes import task_bp
from routes.user_routes import user_bp

logger = logging.getLogger(__name__)


def create_app(settings=None):
    settings = settings or load_settings()

    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = settings.database_url
    app.config['SECRET_KEY'] = settings.secret_key
    app.config['ADMIN_TOKEN'] = settings.admin_token
    app.config['TOKEN_TTL'] = settings.token_ttl

    CORS(app, origins=settings.cors_origins)
    db.init_app(app)

    for blueprint in (system_bp, task_bp, user_bp, category_bp, report_bp):
        app.register_blueprint(blueprint)
    register_error_handlers(app)

    if settings.admin_token is None:
        logger.warning('ADMIN_TOKEN não definido: operações administrativas estão sem proteção')

    with app.app_context():
        db.create_all()
    return app


def main():
    settings = load_settings()
    logging.basicConfig(level=settings.log_level)
    app = create_app(settings)
    app.run(debug=settings.debug, host=settings.host, port=settings.port)


if __name__ == '__main__':
    main()
