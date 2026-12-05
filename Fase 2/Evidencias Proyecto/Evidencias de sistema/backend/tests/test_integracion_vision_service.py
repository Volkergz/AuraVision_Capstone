"""Pruebas de integración de la API HTTP del servicio de inteligencia artificial."""

import importlib.util
import sys
from io import BytesIO
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import Image


ROOT = Path(__file__).parents[1]
VISION_APP = ROOT / "vision_service" / "app"


def load_vision_route_module(name):
    """Carga las rutas del servicio evitando colisiones con el paquete app backend."""
    config = ModuleType("app.config")
    config.DEVICE = "cpu"
    config.CONFIDENCE_THRESHOLD = 0.6
    config.MODEL_PATH = "fake.pt"
    sys.modules["app.config"] = config
    predictor_path = VISION_APP / "predictor.py"
    predictor_spec = importlib.util.spec_from_file_location("vision_predictor_api", predictor_path)
    predictor = importlib.util.module_from_spec(predictor_spec)
    sys.modules["app.predictor"] = predictor
    predictor_spec.loader.exec_module(predictor)
    schema_path = VISION_APP / "schemas.py"
    schema_spec = importlib.util.spec_from_file_location("app.schemas", schema_path)
    schemas = importlib.util.module_from_spec(schema_spec)
    sys.modules["app.schemas"] = schemas
    schema_spec.loader.exec_module(schemas)
    route_path = VISION_APP / "routes" / "predict.py"
    route_spec = importlib.util.spec_from_file_location(name, route_path)
    routes = importlib.util.module_from_spec(route_spec)
    sys.modules[name] = routes
    route_spec.loader.exec_module(routes)
    return routes, predictor


def image_bytes(format_name="JPEG", size=(20, 10)):
    stream = BytesIO()
    Image.new("RGB", size, color="red").save(stream, format=format_name)
    return stream.getvalue()


def vision_client(monkeypatch):
    routes, predictor = load_vision_route_module("vision_predict_routes")
    app = FastAPI()
    app.state.model = SimpleNamespace(predict=lambda **kwargs: [])
    app.include_router(routes.router, prefix="/api")
    monkeypatch.setattr(routes, "predict_image", lambda model, image_bytes: {
        "model_name": "fake",
        "model_version": "v1",
        "image_width": 640,
        "image_height": 480,
        "inference_time_ms": 1,
        "detections": [],
    })
    return TestClient(app), routes, predictor


def test_ai009_api_predict_acepta_jpeg_y_png(monkeypatch):
    """Parte probada: API de prediccion.
    Objetivo: aceptar imagenes JPEG y PNG validas.
    Happy Path: ambos formatos admitidos.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con aceptar imagenes JPEG y PNG validas.
    """
    client, _, _ = vision_client(monkeypatch)

    jpeg = client.post("/api/predict", files={"file": ("image.jpg", image_bytes(), "image/jpeg")})
    png = client.post("/api/predict", files={"file": ("image.png", image_bytes("PNG"), "image/png")})

    assert jpeg.status_code == 200
    assert png.status_code == 200


def test_ai010_api_predict_rechaza_formato_invalido(monkeypatch):
    """Parte probada: Validacion de archivos de prediccion.
    Objetivo: rechazar formatos no soportados.
    Happy Path: verificar el comportamiento valido relacionado con rechazar formatos no soportados.
    Sad Path: archivo de texto.
    """
    client, _, _ = vision_client(monkeypatch)

    response = client.post(
        "/api/predict",
        files={"file": ("datos.txt", b"texto", "text/plain")},
    )

    assert response.status_code == 415


def test_ai011_api_predict_rechaza_mas_de_8_mb(monkeypatch):
    """Parte probada: Limite de carga de imagen.
    Objetivo: impedir archivos que superen 8 MB.
    Happy Path: verificar el comportamiento valido relacionado con impedir archivos que superen 8 MB.
    Sad Path: payload mayor al maximo.
    """
    client, routes, _ = vision_client(monkeypatch)
    oversized = b"x" * (routes.MAX_IMAGE_SIZE + 1)

    response = client.post(
        "/api/predict",
        files={"file": ("large.jpg", oversized, "image/jpeg")},
    )

    assert response.status_code == 413


def test_ai012_preprocesamiento_gira_la_imagen(monkeypatch):
    """Parte probada: Preprocesamiento de imagen.
    Objetivo: verificar que la imagen se transforma antes de inferir.
    Happy Path: modelo espia de la imagen recibida.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar que la imagen se transforma antes de inferir.
    """
    _, predictor = load_vision_route_module("vision_predict_rotation")
    received = {}

    class Model:
        def predict(self, **kwargs):
            received["size"] = kwargs["source"].size
            return []

    predictor.predict_image(Model(), image_bytes(size=(10, 20)))

    assert received["size"] == (640, 480)


def test_ai013_posicionamiento_respeta_tolerancia_del_10_por_ciento():
    """Parte probada: Posicionamiento relativo.
    Objetivo: verificar limites exactos de izquierda, frente y derecha.
    Happy Path: los bordes de la tolerancia.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar limites exactos de izquierda, frente y derecha.
    """
    _, predictor = load_vision_route_module("vision_predict_position")

    assert predictor.image_position(255, 640) == "frente_izquierda"
    assert predictor.image_position(385, 640) == "frente_derecha"
    assert predictor.image_position(320, 640) == "frente"


