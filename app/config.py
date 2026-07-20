import os
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def _confidence(value):
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return 0.25
    return parsed if 0.10 <= parsed <= 0.90 else 0.25


def _positive_float(value, default):
    try:
        parsed = float(value)
        return parsed if parsed > 0 else default
    except (TypeError, ValueError):
        return default


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "development-only-change-me")
    MODEL_PATH = os.getenv("MODEL_PATH", "models/best.pt")
    CONFIDENCE_THRESHOLD = _confidence(os.getenv("CONFIDENCE_THRESHOLD", "0.25"))
    MAX_UPLOAD_MB = _positive_float(os.getenv("MAX_UPLOAD_MB", "10"), 10)
    MAX_CONTENT_LENGTH = int(MAX_UPLOAD_MB * 1024 * 1024)
    UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", "app/static/uploads")
    RESULT_FOLDER = os.getenv("RESULT_FOLDER", "app/static/results")
    ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}
    MAX_IMAGE_PIXELS = 50_000_000

    @classmethod
    def _resolve(cls, value):
        path = Path(value)
        return path.resolve() if path.is_absolute() else (PROJECT_ROOT / path).resolve()

    @classmethod
    def resolved_paths(cls):
        return {
            "PROJECT_ROOT": PROJECT_ROOT,
            "MODEL_PATH": cls._resolve(cls.MODEL_PATH),
            "UPLOAD_FOLDER": cls._resolve(cls.UPLOAD_FOLDER),
            "RESULT_FOLDER": cls._resolve(cls.RESULT_FOLDER),
        }

    @classmethod
    def ensure_directories(cls, config):
        for key in ("UPLOAD_FOLDER", "RESULT_FOLDER"):
            config[key].mkdir(parents=True, exist_ok=True)
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
ROOT_DIR = Path(__file__).resolve().parent.parent

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me")
    MODEL_PATH = os.getenv("MODEL_PATH", "models/best.pt")
    CONFIDENCE_THRESHOLD = 0.30
    MAX_UPLOAD_MB = float(os.getenv("MAX_UPLOAD_MB", "10"))
    MAX_CONTENT_LENGTH = int(MAX_UPLOAD_MB * 1024 * 1024)
    UPLOAD_FOLDER = str(ROOT_DIR / os.getenv("UPLOAD_FOLDER", "app/static/uploads"))
    RESULT_FOLDER = str(ROOT_DIR / os.getenv("RESULT_FOLDER", "app/static/results"))
    ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}
    @classmethod
    def init_app(cls, app):
        Path(cls.UPLOAD_FOLDER).mkdir(parents=True, exist_ok=True)
        Path(cls.RESULT_FOLDER).mkdir(parents=True, exist_ok=True)
