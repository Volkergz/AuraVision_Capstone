from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.sesion import obtener_sesion
from app.schemas.autenticacion_esquema import (
    LoginRequest,
    TokenResponse,
    RefreshTokenRequest,
    RestablecimientoPasswordRequest,
    SolicitudRestablecimientoRequest,
    VerificacionCodigoRestablecimientoRequest,
    CambioPasswordRequest,
)
from app.schemas.usuario_esquema import (
    UsuarioRegistro,
    UsuarioPerfilActualizacion,
    UsuarioRespuesta,
)
from app.services.autenticacion_servicio import (
    AutenticacionServicio,
)
from app.services.usuario_servicio import UsuarioServicio
from app.core.dependencias import obtener_usuario_actual


# =========================================================
# ROUTER
# =========================================================

router = APIRouter(
    prefix="/auth",
    tags=["Autenticación"],
)


# =========================================================
# REGISTRO
# =========================================================

@router.post(
    "/register",
    response_model=UsuarioRespuesta,
    status_code=status.HTTP_201_CREATED,
)
def registrar_usuario(
    datos: UsuarioRegistro,
    db: Session = Depends(obtener_sesion),
):
    """
    Registra un nuevo usuario.

    Flujo:

        Request
           ↓
        Pydantic
           ↓
        Service
           ↓
        Repository
           ↓
        PostgreSQL
    """

    servicio = AutenticacionServicio(db)

    try:

        usuario = servicio.registrar(datos)

        return usuario

    except ValueError as error:

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        )

# =========================================================
# RESTABLECIMIENTO DE CONTRASEÑA
# =========================================================

@router.post("/forgot-password")
def solicitar_restablecimiento(
    datos: SolicitudRestablecimientoRequest,
    db: Session = Depends(obtener_sesion),
):
    servicio = AutenticacionServicio(db)
    servicio.solicitar_restablecimiento(str(datos.email))
    return {
        "message": (
            "Si el correo está registrado, recibirás un código "
            "para restablecer tu contraseña."
        )
    }


@router.post("/verify-reset-code")
def verificar_codigo_restablecimiento(
    datos: VerificacionCodigoRestablecimientoRequest,
    db: Session = Depends(obtener_sesion),
):
    servicio = AutenticacionServicio(db)
    try:
        reset_token = servicio.verificar_codigo_restablecimiento(
            str(datos.email),
            datos.code,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )
    return {
        "reset_token": reset_token,
        "message": "Código validado. Ya puedes establecer una nueva contraseña.",
    }


@router.post("/reset-password")
def restablecer_password(
    datos: RestablecimientoPasswordRequest,
    db: Session = Depends(obtener_sesion),
):
    servicio = AutenticacionServicio(db)
    try:
        servicio.restablecer_password(
            str(datos.email),
            datos.reset_token,
            datos.password,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )
    return {"message": "La contraseña fue restablecida correctamente."}


@router.post("/change-password", status_code=status.HTTP_204_NO_CONTENT)
def cambiar_password(
    datos: CambioPasswordRequest,
    usuario=Depends(obtener_usuario_actual),
    db: Session = Depends(obtener_sesion),
):
    servicio = AutenticacionServicio(db)
    try:
        servicio.cambiar_password(
            usuario.id_usuario,
            datos.password_actual,
            datos.password_nueva,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )
    return None


# =========================================================
# LOGIN
# =========================================================

@router.post(
    "/login",
    response_model=TokenResponse,
)
def iniciar_sesion(
    datos: LoginRequest,
    db: Session = Depends(obtener_sesion),
):
    """
    Autentica un usuario y genera:

        - Access Token
        - Refresh Token

    Además crea una sesión en PostgreSQL.
    """

    servicio = AutenticacionServicio(db)

    try:

        tokens = servicio.iniciar_sesion(
            datos
        )

        return tokens

    except ValueError as error:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(error),
            headers={
                "WWW-Authenticate": "Bearer"
            },
        )


@router.post(
    "/admin-login",
    response_model=TokenResponse,
)
def iniciar_sesion_administrador(
    datos: LoginRequest,
    db: Session = Depends(obtener_sesion),
):
    """Autentica exclusivamente usuarios con el rol Administrador."""
    servicio = AutenticacionServicio(db)

    try:
        return servicio.iniciar_sesion(
            datos,
            solo_administrador=True,
        )
    except ValueError as error:
        if str(error) == "Se requieren permisos de administrador.":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=str(error),
            )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(error),
            headers={"WWW-Authenticate": "Bearer"},
        )


# =========================================================
# REFRESH TOKEN
# =========================================================

@router.post(
    "/refresh",
    response_model=TokenResponse,
)
def refrescar_token(
    datos: RefreshTokenRequest,
    db: Session = Depends(obtener_sesion),
):
    """
    Renueva los tokens utilizando un Refresh Token válido.

    El Refresh Token anterior queda invalidado
    mediante rotación de sesión.
    """

    servicio = AutenticacionServicio(db)

    try:

        tokens = servicio.refrescar_sesion(
            datos.refresh_token
        )

        return tokens

    except ValueError as error:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(error),
        )

# =========================================================
# LOGOUT
# =========================================================

@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
)
def cerrar_sesion(
    datos: RefreshTokenRequest,
    db: Session = Depends(obtener_sesion),
):
    """
    Cierra la sesión actual.

    El Refresh Token se utiliza para localizar
    la sesión correspondiente y revocarla.
    """

    servicio = AutenticacionServicio(db)

    try:

        servicio.cerrar_sesion(
            datos.refresh_token
        )

    except ValueError as error:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(error),
        )

    return None

# =========================================================
# USUARIO ACTUAL
# =========================================================

@router.get(
    "/me",
    response_model=UsuarioRespuesta,
)
def obtener_usuario_actual_endpoint(
    usuario = Depends(obtener_usuario_actual),
):
    """
    Devuelve la información del usuario autenticado.

    Este endpoint requiere un Access Token válido.
    """

    return usuario


# =========================================================
# ACTUALIZAR PERFIL
# =========================================================

@router.put(
    "/me",
    response_model=UsuarioRespuesta,
)
def actualizar_perfil_usuario_actual(
    datos: UsuarioPerfilActualizacion,
    usuario = Depends(obtener_usuario_actual),
    db: Session = Depends(obtener_sesion),
):
    """
    Permite que el usuario autenticado actualice solo su propio perfil.
    """

    servicio = UsuarioServicio(db)

    try:

        return servicio.actualizar_perfil(
            usuario.id_usuario,
            datos,
        )

    except ValueError as error:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )