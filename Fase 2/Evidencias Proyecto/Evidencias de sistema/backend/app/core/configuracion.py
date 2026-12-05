from pydantic_settings import BaseSettings, SettingsConfigDict


class Configuracion(BaseSettings):
    """
    Configuración general de AURA Vision.

    Los valores se obtienen desde las variables
    de entorno definidas en el archivo .env.
    """

    # ---------------------------------------------------------
    # INFORMACIÓN DE LA APLICACIÓN
    # ---------------------------------------------------------

    app_nombre: str = "Aura Vision API"

    app_version: str = "1.0.0"

    app_debug: bool = True

    # ---------------------------------------------------------
    # BASE DE DATOS
    # ---------------------------------------------------------

    database_url: str

    vision_service_url: str = "http://vision-service:8001"

    confidence_threshold: float = 0.85

    # Orígenes permitidos, separados por comas. "*" permite cualquier origen.
    cors_origins: str = "*"

    cors_allow_credentials: bool = False

    # ---------------------------------------------------------
    # CORREO Y RESTABLECIMIENTO DE CONTRASEÑA
    # ---------------------------------------------------------

    emailjs_service_id: str = ""

    emailjs_user_id: str = ""

    emailjs_access_token: str = ""

    emailjs_welcome_template_id: str = ""

    emailjs_reset_template_id: str = ""

    emailjs_request_origin: str = "http://localhost"

    password_reset_expire_minutes: int = 30

    # ---------------------------------------------------------
    # JWT
    # ---------------------------------------------------------

    # Clave utilizada para firmar Access Tokens.
    jwt_secret_key: str

    # Clave independiente para Refresh Tokens.
    jwt_refresh_secret_key: str

    # Algoritmo utilizado para firmar los JWT.
    jwt_algorithm: str = "HS256"

    # Tiempo de vida del Access Token.
    access_token_expire_minutes: int = 15

    # Tiempo de vida del Refresh Token.
    refresh_token_expire_days: int = 7

    # ---------------------------------------------------------
    # CONFIGURACIÓN DE PYDANTIC
    # ---------------------------------------------------------

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    @property
    def cors_origins_list(self) -> list[str]:
        """Convierte la configuración de orígenes en la lista esperada por FastAPI."""
        return [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]


# Instancia global de configuración.
configuracion = Configuracion()