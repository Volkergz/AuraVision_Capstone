import json
import logging
from urllib import error, request

from app.core.configuracion import configuracion


logger = logging.getLogger(__name__)


def enviar_correo(
    destinatario: str,
    template_id: str,
    template_params: dict[str, str],
) -> None:
    """Envía un correo mediante la API REST oficial de EmailJS."""
    if not all(
        (
            configuracion.emailjs_service_id,
            configuracion.emailjs_user_id,
            configuracion.emailjs_access_token,
            template_id,
        )
    ):
        logger.warning(
            "Correo no enviado a %s: falta configuración de EmailJS.",
            destinatario,
        )
        return

    payload = json.dumps(
        {
            "service_id": configuracion.emailjs_service_id,
            "template_id": template_id,
            "user_id": configuracion.emailjs_user_id,
            "accessToken": configuracion.emailjs_access_token,
            "template_params": template_params,
        }
    ).encode("utf-8")
    solicitud = request.Request(
        "https://api.emailjs.com/api/v1.0/email/send",
        data=payload,
        headers={
            "Accept": "application/json, text/plain, */*",
            "Content-Type": "application/json",
            "Origin": configuracion.emailjs_request_origin,
            "Referer": f"{configuracion.emailjs_request_origin.rstrip('/')}/",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36",
        },
        method="POST",
    )
    try:
        with request.urlopen(solicitud, timeout=10) as respuesta:
            if not 200 <= respuesta.status < 300:
                raise RuntimeError(
                    f"EmailJS devolvió el estado HTTP {respuesta.status}."
                )
    except error.HTTPError as exc:
        detalle = exc.read().decode("utf-8", errors="replace")
        logger.error("EmailJS rechazó el correo: %s", detalle)
        return
    except error.URLError as exc:
        logger.error("No se pudo conectar con EmailJS: %s", exc.reason)
        return


def enviar_correo_bienvenida(destinatario: str, nombre: str) -> None:
    enviar_correo(
        destinatario,
        configuracion.emailjs_welcome_template_id,
        {
            "to_email": destinatario,
            "nombre": nombre,
        },
    )


def enviar_correo_restablecimiento(
    destinatario: str,
    nombre: str,
    codigo: str,
) -> None:
    enviar_correo(
        destinatario,
        configuracion.emailjs_reset_template_id,
        {
            "to_email": destinatario,
            "nombre": nombre,
            "verification_code": codigo,
            "expire_minutes": str(configuracion.password_reset_expire_minutes),
        },
    )
