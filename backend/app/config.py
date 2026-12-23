import unicodedata
from datetime import date
from functools import lru_cache
from typing import Literal
from urllib.parse import urlsplit

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def clave_especialidad(nombre: object) -> str:
    """Clave para comparar nombres de especialidad de SALUTEM: sin tildes, en minúsculas
    y con los espacios colapsados ("Evaluación  médica" == "evaluacion medica")."""
    base = unicodedata.normalize("NFD", str(nombre or ""))
    sin_tildes = "".join(c for c in base if unicodedata.category(c) != "Mn")
    return " ".join(sin_tildes.casefold().split())


def _claves_especialidad(lista: str) -> frozenset[str]:
    return frozenset(clave for x in lista.split(",") if (clave := clave_especialidad(x)))


class Settings(BaseSettings):
    """Configuración de la aplicación. El motor de BD se elige solo aquí, vía DATABASE_URL."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://cepa:cepa@localhost:5432/cepa"
    app_name: str = "Sistema CEPA API"

    @field_validator("database_url")
    @classmethod
    def _normalizar_driver(cls, v: str) -> str:
        """Los PaaS (Render/Railway/Fly/Heroku) entregan DATABASE_URL como
        ``postgres://`` o ``postgresql://`` sin driver. SQLAlchemy 2.0 necesita el
        driver explícito; normalizamos a psycopg v3 sin tocar el resto de la URL.
        Las URLs de Oracle (``oracle+oracledb://``) u otras con driver se dejan tal cual.
        """
        if v.startswith("postgres://"):
            v = "postgresql://" + v[len("postgres://"):]
        if v.startswith("postgresql://"):
            v = "postgresql+psycopg://" + v[len("postgresql://"):]
        return v

    # --- Cliente Oracle en modo Thick ---
    # El usuario institucional de UTalca (utcepa01) tiene un verificador de contraseña
    # 0x939, que el modo Thin de python-oracledb no sabe negociar (DPY-3015). Apuntando
    # esta variable al Instant Client se activa el modo Thick, que sí lo soporta.
    # Vacío = modo Thin (por defecto; suficiente para PostgreSQL y para Oracle con
    # verificadores soportados). El directorio debe estar además en LD_LIBRARY_PATH.
    oracle_client_lib_dir: str = ""

    # --- SSO SAML institucional (IdP de UTalca) ---
    # `saml_idp_cert` vacío deja el SP fail-closed: sin certificado no se puede
    # verificar la firma de la aserción, así que el ACS no autentica a nadie.
    saml_sp_entity_id: str = "https://sige-cepa.utalca.cl/saml/metadata"
    saml_sp_acs_url: str = "https://sige-cepa.utalca.cl/api/v1/auth/saml/acs"
    saml_idp_cert: str = ""
    # A dónde vuelve el navegador tras el ACS, con el código de un solo uso.
    frontend_url: str = "http://localhost:5173"

    # --- Entorno de despliegue ---
    # Decide qué atajos de desarrollo se respetan. El valor por defecto es "prod"
    # a propósito: olvidar configurarlo nunca debe abrir nada.
    entorno: Literal["dev", "qa", "prod"] = "prod"

    # --- Acceso UTalca vía huemul (wrapper de SSO institucional) ---
    # huemul devuelve ?id=<RUT>&v=<ticket>, pero `v` es la constante "1": sin validar
    # el token contra UTalca, cualquiera puede escribir el RUT de otra persona.
    #   deshabilitado  -> el callback no autentica a nadie (por defecto)
    #   sin_verificar  -> confía en el RUT; SOLO se respeta con entorno=dev
    #   token          -> exige validar el token contra UTalca (pendiente de DTI)
    sso_huemul_modo: Literal["deshabilitado", "sin_verificar", "token"] = "deshabilitado"
    sso_huemul_login_url: str = "https://huemul.utalca.cl/sso/login.php"
    # URL pública del callback del backend: huemul devuelve el navegador aquí.
    sso_huemul_callback_url: str = "http://localhost:8000/api/v1/auth/sso/callback"

    # --- Autenticación / JWT (EPIC-00, parametrizable; D13) ---
    jwt_secret: str = "cambiar-en-produccion-secreto-jwt-cepa"
    jwt_algorithm: str = "HS256"
    access_token_expira_min: int = 15
    refresh_token_expira_min: int = 60 * 24 * 7  # 7 días

    # --- Bloqueo por intentos fallidos (CEPA-001 RN-3) ---
    login_max_intentos: int = 5
    login_bloqueo_minutos: int = 15

    # --- SMTP para alertas (CEPA-102, D12). Opcionales — si smtp_host está vacío,
    # los correos quedan desactivados y la alerta in-app sigue funcionando (PA6). ---
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_use_tls: bool = True
    smtp_from_addr: str = "cepa-alertas@utalca.cl"

    # --- Rate limiting (CEPA-120 RN-4) ---
    rate_limit_per_minute: int = 60

    # --- Integración SALUTEM (D12, solo lectura) ---
    # La empresa va en la RUTA, no como parámetro: .../salutem/{empresa}/personas
    # Vacíos = integración deshabilitada; la fábrica devuelve el stub y no se
    # sale a la red (fail-closed, mismo criterio que SMTP y SAML).
    salutem_base_url: str = "https://qa.salutem.cl/api/integraciones/salutem"
    salutem_empresa: str = ""
    salutem_api_key: str = ""
    salutem_timeout_s: float = 30.0
    # WA-01 (01-12-2026): carpeta «biblioteca clínica» de la biblioteca de SALUTEM. Con id, se
    # pide solo esa carpeta; sin id, se reconoce por nombre (fragmento, sin tildes).
    salutem_directorio_biblioteca_id: int | None = None
    salutem_directorio_biblioteca_nombre: str = "biblioteca"

    # --- Sync SALUTEM (fase 1, solo lectura) ---
    # Apagado por defecto: el cron puede quedar instalado sin que nada salga a la red.
    salutem_sync_habilitado: bool = False
    # Límites de uso de SALUTEM (anexo de FabricApp, 22-12-2026; ver integrations/salutem/
    # limites.py). Sin definir = se aplican siempre, salvo contra SALUTEM QA.
    salutem_limites: bool | None = None
    # Turnos compartidos entre la API y el cron. Vacío = logs/salutem-limites.json, junto a
    # backend/. No usar /tmp: en PROD systemd le da a la API un /tmp privado.
    salutem_limites_archivo: str = ""
    # Tope general, además de los límites por tipo de consulta.
    salutem_sync_llamadas_por_seg: float = 2.0
    # La carga inicial se detiene tras esta cantidad de días seguidos sin citas.
    salutem_backfill_dias_vacios: int = 365
    # Vacío = log a stderr. En la VM: ~/sige-cepa/logs/salutem-sync.log
    salutem_sync_log: str = ""
    # Log del job de alertas (COMP-2609-06). Vacío = solo consola.
    # En la VM: ~/sige-cepa/logs/alertas-job.log
    alertas_job_log: str = ""
    # IDs de persona SALUTEM separados por coma. Vacío = todas. Con valor, el sync solo
    # copia a esas personas: SALUTEM QA trae identidades reales y mientras se valida
    # hay que limitarse a los pacientes de prueba.
    salutem_sync_personas_permitidas: str = ""
    # Producción (16-12-2026): los pacientes de prueba del CEPA en SALUTEM son las personas
    # "SIN IDENTIFICACION" (identificación sin_id_<n>); los reales traen RUT, RUT provisorio
    # o pasaporte. Con true, sus citas y atenciones no se copian y nunca reciben paciente en
    # el SIGE, así no cuentan en los indicadores. En QA va en false: ahí se prueba con ellos.
    salutem_excluir_sin_identificacion: bool = False
    # Especialidades de SALUTEM cuya atención "Atendido" es un control médico del CEPA,
    # separadas por coma (sin distinguir mayúsculas ni tildes). Por defecto, todas las
    # categorías de atención médica/psiquiátrica que UTalca pidió ver en Controles (QA-002,
    # 22-10-2026); quedan fuera las psicológicas, administrativas, Uclínica y enfermería.
    salutem_especialidades_control: str = (
        "Médico/a,Médico/a AT,Primera consulta médica AT,Primera consulta médica EP,"
        "Psiquiatría,Evaluación médica,Evaluación médica AT,Evaluación médica EP,"
        "Evaluación médica PIPT,Evaluación psiquiátrica,Consultoría Psiquiátrica"
    )
    # Otras especialidades médicas cuya atención no es control pero alerta si el médico
    # emitió una licencia o una receta, separadas por coma. Una especialidad que también
    # está en SALUTEM_ESPECIALIDADES_CONTROL cuenta como control (la alerta va al control).
    # Con el default de control actual estas dos ya son control; se mantienen por si un
    # .env reduce SALUTEM_ESPECIALIDADES_CONTROL.
    salutem_especialidades_alerta: str = "Evaluación médica,Evaluación psiquiátrica"
    # Fecha ISO (AAAA-MM-DD): las personas atendidas en SALUTEM desde ese día y sin paciente
    # en el SIGE reciben un paciente borrador pendiente de folio. Vacía = no se crean.
    salutem_borradores_desde: str = ""
    # Fase 2 (cita desde SALUTEM): fecha ISO desde la que se sincronizan las citas de SALUTEM.
    citas_salutem_desde: str = "2026-01-01"
    # Especialidades de SALUTEM que entran a los reportes de citas, separadas por coma (sin
    # distinguir mayúsculas). Vacía = todas.
    citas_especialidades_reportes: str = ""

    # --- IMED feature flag (CEPA-122, P2, PA5) ---
    imed_enabled: bool = False

    # --- CORS (integración frontend) ---
    cors_origins: str = "http://localhost:5173,http://localhost:4173,https://cepa-preview.vercel.app"

    @property
    def salutem_sync_personas_permitidas_ids(self) -> frozenset[int]:
        return frozenset(
            int(x) for x in self.salutem_sync_personas_permitidas.split(",") if x.strip()
        )

    @property
    def salutem_especialidades_control_set(self) -> frozenset[str]:
        """Claves normalizadas (ver `clave_especialidad`)."""
        return _claves_especialidad(self.salutem_especialidades_control)

    @property
    def salutem_especialidades_alerta_set(self) -> frozenset[str]:
        """Claves normalizadas (ver `clave_especialidad`)."""
        return _claves_especialidad(self.salutem_especialidades_alerta)

    @property
    def salutem_limites_activos(self) -> bool:
        if self.salutem_limites is not None:
            return self.salutem_limites
        return urlsplit(self.salutem_base_url).hostname != "qa.salutem.cl"

    @property
    def salutem_borradores_desde_fecha(self) -> date | None:
        """La fecha de corte; None si está vacía. ValueError si no es AAAA-MM-DD."""
        valor = self.salutem_borradores_desde.strip()
        if not valor:
            return None
        try:
            return date.fromisoformat(valor)
        except ValueError:
            raise ValueError(
                f"SALUTEM_BORRADORES_DESDE inválida: {self.salutem_borradores_desde!r} (se espera AAAA-MM-DD)"
            ) from None

    @property
    def citas_salutem_desde_fecha(self) -> date:
        """La fecha de corte de citas SALUTEM. ValueError si no es AAAA-MM-DD."""
        valor = self.citas_salutem_desde.strip()
        try:
            return date.fromisoformat(valor)
        except ValueError:
            raise ValueError(
                f"CITAS_SALUTEM_DESDE inválida: {self.citas_salutem_desde!r} (se espera AAAA-MM-DD)"
            ) from None

    @property
    def citas_especialidades_reportes_set(self) -> frozenset[str]:
        return frozenset(
            x.strip().casefold() for x in self.citas_especialidades_reportes.split(",") if x.strip()
        )

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
