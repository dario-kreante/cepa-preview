from app.models.audit_log import AuditLog  # noqa: F401
from app.models.usuario import Usuario  # noqa: F401
from app.models.paciente import Paciente  # noqa: F401
from app.models.ingreso import Ingreso  # noqa: F401
from app.models.ingreso_cierre import HistorialCierre  # noqa: F401
from app.models.folio_seq import FolioSeq  # noqa: F401
from app.models.plazo_programa import PlazoPrograma  # noqa: F401
from app.models.seguimiento import Seguimiento  # noqa: F401
from app.models.oda import Oda  # noqa: F401
from app.models.consentimiento import Consentimiento  # noqa: F401
from app.models.farmacos import (  # noqa: F401
    Alerta,
    EsquemaIndicacion,
    Receta,
    RegistroFarmacologico,
    SeguimTratamiento,
)
from app.models.ept import CasoEpt, ContactoEpt, EntrevistaEpt, PlazoEpt, ProcesoEpt  # noqa: F401
from app.models.reintegro import CasoReintegro, Reca  # noqa: F401
from app.models.control_medico import ControlMedico  # noqa: F401
from app.models.licencia import LicenciaMedica  # noqa: F401
from app.models.alerta_licencia import AlertaLicencia  # noqa: F401
from app.agendamiento.models import (  # noqa: F401
    CitaPropuesta,
    DisponibilidadProf,
    GestionCitacion,
    PropuestaAgenda,
)
from app.models.cita import Cita  # noqa: F401
from app.models.plan_tratamiento import PlanTratamiento  # noqa: F401
from app.models.ventana_proceso import ConfigVentanaProceso  # noqa: F401
from app.models.alertas import AlertaNotif  # noqa: F401
from app.models.tareas import TareaItem  # noqa: F401
from app.models.form_definition import FieldDef, FormDefinition, FormVersion  # noqa: F401
from app.models.ficha_clinica import FichaClinica  # noqa: F401
from app.models.imed_payload import ImedPayload  # noqa: F401
from app.models.salutem_copia import SalutemAtencion, SalutemCita, SalutemPersona  # noqa: F401
from app.models.salutem_sync import (  # noqa: F401
    SalutemSyncDia,
    SalutemSyncEjecucion,
    SalutemSyncLease,
)
from app.models.config_alerta import AlertaDestinatario, ConfigAlerta, Festivo  # noqa: F401
from app.models.gaf_tramo import GafTramo  # noqa: F401
from app.models.convenio import Convenio  # noqa: F401
from app.models.monto_prestacion import MontoPrestacion  # noqa: F401
from app.models.profesional import Profesional  # noqa: F401
from app.models.farmaco_convenio import (  # noqa: F401
    FarmacoCanasta,
    FarmacoExternalizado,
    RetiroExternalizado,
)
