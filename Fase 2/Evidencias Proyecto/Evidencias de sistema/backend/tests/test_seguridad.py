import uuid
from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.core.configuracion import configuracion
from app.core.seguridad import (
    crear_access_token,
    crear_refresh_token,
    decodificar_access_token,
    decodificar_refresh_token,
    generar_password_hash,
    generar_refresh_token_hash,
    verificar_password,
    verificar_refresh_token,
)


def test_generar_y_verificar_password():
    """Parte probada: Funciones de seguridad y tokens.
    Objetivo: verificar generar y verificar password.
    Happy Path: verificar generar y verificar password.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar generar y verificar password.
    """
    password = "MiPassword123!"
    password_hash = generar_password_hash(password)

    assert password_hash != password
    assert verificar_password(password, password_hash) is True
    assert verificar_password("OtraPassword123!", password_hash) is False


def test_crear_y_decodificar_access_token():
    """Parte probada: Funciones de seguridad y tokens.
    Objetivo: verificar crear y decodificar access token.
    Happy Path: verificar crear y decodificar access token.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar crear y decodificar access token.
    """
    usuario_id = uuid.uuid4()
    sesion_id = uuid.uuid4()

    token = crear_access_token(usuario_id, sesion_id)
    payload = decodificar_access_token(token)

    assert payload["sub"] == str(usuario_id)
    assert payload["sid"] == str(sesion_id)
    assert payload["type"] == "access"


def test_crear_y_decodificar_refresh_token():
    """Parte probada: Funciones de seguridad y tokens.
    Objetivo: verificar crear y decodificar refresh token.
    Happy Path: verificar crear y decodificar refresh token.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar crear y decodificar refresh token.
    """
    usuario_id = uuid.uuid4()
    sesion_id = uuid.uuid4()

    token = crear_refresh_token(usuario_id, sesion_id)
    payload = decodificar_refresh_token(token)

    assert payload["sub"] == str(usuario_id)
    assert payload["sid"] == str(sesion_id)
    assert payload["type"] == "refresh"


def test_refresh_token_hash_verifica_igualdad():
    """Parte probada: Funciones de seguridad y tokens.
    Objetivo: verificar refresh token hash verifica igualdad.
    Happy Path: verificar refresh token hash verifica igualdad.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar refresh token hash verifica igualdad.
    """
    token = "refresh-token-de-prueba-123"
    token_hash = generar_refresh_token_hash(token)

    assert verificar_refresh_token(token, token_hash) is True
    assert verificar_refresh_token("otro-token", token_hash) is False


def test_decofificar_access_token_falla_si_no_es_access():
    """Parte probada: Funciones de seguridad y tokens.
    Objetivo: verificar decofificar access token falla si no es access.
    Happy Path: verificar decofificar access token falla si no es access.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar decofificar access token falla si no es access.
    """
    payload = {
        "sub": str(uuid.uuid4()),
        "sid": str(uuid.uuid4()),
        "type": "refresh",
        "iat": datetime.now(timezone.utc),
        "exp": datetime.now(timezone.utc) + timedelta(days=1),
        "jti": str(uuid.uuid4()),
    }
    token = jwt.encode(
        payload,
        configuracion.jwt_secret_key,
        algorithm=configuracion.jwt_algorithm,
    )

    with pytest.raises(ValueError, match="El token no es un Access Token"):
        decodificar_access_token(token)


def test_decodificar_access_token_rechaza_token_manipulado():
    """Parte probada: Funciones de seguridad y tokens.
    Objetivo: verificar decodificar access token rechaza token manipulado.
    Happy Path: verificar decodificar access token rechaza token manipulado.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar decodificar access token rechaza token manipulado.
    """
    token = crear_access_token(uuid.uuid4(), uuid.uuid4())

    with pytest.raises(jwt.InvalidTokenError):
        decodificar_access_token(token + "alterado")


def test_decodificar_refresh_token_acepta_refresh_valido():
    """Parte probada: Funciones de seguridad y tokens.
    Objetivo: verificar decodificar refresh token acepta refresh valido.
    Happy Path: verificar decodificar refresh token acepta refresh valido.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar decodificar refresh token acepta refresh valido.
    """
    token = crear_refresh_token(uuid.uuid4(), uuid.uuid4())

    assert decodificar_refresh_token(token)["type"] == "refresh"


def test_decodificar_refresh_token_rechaza_access_token():
    """Parte probada: Funciones de seguridad y tokens.
    Objetivo: verificar decodificar refresh token rechaza access token.
    Happy Path: verificar decodificar refresh token rechaza access token.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar decodificar refresh token rechaza access token.
    """
    token = crear_access_token(uuid.uuid4(), uuid.uuid4())

    with pytest.raises(jwt.InvalidTokenError):
        decodificar_refresh_token(token)
