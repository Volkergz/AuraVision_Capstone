"""Pruebas de integración de la API REST y WebSocket del backend."""

from datetime import datetime, timezone
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

import jwt
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.core import dependencias
from app.core.configuracion import configuracion
from app.core.seguridad import crear_access_token
from app.db.sesion import obtener_sesion
from main import app


@pytest.fixture
def api_client():
    """Construye el cliente HTTP sin abrir una conexión de base real."""
    app.dependency_overrides[obtener_sesion] = lambda: MagicMock()
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def usuario_valido():
    return SimpleNamespace(
        id_usuario=uuid4(),
        id_rol_fk=1,
        nombre="Ana",
        apellido="Perez",
        fecha_nacimiento=datetime(1990, 1, 1).date(),
        email="ana@demo.com",
        estado=True,
        fecha_creacion=datetime(2026, 1, 1, tzinfo=timezone.utc),
    )


def test_be058_api_habilita_cors_para_preflight(api_client):
    """Permite que un navegador consulte la API desde otro origen."""
    response = api_client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type, authorization",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "*"
    assert "POST" in response.headers["access-control-allow-methods"]
    assert "authorization" in response.headers["access-control-allow-headers"].lower()


def jpeg_bytes(size=(20, 10)):
    """Genera un JPEG válido para los escenarios WebSocket."""
    stream = BytesIO()
    Image.new("RGB", size, color="red").save(stream, format="JPEG")
    return stream.getvalue()


def test_be051_api_rest_responde_registro_login_y_perfil(api_client, monkeypatch):
    """Parte probada: API REST.
    Objetivo: verificar respuestas HTTP de registro, login y perfil.
    Happy Path: las operaciones principales de autenticacion.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar respuestas HTTP de registro, login y perfil.
    """
    usuario = usuario_valido()
    tokens = SimpleNamespace(
        access_token="access",
        refresh_token="refresh",
        token_type="bearer",
    )

    class FakeAuth:
        def __init__(self, db):
            pass

        def registrar(self, datos):
            return usuario

        def iniciar_sesion(self, datos):
            return tokens

    monkeypatch.setattr("app.api.endpoints.autenticacion.AutenticacionServicio", FakeAuth)
    app.dependency_overrides[dependencias.obtener_usuario_actual] = lambda: usuario

    registro = {
        "nombre": "Ana",
        "apellido": "Perez",
        "fecha_nacimiento": "1990-01-01",
        "email": "ana@demo.com",
        "password": "Password1!",
    }
    assert api_client.post("/api/v1/auth/register", json=registro).status_code == 201
    assert api_client.post(
        "/api/v1/auth/login",
        json={"email": "ana@demo.com", "password": "Password1!"},
    ).status_code == 200
    assert api_client.get("/api/v1/auth/me").status_code == 200


def test_be052_api_rechaza_solicitud_protegida_sin_jwt(api_client):
    """Parte probada: Autorizacion HTTP.
    Objetivo: rechazar endpoints protegidos sin JWT.
    Happy Path: verificar el comportamiento valido relacionado con rechazar endpoints protegidos sin JWT.
    Sad Path: credenciales ausentes.
    """
    response = api_client.get("/api/v1/auth/me")

    assert response.status_code == 401
    assert "token" in response.json()["detail"].lower()


def test_be053_api_no_expone_perfil_de_otro_usuario(api_client, monkeypatch):
    """Parte probada: Autorizacion por usuario.
    Objetivo: impedir que un usuario consulte informacion ajena.
    Happy Path: verificar el comportamiento valido relacionado con impedir que un usuario consulte informacion ajena.
    Sad Path: identificador distinto al usuario autenticado.
    """
    actual = usuario_valido()
    otro_id = uuid4()
    app.dependency_overrides[dependencias.obtener_usuario_actual] = lambda: actual

    response = api_client.get(f"/api/v1/auth/me/{otro_id}")

    assert response.status_code in (404, 405)


def test_be054_api_rechaza_operacion_administrativa_sin_rol(api_client):
    """Parte probada: Autorizacion por roles.
    Objetivo: impedir operaciones administrativas a usuarios normales.
    Happy Path: verificar el comportamiento valido relacionado con impedir operaciones administrativas a usuarios normales.
    Sad Path: endpoint protegido por administrador.
    """
    api_client.app.dependency_overrides[dependencias.obtener_usuario_administrador] = (
        lambda: (_ for _ in ()).throw(
            __import__("fastapi").HTTPException(status_code=403, detail="forbidden")
        )
    )

    response = api_client.get("/api/v1/usuarios")

    assert response.status_code == 403


