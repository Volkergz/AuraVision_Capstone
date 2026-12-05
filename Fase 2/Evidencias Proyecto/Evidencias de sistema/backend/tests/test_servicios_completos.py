"""Pruebas unitarias de las reglas de negocio de todos los servicios."""

from datetime import date, datetime
from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from app.schemas.componente_esquema import ComponenteActualizar, ComponenteCrear
from app.schemas.deteccion_esquema import DeteccionCrear
from app.schemas.dispositivo_esquema import DispositivoActualizar, DispositivoCrear
from app.schemas.estado_componente_esquema import (
    EstadoComponenteActualizar,
    EstadoComponenteCrear,
)
from app.schemas.rol_esquema import RolActualizar, RolCrear
from app.schemas.sesion_dispositivo_esquema import SesionDispositivoCrear
from app.schemas.telemetria_esquema import TelemetriaCrear
from app.services.componente_servicio import ComponenteServicio
from app.services.deteccion_servicio import DeteccionServicio
from app.services.dispositivo_servicio import DispositivoServicio
from app.services.estado_componente_servicio import EstadoComponenteServicio
from app.services.rol_servicio import RolServicio
from app.services.sesion_dispositivo_servicio import SesionDispositivoServicio
from app.services.telemetria_servicio import TelemetriaServicio


def db_mock():
    """Crea una sesión mínima para verificar commits y rollbacks."""
    return MagicMock()


def component_row(**changes):
    return SimpleNamespace(id_componente=1, nombre="Sensor", tipo="visual", **changes)


def role_row(**changes):
    return SimpleNamespace(id_rol=1, nombre="Usuario", estado=True, **changes)


def device_row(**changes):
    values = dict(
        id_dispositivo=uuid4(),
        nombre="Gafas",
        numero_serie="SER-1",
        version_firmware="1.0",
        estado_conexion="online",
    )
    values.update(changes)
    return SimpleNamespace(**values)


def state_row(**changes):
    return SimpleNamespace(
        id_estado=1,
        id_dispositivo_fk=uuid4(),
        id_componente_fk=1,
        estado="ok",
        mensaje="Funcionando",
        fecha_revision=date(2026, 1, 1),
        **changes,
    )


def telemetry_row(**changes):
    return SimpleNamespace(
        id_telemetria=1,
        id_dispositivo_fk=uuid4(),
        porcentaje_bateria=80,
        tiempo_restante=120,
        estado_conexion=True,
        voltaje_bateria=3.7,
        nivel_senal=90,
        fecha_dispositivo=datetime(2026, 1, 1),
        **changes,
    )


def detection_row(**changes):
    return SimpleNamespace(
        id_deteccion=1,
        id_dispositivo_fk=uuid4(),
        id_usuario_fk=None,
        tipo_objeto="persona",
        descripcion="Persona detectada",
        confianza=0.9,
        fecha_deteccion=datetime(2026, 1, 1),
        **changes,
    )


def session_row(**changes):
    values = dict(
        id_sesion_dispositivo=uuid4(),
        id_dispositivo_fk=uuid4(),
        id_usuario_fk=uuid4(),
        fecha_inicio=datetime(2026, 1, 1),
        fecha_fin=None,
        activa=True,
    )
    values.update(changes)
    return SimpleNamespace(**values)


def test_componente_servicio_cubre_crud_y_errores():
    """Parte probada: Servicios de negocio restantes.
    Objetivo: verificar componente servicio cubre crud y errores.
    Happy Path: verificar componente servicio cubre crud y errores.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar componente servicio cubre crud y errores.
    """
    db = db_mock()
    service = ComponenteServicio(db)
    service.componente_repositorio = MagicMock()
    repo = service.componente_repositorio
    repo.listar.return_value = [component_row()]
    repo.buscar_por_id.return_value = component_row()

    # Happy Path: listar, consultar, actualizar y eliminar una entidad existente.
    assert service.listar_componentes()[0].nombre == "Sensor"
    assert service.obtener_componente(1).id_componente == 1
    assert service.actualizar_componente(1, ComponenteActualizar(nombre="Camara")).nombre == "Camara"
    service.eliminar_componente(1)
    assert db.commit.call_count == 2

    # Sad Path: una consulta inexistente y un nombre duplicado se rechazan.
    repo.buscar_por_id.return_value = None
    with pytest.raises(ValueError, match="no existe"):
        service.obtener_componente(99)
    repo.buscar_por_nombre.return_value = component_row()
    with pytest.raises(ValueError, match="ya existe"):
        service.crear_componente(ComponenteCrear(nombre="Sensor", tipo="visual"))


