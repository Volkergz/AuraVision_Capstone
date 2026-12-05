import uuid
from datetime import date

import pytest

from app.core.seguridad import generar_password_hash
from app.models.configuracion import Configuracion
from app.models.rol import Rol
from app.models.usuario import Usuario
from app.schemas.autenticacion_esquema import LoginRequest
from app.schemas.configuracion_esquema import ConfiguracionActualizar, ConfiguracionCrear
from app.schemas.usuario_esquema import (
    UsuarioActualizacion,
    UsuarioPerfilActualizacion,
    UsuarioRegistro,
)
from app.services.autenticacion_servicio import AutenticacionServicio
from app.services.configuracion_servicio import ConfiguracionServicio
from app.services.usuario_servicio import UsuarioServicio


def crear_rol(db_session, id_rol=1):
    rol = Rol(id_rol=id_rol, nombre="Usuario", estado=True)
    db_session.add(rol)
    db_session.commit()
    return rol


def crear_usuario_db(db_session, email="usuario@demo.com"):
    crear_rol(db_session)
    usuario = Usuario(
        id_rol_fk=1,
        nombre="Ana",
        apellido="Pérez",
        fecha_nacimiento=date(1990, 5, 20),
        email=email,
        password_hash="hash-falso",
        estado=True,
    )
    db_session.add(usuario)
    db_session.commit()
    return usuario


def test_autenticacion_servicio_registro_crea_usuario_y_configuracion(db_session):
    """Parte probada: Servicios de autenticacion, usuarios y configuracion.
    Objetivo: verificar autenticacion servicio registro crea usuario y configuracion.
    Happy Path: verificar autenticacion servicio registro crea usuario y configuracion.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar autenticacion servicio registro crea usuario y configuracion.
    """
    rol_usuario = crear_rol(db_session, id_rol=7)
    servicio = AutenticacionServicio(db_session)

    datos = UsuarioRegistro(
        nombre="Pedro",
        apellido="López",
        fecha_nacimiento=date(1994, 2, 11),
        email="pedro@demo.com",
        password="Password1!",
    )

    respuesta = servicio.registrar(datos)

    assert respuesta.email == "pedro@demo.com"
    assert respuesta.id_rol_fk == rol_usuario.id_rol
    assert db_session.query(Usuario).filter_by(email="pedro@demo.com").count() == 1
    assert db_session.query(Configuracion).filter_by(id_usuario_fk=respuesta.id_usuario).count() == 1


def test_autenticacion_servicio_registro_ignora_mayusculas_del_rol_usuario(
    db_session,
):
    crear_rol(db_session, id_rol=7).nombre = "usuario"
    db_session.commit()
    servicio = AutenticacionServicio(db_session)

    respuesta = servicio.registrar(
        UsuarioRegistro(
            nombre="Pedro",
            apellido="López",
            fecha_nacimiento=date(1994, 2, 11),
            email="pedro-case@demo.com",
            password="Password1!",
        )
    )

    assert respuesta.id_rol_fk == 7


def test_autenticacion_servicio_login_y_refresh_token(db_session):
    """Parte probada: Servicios de autenticacion, usuarios y configuracion.
    Objetivo: verificar autenticacion servicio login y refresh token.
    Happy Path: verificar autenticacion servicio login y refresh token.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar autenticacion servicio login y refresh token.
    """
    crear_rol(db_session)
    servicio = AutenticacionServicio(db_session)

    datos = UsuarioRegistro(
        nombre="Laura",
        apellido="Mora",
        fecha_nacimiento=date(1988, 8, 12),
        email="laura@demo.com",
        password="Password1!",
    )
    servicio.registrar(datos)

    tokens = servicio.iniciar_sesion(LoginRequest(email="laura@demo.com", password="Password1!"))

    assert tokens.access_token
    assert tokens.refresh_token

    tokens_nuevos = servicio.refrescar_sesion(tokens.refresh_token)

    assert tokens_nuevos.access_token != tokens.access_token
    assert tokens_nuevos.refresh_token != tokens.refresh_token


def test_autenticacion_servicio_login_rechaza_credenciales_invalidas(db_session):
    """Parte probada: Servicios de autenticacion, usuarios y configuracion.
    Objetivo: verificar autenticacion servicio login rechaza credenciales invalidas.
    Happy Path: verificar autenticacion servicio login rechaza credenciales invalidas.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar autenticacion servicio login rechaza credenciales invalidas.
    """
    crear_rol(db_session)
    servicio = AutenticacionServicio(db_session)

    with pytest.raises(ValueError, match="Credenciales incorrectas"):
        servicio.iniciar_sesion(LoginRequest(email="no@existe.com", password="Password1!"))

    usuario = Usuario(
        id_rol_fk=1,
        nombre="Lucía",
        apellido="Ruiz",
        fecha_nacimiento=date(2000, 1, 1),
        email="lucia@demo.com",
        password_hash=generar_password_hash("PasswordReal1!"),
        estado=True,
    )
    db_session.add(usuario)
    db_session.commit()

    with pytest.raises(ValueError, match="Credenciales incorrectas"):
        servicio.iniciar_sesion(LoginRequest(email="lucia@demo.com", password="PasswordWrong1!"))