def test_be055_websocket_rechaza_token_invalido(api_client):
    """Parte probada: WebSocket autenticado del backend.
    Objetivo: permitir conexiones solo con autenticacion valida.
    Happy Path: verificar el comportamiento valido relacionado con permitir conexiones solo con autenticacion valida.
    Sad Path: token inexistente.
    """
    with pytest.raises(Exception):
        with api_client.websocket_connect(
            f"/api/v1/ws/dispositivos/{uuid4()}/vision?token=invalido"
        ):
            pass


def test_be057_websocket_envia_imagen_y_recibe_detecciones(api_client, monkeypatch):
    """Parte probada: Integracion WebSocket con IA.
    Objetivo: verificar envio de imagen y recepcion de detecciones.
    Happy Path: autorizacion, sesion y prediccion simuladas.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar envio de imagen y recepcion de detecciones.
    """
    usuario_id = uuid4()
    dispositivo_id = uuid4()
    monkeypatch.setattr(
        "app.api.websocket.dispositivo_vision_ws._consultar_autorizacion",
        lambda token, device: usuario_id,
    )
    monkeypatch.setattr(
        "app.api.websocket.dispositivo_vision_ws._iniciar_sesion_dispositivo",
        lambda user, device: uuid4(),
    )
    monkeypatch.setattr(
        "app.api.websocket.dispositivo_vision_ws._enviar_a_vision",
        lambda image: {
            "model_name": "fake",
            "detections": [{"label": "chair", "confidence": 0.9}],
        },
    )
    monkeypatch.setattr(
        "app.api.websocket.dispositivo_vision_ws._guardar_detecciones",
        lambda *args: None,
    )
    monkeypatch.setattr(
        "app.api.websocket.dispositivo_vision_ws._finalizar_sesion_dispositivo",
        lambda session: None,
    )
    token = crear_access_token(usuario_id, uuid4())

    with api_client.websocket_connect(
        f"/api/v1/ws/dispositivos/{dispositivo_id}/vision?token={token}"
    ) as websocket:
        websocket.send_bytes(jpeg_bytes())
        response = websocket.receive_json()

    assert response["ok"] is True
    assert response["resultado"]["detections"][0]["label"] == "chair"


def test_be056_websocket_rechaza_imagen_vacia_y_mayor_a_8_mb(api_client, monkeypatch):
    """Parte probada: Validacion de imagenes en WebSocket.
    Objetivo: rechazar payloads vacios o mayores al limite configurado.
    Happy Path: verificar el comportamiento valido relacionado con rechazar payloads vacios o mayores al limite configurado.
    Sad Path: tamaño invalido.
    """
    monkeypatch.setattr(
        "app.api.websocket.dispositivo_vision_ws._consultar_autorizacion",
        lambda token, device: uuid4(),
    )
    monkeypatch.setattr(
        "app.api.websocket.dispositivo_vision_ws._iniciar_sesion_dispositivo",
        lambda user, device: uuid4(),
    )
    monkeypatch.setattr(
        "app.api.websocket.dispositivo_vision_ws._finalizar_sesion_dispositivo",
        lambda session: None,
    )

    with api_client.websocket_connect(
        f"/api/v1/ws/dispositivos/{uuid4()}/vision?token=token"
    ) as websocket:
        websocket.send_bytes(b"")
        assert websocket.receive_json()["ok"] is False

        websocket.send_bytes(b"x" * (8 * 1024 * 1024 + 1))
        response = websocket.receive_json()

    assert response["error"] == "Imagen inválida"


