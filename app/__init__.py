import logging

from flask import Flask

from .config import Config
from .errors import register_error_handlers
from .extensions import init_extensions
from .routes import main_bp


def create_app(config_object=Config):
    app = Flask(__name__)
    app.config.from_object(config_object)
    app.config.from_mapping(config_object.resolved_paths())
    config_object.ensure_directories(app.config)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    init_extensions(app)
    app.register_blueprint(main_bp)
    register_error_handlers(app)
    app.logger.info("Aplikasi deteksi kerusakan jalan dimulai")
    return app
import logging
from flask import Flask
from .config import Config
from .routes import main_bp
from .errors import register_error_handlers
from .services.model_service import ModelService
from .services.image_service import ImageService

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    config_class.init_app(app)
    logging.basicConfig(level=logging.INFO)
    app.extensions["model_service"] = ModelService(app.config)
    app.extensions["image_service"] = ImageService(app.config)
    app.register_blueprint(main_bp)
    register_error_handlers(app)
    return app