def test_usuario_servicio_actualiza_y_obtiene_usuario(db_session):
    """Parte probada: Servicios de autenticacion, usuarios y configuracion.
    Objetivo: verificar usuario servicio actualiza y obtiene usuario.
    Happy Path: verificar usuario servicio actualiza y obtiene usuario.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar usuario servicio actualiza y obtiene usuario.
    """
    usuario = crear_usuario_db(db_session, "usuario_actualizar@demo.com")
    servicio = UsuarioServicio(db_session)

    actualizado = servicio.actualizar_usuario(
        usuario.id_usuario,
        UsuarioActualizacion(nombre="Nuevo nombre", email="nuevo@demo.com"),
    )

    assert actualizado.nombre == "Nuevo nombre"
    assert actualizado.email == "nuevo@demo.com"
    assert servicio.obtener_usuario(usuario.id_usuario).nombre == "Nuevo nombre"


def test_usuario_servicio_lanza_error_si_usuario_no_existe(db_session):
    """Parte probada: Servicios de autenticacion, usuarios y configuracion.
    Objetivo: verificar usuario servicio lanza error si usuario no existe.
    Happy Path: verificar usuario servicio lanza error si usuario no existe.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar usuario servicio lanza error si usuario no existe.
    """
    servicio = UsuarioServicio(db_session)
    usuario_inexistente = uuid.uuid4()

    with pytest.raises(ValueError, match="El usuario no existe"):
        servicio.obtener_usuario(usuario_inexistente)


def test_configuracion_servicio_crea_actualiza_y_elimina(db_session):
    """Parte probada: Servicios de autenticacion, usuarios y configuracion.
    Objetivo: verificar configuracion servicio crea actualiza y elimina.
    Happy Path: verificar configuracion servicio crea actualiza y elimina.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar configuracion servicio crea actualiza y elimina.
    """
    usuario = crear_usuario_db(db_session, "config@demo.com")
    servicio = ConfiguracionServicio(db_session)

    creada = servicio.crear_configuracion(
        ConfiguracionCrear(id_usuario_fk=usuario.id_usuario, volumen=70, auto_conexion=True)
    )

    assert creada.volumen == 70
    assert creada.auto_conexion is True

    actualizada = servicio.actualizar_configuracion(
        usuario.id_usuario,
        ConfiguracionActualizar(volumen=90, auto_conexion=False),
    )

    assert actualizada.volumen == 90
    assert actualizada.auto_conexion is False

    servicio.eliminar_configuracion(usuario.id_usuario)

    with pytest.raises(ValueError, match="La configuración no existe para este usuario"):
        servicio.obtener_por_usuario(usuario.id_usuario)


def test_configuracion_servicio_rechaza_registro_doble_para_mismo_usuario(db_session):
    """Parte probada: Servicios de autenticacion, usuarios y configuracion.
    Objetivo: verificar configuracion servicio rechaza registro doble para mismo usuario.
    Happy Path: verificar configuracion servicio rechaza registro doble para mismo usuario.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar configuracion servicio rechaza registro doble para mismo usuario.
    """
    usuario = crear_usuario_db(db_session, "dupla@demo.com")
    servicio = ConfiguracionServicio(db_session)

    servicio.crear_configuracion(
        ConfiguracionCrear(id_usuario_fk=usuario.id_usuario, volumen=50, auto_conexion=False)
    )

    with pytest.raises(ValueError, match="El usuario ya tiene configuración"):
        servicio.crear_configuracion(
            ConfiguracionCrear(id_usuario_fk=usuario.id_usuario, volumen=80, auto_conexion=True)
        )


def test_autenticacion_servicio_rechaza_refresh_inexistente_y_cierre_repetido(db_session):
    """Parte probada: Servicios de autenticacion, usuarios y configuracion.
    Objetivo: verificar autenticacion servicio rechaza refresh inexistente y cierre repetido.
    Happy Path: verificar autenticacion servicio rechaza refresh inexistente y cierre repetido.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar autenticacion servicio rechaza refresh inexistente y cierre repetido.
    """
    crear_rol(db_session)
    servicio = AutenticacionServicio(db_session)

    with pytest.raises(ValueError, match="Refresh Token inválido"):
        servicio.refrescar_sesion("refresh-inexistente")

    with pytest.raises(ValueError, match="Refresh Token inválido"):
        servicio.cerrar_sesion("refresh-inexistente")


def test_autenticacion_servicio_cierra_sesion_valida(db_session):
    """Parte probada: Servicios de autenticacion, usuarios y configuracion.
    Objetivo: verificar autenticacion servicio cierra sesion valida.
    Happy Path: verificar autenticacion servicio cierra sesion valida.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar autenticacion servicio cierra sesion valida.
    """
    crear_rol(db_session)
    servicio = AutenticacionServicio(db_session)
    registro = UsuarioRegistro(
        nombre="Cierre",
        apellido="Correcto",
        fecha_nacimiento=date(1990, 1, 1),
        email="cierre@demo.com",
        password="Password1!",
    )
    servicio.registrar(registro)
    tokens = servicio.iniciar_sesion(
        LoginRequest(email="cierre@demo.com", password="Password1!")
    )

    servicio.cerrar_sesion(tokens.refresh_token)

    with pytest.raises(ValueError, match="Refresh Token inválido"):
        servicio.refrescar_sesion(tokens.refresh_token)