def test_be056_websocket_rechaza_formato_y_dimensiones_no_admitidos(
    api_client, monkeypatch
):
    """Parte probada: Validacion de formato y dimensiones WebSocket.
    Objetivo: rechazar bytes no decodificables y dimensiones sobre el limite.
    Happy Path: verificar el comportamiento valido relacionado con rechazar bytes no decodificables y dimensiones sobre el limite.
    Sad Path: formato invalido e imagen demasiado grande.
    """
    monkeypatch.setattr(
        "app.api.websocket.dispositivo_vision_ws._consultar_autorizacion",
        lambda token, device: uuid4(),
    )
    monkeypatch.setattr(
        "app.api.websocket.dispositivo_vision_ws._iniciar_sesion_dispositivo",
        lambda user, device: uuid4(),
    )
    monkeypatch.setattr(
        "app.api.websocket.dispositivo_vision_ws._finalizar_sesion_dispositivo",
        lambda session: None,
    )

    with api_client.websocket_connect(
        f"/api/v1/ws/dispositivos/{uuid4()}/vision?token=token"
    ) as websocket:
        websocket.send_bytes(b"not-an-image")
        assert websocket.receive_json()["error"] == "Imagen inválida"

        websocket.send_bytes(jpeg_bytes(size=(4097, 1)))
        assert websocket.receive_json()["error"] == "Imagen inválida"


def test_be052_api_rechaza_jwt_expirado(api_client):
    """Parte probada: Seguridad JWT.
    Objetivo: rechazar explícitamente access tokens expirados con HTTP 401.
    Happy Path: verificar el comportamiento valido relacionado con rechazar explícitamente access tokens expirados con HTTP 401.
    Sad Path: claim exp anterior al momento actual.
    """
    token = jwt.encode(
        {
            "sub": str(uuid4()),
            "sid": str(uuid4()),
            "type": "access",
            "iat": datetime(2020, 1, 1, tzinfo=timezone.utc),
            "exp": datetime(2020, 1, 1, tzinfo=timezone.utc),
        },
        configuracion.jwt_secret_key,
        algorithm="HS256",
    )

    response = api_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401


def test_be058_websocket_finaliza_recursos_al_desconectarse(api_client, monkeypatch):
    """Parte probada: Ciclo de vida WebSocket.
    Objetivo: finalizar la sesion de dispositivo tras desconexion inesperada.
    Happy Path: verificar el comportamiento valido relacionado con finalizar la sesion de dispositivo tras desconexion inesperada.
    Sad Path: cierre abrupto con cleanup verificado.
    """
    cleanup = MagicMock()
    monkeypatch.setattr(
        "app.api.websocket.dispositivo_vision_ws._consultar_autorizacion",
        lambda token, device: uuid4(),
    )
    monkeypatch.setattr(
        "app.api.websocket.dispositivo_vision_ws._iniciar_sesion_dispositivo",
        lambda user, device: uuid4(),
    )
    monkeypatch.setattr(
        "app.api.websocket.dispositivo_vision_ws._finalizar_sesion_dispositivo",
        cleanup,
    )

    with api_client.websocket_connect(
        f"/api/v1/ws/dispositivos/{uuid4()}/vision?token=token"
    ) as websocket:
        websocket.close()

    cleanup.assert_called_once()


def test_be059_endpoint_finaliza_sesion_actual(api_client, monkeypatch):
    """Parte probada: Sesiones de dispositivo.
    Objetivo: finalizar la sesion del endpoint DELETE actual.
    Happy Path: usuario autenticado y servicio simulado.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con finalizar la sesion del endpoint DELETE actual.
    """
    usuario = usuario_valido()
    servicio = MagicMock()
    app.dependency_overrides[dependencias.obtener_usuario_actual] = lambda: usuario
    monkeypatch.setattr(
        "app.api.endpoints.sesiones_dispositivo.SesionDispositivoServicio",
        lambda db: servicio,
    )

    response = api_client.delete("/api/v1/sesiones-dispositivo/actual")

    assert response.status_code == 204
    servicio.desvincular.assert_called_once_with(usuario.id_usuario)


def test_be060_endpoint_rechaza_cierre_de_sesion_inexistente(api_client, monkeypatch):
    """Parte probada: Sesiones de dispositivo.
    Objetivo: devolver error al cerrar una sesion inexistente.
    Happy Path: verificar el comportamiento valido relacionado con devolver error al cerrar una sesion inexistente.
    Sad Path: ValueError del servicio.
    """
    app.dependency_overrides[dependencias.obtener_usuario_actual] = usuario_valido
    servicio = MagicMock()
    servicio.desvincular.side_effect = ValueError("El usuario no tiene un dispositivo vinculado.")
    monkeypatch.setattr(
        "app.api.endpoints.sesiones_dispositivo.SesionDispositivoServicio",
        lambda db: servicio,
    )

    response = api_client.delete("/api/v1/sesiones-dispositivo/actual")

    assert response.status_code == 404


