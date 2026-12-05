from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.sesion_dispositivo import SesionDispositivo
from app.repositories.dispositivo_repositorio import DispositivoRepositorio
from app.repositories.sesion_dispositivo_repositorio import SesionDispositivoRepositorio
from app.schemas.sesion_dispositivo_esquema import (
    SesionDispositivoCrear,
    SesionDispositivoHistoricoItem,
    SesionDispositivoHistoricoRespuesta,
    SesionDispositivoRespuesta,
)


class SesionDispositivoServicio:
    """Gestiona el vínculo activo entre un usuario y un dispositivo."""

    def __init__(self, db: Session):
        self.db = db
        self.repositorio = SesionDispositivoRepositorio(db)
        self.dispositivo_repositorio = DispositivoRepositorio(db)

    def vincular(
        self,
        usuario_id: UUID,
        datos: SesionDispositivoCrear,
    ) -> SesionDispositivoRespuesta:
        dispositivo = self.dispositivo_repositorio.buscar_por_id(
            datos.id_dispositivo_fk,
        )
        if not dispositivo:
            raise ValueError("El dispositivo no existe.")

        if self.repositorio.buscar_activa(usuario_id, datos.id_dispositivo_fk):
            raise ValueError("El dispositivo ya está vinculado a este usuario.")

        sesion = SesionDispositivo(
            id_dispositivo_fk=datos.id_dispositivo_fk,
            id_usuario_fk=usuario_id,
        )

        try:
            self.repositorio.crear(sesion)
            self.db.commit()
            return SesionDispositivoRespuesta.model_validate(sesion)
        except Exception:
            self.db.rollback()
            raise

    def reiniciar(
        self,
        usuario_id: UUID,
        datos: SesionDispositivoCrear,
    ) -> SesionDispositivoRespuesta:
        dispositivo = self.dispositivo_repositorio.buscar_por_id(
            datos.id_dispositivo_fk,
        )
        if not dispositivo:
            raise ValueError("El dispositivo no existe.")

        sesion_actual = self.repositorio.buscar_activa_por_usuario(usuario_id)
        if sesion_actual:
            sesion_actual.activa = False
            sesion_actual.fecha_fin = datetime.now(timezone.utc)

        sesion = SesionDispositivo(
            id_dispositivo_fk=datos.id_dispositivo_fk,
            id_usuario_fk=usuario_id,
        )

        try:
            self.repositorio.crear(sesion)
            self.db.commit()
            return SesionDispositivoRespuesta.model_validate(sesion)
        except Exception:
            self.db.rollback()
            raise

    def finalizar_por_id(self, sesion_id: UUID) -> None:
        sesion = self.repositorio.buscar_por_id(sesion_id)
        if not sesion or not sesion.activa:
            return

        sesion.activa = False
        sesion.fecha_fin = datetime.now(timezone.utc)

        try:
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

    def obtener_activa(self, usuario_id: UUID) -> SesionDispositivoRespuesta:
        sesion = self.repositorio.buscar_activa_por_usuario(usuario_id)
        if not sesion:
            raise ValueError("El usuario no tiene un dispositivo vinculado.")
        return SesionDispositivoRespuesta.model_validate(sesion)

    def obtener_historico(
        self,
        usuario_id: UUID | None = None,
        dispositivo_id: UUID | None = None,
    ) -> SesionDispositivoHistoricoRespuesta:
        sesiones = self.repositorio.listar_historico(
            usuario_id=usuario_id,
            dispositivo_id=dispositivo_id,
        )
        duraciones = [
            (sesion.fecha_fin - sesion.fecha_inicio).total_seconds()
            for sesion in sesiones
            if sesion.fecha_fin is not None
        ]
        items = [
            SesionDispositivoHistoricoItem(
                id_sesion_dispositivo=sesion.id_sesion_dispositivo,
                id_dispositivo_fk=sesion.id_dispositivo_fk,
                id_usuario_fk=sesion.id_usuario_fk,
                fecha_inicio=sesion.fecha_inicio,
                fecha_fin=sesion.fecha_fin,
                activa=sesion.activa,
                duracion_segundos=(
                    (sesion.fecha_fin - sesion.fecha_inicio).total_seconds()
                    if sesion.fecha_fin is not None
                    else None
                ),
            )
            for sesion in sesiones
        ]

        return SesionDispositivoHistoricoRespuesta(
            sesiones=items,
            total_sesiones=len(sesiones),
            sesiones_finalizadas=len(duraciones),
            promedio_duracion_segundos=(
                sum(duraciones) / len(duraciones)
                if duraciones
                else None
            ),
        )

    def desvincular(self, usuario_id: UUID) -> None:
        sesion = self.repositorio.buscar_activa_por_usuario(usuario_id)
        if not sesion:
            raise ValueError("El usuario no tiene un dispositivo vinculado.")

        sesion.activa = False
        sesion.fecha_fin = datetime.now(timezone.utc)

        try:
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise