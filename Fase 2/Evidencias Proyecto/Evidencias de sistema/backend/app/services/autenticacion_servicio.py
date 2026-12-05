import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.configuracion import configuracion
from app.core.seguridad import (
    crear_access_token,
    crear_refresh_token,
    generar_password_hash,
    generar_refresh_token_hash,
    verificar_password,
    verificar_refresh_token,
)
from app.services.correo_servicio import (
    enviar_correo_bienvenida,
    enviar_correo_restablecimiento,
)
from app.models.configuracion import Configuracion
from app.models.rol import Rol
from app.models.sesion import Sesion
from app.models.usuario import Usuario
from app.repositories.sesion_repositorio import SesionRepositorio
from app.repositories.rol_repositorio import RolRepositorio
from app.repositories.usuario_repositorio import UsuarioRepositorio
from app.schemas.autenticacion_esquema import (
    LoginRequest,
    TokenResponse,
)
from app.schemas.usuario_esquema import (
    UsuarioRegistro,
    UsuarioRespuesta,
)


class AutenticacionServicio:
    """
    Contiene la lógica de negocio relacionada
    con autenticación y sesiones.

    Esta clase NO maneja HTTP directamente.
    """

    def __init__(self, db: Session):
        self.db = db
        self.usuario_repositorio = UsuarioRepositorio(db)
        self.sesion_repositorio = SesionRepositorio(db)
        self.rol_repositorio = RolRepositorio(db)

    # =========================================================
    # REGISTRO
    # =========================================================

    def registrar(
        self,
        datos: UsuarioRegistro,
    ) -> UsuarioRespuesta:
        """
        Registra un nuevo usuario.
        """

        usuario_existente = self.usuario_repositorio.buscar_por_email(
            datos.email,
        )

        if usuario_existente:
            raise ValueError(
                "El correo electrónico ya está registrado."
            )

        rol_usuario = self.rol_repositorio.buscar_por_nombre("Usuario")
        if not rol_usuario or not rol_usuario.estado:
            raise ValueError(
                "El rol Usuario no está disponible para registrar usuarios."
            )

        password_hash = generar_password_hash(datos.password)

        usuario = Usuario(
            id_rol_fk=rol_usuario.id_rol,
            nombre=datos.nombre,
            apellido=datos.apellido,
            fecha_nacimiento=datos.fecha_nacimiento,
            email=datos.email,
            password_hash=password_hash,
            estado=True,
        )

        try:
            self.usuario_repositorio.crear(usuario)
            self.db.flush()

            configuracion_predeterminada = Configuracion(
                id_usuario_fk=usuario.id_usuario,
                volumen=100,
                auto_conexion=False,
            )

            self.db.add(configuracion_predeterminada)
            self.db.flush()
            self.db.commit()

            respuesta = UsuarioRespuesta.model_validate(usuario)

        except Exception:
            self.db.rollback()
            raise

        enviar_correo_bienvenida(usuario.email, usuario.nombre)
        return respuesta

    def solicitar_restablecimiento(self, email: str) -> None:
        usuario = self.usuario_repositorio.buscar_por_email(email)
        if not usuario or not usuario.estado:
            return

        codigo = f"{secrets.randbelow(1_000_000):06d}"
        usuario.password_reset_token_hash = generar_refresh_token_hash(codigo)
        usuario.password_reset_expires_at = datetime.now(timezone.utc) + timedelta(
            minutes=configuracion.password_reset_expire_minutes
        )
        usuario.password_reset_verified_token_hash = None
        usuario.password_reset_verified_expires_at = None
        self.db.commit()
        enviar_correo_restablecimiento(usuario.email, usuario.nombre, codigo)

    def verificar_codigo_restablecimiento(self, email: str, codigo: str) -> str:
        usuario = self.usuario_repositorio.buscar_por_email(email)
        ahora = datetime.now(timezone.utc)
        if not usuario or not usuario.password_reset_token_hash:
            raise ValueError("El código es inválido o expiró.")
        if not usuario.password_reset_expires_at:
            raise ValueError("El código es inválido o expiró.")

        expiracion = usuario.password_reset_expires_at
        if expiracion.tzinfo is None:
            expiracion = expiracion.replace(tzinfo=timezone.utc)
        if expiracion <= ahora or not verificar_refresh_token(
            codigo,
            usuario.password_reset_token_hash,
        ):
            raise ValueError("El código es inválido o expiró.")

        reset_token = secrets.token_urlsafe(32)
        usuario.password_reset_token_hash = None
        usuario.password_reset_expires_at = None
        usuario.password_reset_verified_token_hash = generar_refresh_token_hash(
            reset_token
        )
        usuario.password_reset_verified_expires_at = ahora + timedelta(
            minutes=configuracion.password_reset_expire_minutes
        )
        self.db.commit()
        return reset_token

    def restablecer_password(
        self,
        email: str,
        reset_token: str,
        password: str,
    ) -> None:
        usuario = self.usuario_repositorio.buscar_por_email(email)
        ahora = datetime.now(timezone.utc)
        if not usuario or not usuario.password_reset_verified_token_hash:
            raise ValueError("La autorización es inválida o expiró.")
        if not usuario.password_reset_verified_expires_at:
            raise ValueError("La autorización es inválida o expiró.")

        expiracion = usuario.password_reset_verified_expires_at
        if expiracion.tzinfo is None:
            expiracion = expiracion.replace(tzinfo=timezone.utc)
        if expiracion <= ahora or not verificar_refresh_token(
            reset_token,
            usuario.password_reset_verified_token_hash,
        ):
            raise ValueError("La autorización es inválida o expiró.")

        usuario.password_hash = generar_password_hash(password)
        usuario.password_reset_verified_token_hash = None
        usuario.password_reset_verified_expires_at = None
        for sesion in self.sesion_repositorio.buscar_sesiones_activas():
            if sesion.id_usuario_fk == usuario.id_usuario:
                self.sesion_repositorio.revocar(sesion)
        self.db.commit()

    def cambiar_password(
        self,
        usuario_id,
        password_actual: str,
        password_nueva: str,
    ) -> None:
        usuario = self.usuario_repositorio.buscar_por_id(usuario_id)
        if not usuario:
            raise ValueError("El usuario no existe.")

        if not verificar_password(password_actual, usuario.password_hash):
            raise ValueError("La contraseña actual es incorrecta.")

        if password_actual == password_nueva:
            raise ValueError(
                "La nueva contraseña debe ser diferente a la actual."
            )

        usuario.password_hash = generar_password_hash(password_nueva)
        for sesion in self.sesion_repositorio.buscar_sesiones_activas():
            if sesion.id_usuario_fk == usuario.id_usuario:
                self.sesion_repositorio.revocar(sesion)
        self.db.commit()

    # =========================================================
    # LOGIN
    # =========================================================

    def iniciar_sesion(
        self,
        datos: LoginRequest,
        solo_administrador: bool = False,
    ) -> TokenResponse:
        """
        Autentica un usuario y crea una nueva sesión.
        """

        usuario = self.usuario_repositorio.buscar_por_email(
            datos.email,
        )

        if not usuario:
            raise ValueError(
                "Credenciales incorrectas."
            )

        if not usuario.estado:
            raise ValueError(
                "La cuenta se encuentra desactivada."
            )

        if not verificar_password(
            datos.password,
            usuario.password_hash,
        ):
            raise ValueError(
                "Credenciales incorrectas."
            )

        if solo_administrador:
            rol = self.db.query(Rol).filter(
                Rol.id_rol == usuario.id_rol_fk,
            ).first()
            if not rol or not rol.estado or rol.nombre.lower() != "administrador":
                raise ValueError(
                    "Se requieren permisos de administrador."
                )

        try:
            ahora = datetime.now(timezone.utc)
            fecha_expiracion = ahora + timedelta(
                days=configuracion.refresh_token_expire_days,
            )

            sesion = Sesion(
                id_usuario_fk=usuario.id_usuario,
                token_hash="PENDIENTE",
                fecha_expiracion=fecha_expiracion,
                ultimo_acceso=ahora,
            )

            self.sesion_repositorio.crear(sesion)

            access_token = crear_access_token(
                usuario_id=usuario.id_usuario,
                sesion_id=sesion.id_sesion,
            )

            refresh_token = crear_refresh_token(
                usuario_id=usuario.id_usuario,
                sesion_id=sesion.id_sesion,
            )

            sesion.token_hash = generar_refresh_token_hash(
                refresh_token,
            )

            self.db.flush()
            self.db.commit()

            return TokenResponse(
                access_token=access_token,
                refresh_token=refresh_token,
                token_type="bearer",
            )

        except Exception:
            self.db.rollback()
            raise

    # =========================================================
    # REFRESCAR SESIÓN
    # =========================================================

    def refrescar_sesion(
        self,
        refresh_token: str,
    ) -> TokenResponse:
        """
        Renueva una sesión utilizando un Refresh Token válido.
        """

        sesiones = self.sesion_repositorio.buscar_sesiones_activas()
        sesion_encontrada = None

        for sesion in sesiones:
            if verificar_refresh_token(
                refresh_token,
                sesion.token_hash,
            ):
                sesion_encontrada = sesion
                break

        if not sesion_encontrada:
            raise ValueError(
                "Refresh Token inválido o expirado."
            )

        try:
            usuario = self.usuario_repositorio.buscar_por_id(
                sesion_encontrada.id_usuario_fk,
            )

            if not usuario:
                raise ValueError(
                    "El usuario asociado a la sesión no existe."
                )

            if not usuario.estado:
                raise ValueError(
                    "La cuenta se encuentra desactivada."
                )

            self.sesion_repositorio.revocar(sesion_encontrada)

            ahora = datetime.now(timezone.utc)
            fecha_expiracion = ahora + timedelta(
                days=configuracion.refresh_token_expire_days,
            )

            nueva_sesion = Sesion(
                id_usuario_fk=usuario.id_usuario,
                token_hash="PENDIENTE",
                fecha_expiracion=fecha_expiracion,
                ultimo_acceso=ahora,
            )

            self.sesion_repositorio.crear(nueva_sesion)

            nuevo_access_token = crear_access_token(
                usuario_id=usuario.id_usuario,
                sesion_id=nueva_sesion.id_sesion,
            )

            nuevo_refresh_token = crear_refresh_token(
                usuario_id=usuario.id_usuario,
                sesion_id=nueva_sesion.id_sesion,
            )

            nueva_sesion.token_hash = generar_refresh_token_hash(
                nuevo_refresh_token,
            )

            self.db.flush()
            self.db.commit()

            return TokenResponse(
                access_token=nuevo_access_token,
                refresh_token=nuevo_refresh_token,
                token_type="bearer",
            )

        except Exception:
            self.db.rollback()
            raise

    # =====================================================
    # CERRAR SESIÓN
    # =====================================================

    def cerrar_sesion(
        self,
        refresh_token: str,
    ) -> None:
        """
        Cierra una sesión existente.
        """

        sesiones = self.sesion_repositorio.buscar_sesiones_activas()
        sesion_encontrada = None

        for sesion in sesiones:
            if verificar_refresh_token(
                refresh_token,
                sesion.token_hash,
            ):
                sesion_encontrada = sesion
                break

        if not sesion_encontrada:
            raise ValueError(
                "Refresh Token inválido o sesión no encontrada."
            )

        try:
            self.sesion_repositorio.revocar(sesion_encontrada)
            self.db.commit()

        except Exception:
            self.db.rollback()
            raise