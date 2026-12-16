"""Qué personas de SALUTEM entran al sync y cómo se cruzan con los pacientes del CEPA."""

from datetime import date

from typing import Any

from sqlalchemy import ColumnElement, and_, or_, select
from sqlalchemy.orm import Session

from app.integrations.salutem.models import (
    ArchivoSalutem,
    AtencionSalutem,
    CitaSalutem,
    ContenidoArchivo,
    ConvenioSalutem,
    EstadoCitaSalutem,
    PersonaSalutem,
    TipoFechaCita,
)
from app.integrations.salutem.protocol import SalutemClientProtocol
from app.models.paciente import Paciente
from app.models.salutem_copia import SalutemPersona


def cruce_con_paciente() -> ColumnElement[bool]:
    """Una persona de SALUTEM es un paciente del CEPA si comparten RUT o si el
    paciente apunta a ella por id (personas sin RUT, como los pacientes de prueba)."""
    return or_(
        Paciente.rut == SalutemPersona.rut,
        and_(
            Paciente.salutem_persona_id.is_not(None),
            Paciente.salutem_persona_id == SalutemPersona.salutem_id,
        ),
    )


def es_sin_identificacion(contenido: dict[str, Any] | None) -> bool:
    """La persona no tiene RUT, RUT provisorio ni pasaporte: es un paciente de prueba.

    SALUTEM la marca con `tipoIdentificacion` "SIN IDENTIFICACION" e identificación
    `sin_id_<n>`; basta cualquiera de las dos (o la identificación vacía).
    """
    c = contenido or {}
    tipo = str(c.get("tipoIdentificacion") or "").strip().casefold()
    identificacion = str(c.get("identificacion") or "").strip().casefold()
    return tipo.startswith("sin ident") or not identificacion or identificacion.startswith("sin_id")


def persona_sin_identificacion(db: Session, persona_id: int) -> bool:
    """True si la persona está en la copia y es SIN IDENTIFICACION."""
    contenido = db.scalar(select(SalutemPersona.contenido).where(SalutemPersona.salutem_id == persona_id))
    return contenido is not None and es_sin_identificacion(contenido)


class ClientePersonasPermitidas:
    """Envuelve el cliente SALUTEM y deja pasar solo a las personas permitidas.

    Las citas de otras personas se descartan al listarlas, y nunca se piden sus
    datos ni sus atenciones: lo que no está en la lista no llega a la copia.
    """

    def __init__(self, cliente: SalutemClientProtocol, permitidas: frozenset[int]) -> None:
        self._cliente = cliente
        self._permitidas = permitidas

    def resolver_persona(self, rut: str) -> PersonaSalutem | None:
        # Una búsqueda por RUT llegaría a identidades reales: con lista, no se hace.
        return None

    def obtener_persona(self, salutem_id: int) -> PersonaSalutem | None:
        if salutem_id not in self._permitidas:
            return None
        return self._cliente.obtener_persona(salutem_id)

    def listar_personas(self, dia: date) -> list[PersonaSalutem]:
        return [p for p in self._cliente.listar_personas(dia) if p.salutem_id in self._permitidas]

    def listar_atenciones(self, salutem_id: int) -> list[CitaSalutem]:
        if salutem_id not in self._permitidas:
            return []
        return self._cliente.listar_atenciones(salutem_id)

    def obtener_atencion(self, salutem_id: int, cita_id: int) -> AtencionSalutem | None:
        if salutem_id not in self._permitidas:
            return None
        return self._cliente.obtener_atencion(salutem_id, cita_id)

    def listar_citas(
        self,
        dia: date,
        estado: EstadoCitaSalutem,
        por: TipoFechaCita = TipoFechaCita.FECHA_CITA,
    ) -> list[CitaSalutem]:
        return [
            c for c in self._cliente.listar_citas(dia, estado, por) if c.persona_id in self._permitidas
        ]

    def listar_archivos(
        self, salutem_id: int, directorio_id: int | None = None
    ) -> list[ArchivoSalutem]:
        if salutem_id not in self._permitidas:
            return []
        return self._cliente.listar_archivos(salutem_id, directorio_id)

    def obtener_archivo(self, salutem_id: int, archivo_id: int) -> ContenidoArchivo | None:
        if salutem_id not in self._permitidas:
            return None
        return self._cliente.obtener_archivo(salutem_id, archivo_id)

    def listar_convenios(self) -> list[ConvenioSalutem]:
        # El catálogo no contiene datos de personas: no hay nada que filtrar.
        return self._cliente.listar_convenios()


def envolver_si_corresponde(
    cliente: SalutemClientProtocol, permitidas: frozenset[int]
) -> SalutemClientProtocol:
    """Sin lista, el cliente queda tal cual (todas las personas)."""
    return ClientePersonasPermitidas(cliente, permitidas) if permitidas else cliente
