"""Detalle de cada indicador del dashboard operativo (Q-016 y Q-017, QA 25-11).

Al pinchar una tarjeta del dashboard se abre la lista de pacientes que la componen,
con el mismo período y las mismas reglas que la cifra (``dashboard_operativo``): la
lista y el número no pueden contar cosas distintas.

Las citas de SALUTEM se cruzan con el paciente del SIGE por ``salutem_persona_id``;
si la persona no está en el SIGE se muestra el nombre y RUT de la copia de SALUTEM.
"""

from __future__ import annotations

from datetime import date, timedelta
from enum import StrEnum

from sqlalchemy import false, select, true
from sqlalchemy.orm import Session

from app.domain.enums import EstadoCaso, EstadoRegistroPaciente
from app.domain.enums_ept import EstadoEpt
from app.domain.enums_licencia import EstadoEnvioISL
from app.models.control_medico import ControlMedico
from app.models.ept import CasoEpt
from app.models.ingreso import Ingreso
from app.models.licencia import LicenciaMedica
from app.models.oda import Oda
from app.models.paciente import Paciente
from app.models.salutem_copia import SalutemCita, SalutemPersona
from app.schemas.reportes import DetalleIndicador, FilaDetalleIndicador
from app.services.dashboard_operativo import (
    _ANULADO,
    _ATENDIDO,
    _NO_ASISTE,
    _NO_VIGENTES,
    DIAS_AGENDA_PROXIMA,
    DIAS_ODA_POR_VENCER,
    PERIODO_DEFECTO_DIAS,
    PeriodoInvalido,
)

LIMITE_FILAS = 2000


class Indicador(StrEnum):
    ATENCIONES = "atenciones"
    INASISTENCIAS = "inasistencias"
    ANULACIONES = "anulaciones"
    AGENDADAS = "agendadas"
    INGRESOS = "ingresos"
    CONTROLES = "controles"
    AGENDA_PROXIMA = "agenda_proxima"
    CASOS_ACTIVOS = "casos_activos"
    LICENCIAS_VIGENTES = "licencias_vigentes"
    LICENCIAS_SIN_ISL = "licencias_sin_isl"
    ODAS_VENCIDAS = "odas_vencidas"
    ODAS_POR_VENCER = "odas_por_vencer"
    SIN_FOLIO = "sin_folio"
    EPT_ABIERTOS = "ept_abiertos"


TITULOS: dict[Indicador, str] = {
    Indicador.ATENCIONES: "Atenciones del período",
    Indicador.INASISTENCIAS: "Inasistencias del período",
    Indicador.ANULACIONES: "Anulaciones del período",
    Indicador.AGENDADAS: "Citas agendadas del período",
    Indicador.INGRESOS: "Ingresos del período",
    Indicador.CONTROLES: "Controles médicos del período",
    Indicador.AGENDA_PROXIMA: "Agenda de los próximos 7 días",
    Indicador.CASOS_ACTIVOS: "Casos activos",
    Indicador.LICENCIAS_VIGENTES: "Licencias vigentes",
    Indicador.LICENCIAS_SIN_ISL: "Licencias sin enviar al ISL",
    Indicador.ODAS_VENCIDAS: "ODA vencidas",
    Indicador.ODAS_POR_VENCER: "ODA que vencen en 15 días",
    Indicador.SIN_FOLIO: "Pacientes sin folio",
    Indicador.EPT_ABIERTOS: "Casos EPT abiertos",
}


def _txt(v: object) -> str:
    return str(v or "").strip()