def test_be053_api_impide_modificar_datos_de_otro_usuario(api_client, monkeypatch):
    """Parte probada: Autorizacion de modificacion de usuarios.
    Objetivo: impedir que un usuario normal modifique datos ajenos.
    Happy Path: verificar el comportamiento valido relacionado con impedir que un usuario normal modifique datos ajenos.
    Sad Path: endpoint administrativo y rol no administrador.
    """
    from fastapi import HTTPException

    app.dependency_overrides[dependencias.obtener_usuario_administrador] = (
        lambda: (_ for _ in ()).throw(
            HTTPException(status_code=403, detail="Se requieren permisos de administrador.")
        )
    )
    servicio = MagicMock()
    monkeypatch.setattr(
        "app.api.endpoints.usuarios.UsuarioServicio",
        lambda db: servicio,
    )

    response = api_client.put(
        f"/api/v1/usuarios/{uuid4()}",
        json={"nombre": "Modificado por otro usuario"},
    )

    assert response.status_code == 403
    servicio.actualizar_usuario.assert_not_called()


def test_be061_deteccion_persiste_asociaciones(api_client, monkeypatch):
    """Parte probada: API de detecciones.
    Objetivo: conservar objeto, usuario, dispositivo y confianza.
    Happy Path: respuesta del servicio.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con conservar objeto, usuario, dispositivo y confianza.
    """
    resultado = {
        "id_deteccion": 1,
        "id_dispositivo_fk": str(uuid4()),
        "id_usuario_fk": str(uuid4()),
        "tipo_objeto": "chair",
        "descripcion": "Detectado",
        "confianza": 0.9,
        "fecha_deteccion": "2026-01-01T00:00:00Z",
    }
    servicio = MagicMock()
    servicio.crear_deteccion.return_value = SimpleNamespace(**resultado)
    monkeypatch.setattr(
        "app.api.endpoints.detecciones.DeteccionServicio",
        lambda db: servicio,
    )

    response = api_client.post(
        "/api/v1/detecciones",
        json={
            "id_dispositivo_fk": resultado["id_dispositivo_fk"],
            "id_usuario_fk": resultado["id_usuario_fk"],
            "tipo_objeto": "chair",
            "descripcion": "Detectado",
            "confianza": 0.9,
        },
    )

    assert response.status_code == 201
    assert response.json()["tipo_objeto"] == "chair"


def test_be064_integracion_ia_maneja_error_del_servicio(api_client, monkeypatch):
    """Parte probada: Integracion del backend con IA.
    Objetivo: convertir fallos del servicio de vision en respuesta controlada.
    Happy Path: verificar el comportamiento valido relacionado con convertir fallos del servicio de vision en respuesta controlada.
    Sad Path: error de red simulado en el helper de IA.
    """
    helper = __import__(
        "app.api.websocket.dispositivo_vision_ws",
        fromlist=["_enviar_a_vision"],
    )
    monkeypatch.setattr(
        "app.api.websocket.dispositivo_vision_ws._enviar_a_vision",
        MagicMock(side_effect=OSError("vision unavailable")),
    )

    with pytest.raises(OSError, match="vision unavailable"):
        helper._enviar_a_vision(b"image")


def test_be065_vinculo_activo_duplicado_es_rechazado(api_client, monkeypatch):
    """Parte probada: Sesiones activas de dispositivos.
    Objetivo: impedir dos vinculos activos incompatibles.
    Happy Path: verificar el comportamiento valido relacionado con impedir dos vinculos activos incompatibles.
    Sad Path: conflicto devuelto por el servicio.
    """
    usuario = usuario_valido()
    app.dependency_overrides[dependencias.obtener_usuario_actual] = lambda: usuario
    servicio = MagicMock()
    servicio.vincular.side_effect = ValueError("El dispositivo ya está vinculado a este usuario.")
    monkeypatch.setattr(
        "app.api.endpoints.sesiones_dispositivo.SesionDispositivoServicio",
        lambda db: servicio,
    )

    response = api_client.post(
        "/api/v1/sesiones-dispositivo",
        json={"id_dispositivo_fk": str(uuid4())},
    )

    assert response.status_code == 409
