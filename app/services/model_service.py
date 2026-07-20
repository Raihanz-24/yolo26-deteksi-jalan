import logging
import threading
import time
from collections import Counter
from pathlib import Path


logger = logging.getLogger(__name__)


class ModelService:
    def __init__(self, model_path):
        self.model_path = Path(model_path)
        self.model_name = self.model_path.name
        self.available = self.model_path.is_file()
        self.loaded = False
        self.device = "cuda:0" if self._cuda_available() else "cpu"
        self.classes = {}
        self.error_message = None
        self._model = None
        self._lock = threading.RLock()
        if self.available:
            self._load_model()
        else:
            self.error_message = "Model belum tersedia."
            logger.warning("Model belum tersedia: %s", self.model_name)

    @staticmethod
    def _cuda_available():
        try:
            import torch
            return bool(torch.cuda.is_available())
        except ImportError:
            return False

    def _load_model(self):
        with self._lock:
            if self.loaded:
                return
            try:
                from ultralytics import YOLO
                self._model = YOLO(str(self.model_path))
                names = self._model.names or {}
                if isinstance(names, list):
                    names = dict(enumerate(names))
                self.classes = {str(key): str(value) for key, value in names.items()}
                self.loaded = True
                self.error_message = None
                logger.info("Model %s berhasil dimuat pada device %s", self.model_name, self.device)
            except Exception:
                self._model = None
                self.loaded = False
                self.error_message = "Model tidak dapat dimuat. Periksa file model dan dependensi."
                logger.exception("Model %s gagal dimuat", self.model_name)

    def status(self):
        return {
            "model_available": self.available,
            "model_loaded": self.loaded,
            "model_name": self.model_name,
            "device": self.device,
            "classes": self.classes,
        }

    def predict_image(self, image_path, confidence_threshold):
        if not self.available:
            raise RuntimeError("Model belum tersedia.")
        if not self.loaded or self._model is None:
            raise RuntimeError(self.error_message or "Model tidak dapat digunakan.")

        with self._lock:
            started = time.perf_counter()
            try:
                results = self._model.predict(
                    source=str(image_path), conf=confidence_threshold,
                    device=self.device, verbose=False,
                )
                detections = []
                for result in results:
                    boxes = getattr(result, "boxes", None)
                    if boxes is None:
                        continue
                    xyxy = boxes.xyxy.detach().cpu().tolist()
                    confidences = boxes.conf.detach().cpu().tolist()
                    class_ids = boxes.cls.detach().cpu().tolist()
                    for coordinates, confidence, class_id_value in zip(xyxy, confidences, class_ids):
                        class_id = int(class_id_value)
                        class_name = self.classes.get(str(class_id), f"Kelas {class_id}")
                        detections.append({
                            "class_id": class_id,
                            "class_name": class_name,
                            "confidence": round(float(confidence), 6),
                            "box": {
                                "x1": round(float(coordinates[0]), 2),
                                "y1": round(float(coordinates[1]), 2),
                                "x2": round(float(coordinates[2]), 2),
                                "y2": round(float(coordinates[3]), 2),
                            },
                        })
                elapsed = round((time.perf_counter() - started) * 1000, 2)
                summary = dict(Counter(item["class_name"] for item in detections))
                logger.info("Inferensi berhasil: %d objek dalam %.2f ms", len(detections), elapsed)
                return {"detections": detections, "class_summary": summary,
                        "total_detections": len(detections), "processing_time_ms": elapsed}
            except Exception:
                logger.exception("Inferensi gagal")
                raise
import logging, threading, time
from pathlib import Path
import torch
from ultralytics import YOLO

logger = logging.getLogger(__name__)
class ModelService:
    def __init__(self, config):
        self.path = Path(config["MODEL_PATH"])
        if not self.path.is_absolute(): self.path = Path(__file__).resolve().parents[2] / self.path
        self.model = None; self.error_message = None; self.loaded = False; self.available = self.path.is_file()
        self.device = "cuda:0" if torch.cuda.is_available() else "cpu"; self.classes = {}; self.lock = threading.RLock()
        self.model_name = self.path.name
        if self.available:
            try:
                self.model = YOLO(str(self.path)); self.model.to(self.device); self.loaded = True
                names = self.model.names
                self.classes = {str(k): str(v) for k, v in (names.items() if isinstance(names, dict) else enumerate(names))}
                logger.info("Model loaded on %s", self.device)
            except Exception as exc: self.error_message = "Model gagal dimuat."; logger.exception("Model loading failed")
        else: logger.warning("Model belum tersedia")
    def status(self):
        return {"model_available": self.available, "model_loaded": self.loaded, "model_name": self.model_name, "device": self.device, "classes": self.classes}
    def predict_image(self, image_path, confidence_threshold):
        with self.lock:
            start = time.perf_counter(); results = self.model.predict(source=str(image_path), conf=confidence_threshold, device=self.device, verbose=False)
            detections=[]; summary={}
            if results:
                boxes=results[0].boxes
                if boxes is not None:
                    xyxy=boxes.xyxy.detach().cpu().numpy(); confs=boxes.conf.detach().cpu().numpy(); ids=boxes.cls.detach().cpu().numpy().astype(int)
                    for box, conf, cid in zip(xyxy, confs, ids):
                        name=self.classes.get(str(cid), str(cid)); detections.append({"class_id":int(cid),"class_name":name,"confidence":float(conf),"box":dict(zip(("x1","y1","x2","y2"), [int(round(x)) for x in box]))}); summary[name]=summary.get(name,0)+1
            return {"detections":detections,"class_summary":summary,"total_detections":len(detections),"processing_time_ms":round((time.perf_counter()-start)*1000,2)}
