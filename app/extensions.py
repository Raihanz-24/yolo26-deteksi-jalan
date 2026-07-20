from .services.image_service import ImageService
from .services.model_service import ModelService


def init_extensions(app):
    app.extensions["model_service"] = ModelService(app.config["MODEL_PATH"])
    app.extensions["image_service"] = ImageService(
        app.config["UPLOAD_FOLDER"],
        app.config["RESULT_FOLDER"],
        app.config["ALLOWED_EXTENSIONS"],
        app.config["MAX_IMAGE_PIXELS"],
    )
