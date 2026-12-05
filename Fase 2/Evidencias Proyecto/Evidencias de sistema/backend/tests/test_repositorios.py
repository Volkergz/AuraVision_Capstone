from datetime import date, datetime, timedelta, timezone
import uuid

from app.models.configuracion import Configuracion
from app.models.rol import Rol
from app.models.sesion import Sesion
from app.models.usuario import Usuario
from app.repositories.configuracion_repositorio import ConfiguracionRepositorio
from app.repositories.sesion_repositorio import SesionRepositorio
from app.repositories.usuario_repositorio import UsuarioRepositorio


def crear_usuario(db_session, email="usuario@test.com"):
    rol = Rol(id_rol=1, nombre="Usuario", estado=True)
    usuario = Usuario(
        id_rol_fk=1,
        nombre="Test",
        apellido="User",
        fecha_nacimiento=date(1990, 1, 1),
        email=email,
        password_hash="hash-test",
        estado=True,
    )
    db_session.add(rol)
    db_session.add(usuario)
    db_session.commit()
    return usuario


def test_usuario_repositorio_busca_por_email_y_lista(db_session):
    """Parte probada: Repositorios de persistencia.
    Objetivo: verificar usuario repositorio busca por email y lista.
    Happy Path: verificar usuario repositorio busca por email y lista.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar usuario repositorio busca por email y lista.
    """
    usuario = crear_usuario(db_session, "email@demo.com")
    repositorio = UsuarioRepositorio(db_session)

    assert repositorio.buscar_por_email("email@demo.com") is not None
    assert repositorio.buscar_por_id(usuario.id_usuario) == usuario
    assert len(repositorio.listar()) == 1
    assert repositorio.buscar_por_email("no-existe@demo.com") is None
    assert repositorio.buscar_por_id(uuid.uuid4()) is None


def test_configuracion_repositorio_busca_por_usuario(db_session):
    """Parte probada: Repositorios de persistencia.
    Objetivo: verificar configuracion repositorio busca por usuario.
    Happy Path: verificar configuracion repositorio busca por usuario.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar configuracion repositorio busca por usuario.
    """
    usuario = crear_usuario(db_session, "config@demo.com")
    configuracion = Configuracion(
        id_usuario_fk=usuario.id_usuario,
        volumen=60,
        auto_conexion=True,
    )
    db_session.add(configuracion)
    db_session.commit()

    repositorio = ConfiguracionRepositorio(db_session)

    assert repositorio.buscar_por_usuario(usuario.id_usuario) == configuracion
    assert len(repositorio.listar()) == 1
    assert repositorio.buscar_por_usuario(uuid.uuid4()) is None


def test_sesion_repositorio_filtra_sesiones_activas(db_session):
    """Parte probada: Repositorios de persistencia.
    Objetivo: verificar sesion repositorio filtra sesiones activas.
    Happy Path: verificar sesion repositorio filtra sesiones activas.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar sesion repositorio filtra sesiones activas.
    """
    usuario = crear_usuario(db_session, "sesion@demo.com")
    ahora = datetime.now(timezone.utc)

    activa = Sesion(
        id_usuario_fk=usuario.id_usuario,
        token_hash="hash-activa",
        fecha_expiracion=ahora + timedelta(days=2),
        ultimo_acceso=ahora,
    )
    revocada = Sesion(
        id_usuario_fk=usuario.id_usuario,
        token_hash="hash-revocada",
        fecha_expiracion=ahora + timedelta(days=2),
        ultimo_acceso=ahora,
        revocada=True,
    )
    expirada = Sesion(
        id_usuario_fk=usuario.id_usuario,
        token_hash="hash-expirada",
        fecha_expiracion=ahora - timedelta(days=1),
        ultimo_acceso=ahora,
    )

    db_session.add_all([activa, revocada, expirada])
    db_session.commit()

    sesiones_activas = SesionRepositorio(db_session).buscar_sesiones_activas()

    assert len(sesiones_activas) == 1
    assert sesiones_activas[0].id_sesion == activa.id_sesion


def test_usuario_repositorio_actualiza_y_elimina(db_session):
    """Parte probada: Repositorios de persistencia.
    Objetivo: verificar usuario repositorio actualiza y elimina.
    Happy Path: verificar usuario repositorio actualiza y elimina.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar usuario repositorio actualiza y elimina.
    """
    usuario = crear_usuario(db_session, "crud@demo.com")
    repositorio = UsuarioRepositorio(db_session)

    usuario.nombre = "Actualizado"
    assert repositorio.actualizar(usuario).nombre == "Actualizado"
    db_session.commit()
    repositorio.eliminar(usuario)
    db_session.commit()

    assert repositorio.buscar_por_id(usuario.id_usuario) is None


def test_sesion_repositorio_no_devuelve_usuario_sin_sesiones(db_session):
    """Parte probada: Repositorios de persistencia.
    Objetivo: verificar sesion repositorio no devuelve usuario sin sesiones.
    Happy Path: verificar sesion repositorio no devuelve usuario sin sesiones.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar sesion repositorio no devuelve usuario sin sesiones.
    """
    usuario = crear_usuario(db_session, "sin-sesion@demo.com")

    assert SesionRepositorio(db_session).buscar_por_usuario(usuario.id_usuario) == []
