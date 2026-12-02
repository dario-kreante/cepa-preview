"""DTOs de la integración SALUTEM (capa anticorrupción).

Estos objetos aíslan al dominio CEPA de las rarezas del payload de SALUTEM:
claves en camelCase, nombres que cambian entre endpoints (`citaHoraInicio` en
`/cita` vs `citaHorarioInicio` en `/atencion`) y bloques clínicos cuya forma
depende de la especialidad.

El contenido clínico NO se modela campo a campo: varía demasiado entre
especialidades (una atención oftalmológica trae bloques de refracción que una
de medicina general no tiene). Se conserva crudo en `contenido`, que es lo que
termina en `FichaClinica.contenido`.
"""

import base64
import binascii
from datetime import date, datetime
from enum import IntEnum
from typing import Any

from pydantic import BaseModel, ConfigDict

from app.integrations.salutem.errors import SalutemError


class EstadoCitaSalutem(IntEnum):
    """Estados de cita de SALUTEM.

    `/cita` exige este parámetro pese a que la documentación lo presenta como
    opcional: sin él responde ERROR_ESTADO_ID_NO_INGRESADO.
    """

    AGENDADO = 1
    ANULADO = 2
    ATENDIDO = 3
    AGENDADO_WEB = 4
    CONFIRMADO = 5
    CONFIRMADO_WEB = 6
    CONFIRMADO_EMAIL = 7
    RECEPCIONADO = 8
    NO_ASISTE = 9


class TipoFechaCita(IntEnum):
    """Sobre qué fecha filtra `/cita`: la de la cita o la de su creación."""

    FECHA_CITA = 1
    FECHA_CREACION = 2


class PersonaSalutem(BaseModel):
    """Persona de SALUTEM, resuelta a partir del RUT del paciente CEPA."""

    model_config = ConfigDict(frozen=True)

    salutem_id: int
    identificacion: str | None = None
    tipo_identificacion: str | None = None
    nombres: str | None = None
    apellidos: str | None = None
    # SALUTEM entrega la fecha de nacimiento como "DD-MM-YYYY", no ISO. Se deja
    # como string para no adivinar el formato en el borde de la integración.
    fecha_nacimiento: str | None = None
    sexo: str | None = None
    comuna: str | None = None
    financiador: str | None = None
    crudo: dict[str, Any] = {}

    @classmethod
    def desde_api(cls, d: dict[str, Any]) -> "PersonaSalutem":
        return cls(
            salutem_id=int(d["SALUTEM_ID"]),
            identificacion=d.get("identificacion"),
            tipo_identificacion=d.get("tipoIdentificacion"),
            nombres=d.get("nombres"),
            apellidos=d.get("apellidos"),
            fecha_nacimiento=d.get("fechaNacimiento"),
            sexo=d.get("sexo"),
            comuna=d.get("comuna"),
            financiador=d.get("financiador"),
            crudo=d,
        )


class ConvenioSalutem(BaseModel):
    """Convenio del catálogo de SALUTEM (`/financiadores` con `tipo == "CONVENIO"`)."""

    model_config = ConfigDict(frozen=True)

    salutem_id: int
    nombre: str
    activo: bool = True

    @classmethod
    def desde_api(cls, d: dict[str, Any]) -> "ConvenioSalutem":
        return cls(
            salutem_id=int(d["id"]),
            nombre=str(d["nombre"]),
            activo=bool(d.get("activo", True)),
        )


class CitaSalutem(BaseModel):
    """Cita de SALUTEM. Sirve tanto para `/cita` como para el listado de `/atencion`."""

    model_config = ConfigDict(frozen=True)

    persona_id: int
    cita_id: int
    cita_token: str | None = None
    fecha: date | None = None
    hora_inicio: str | None = None
    estado_id: int | None = None
    estado_nombre: str | None = None
    especialidad_nombre: str | None = None
    profesional_nombre: str | None = None
    sucursal_nombre: str | None = None
    financiador_nombre: str | None = None
    crudo: dict[str, Any] = {}

    @classmethod
    def desde_api(cls, d: dict[str, Any]) -> "CitaSalutem":
        # `/cita` usa citaHoraInicio; `/atencion` usa citaHorarioInicio para lo mismo.
        hora = d.get("citaHoraInicio") or d.get("citaHorarioInicio")
        fecha_cruda = d.get("citaFecha")
        return cls(
            persona_id=int(d["personaId"]),
            cita_id=int(d["citaId"]),
            cita_token=d.get("citaToken"),
            fecha=date.fromisoformat(fecha_cruda) if fecha_cruda else None,
            hora_inicio=hora,
            estado_id=d.get("estadoCitaId"),
            estado_nombre=d.get("estadoCitaNombre"),
            especialidad_nombre=d.get("especialidadNombre"),
            profesional_nombre=d.get("profesionalNombre"),
            sucursal_nombre=d.get("sucursalNombre"),
            financiador_nombre=d.get("financiadorNombre"),
            crudo=d,
        )