def _filas_citas(db: Session, condiciones: list) -> list[FilaDetalleIndicador]:
    citas = db.execute(
        select(SalutemCita)
        .where(SalutemCita.desaparecida_en.is_(None), *condiciones)
        .order_by(SalutemCita.fecha_cita.desc(), SalutemCita.cita_id.desc())
        .limit(LIMITE_FILAS)
    ).scalars().all()
    personas = {c.persona_id for c in citas}
    pacientes: dict[int, Paciente] = {}
    copia: dict[int, SalutemPersona] = {}
    if personas:
        ids = list(personas)
        for p in db.execute(select(Paciente).where(Paciente.salutem_persona_id.in_(ids))).scalars():
            pacientes[p.salutem_persona_id] = p
        faltan = [i for i in ids if i not in pacientes]
        if faltan:
            for sp in db.execute(
                select(SalutemPersona).where(SalutemPersona.salutem_id.in_(faltan))
            ).scalars():
                copia[sp.salutem_id] = sp
    filas = []
    for c in citas:
        cont = c.contenido or {}
        detalle = " · ".join(
            x for x in (_txt(cont.get("especialidadNombre")), _txt(cont.get("profesionalNombre"))) if x
        )
        pac = pacientes.get(c.persona_id)
        if pac is not None:
            nombre, rut, pid = pac.nombre, pac.rut, pac.id
        else:
            sp = copia.get(c.persona_id)
            sc = (sp.contenido if sp else None) or {}
            nombre = " ".join(x for x in (_txt(sc.get("nombres")), _txt(sc.get("apellidos"))) if x)
            rut, pid = (sp.rut if sp else None), None
            nombre = nombre or f"Persona SALUTEM {c.persona_id}"
        filas.append(
            FilaDetalleIndicador(
                paciente_id=pid, nombre=nombre, rut=rut, folio=None, fecha=c.fecha_cita,
                detalle=detalle or None,
            )
        )
    return filas


def _fila_ingreso(ing: Ingreso, pac: Paciente, fecha: date | None, detalle: str | None):
    return FilaDetalleIndicador(
        paciente_id=pac.id, nombre=pac.nombre, rut=pac.rut, folio=ing.folio, fecha=fecha,
        detalle=detalle,
    )