def test_usuario_servicio_actualiza_perfil_y_elimina(db_session):
    """Parte probada: Servicios de autenticacion, usuarios y configuracion.
    Objetivo: verificar usuario servicio actualiza perfil y elimina.
    Happy Path: verificar usuario servicio actualiza perfil y elimina.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar usuario servicio actualiza perfil y elimina.
    """
    usuario = crear_usuario_db(db_session, "perfil@demo.com")
    servicio = UsuarioServicio(db_session)

    actualizado = servicio.actualizar_perfil(
        usuario.id_usuario,
        UsuarioPerfilActualizacion(nombre="Perfil actualizado"),
    )
    assert actualizado.nombre == "Perfil actualizado"

    servicio.eliminar_usuario(usuario.id_usuario)
    with pytest.raises(ValueError, match="El usuario no existe"):
        servicio.obtener_usuario(usuario.id_usuario)


def test_configuracion_servicio_rechaza_usuario_sin_configuracion(db_session):
    """Parte probada: Servicios de autenticacion, usuarios y configuracion.
    Objetivo: verificar configuracion servicio rechaza usuario sin configuracion.
    Happy Path: verificar configuracion servicio rechaza usuario sin configuracion.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar configuracion servicio rechaza usuario sin configuracion.
    """
    servicio = ConfiguracionServicio(db_session)

    with pytest.raises(ValueError, match="no existe"):
        servicio.obtener_por_usuario(uuid.uuid4())


def test_autenticacion_servicio_restablece_password_con_token_de_un_solo_uso(
    db_session,
    monkeypatch,
):
    crear_rol(db_session)
    servicio = AutenticacionServicio(db_session)
    registro = UsuarioRegistro(
        nombre="Sofía",
        apellido="Pérez",
        fecha_nacimiento=date(1995, 3, 10),
        email="sofia@demo.com",
        password="Password1!",
    )
    servicio.registrar(registro)
    correo = {}
    monkeypatch.setattr(
        "app.services.autenticacion_servicio.enviar_correo_restablecimiento",
        lambda destinatario, nombre, codigo: correo.update(codigo=codigo),
    )

    servicio.solicitar_restablecimiento("sofia@demo.com")
    reset_token = servicio.verificar_codigo_restablecimiento(
        "sofia@demo.com",
        correo["codigo"],
    )
    servicio.restablecer_password(
        "sofia@demo.com",
        reset_token,
        "NuevaPassword1!",
    )

    tokens = servicio.iniciar_sesion(
        LoginRequest(email="sofia@demo.com", password="NuevaPassword1!")
    )
    assert tokens.access_token
    with pytest.raises(ValueError, match="autorización es inválida o expiró"):
        servicio.restablecer_password(
            "sofia@demo.com",
            reset_token,
            "OtraPassword1!",
        )


def test_autenticacion_servicio_cambia_password_desde_perfil(db_session):
    crear_rol(db_session)
    servicio = AutenticacionServicio(db_session)
    registro = UsuarioRegistro(
        nombre="Mario",
        apellido="Pérez",
        fecha_nacimiento=date(1992, 4, 12),
        email="mario@demo.com",
        password="Password1!",
    )
    usuario = servicio.registrar(registro)

    servicio.cambiar_password(
        usuario.id_usuario,
        "Password1!",
        "NuevaPassword1!",
    )

    tokens = servicio.iniciar_sesion(
        LoginRequest(email="mario@demo.com", password="NuevaPassword1!")
    )
    assert tokens.access_token
    with pytest.raises(ValueError, match="contraseña actual"):
        servicio.cambiar_password(
            usuario.id_usuario,
            "Password1!",
            "OtraPassword1!",
        )


def test_autenticacion_servicio_login_solo_administrador(db_session):
    crear_rol(db_session, id_rol=1)
    db_session.add(Rol(id_rol=2, nombre="Administrador", estado=True))
    db_session.commit()
    usuario = Usuario(
        id_rol_fk=2,
        nombre="Admin",
        apellido="Principal",
        fecha_nacimiento=date(1990, 1, 1),
        email="admin@demo.com",
        password_hash=generar_password_hash("Password1!"),
        estado=True,
    )
    db_session.add(usuario)
    db_session.commit()

    servicio = AutenticacionServicio(db_session)
    tokens = servicio.iniciar_sesion(
        LoginRequest(email="admin@demo.com", password="Password1!"),
        solo_administrador=True,
    )

    assert tokens.access_token

    usuario.id_rol_fk = 1
    db_session.commit()
    with pytest.raises(ValueError, match="permisos de administrador"):
        servicio.iniciar_sesion(
            LoginRequest(email="admin@demo.com", password="Password1!"),
            solo_administrador=True,
        )