class AtencionSalutem(BaseModel):
    """Atención completa: la cita más el contenido clínico crudo."""

    model_config = ConfigDict(frozen=True)

    cita: CitaSalutem
    contenido: dict[str, Any]

    @classmethod
    def desde_api(cls, d: dict[str, Any]) -> "AtencionSalutem":
        return cls(cita=CitaSalutem.desde_api(d), contenido=d)


def _fecha_archivo(valor: Any) -> datetime | None:
    """SALUTEM entrega `fechaCreacion` como "DD-MM-AAAA HH:MM", hora de Chile."""
    if not isinstance(valor, str):
        return None
    try:
        return datetime.strptime(valor.strip()[:16], "%d-%m-%Y %H:%M")
    except ValueError:
        return None


_FIRMAS = (
    (b"%PDF", "application/pdf"),
    (b"\xff\xd8\xff", "image/jpeg"),
    (b"\x89PNG", "image/png"),
    (b"GIF8", "image/gif"),
)


def _media_type(datos: bytes) -> str:
    for firma, tipo in _FIRMAS:
        if datos.startswith(firma):
            return tipo
    if datos[4:12] in (b"ftypheic", b"ftypheix", b"ftypmif1"):
        return "image/heic"
    return "application/octet-stream"


class ArchivoSalutem(BaseModel):
    """Un archivo de la biblioteca de la persona. Desde nov-2026 el listado trae su carpeta
    (``directorioId`` / ``directorioNombre``); no trae la cita."""

    model_config = ConfigDict(frozen=True)

    archivo_id: int
    persona_id: int
    nombre: str
    tipo: str | None = None
    fecha_creacion: datetime | None = None
    directorio_id: int | None = None
    directorio_nombre: str | None = None
    crudo: dict[str, Any] = {}

    @classmethod
    def desde_api(cls, d: dict[str, Any], persona_id: int) -> "ArchivoSalutem":
        nombre = str(d.get("nombreOriginal") or d.get("nombre") or "")
        try:
            directorio_id = int(d["directorioId"]) if d.get("directorioId") not in (None, "") else None
        except (TypeError, ValueError):
            directorio_id = None
        directorio_nombre = str(d.get("directorioNombre") or "").strip() or None
        return cls(
            archivo_id=int(d["id"]),
            persona_id=persona_id,
            nombre=nombre[:255],
            tipo=str(d["tipo"])[:30] if d.get("tipo") else None,
            fecha_creacion=_fecha_archivo(d.get("fechaCreacion")),
            directorio_id=directorio_id,
            directorio_nombre=directorio_nombre,
            crudo=d,
        )


def archivos_desde_api(registros: list[Any], persona_id: int) -> list[ArchivoSalutem]:
    """Convierte el listado de la biblioteca saltando los registros ilegibles (sin id, id no
    numérico, no objeto): uno malformado no debe tumbar la lista entera."""
    archivos = []
    for registro in registros:
        try:
            archivos.append(ArchivoSalutem.desde_api(registro, persona_id))
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
    return archivos


class ContenidoArchivo(BaseModel):
    """El archivo descargado. No se persiste: se entrega al navegador y se descarta."""

    model_config = ConfigDict(frozen=True)

    nombre: str
    media_type: str
    datos: bytes

    @classmethod
    def desde_api(cls, d: dict[str, Any]) -> "ContenidoArchivo | None":
        # La copia de QA no conserva los binarios antiguos: llega el registro con base64 vacío.
        crudo = d.get("archivo_base64")
        if crudo is None or (isinstance(crudo, str) and not crudo.strip()):
            return None
        if not isinstance(crudo, str):
            raise SalutemError(
                "SALUTEM entregó un archivo con contenido ilegible", codigo="ARCHIVO_ILEGIBLE"
            )
        try:
            # Los espacios se descartan antes: el base64 de SALUTEM puede venir partido en líneas.
            datos = base64.b64decode("".join(crudo.split()), validate=True)
        except (binascii.Error, ValueError) as e:
            raise SalutemError(
                "SALUTEM entregó un archivo con contenido ilegible", codigo="ARCHIVO_ILEGIBLE"
            ) from e
        return cls(
            nombre=str(d.get("nombreOriginal") or d.get("nombre") or "archivo"),
            media_type=_media_type(datos),
            datos=datos,
        )
