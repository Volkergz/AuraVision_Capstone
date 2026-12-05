from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.rutas import router
from app.core.configuracion import configuracion


# =========================================================
# AURA VISION API
# =========================================================

app = FastAPI(
    title="Aura Vision API",
    description="API de autenticación y gestión de Aura Vision",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=configuracion.cors_origins_list,
    allow_credentials=configuracion.cors_allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =========================================================
# RUTAS
# =========================================================

app.include_router(router)


# =========================================================
# HEALTH CHECK
# =========================================================

@app.get(
    "/",
    tags=["Sistema"],
)
def health_check():
    """
    Endpoint básico para comprobar que la API
    está funcionando.
    """

    return {
        "message": "AURA Vision API funcionando",
    }