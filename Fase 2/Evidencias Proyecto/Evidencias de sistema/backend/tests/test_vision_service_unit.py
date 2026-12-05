"""Pruebas unitarias aisladas del servicio de inferencia."""

import importlib.util
import sys
from io import BytesIO
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest
from PIL import Image
from pydantic import ValidationError


ROOT = Path(__file__).parents[1]
VISION_APP = ROOT / "vision_service" / "app"


def load_vision_module(name, relative_path, config_values=None):
    """Carga un módulo de vision_service sin confundirlo con el paquete app del backend."""
    config = ModuleType("app.config")
    config.DEVICE = "cpu"
    config.CONFIDENCE_THRESHOLD = 0.6
    config.MODEL_PATH = "weights.pt"
    if config_values:
        config.__dict__.update(config_values)
    sys.modules["app.config"] = config
    path = VISION_APP / relative_path
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def jpeg_bytes():
    """Genera una imagen pequeña válida para no depender de archivos de cámara."""
    stream = BytesIO()
    Image.new("RGB", (20, 10), color="red").save(stream, format="JPEG")
    return stream.getvalue()


def test_image_position_cubre_centro_y_extremos():
    """Parte probada: Servicio de inteligencia artificial y vision.
    Objetivo: verificar image position cubre centro y extremos.
    Happy Path: verificar image position cubre centro y extremos.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar image position cubre centro y extremos.
    """
    predictor = load_vision_module("vision_predictor_position", "predictor.py")

    # Happy Path: el centro de la imagen no tiene orientación lateral.
    assert predictor.image_position(320, 640) == "frente"
    assert predictor.image_position(10, 640) == "frente_izquierda"
    assert predictor.image_position(630, 640) == "frente_derecha"

    # Sad Path: un ancho cero no tiene una geometría válida para clasificar.
    # Se conserva el comportamiento explícito de la función en este límite.
    assert predictor.image_position(0, 0) == "frente"


def test_predict_image_procesa_detecciones_y_actualiza_frame():
    """Parte probada: Servicio de inteligencia artificial y vision.
    Objetivo: verificar predict image procesa detecciones y actualiza frame.
    Happy Path: verificar predict image procesa detecciones y actualiza frame.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar predict image procesa detecciones y actualiza frame.
    """
    predictor = load_vision_module("vision_predictor_prediction", "predictor.py")

    class Box:
        cls = [0]
        conf = [0.87654]
        xyxy = [[0, 100, 100, 200]]

    model = SimpleNamespace(
        predict=lambda **kwargs: [
            SimpleNamespace(names={0: "persona"}, boxes=[Box()])
        ]
    )

    # Happy Path: redimensiona la imagen, clasifica la posición y devuelve el contrato.
    result = predictor.predict_image(model, jpeg_bytes())
    assert (result["image_width"], result["image_height"]) == (640, 480)
    assert result["detections"] == [{
        "label": "persona",
        "confidence": 0.8765,
        "relative_position": "frente_izquierda",
    }]
    assert predictor.get_latest_frame()

    # Sad Path: un JPEG corrupto se rechaza en el punto de entrada, sin resultado falso.
    with pytest.raises(Exception):
        predictor.predict_image(model, b"not-an-image")


def test_predict_image_ignora_resultados_sin_cajas():
    """Parte probada: Servicio de inteligencia artificial y vision.
    Objetivo: verificar predict image ignora resultados sin cajas.
    Happy Path: verificar predict image ignora resultados sin cajas.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar predict image ignora resultados sin cajas.
    """
    predictor = load_vision_module("vision_predictor_empty", "predictor.py")
    model = SimpleNamespace(
        predict=lambda **kwargs: [SimpleNamespace(names={}, boxes=None)]
    )

    # Happy path vacío: una inferencia sin cajas es una respuesta válida y estable.
    result = predictor.predict_image(model, jpeg_bytes())
    assert result["detections"] == []


def test_model_loader_configura_clases_y_dispositivo(monkeypatch):
    """Parte probada: Servicio de inteligencia artificial y vision.
    Objetivo: verificar model loader configura clases y dispositivo.
    Happy Path: verificar model loader configura clases y dispositivo.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar model loader configura clases y dispositivo.
    """
    calls = {}

    class FakeModel:
        def set_classes(self, classes, embeddings):
            calls["classes"] = classes
            calls["embeddings"] = embeddings

        def get_text_pe(self, classes):
            calls["text_classes"] = classes
            return "embeddings"

        def to(self, device):
            calls["device"] = device
            return self

    class FakeYOLO:
        def __new__(cls, path):
            calls["path"] = path
            return FakeModel()

    fake_ultralytics = ModuleType("ultralytics")
    fake_ultralytics.YOLO = FakeYOLO
    monkeypatch.setitem(sys.modules, "ultralytics", fake_ultralytics)
    loader = load_vision_module(
        "vision_model_loader", "model_loader.py",
        {"MODEL_PATH": "fake.pt", "DEVICE": "cpu"},
    )

    # Happy Path: se carga el peso configurado y se prepara el modelo para CPU.
    assert loader.load_model() is not None
    assert calls["path"] == "fake.pt"
    assert calls["device"] == "cpu"
    assert len(calls["classes"]) == 15

    # Sad Path: una carga fallida no se oculta ni se transforma en un modelo inválido.
    class BrokenYOLO:
        def __new__(cls, path):
            raise RuntimeError("weights missing")

    monkeypatch.setattr(loader, "YOLO", BrokenYOLO)
    with pytest.raises(RuntimeError, match="weights missing"):
        loader.load_model()


def test_schemas_vision_rechazan_respuestas_incompletas():
    """Parte probada: Servicio de inteligencia artificial y vision.
    Objetivo: verificar schemas vision rechazan respuestas incompletas.
    Happy Path: verificar schemas vision rechazan respuestas incompletas.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar schemas vision rechazan respuestas incompletas.
    """
    schemas = load_vision_module("vision_schemas", "schemas.py")

    # Happy Path: el contrato admite detecciones con posición opcional.
    response = schemas.PredictionResponse(
        model_name="yoloe-11l-seg",
        model_version="v1",
        image_width=640,
        image_height=480,
        inference_time_ms=12,
        detections=[{"label": "persona", "confidence": 0.9}],
    )
    assert response.detections[0].relative_position is None

    # Sad Path: faltan campos requeridos, por lo que Pydantic debe fallar.
    with pytest.raises(ValidationError):
        schemas.PredictionResponse(
            model_name="modelo",
            model_version="v1",
            image_width=640,
            image_height=480,
            detections=[],
        )