def test_ai014_inferencia_entrega_confianza_al_modelo(monkeypatch):
    """Parte probada: Inferencia y umbral de confianza.
    Objetivo: aplicar CONFIDENCE_THRESHOLD en la llamada al modelo.
    Happy Path: el valor enviado al predictor.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con aplicar CONFIDENCE_THRESHOLD en la llamada al modelo.
    """
    _, predictor = load_vision_route_module("vision_predict_threshold")
    received = {}

    class Model:
        def predict(self, **kwargs):
            received["conf"] = kwargs["conf"]
            return []

    predictor.predict_image(Model(), image_bytes())

    assert received["conf"] == 0.6


def test_ai015_inferencia_procesa_multiples_objetos():
    """Parte probada: Inferencia multiple.
    Objetivo: devolver todos los objetos detectados en una imagen.
    Happy Path: dos cajas del modelo simulado.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con devolver todos los objetos detectados en una imagen.
    """
    _, predictor = load_vision_route_module("vision_predict_multiple")

    class Box:
        def __init__(self, class_id, confidence, coords):
            self.cls = [class_id]
            self.conf = [confidence]
            self.xyxy = [coords]

    model = SimpleNamespace(predict=lambda **kwargs: [
        SimpleNamespace(
            names={0: "chair", 1: "person"},
            boxes=[Box(0, 0.9, [0, 100, 100, 200]), Box(1, 0.8, [300, 100, 400, 200])],
        )
    ])

    result = predictor.predict_image(model, image_bytes())

    assert len(result["detections"]) == 2


def test_ai016_debug_camera_devuelve_ultimo_frame(monkeypatch):
    """Parte probada: Endpoint de camara.
    Objetivo: devolver el ultimo frame disponible como JPEG.
    Happy Path: frame capturado.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con devolver el ultimo frame disponible como JPEG.
    """
    client, routes, _ = vision_client(monkeypatch)
    monkeypatch.setattr(routes, "get_latest_frame", lambda: b"frame")

    response = client.get("/api/debug/camera")

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/jpeg"
    assert response.content == b"frame"


def test_ai017_debug_camera_responde_404_sin_frame(monkeypatch):
    """Parte probada: Endpoint de camara.
    Objetivo: manejar la ausencia de imagen capturada.
    Happy Path: verificar el comportamiento valido relacionado con manejar la ausencia de imagen capturada.
    Sad Path: sin frame disponible.
    """
    client, routes, _ = vision_client(monkeypatch)
    monkeypatch.setattr(routes, "get_latest_frame", lambda: None)

    response = client.get("/api/debug/camera")

    assert response.status_code == 404


def test_ai018_model_loader_falla_si_no_hay_pesos(monkeypatch):
    """Parte probada: Inicializacion del modelo YOLO.
    Objetivo: propagar el error de pesos no disponibles.
    Happy Path: verificar el comportamiento valido relacionado con propagar el error de pesos no disponibles.
    Sad Path: durante el arranque.
    """
    fake = ModuleType("ultralytics")
    fake.YOLO = lambda path: (_ for _ in ()).throw(RuntimeError("weights missing"))
    monkeypatch.setitem(sys.modules, "ultralytics", fake)
    path = VISION_APP / "model_loader.py"
    spec = importlib.util.spec_from_file_location("vision_loader_startup", path)
    loader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loader)

    with pytest.raises(RuntimeError, match="weights missing"):
        loader.load_model()


def test_ai019_dispositivo_no_disponible_se_reporta(monkeypatch):
    """Parte probada: Disponibilidad del dispositivo de inferencia.
    Objetivo: no ocultar fallos del dispositivo configurado.
    Happy Path: verificar el comportamiento valido relacionado con no ocultar fallos del dispositivo configurado.
    Sad Path: error de ejecucion del modelo.
    """
    _, predictor = load_vision_route_module("vision_predict_gpu")
    model = SimpleNamespace(predict=MagicMock(side_effect=RuntimeError("cuda unavailable")))

    with pytest.raises(RuntimeError, match="cuda unavailable"):
        predictor.predict_image(model, image_bytes())


def test_ai020_respuesta_contiene_estructura_completa(monkeypatch):
    """Parte probada: Contrato de respuestas.
    Objetivo: verificar clase, confianza y posicion de cada deteccion.
    Happy Path: deteccion valida.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar clase, confianza y posicion de cada deteccion.
    """
    _, predictor = load_vision_route_module("vision_predict_response")

    class Box:
        cls = [0]
        conf = [0.95]
        xyxy = [[300, 100, 400, 200]]

    result = predictor.predict_image(
        SimpleNamespace(
            predict=lambda **kwargs: [
                SimpleNamespace(names={0: "chair"}, boxes=[Box()])
            ]
        ),
        image_bytes(),
    )

    detection = result["detections"][0]
    assert set(detection) == {"label", "confidence", "relative_position"}
    assert detection["label"] == "chair"
    assert detection["confidence"] == 0.95
    assert detection["relative_position"] in {
        "frente_izquierda", "frente", "frente_derecha"
    }