def test_rol_servicio_cubre_crud_y_errores():
    """Parte probada: Servicios de negocio restantes.
    Objetivo: verificar rol servicio cubre crud y errores.
    Happy Path: verificar rol servicio cubre crud y errores.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar rol servicio cubre crud y errores.
    """
    db = db_mock()
    service = RolServicio(db)
    service.rol_repositorio = MagicMock()
    repo = service.rol_repositorio
    repo.listar.return_value = [role_row()]
    repo.buscar_por_id.return_value = role_row()

    # Happy Path: se serializan listados y se aplican cambios parciales.
    assert service.listar_roles()[0].nombre == "Usuario"
    assert service.obtener_rol(1).estado is True
    assert service.actualizar_rol(1, RolActualizar(estado=False)).estado is False
    service.eliminar_rol(1)

    # Sad Path: no se permite consultar ni crear un rol inexistente/duplicado.
    repo.buscar_por_id.return_value = None
    with pytest.raises(ValueError, match="no existe"):
        service.obtener_rol(99)
    repo.buscar_por_nombre.return_value = role_row()
    with pytest.raises(ValueError, match="ya existe"):
        service.crear_rol(RolCrear(nombre="Usuario"))


def test_dispositivo_servicio_cubre_crud_y_errores():
    """Parte probada: Servicios de negocio restantes.
    Objetivo: verificar dispositivo servicio cubre crud y errores.
    Happy Path: verificar dispositivo servicio cubre crud y errores.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar dispositivo servicio cubre crud y errores.
    """
    db = db_mock()
    service = DispositivoServicio(db)
    service.dispositivo_repositorio = MagicMock()
    repo = service.dispositivo_repositorio
    row = device_row()
    repo.listar.return_value = [row]
    repo.buscar_por_id.return_value = row
    repo.buscar_por_usuario.return_value = [row]

    # Happy Path: se listan dispositivos, incluso filtrados por usuario, y se actualizan.
    assert service.listar_dispositivos()[0].numero_serie == "SER-1"
    assert service.listar_por_usuario(uuid4())[0].id_dispositivo == row.id_dispositivo
    assert service.actualizar_dispositivo(
        row.id_dispositivo, DispositivoActualizar(estado_conexion="offline")
    ).estado_conexion == "offline"
    service.eliminar_dispositivo(row.id_dispositivo)

    # Sad Path: el número de serie duplicado y el identificador inexistente fallan.
    repo.buscar_por_numero_serie.return_value = row
    with pytest.raises(ValueError, match="serie"):
        service.crear_dispositivo(
            DispositivoCrear(
                nombre="Gafas", numero_serie="SER-1", version_firmware="1.0",
                estado_conexion="online",
            )
        )
    repo.buscar_por_id.return_value = None
    with pytest.raises(ValueError, match="no existe"):
        service.eliminar_dispositivo(uuid4())


def test_estado_componente_servicio_cubre_listados_y_crud():
    """Parte probada: Servicios de negocio restantes.
    Objetivo: verificar estado componente servicio cubre listados y crud.
    Happy Path: verificar estado componente servicio cubre listados y crud.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar estado componente servicio cubre listados y crud.
    """
    db = db_mock()
    service = EstadoComponenteServicio(db)
    service.estado_repositorio = MagicMock()
    repo = service.estado_repositorio
    row = state_row()
    repo.listar.return_value = [row]
    repo.buscar_por_id.return_value = row
    repo.buscar_por_dispositivo.return_value = [row]
    repo.buscar_por_componente.return_value = [row]

    # Happy Path: cada filtro devuelve respuestas tipadas y el estado se actualiza.
    assert service.listar_estados()[0].estado == "ok"
    assert service.listar_por_dispositivo(row.id_dispositivo_fk)
    assert service.listar_por_componente(1)
    assert service.actualizar_estado(1, EstadoComponenteActualizar(estado="warning")).estado == "warning"
    service.eliminar_estado(1)

    # Sad Path: se informa claramente cuando el estado no existe.
    repo.buscar_por_id.return_value = None
    with pytest.raises(ValueError, match="no existe"):
        service.obtener_estado(99)


