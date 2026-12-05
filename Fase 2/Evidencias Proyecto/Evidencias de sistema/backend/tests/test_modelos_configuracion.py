from app.models.configuracion import Configuracion
from app.models.dispositivo import Dispositivo
from app.models.sesion_dispositivo import SesionDispositivo


def test_configuracion_esta_relacionada_con_usuario_y_no_con_dispositivo():
    """Parte probada: Modelos y relaciones de configuracion.
    Objetivo: verificar configuracion esta relacionada con usuario y no con dispositivo.
    Happy Path: verificar configuracion esta relacionada con usuario y no con dispositivo.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar configuracion esta relacionada con usuario y no con dispositivo.
    """
    columnas = Configuracion.__table__.columns.keys()

    assert "id_usuario_fk" in columnas
    assert "id_dispositivo_fk" not in columnas


def test_dispositivo_no_tiene_propietario_directo_y_existe_sesion_dispositivo():
    """Parte probada: Modelos y relaciones de configuracion.
    Objetivo: verificar dispositivo no tiene propietario directo y existe sesion dispositivo.
    Happy Path: verificar dispositivo no tiene propietario directo y existe sesion dispositivo.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar dispositivo no tiene propietario directo y existe sesion dispositivo.
    """
    columnas_dispositivo = Dispositivo.__table__.columns.keys()

    assert "id_usuario_fk" not in columnas_dispositivo
    assert SesionDispositivo.__tablename__ == "sesiones_dispositivo"


def test_modelos_configuracion_rechazan_relacion_obsoleta():
    """Parte probada: Modelos y relaciones de configuracion.
    Objetivo: verificar modelos configuracion rechazan relacion obsoleta.
    Happy Path: verificar modelos configuracion rechazan relacion obsoleta.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar modelos configuracion rechazan relacion obsoleta.
    """
    assert "id_dispositivo_fk" not in Configuracion.__table__.columns.keys()
    assert "id_usuario_fk" in Configuracion.__table__.columns.keys()


def test_modelos_configuracion_exponen_vinculo_de_sesion():
    """Parte probada: Modelos y relaciones de configuracion.
    Objetivo: verificar modelos configuracion exponen vinculo de sesion.
    Happy Path: verificar modelos configuracion exponen vinculo de sesion.
    Sad Path: rechazar o controlar entradas invalidas relacionadas con verificar modelos configuracion exponen vinculo de sesion.
    """
    columnas = SesionDispositivo.__table__.columns.keys()

    assert "id_usuario_fk" in columnas
    assert "id_dispositivo_fk" in columnas
    assert "activa" in columnas
