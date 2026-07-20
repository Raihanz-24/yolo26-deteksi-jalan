import logging

from flask import Blueprint, current_app, jsonify, render_template, request, url_for

from .services.image_service import ImageValidationError


main_bp = Blueprint("main", __name__)
logger = logging.getLogger(__name__)


def _model():
    return current_app.extensions["model_service"]


@main_bp.get("/")
def index():
    return render_template(
        "index.html",
        model_status=_model().status(),
        model_error=_model().error_message,
        confidence_default=current_app.config["CONFIDENCE_THRESHOLD"],
        max_upload_mb=current_app.config["MAX_UPLOAD_MB"],
        allowed_extensions=sorted(current_app.config["ALLOWED_EXTENSIONS"]),
    )


@main_bp.get("/api/model-status")
def model_status():
    return jsonify(_model().status())


@main_bp.get("/health")
def health():
    return jsonify(status="ok", model_available=_model().available)


@main_bp.post("/detect")
def detect():
    model_service = _model()
    if not model_service.available:
        return jsonify(success=False, message="Model deteksi belum tersedia. Letakkan file best.pt pada folder models."), 503
    if not model_service.loaded:
        return jsonify(success=False, message=model_service.error_message or "Model tidak dapat digunakan."), 503

    image_file = request.files.get("image")
    if image_file is None or not image_file.filename:
        return jsonify(success=False, message="Pilih atau ambil gambar terlebih dahulu."), 400
    source_type = request.form.get("source_type", "")
    if source_type not in {"upload", "camera"}:
        return jsonify(success=False, message="Sumber gambar tidak valid."), 400
    confidence = 0.30
    latitude = request.form.get("latitude", "").strip()
    longitude = request.form.get("longitude", "").strip()
    location = None
    try:
        if latitude and longitude:
            lat, lon = float(latitude), float(longitude)
            if -90 <= lat <= 90 and -180 <= lon <= 180: location = {"latitude": round(lat, 6), "longitude": round(lon, 6)}
    except ValueError:
        location = None

    image_service = current_app.extensions["image_service"]
    original_path = result_path = None
    try:
        original_path, original_filename = image_service.save_validated(image_file)
        prediction = model_service.predict_image(original_path, confidence)
        result_path, result_filename = image_service.draw_detections(original_path, prediction["detections"], location)
        return jsonify(
            success=True,
            message="Gambar berhasil diupload.",
            original_image_url=url_for("static", filename=f"uploads/{original_filename}"),
            result_image_url=url_for("static", filename=f"results/{result_filename}"),
            source_type=source_type,
            location=location,
            confidence_threshold=confidence,
            **prediction,
        )
    except ImageValidationError as exc:
        image_service.cleanup(original_path, result_path)
        logger.warning("File ditolak: %s", exc)
        return jsonify(success=False, message=str(exc)), 422
    except Exception:
        image_service.cleanup(original_path, result_path)
        logger.exception("Proses deteksi gagal")
        return jsonify(success=False, message="Terjadi kesalahan saat memproses gambar."), 500