def detalle_indicador(
    db: Session,
    indicador: Indicador,
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
    hoy: date | None = None,
) -> DetalleIndicador:
    hoy = hoy or date.today()
    hasta = fecha_hasta or hoy
    desde = fecha_desde or (hasta - timedelta(days=PERIODO_DEFECTO_DIAS - 1))
    if desde > hasta:
        raise PeriodoInvalido(
            f"El período queda invertido: desde {desde.isoformat()} es posterior a hasta {hasta.isoformat()}"
        )
    en_periodo = [SalutemCita.fecha_cita >= desde, SalutemCita.fecha_cita <= hasta]
    activo = Ingreso.estado == EstadoCaso.ACTIVO.value
    filas: list[FilaDetalleIndicador]

    if indicador == Indicador.ATENCIONES:
        filas = _filas_citas(db, [SalutemCita.estado_id == _ATENDIDO, *en_periodo])
    elif indicador == Indicador.INASISTENCIAS:
        filas = _filas_citas(db, [SalutemCita.estado_id == _NO_ASISTE, *en_periodo])
    elif indicador == Indicador.ANULACIONES:
        filas = _filas_citas(db, [SalutemCita.estado_id == _ANULADO, *en_periodo])
    elif indicador == Indicador.AGENDADAS:
        filas = _filas_citas(db, [SalutemCita.estado_id.not_in(_NO_VIGENTES), *en_periodo])
    elif indicador == Indicador.AGENDA_PROXIMA:
        filas = _filas_citas(
            db,
            [
                SalutemCita.estado_id.not_in(_NO_VIGENTES),
                SalutemCita.fecha_cita >= hoy,
                SalutemCita.fecha_cita < hoy + timedelta(days=DIAS_AGENDA_PROXIMA),
            ],
        )
    elif indicador == Indicador.INGRESOS:
        res = db.execute(
            select(Ingreso, Paciente)
            .join(Paciente, Ingreso.paciente_id == Paciente.id)
            .where(Ingreso.fecha_ingreso >= desde, Ingreso.fecha_ingreso <= hasta)
            .order_by(Ingreso.fecha_ingreso.desc())
            .limit(LIMITE_FILAS)
        ).all()
        filas = [_fila_ingreso(i, p, i.fecha_ingreso, i.programa) for i, p in res]
    elif indicador == Indicador.CONTROLES:
        res = db.execute(
            select(ControlMedico, Ingreso, Paciente)
            .join(Ingreso, ControlMedico.ingreso_id == Ingreso.id)
            .join(Paciente, Ingreso.paciente_id == Paciente.id)
            .where(ControlMedico.fecha_control >= desde, ControlMedico.fecha_control <= hasta)
            .order_by(ControlMedico.fecha_control.desc())
            .limit(LIMITE_FILAS)
        ).all()
        filas = [_fila_ingreso(i, p, c.fecha_control, c.medico_tratante) for c, i, p in res]
    elif indicador == Indicador.CASOS_ACTIVOS:
        res = db.execute(
            select(Ingreso, Paciente)
            .join(Paciente, Ingreso.paciente_id == Paciente.id)
            .where(activo)
            .order_by(Paciente.nombre)
            .limit(LIMITE_FILAS)
        ).all()
        filas = [_fila_ingreso(i, p, i.fecha_ingreso, i.programa) for i, p in res]
    elif indicador in (Indicador.LICENCIAS_VIGENTES, Indicador.LICENCIAS_SIN_ISL):
        cond = [LicenciaMedica.anulada == false()]
        if indicador == Indicador.LICENCIAS_VIGENTES:
            cond += [LicenciaMedica.fecha_inicio <= hoy, LicenciaMedica.fecha_termino >= hoy]
        else:
            cond.append(LicenciaMedica.envio_isl == EstadoEnvioISL.PENDIENTE.value)
        res = db.execute(
            select(LicenciaMedica, Ingreso, Paciente)
            .join(Ingreso, LicenciaMedica.ingreso_id == Ingreso.id)
            .join(Paciente, Ingreso.paciente_id == Paciente.id)
            .where(*cond)
            .order_by(LicenciaMedica.fecha_termino.asc())
            .limit(LIMITE_FILAS)
        ).all()
        filas = [
            _fila_ingreso(
                i, p, lm.fecha_termino,
                f"{lm.fecha_inicio.strftime('%d-%m-%Y')} al {lm.fecha_termino.strftime('%d-%m-%Y')}"
                f" · {lm.cantidad_dias} días",
            )
            for lm, i, p in res
        ]
    elif indicador in (Indicador.ODAS_VENCIDAS, Indicador.ODAS_POR_VENCER):
        cond = [Oda.vigente == true(), activo]
        if indicador == Indicador.ODAS_VENCIDAS:
            cond.append(Oda.fecha_vencimiento < hoy)
        else:
            cond += [
                Oda.fecha_vencimiento >= hoy,
                Oda.fecha_vencimiento <= hoy + timedelta(days=DIAS_ODA_POR_VENCER),
            ]
        res = db.execute(
            select(Oda, Ingreso, Paciente)
            .join(Ingreso, Oda.ingreso_id == Ingreso.id)
            .join(Paciente, Ingreso.paciente_id == Paciente.id)
            .where(*cond)
            .order_by(Oda.fecha_vencimiento.asc())
            .limit(LIMITE_FILAS)
        ).all()
        filas = [_fila_ingreso(i, p, o.fecha_vencimiento, o.identificador) for o, i, p in res]
    elif indicador == Indicador.SIN_FOLIO:
        res = db.execute(
            select(Paciente)
            .where(Paciente.estado_registro == EstadoRegistroPaciente.PENDIENTE_FOLIO.value)
            .order_by(Paciente.nombre)
            .limit(LIMITE_FILAS)
        ).scalars().all()
        filas = [
            FilaDetalleIndicador(
                paciente_id=p.id, nombre=p.nombre, rut=p.rut, folio=None, fecha=None,
                detalle="Atendido en SALUTEM, sin folio",
            )
            for p in res
        ]
    elif indicador == Indicador.EPT_ABIERTOS:
        res = db.execute(
            select(CasoEpt, Ingreso, Paciente)
            .join(Ingreso, CasoEpt.ingreso_id == Ingreso.id)
            .join(Paciente, Ingreso.paciente_id == Paciente.id)
            .where(CasoEpt.estado == EstadoEpt.ABIERTO.value)
            .order_by(CasoEpt.fecha_ingreso_ept.desc())
            .limit(LIMITE_FILAS)
        ).all()
        filas = [_fila_ingreso(i, p, c.fecha_ingreso_ept, c.eista) for c, i, p in res]
    else:  # pragma: no cover - el enum cubre todos los casos
        raise ValueError(indicador)

    return DetalleIndicador(
        indicador=indicador.value,
        titulo=TITULOS[indicador],
        periodo_desde=desde,
        periodo_hasta=hasta,
        filas=filas,
    )
