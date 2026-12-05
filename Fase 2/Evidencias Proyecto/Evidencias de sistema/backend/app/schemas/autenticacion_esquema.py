from pydantic import BaseModel, EmailStr, Field, field_validator


def validar_password_segura(password: str) -> str:
    if not any(caracter.isupper() for caracter in password):
        raise ValueError("La contraseña debe contener al menos una mayúscula")
    if not any(caracter.islower() for caracter in password):
        raise ValueError("La contraseña debe contener al menos una minúscula")
    if not any(caracter.isdigit() for caracter in password):
        raise ValueError("La contraseña debe contener al menos un número")
    if not any(not caracter.isalnum() for caracter in password):
        raise ValueError(
            "La contraseña debe contener al menos un carácter especial"
        )
    return password


class LoginRequest(BaseModel):
    """
    Datos necesarios para iniciar sesión.

    El usuario proporciona únicamente:
    - email
    - password
    """

    email: EmailStr = Field(
        ...,
        description="Correo electrónico",
    )

    password: str = Field(
        ...,
        min_length=1,
        max_length=280,
        description="Contraseña",
    )


class TokenResponse(BaseModel):
    """
    Respuesta generada después de una autenticación
    exitosa.

    Contiene los tokens necesarios para mantener
    la sesión del usuario.
    """

    access_token: str

    refresh_token: str

    token_type: str = "bearer"


class RefreshTokenRequest(BaseModel):
    """
    Datos necesarios para renovar una sesión.

    El Refresh Token nunca debe ser enviado como parte
    de la URL. Se envía dentro del body de la petición.
    """

    refresh_token: str = Field(
        min_length=1,
        max_length=2048,
    )


class SolicitudRestablecimientoRequest(BaseModel):
    email: EmailStr


class VerificacionCodigoRestablecimientoRequest(BaseModel):
    email: EmailStr

    code: str = Field(
        min_length=6,
        max_length=6,
        pattern=r"^\d{6}$",
    )


class RestablecimientoPasswordRequest(BaseModel):
    email: EmailStr

    reset_token: str = Field(min_length=1, max_length=512)

    password: str = Field(min_length=8, max_length=20)

    @field_validator("password")
    @classmethod
    def validar_password(cls, password: str) -> str:
        return validar_password_segura(password)


class CambioPasswordRequest(BaseModel):
    password_actual: str = Field(min_length=1, max_length=280)

    password_nueva: str = Field(min_length=8, max_length=20)

    @field_validator("password_nueva")
    @classmethod
    def validar_password(cls, password: str) -> str:
        return validar_password_segura(password)