def test_telemetria_y_deteccion_servicios_validan_creacion():
    """Parte probada: Servicios de negocio restantes.
    Objetivo: verificar telemetria y deteccion servicios validan creacion.
    Happy Path: verificar telemetria y deteccion servicios validan creacion.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar telemetria y deteccion servicios validan creacion.
    """
    dispositivo_id = uuid4()

    # Happy Path: ambos servicios convierten la entidad persistida en su respuesta.
    db = db_mock()
    telemetry = TelemetriaServicio(db)
    telemetry.telemetria_repositorio = MagicMock()
    telemetry.telemetria_repositorio.crear.side_effect = lambda value: (
        setattr(value, "id_telemetria", 1),
        setattr(value, "fecha_dispositivo", datetime(2026, 1, 1)),
    )
    telemetry.telemetria_repositorio.listar.return_value = [telemetry_row()]
    assert telemetry.listar_telemetria()
    assert telemetry.crear_telemetria(
        TelemetriaCrear(
            id_dispositivo_fk=dispositivo_id, porcentaje_bateria=50,
            tiempo_restante=10, estado_conexion=True,
        )
    ).porcentaje_bateria == 50

    detection = DeteccionServicio(db)
    detection.deteccion_repositorio = MagicMock()
    detection.deteccion_repositorio.crear.side_effect = (
        lambda value: (setattr(value, "id_deteccion", 1), setattr(
            value, "fecha_deteccion", datetime(2026, 1, 1)
        ))
    )
    created = detection.crear_deteccion(
        DeteccionCrear(
            id_dispositivo_fk=dispositivo_id, tipo_objeto="persona",
            descripcion="Persona detectada", confianza=0.9,
        )
    )
    assert created.confianza == 0.9

    # Sad Path: una confianza menor al umbral nunca llega al repositorio.
    with pytest.raises(ValueError, match="confianza"):
        detection.crear_deteccion(
            DeteccionCrear(
                id_dispositivo_fk=dispositivo_id, tipo_objeto="persona",
                descripcion="Persona detectada", confianza=0.1,
            )
        )
    assert detection.deteccion_repositorio.crear.call_count == 1


def test_sesion_dispositivo_servicio_cubre_vinculos_y_errores():
    """Parte probada: Servicios de negocio restantes.
    Objetivo: verificar sesion dispositivo servicio cubre vinculos y errores.
    Happy Path: verificar sesion dispositivo servicio cubre vinculos y errores.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar sesion dispositivo servicio cubre vinculos y errores.
    """
    db = db_mock()
    service = SesionDispositivoServicio(db)
    service.repositorio = MagicMock()
    service.dispositivo_repositorio = MagicMock()
    usuario_id = uuid4()
    dispositivo_id = uuid4()
    service.dispositivo_repositorio.buscar_por_id.return_value = device_row(
        id_dispositivo=dispositivo_id
    )
    service.repositorio.buscar_activa.return_value = None

    def assign_id(value):
        value.id_sesion_dispositivo = uuid4()
        value.fecha_inicio = datetime(2026, 1, 1)
        value.fecha_fin = None
        value.activa = True

    service.repositorio.crear.side_effect = assign_id

    # Happy Path: vincular, consultar y finalizar un vínculo activo.
    created = service.vincular(usuario_id, SesionDispositivoCrear(id_dispositivo_fk=dispositivo_id))
    assert created.id_dispositivo_fk == dispositivo_id
    active = session_row(id_usuario_fk=usuario_id, id_dispositivo_fk=dispositivo_id)
    service.repositorio.buscar_activa_por_usuario.return_value = active
    assert service.obtener_activa(usuario_id).activa is True
    service.desvincular(usuario_id)
    service.repositorio.buscar_por_id.return_value = active
    service.finalizar_por_id(active.id_sesion_dispositivo)
    assert active.activa is False

    # Sad Path: no se puede vincular dos veces el mismo dispositivo.
    service.repositorio.buscar_activa.return_value = active
    with pytest.raises(ValueError, match="vinculado"):
        service.vincular(usuario_id, SesionDispositivoCrear(id_dispositivo_fk=dispositivo_id))
    service.repositorio.buscar_activa_por_usuario.return_value = None
    with pytest.raises(ValueError, match="no tiene"):
        service.obtener_activa(usuario_id)
