import logging
import warnings
from pathlib import Path
from uuid import uuid4

from PIL import Image, ImageDraw, ImageFont, ImageOps, UnidentifiedImageError
from werkzeug.utils import secure_filename


logger = logging.getLogger(__name__)


class ImageValidationError(ValueError):
    pass


class ImageService:
    FORMAT_EXTENSIONS = {"JPEG": {"jpg", "jpeg"}, "PNG": {"png"}, "WEBP": {"webp"}}

    def __init__(self, upload_folder, result_folder, allowed_extensions, max_image_pixels):
        self.upload_folder = Path(upload_folder)
        self.result_folder = Path(result_folder)
        self.allowed_extensions = set(allowed_extensions)
        self.max_image_pixels = max_image_pixels

    def save_validated(self, file_storage):
        original_name = secure_filename(file_storage.filename or "")
        if not original_name or "." not in original_name:
            raise ImageValidationError("Nama atau ekstensi file tidak valid.")
        extension = original_name.rsplit(".", 1)[1].lower()
        if extension not in self.allowed_extensions:
            raise ImageValidationError("Format file harus JPG, JPEG, PNG, atau WEBP.")
        stream = file_storage.stream
        stream.seek(0, 2)
        if stream.tell() == 0:
            raise ImageValidationError("File gambar kosong.")
        stream.seek(0)
        previous_limit = Image.MAX_IMAGE_PIXELS
        Image.MAX_IMAGE_PIXELS = self.max_image_pixels
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(stream) as probe:
                    probe.verify()
                stream.seek(0)
                with Image.open(stream) as opened:
                    if getattr(opened, "is_animated", False):
                        raise ImageValidationError("Gambar animasi tidak didukung.")
                    if opened.format not in self.FORMAT_EXTENSIONS or extension not in self.FORMAT_EXTENSIONS[opened.format]:
                        raise ImageValidationError("Ekstensi file tidak sesuai dengan isi gambar.")
                    if opened.width <= 0 or opened.height <= 0:
                        raise ImageValidationError("Dimensi gambar tidak valid.")
                    image = ImageOps.exif_transpose(opened).copy()
        except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError,
                Image.DecompressionBombWarning) as exc:
            logger.warning("File gambar ditolak: %s", type(exc).__name__)
            raise ImageValidationError("File bukan gambar valid atau dimensinya terlalu besar.") from exc
        finally:
            Image.MAX_IMAGE_PIXELS = previous_limit

        has_transparency = image.mode in {"RGBA", "LA"} or (image.mode == "P" and "transparency" in image.info)
        output_extension = "png" if has_transparency else "jpg"
        filename = f"{uuid4().hex}.{output_extension}"
        destination = self.upload_folder / filename
        try:
            if has_transparency:
                image.convert("RGBA").save(destination, "PNG", optimize=True)
            else:
                image.convert("RGB").save(destination, "JPEG", quality=92, optimize=True)
        except Exception:
            destination.unlink(missing_ok=True)
            raise
        return destination, filename

    def draw_detections(self, image_path, detections):
        result_filename = f"{uuid4().hex}.jpg"
        result_path = self.result_folder / result_filename
        try:
            with Image.open(image_path) as source:
                image = source.convert("RGB")
            draw = ImageDraw.Draw(image)
            font = ImageFont.load_default()
            width, height = image.size
            line_width = max(2, min(width, height) // 300)
            for item in detections:
                box = item["box"]
                x1 = max(0, min(width - 1, int(round(box["x1"]))))
                y1 = max(0, min(height - 1, int(round(box["y1"]))))
                x2 = max(x1, min(width - 1, int(round(box["x2"]))))
                y2 = max(y1, min(height - 1, int(round(box["y2"]))))
                draw.rectangle((x1, y1, x2, y2), outline=(239, 68, 68), width=line_width)
                label = f'{item["class_name"]} {item["confidence"] * 100:.1f}%'
                bounds = draw.textbbox((0, 0), label, font=font)
                label_width, label_height = bounds[2] - bounds[0] + 8, bounds[3] - bounds[1] + 6
                label_y = max(0, y1 - label_height)
                draw.rectangle((x1, label_y, min(width, x1 + label_width), label_y + label_height), fill=(239, 68, 68))
                draw.text((x1 + 4, label_y + 3), label, fill="white", font=font)
            image.save(result_path, "JPEG", quality=92, optimize=True)
            return result_path, result_filename
        except Exception:
            result_path.unlink(missing_ok=True)
            raise

    @staticmethod
    def cleanup(*paths):
        for path in paths:
            if path:
                Path(path).unlink(missing_ok=True)
from pathlib import Path
from uuid import uuid4
from PIL import Image, ImageOps, ImageDraw, ImageFont, UnidentifiedImageError
from werkzeug.utils import secure_filename
import cv2
import numpy as np

class ImageValidationError(Exception): pass
class ImageService:
    def __init__(self, config): self.upload_dir=Path(config["UPLOAD_FOLDER"]); self.result_dir=Path(config["RESULT_FOLDER"]); self.allowed=config["ALLOWED_EXTENSIONS"]
    def save_validated(self, file):
        if not file or not file.filename: raise ImageValidationError("File gambar kosong.")
        ext=Path(secure_filename(file.filename)).suffix.lower().lstrip('.')
        if ext not in self.allowed: raise ImageValidationError("Format file tidak didukung.")
        try: img=Image.open(file.stream); img=ImageOps.exif_transpose(img); img.load()
        except (UnidentifiedImageError, OSError): raise ImageValidationError("File bukan gambar yang valid.")
        if img.width<1 or img.height<1: raise ImageValidationError("Dimensi gambar tidak valid.")
        has_alpha=img.mode in ("RGBA","LA") or (img.mode=="P" and "transparency" in img.info)
        out_ext="png" if has_alpha else "jpg"; name=f"{uuid4().hex}.{out_ext}"; path=self.upload_dir/name
        prepared = img.convert("RGBA" if has_alpha else "RGB")
        if not has_alpha:
            # Adaptive enhancement: only low-contrast/dark photos are adjusted.
            # Normal photos remain unchanged to preserve the model's training distribution.
            rgb = np.asarray(prepared)
            lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)
            luminance = lab[:, :, 0]
            mean_luma, contrast = float(luminance.mean()), float(luminance.std())
            if mean_luma < 75 or contrast < 28:
                clahe = cv2.createCLAHE(clipLimit=1.5, tileGridSize=(8, 8))
                lab[:, :, 0] = clahe.apply(luminance)
                enhanced = cv2.cvtColor(lab, cv2.COLOR_LAB2RGB)
                # Very mild unsharp mask improves worn/cracked edges without halos.
                blur = cv2.GaussianBlur(enhanced, (0, 0), 1.0)
                enhanced = cv2.addWeighted(enhanced, 1.12, blur, -0.12, 0)
                prepared = Image.fromarray(np.clip(enhanced, 0, 255).astype(np.uint8), "RGB")
        prepared.save(path, format="PNG" if has_alpha else "JPEG", quality=95)
        return path, name
    def draw_detections(self, original_path, detections, location=None):
        img=Image.open(original_path).convert("RGB"); draw=ImageDraw.Draw(img)
        try: label_font = ImageFont.truetype("arial.ttf", 18); location_font = ImageFont.truetype("arial.ttf", 24)
        except OSError: label_font = ImageFont.load_default(); location_font = label_font
        occupied = []
        for d in detections:
            b=d["box"]
            x1=max(0,min(img.width-1,b["x1"])); y1=max(0,min(img.height-1,b["y1"]))
            x2=max(x1,min(img.width-1,b["x2"])); y2=max(y1,min(img.height-1,b["y2"]))
            draw.rectangle((x1,y1,x2,y2), outline=(255,193,7), width=3)
            label=f'{d["class_name"]} {d["confidence"]*100:.1f}%'
            # Put plain outlined text above the box; stagger labels that share a location.
            tx, ty = x1 + 3, max(2, y1 - 19)
            while any(abs(tx-ox) < 110 and abs(ty-oy) < 18 for ox, oy in occupied):
                ty += 19
                if ty + 18 >= img.height: ty = max(2, y1 + 3); break
            occupied.append((tx, ty))
            draw.text((tx, ty), label, font=label_font, fill="white", stroke_width=1, stroke_fill=(15,23,42))
        if location:
            loc_text = f'Lokasi: {location["latitude"]:.6f}, {location["longitude"]:.6f}'
            draw.text((10, max(8, img.height - 34)), loc_text, font=location_font, fill=(255,230,80), stroke_width=1, stroke_fill=(20,25,35))
        name=f"{uuid4().hex}.jpg"; img.save(self.result_dir/name, "JPEG", quality=92); return self.result_dir/name, name
    def cleanup(self,*paths):
        for p in paths:
            if p:
                try: Path(p).unlink(missing_ok=True)
                except OSError: pass
