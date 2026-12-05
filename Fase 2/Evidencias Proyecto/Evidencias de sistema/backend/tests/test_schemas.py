from datetime import date
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.schemas.autenticacion_esquema import LoginRequest
from app.schemas.configuracion_esquema import ConfiguracionCrear
from app.schemas.usuario_esquema import UsuarioRegistro


def test_usuario_registro_rechaza_password_debil():
    """Parte probada: Schemas Pydantic.
    Objetivo: verificar usuario registro rechaza password debil.
    Happy Path: verificar usuario registro rechaza password debil.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar usuario registro rechaza password debil.
    """
    with pytest.raises(ValidationError):
        UsuarioRegistro(
            nombre="Ana",
            apellido="García",
            fecha_nacimiento=date(1995, 4, 10),
            email="ana@example.com",
            password="password",
        )


def test_usuario_registro_valida_password_fuertes():
    """Parte probada: Schemas Pydantic.
    Objetivo: verificar usuario registro valida password fuertes.
    Happy Path: verificar usuario registro valida password fuertes.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar usuario registro valida password fuertes.
    """
    usuario = UsuarioRegistro(
        nombre="Ana",
        apellido="García",
        fecha_nacimiento=date(1995, 4, 10),
        email="ana@example.com",
        password="Password1!",
    )

    assert usuario.email == "ana@example.com"
    assert usuario.password == "Password1!"


def test_configuracion_crear_rechaza_volumen_fuera_de_rango():
    """Parte probada: Schemas Pydantic.
    Objetivo: verificar configuracion crear rechaza volumen fuera de rango.
    Happy Path: verificar configuracion crear rechaza volumen fuera de rango.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar configuracion crear rechaza volumen fuera de rango.
    """
    with pytest.raises(ValidationError):
        ConfiguracionCrear(
            id_usuario_fk=uuid4(),
            volumen=101,
            auto_conexion=True,
        )


def test_login_request_acepta_email_y_password_validos():
    """Parte probada: Schemas Pydantic.
    Objetivo: verificar login request acepta email y password validos.
    Happy Path: verificar login request acepta email y password validos.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar login request acepta email y password validos.
    """
    datos = LoginRequest(email="cliente@correo.com", password="123456")

    assert datos.email == "cliente@correo.com"
    assert datos.password == "123456"


def test_usuario_registro_rechaza_email_invalido():
    """Parte probada: Schemas Pydantic.
    Objetivo: verificar usuario registro rechaza email invalido.
    Happy Path: verificar usuario registro rechaza email invalido.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar usuario registro rechaza email invalido.
    """
    with pytest.raises(ValidationError):
        UsuarioRegistro(
            nombre="Ana",
            apellido="García",
            fecha_nacimiento=date(1995, 4, 10),
            email="correo-invalido",
            password="Password1!",
        )


def test_configuracion_crear_acepta_volumen_en_limites():
    """Parte probada: Schemas Pydantic.
    Objetivo: verificar configuracion crear acepta volumen en limites.
    Happy Path: verificar configuracion crear acepta volumen en limites.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar configuracion crear acepta volumen en limites.
    """
    for volumen in (0, 100):
        datos = ConfiguracionCrear(
            id_usuario_fk=uuid4(),
            volumen=volumen,
            auto_conexion=False,
        )
        assert datos.volumen == volumen


def test_login_request_rechaza_email_invalido():
    """Parte probada: Schemas Pydantic.
    Objetivo: verificar login request rechaza email invalido.
    Happy Path: verificar login request rechaza email invalido.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar login request rechaza email invalido.
    """
    with pytest.raises(ValidationError):
        LoginRequest(email="sin-formato", password="123456")
