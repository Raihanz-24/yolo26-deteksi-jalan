from flask import jsonify, render_template, request


MESSAGES = {
    400: "Permintaan tidak valid.", 404: "Halaman tidak ditemukan.",
    405: "Metode tidak diizinkan.", 413: "Ukuran file melebihi batas yang diizinkan.",
    422: "Gambar tidak dapat diproses.", 500: "Terjadi kesalahan internal.",
    503: "Layanan model belum tersedia.",
}


def register_error_handlers(app):
    for status_code in MESSAGES:
        app.register_error_handler(status_code, _handler)


def _handler(error):
    code = getattr(error, "code", 500)
    message = MESSAGES.get(code, MESSAGES[500])
    if request.path == "/detect" or request.path.startswith("/api/"):
        return jsonify(success=False, message=message), code
    if code == 404:
        return render_template("base.html", standalone_message=message), code
    return jsonify(success=False, message=message), code
from flask import jsonify, request, render_template
def register_error_handlers(app):
    for code, msg in {400:"Request tidak valid.",404:"Halaman tidak ditemukan.",405:"Metode tidak diizinkan.",413:"File terlalu besar.",422:"Gambar tidak dapat diproses.",500:"Terjadi kesalahan internal.",503:"Model belum tersedia."}.items():
        def handler(error, code=code, msg=msg):
            if request.path == "/detect" or request.accept_mimetypes.best == "application/json": return jsonify(success=False,message=msg), code
            return render_template("index.html", model_status=app.extensions["model_service"].status(), confidence_default=app.config["CONFIDENCE_THRESHOLD"], max_upload_mb=app.config["MAX_UPLOAD_MB"], allowed_extensions=sorted(app.config["ALLOWED_EXTENSIONS"])), code
        app.register_error_handler(code, handler)
