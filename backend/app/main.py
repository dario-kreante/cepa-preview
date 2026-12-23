from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.config import get_settings
from app.integrations.salutem.errors import SalutemLimiteError
from app.middleware.rate_limit import limiter
from app.routers import audit_log, auth, usuarios, ingresos, pacientes, odas, consentimientos
from app.routers import auth_sso
from app.routers import auth_saml
from app.routers import farmacos
from app.routers import ept as ept_router
from app.routers import reintegros
from app.routers import controles_medicos
from app.routers import licencias
from app.routers import auditoria
from app.agendamiento import router as agendamiento_router
from app.routers import dashboard, reporte_operativo, reporte_convenio, reporte_carga, reporte_licencias, reporte_odas, reporte_ingresos, reporte_adherencia, ventana_proceso
from app.routers import reporte_ambulatorio, reporte_farmacos_convenio
from app.routers import citas as citas_router
from app.routers import alertas as alertas_router
from app.routers import config_alertas as config_alertas_router
from app.routers import gaf_tramos as gaf_tramos_router
from app.routers import convenios as convenios_router
from app.routers import profesionales as profesionales_router
from app.routers import tareas as tareas_router
from app.routers import form_config as form_config_router
from app.routers import pdf_extract as pdf_extract_router
from app.routers import fichas_clinicas as fichas_clinicas_router
from app.routers import licencias_api as licencias_api_router
from app.routers import ingresos_estado as ingresos_estado_router
from app.routers import imed as imed_router
from app.routers import salutem_sync as salutem_sync_router
from app.routers import salutem_atenciones as salutem_atenciones_router
from app.routers import documentos_salutem as documentos_salutem_router
from app.routers.v2 import health_v2 as health_v2_router

app = FastAPI(title=get_settings().app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)


@app.exception_handler(SalutemLimiteError)
def _limite_de_salutem(_request: Request, exc: SalutemLimiteError) -> JSONResponse:
    return JSONResponse(
        status_code=503, content={"detail": str(exc)}, headers={"Retry-After": str(exc.espera_s)}
    )


app.include_router(auth.router)
app.include_router(auth_sso.router)
app.include_router(auth_saml.router)
app.include_router(usuarios.router)
app.include_router(audit_log.router)
app.include_router(ingresos.router)
app.include_router(pacientes.router)
app.include_router(odas.router)
app.include_router(consentimientos.router)
app.include_router(farmacos.router)
app.include_router(ept_router.router)
app.include_router(reintegros.router)
app.include_router(controles_medicos.router)
app.include_router(licencias.router)
app.include_router(auditoria.router)
app.include_router(agendamiento_router.router)
app.include_router(dashboard.router)
app.include_router(reporte_operativo.router)
app.include_router(reporte_convenio.router)
app.include_router(reporte_carga.router)
app.include_router(reporte_licencias.router)
app.include_router(reporte_odas.router)
app.include_router(reporte_ambulatorio.router)
app.include_router(reporte_farmacos_convenio.router)
app.include_router(reporte_ingresos.router)
app.include_router(reporte_adherencia.router)
app.include_router(ventana_proceso.router)
app.include_router(citas_router.router)
app.include_router(alertas_router.router)
app.include_router(config_alertas_router.router)
app.include_router(gaf_tramos_router.router)
app.include_router(profesionales_router.router)
app.include_router(convenios_router.router)
app.include_router(tareas_router.router)
app.include_router(form_config_router.router)
app.include_router(pdf_extract_router.router)
app.include_router(fichas_clinicas_router.router)
app.include_router(salutem_sync_router.router)
app.include_router(salutem_atenciones_router.router)
app.include_router(documentos_salutem_router.router)
app.include_router(licencias_api_router.router)
app.include_router(ingresos_estado_router.router)
app.include_router(imed_router.router)
app.include_router(health_v2_router.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
