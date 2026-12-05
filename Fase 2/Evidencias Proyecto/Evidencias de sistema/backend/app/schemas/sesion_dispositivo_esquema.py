from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class SesionDispositivoCrear(BaseModel):
    id_dispositivo_fk: UUID


class SesionDispositivoRespuesta(BaseModel):
    id_sesion_dispositivo: UUID
    id_dispositivo_fk: UUID
    id_usuario_fk: UUID
    fecha_inicio: datetime
    fecha_fin: datetime | None
    activa: bool

    model_config = ConfigDict(from_attributes=True)


class SesionDispositivoHistoricoItem(BaseModel):
    id_sesion_dispositivo: UUID
    id_dispositivo_fk: UUID
    id_usuario_fk: UUID
    fecha_inicio: datetime
    fecha_fin: datetime | None
    activa: bool
    duracion_segundos: float | None

    model_config = ConfigDict(from_attributes=True)


class SesionDispositivoHistoricoRespuesta(BaseModel):
    sesiones: list[SesionDispositivoHistoricoItem]
    total_sesiones: int
    sesiones_finalizadas: int
    promedio_duracion_segundos: float | None