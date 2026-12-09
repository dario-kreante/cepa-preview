"""Lógica de negocio del módulo EPT (EPIC-03).

Reglas de negocio clave:
- RN-4 (CEPA-030): contactos por caso EPT; sin el tope de 2 desde la QA del 25-11 (Q-023b),
  con un máximo técnico de 20.
- RN-5 (CEPA-030): corresponde_ept=False -> estado no_corresponde.
- RN-4 (CEPA-031): plazos no pueden ser anteriores a fecha_ingreso_ept.
- RN-2 (CEPA-031): testigos=True exige cantidad ≥ 1; testigos=False fuerza cantidad=0.
- RN-3 (CEPA-031): num_entrevistas ≥ 0.
- RN-3 (CEPA-032): fecha_entrega_isl no puede ser anterior a fecha_ingreso_ept.
"""

from datetime import date, datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.enums_alertas import EstadoAlerta
from app.domain.enums_ept import EstadoCumplimiento, EstadoEpt
from app.models.alertas import AlertaNotif
from app.models.ingreso import Ingreso
from app.models.ept import CasoEpt, ContactoEpt, EntrevistaEpt, PlazoEpt, ProcesoEpt
from app.models.paciente import Paciente
from app.schemas.ept import (
    CasoEptCreate,
    CasoEptUpdate,
    ContactoEptCreate,
    PlazoEptCreate,
    PlazoEptUpdate,
    ProcesoEptCreate,
    ProcesoEptUpdate,
)

# Q-023b (QA 25-11): el área necesita más de 3 correos por caso; queda un tope técnico.
_MAX_CONTACTOS = 20


# ──────────────────────────────────────────
# CasoEpt
# ──────────────────────────────────────────

_MESES = (
    "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
    "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
)


def mes_desde_fecha(d: date) -> str:
    """Mes del caso como lo muestra la planilla del área («Noviembre 2026», QA-002)."""
    return f"{_MESES[d.month - 1]} {d.year}"


def _caso_del_ingreso(db: Session, ingreso_id: int) -> CasoEpt | None:
    return db.scalars(
        select(CasoEpt).where(CasoEpt.ingreso_id == ingreso_id).order_by(CasoEpt.id)
    ).first()


def crear_caso_ept(db: Session, data: CasoEptCreate) -> CasoEpt:
    """Crea un caso EPT. Ajusta el estado si corresponde_ept=False (RN-5).

    QA-009: cada ingreso (folio) tiene como máximo una EPT (409 si ya existe). Nombre, RUT,
    región y fecha de ingreso EPT que no vengan se toman del paciente y de su ingreso.
    """
    ingreso = db.get(Ingreso, data.ingreso_id)
    if ingreso is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ingreso {data.ingreso_id} no encontrado.",
        )
    existente = _caso_del_ingreso(db, ingreso.id)
    if existente is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"El folio {ingreso.folio} ya tiene una EPT (caso N° {existente.id}). "
                "Cada folio admite una sola EPT: abre la existente para editarla."
            ),
        )
    paciente = db.get(Paciente, ingreso.paciente_id)
    fecha_ingreso_ept = data.fecha_ingreso_ept or ingreso.fecha_ingreso
    nombre = data.nombre_trabajador or (paciente.nombre if paciente else None)
    rut = data.rut_trabajador or (paciente.rut if paciente else None)
    region = data.region_trabajador or (paciente.region if paciente else None)
    faltan = [
        etiqueta
        for valor, etiqueta in [
            (nombre, "nombre"),
            (rut, "RUT"),
            (region, "región"),
        ]
        if not valor
    ]
    if faltan:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                "Falta " + ", ".join(faltan) + " del trabajador: el paciente no lo tiene "
                "registrado, complétalo en el formulario."
            ),
        )
    estado = (
        EstadoEpt.NO_CORRESPONDE.value
        if not data.corresponde_ept
        else EstadoEpt.ABIERTO.value
    )
    caso = CasoEpt(
        ingreso_id=data.ingreso_id,
        mes=data.mes or mes_desde_fecha(fecha_ingreso_ept),
        fecha_ingreso_ept=fecha_ingreso_ept,
        nombre_trabajador=nombre,
        rut_trabajador=rut,
        region_trabajador=region,
        eista=data.eista,
        factor_riesgo=data.factor_riesgo.value,
        factores_adicionales=_unir(data.factores_adicionales),
        corresponde_ept=data.corresponde_ept,
        estado=estado,
        razon_social=data.razon_social,
        unidad_cargo_horario=data.unidad_cargo_horario,
        folio_ept=data.folio_ept,
        observaciones=data.observaciones,
        informe_realizado=data.informe_realizado,
        aplica_portal=data.aplica_portal,
        obstaculizaciones=data.obstaculizaciones,
    )
    caso.portal_peritaje = data.portal_peritaje if caso.portal_peritaje_habilitado else None
    db.add(caso)
    db.flush()
    if data.fechas_entrevista:
        reemplazar_entrevistas(db, caso, data.fechas_entrevista)
    return caso


def reemplazar_entrevistas(db: Session, caso: CasoEpt, fechas: list[date]) -> None:
    """Q-023e: deja exactamente estas fechas de entrevista (sin repetir, ordenadas).

    El N° de entrevistas del proceso pasa a ser la cantidad de fechas, salvo que el caso no
    tuviera fechas y lleguen vacías: así un caso antiguo (N° escrito a mano, sin fechas) no
    pierde su número al guardar otra cosa.
    """
    habia = len(caso.entrevistas)
    if not habia and not fechas:
        return
    for e in list(caso.entrevistas):
        caso.entrevistas.remove(e)
    db.flush()
    for f in sorted(set(fechas)):
        caso.entrevistas.append(EntrevistaEpt(fecha=f))
    proceso = db.scalars(select(ProcesoEpt).where(ProcesoEpt.caso_ept_id == caso.id)).first()
    if proceso is not None:
        proceso.num_entrevistas = len(set(fechas))
    db.flush()


def _aplicar_portal(db: Session, caso: CasoEpt) -> None:
    """Q-023g: sin portal no hay plazo de portal; con portal y sin plazo, se calcula el
    automático. QA-014: fuera de Biobío y La Araucanía, «portal peritaje» no aplica."""
    plazo = db.scalars(select(PlazoEpt).where(PlazoEpt.caso_ept_id == caso.id)).first()
    if not caso.portal_peritaje_habilitado:
        caso.portal_peritaje = None
    if not caso.aplica_portal_efectivo:
        if plazo is not None:
            plazo.plazo_portal_isl = None
    elif plazo is not None and plazo.plazo_portal_isl is None:
        plazo.plazo_portal_isl = plazos_sugeridos(db, caso)[1]


def _unir(factores) -> str | None:
    return ",".join(f.value if hasattr(f, "value") else f for f in factores) or None


_CAMPOS_ANULABLES = {
    "folio_ept", "observaciones", "informe_realizado", "aplica_portal", "portal_peritaje",
    "obstaculizaciones",
}


def actualizar_caso_ept(db: Session, caso: CasoEpt, data: CasoEptUpdate) -> CasoEpt:
    principal = data.factor_riesgo.value if data.factor_riesgo else caso.factor_riesgo
    if data.factores_adicionales is not None:
        if principal in {f.value for f in data.factores_adicionales}:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="El factor principal no se repite entre los adicionales.",
            )
        caso.factores_adicionales = _unir(data.factores_adicionales)
    elif data.factor_riesgo is not None and principal in (caso.factores_adicionales or "").split(","):
        # El nuevo principal estaba entre los adicionales: se quita de ahí.
        caso.factores_adicionales = _unir(
            [f for f in caso.factores_adicionales.split(",") if f and f != principal]
        )
    if data.fechas_entrevista is not None:
        reemplazar_entrevistas(db, caso, data.fechas_entrevista)
    aplica_portal_antes = caso.aplica_portal_efectivo
    region_antes = caso.region_trabajador
    # QA 25-11: estos campos se pueden volver a «sin registrar» (null explícito).
    for campo, valor in data.model_dump(exclude_unset=True, include=_CAMPOS_ANULABLES).items():
        setattr(caso, campo, valor)
    for campo, valor in data.model_dump(
        exclude_none=True, exclude={"factores_adicionales", "fechas_entrevista", *_CAMPOS_ANULABLES}
    ).items():
        if campo == "factor_riesgo" and valor is not None:
            valor = valor.value if hasattr(valor, "value") else valor
        if campo == "estado" and valor is not None:
            valor = valor.value if hasattr(valor, "value") else valor
        setattr(caso, campo, valor)
    # si se cambia corresponde_ept a False, actualizar estado
    if data.corresponde_ept is False:
        caso.estado = EstadoEpt.NO_CORRESPONDE.value
    # QA 09-12: un caso cerrado (o que no corresponde) ya no tiene plazos que vigilar.
    if caso.estado != EstadoEpt.ABIERTO.value:
        resolver_alertas_caso_ept(db, caso)
    # Solo si cambió el portal o la región: un PATCH de otra cosa no crea plazos ni alertas
    # de portal en casos antiguos.
    if caso.aplica_portal_efectivo != aplica_portal_antes or caso.region_trabajador != region_antes:
        _aplicar_portal(db, caso)
    elif not caso.portal_peritaje_habilitado:
        caso.portal_peritaje = None
    db.flush()
    return caso


def listar_casos_ept_por_paciente(db: Session, paciente_id: int) -> list[dict]:
    """Casos EPT de todos los ingresos del paciente, del más reciente al más antiguo.

    QA-009: cada fila trae el folio y la fecha del ingreso y los plazos del caso, para
    listar las EPT del paciente (una por folio) sin abrir cada una.
    """
    filas = db.execute(
        select(CasoEpt, Ingreso.folio, Ingreso.fecha_ingreso)
        .join(Ingreso, CasoEpt.ingreso_id == Ingreso.id)
        .where(Ingreso.paciente_id == paciente_id)
        .order_by(CasoEpt.fecha_ingreso_ept.desc(), CasoEpt.id.desc())
    ).all()
    return [_resumen(caso, folio, fecha_ingreso) for caso, folio, fecha_ingreso in filas]


def _resumen(caso: CasoEpt, folio: str, fecha_ingreso: date, **extra) -> dict:
    plazo = caso.plazo
    proceso = caso.proceso
    return {
        **{c.key: getattr(caso, c.key) for c in CasoEpt.__table__.columns},
        "fechas_entrevista": caso.fechas_entrevista,
        "aplica_portal_efectivo": caso.aplica_portal_efectivo,
        "portal_peritaje_habilitado": caso.portal_peritaje_habilitado,
        "num_entrevistas": len(caso.entrevistas) or (proceso.num_entrevistas if proceso else 0),
        "folio": folio,
        "fecha_ingreso": fecha_ingreso,
        "plazo_informe_ept": plazo.plazo_informe_ept if plazo else None,
        "plazo_portal_isl": plazo.plazo_portal_isl if plazo else None,
        "fecha_envio": plazo.fecha_envio if plazo else None,
        **extra,
    }


def listar_casos_ept(
    db: Session,
    *,
    estado: str | None = None,
    mes: tuple[int, int] | None = None,
) -> list[dict]:
    """Casos EPT de todos los pacientes (Q-023c / Q-023d).

    ``estado`` filtra por estado del caso (p. ej. «abierto»). ``mes`` = (año, mes) deja solo
    los casos con entrevistas en ese mes y agrega ``entrevistas_mes`` (cuántas). Más
    recientes primero.
    """
    stmt = (
        select(CasoEpt, Ingreso.folio, Ingreso.fecha_ingreso)
        .join(Ingreso, CasoEpt.ingreso_id == Ingreso.id)
        .order_by(CasoEpt.fecha_ingreso_ept.desc(), CasoEpt.id.desc())
    )
    if estado:
        stmt = stmt.where(CasoEpt.estado == estado)
    desde = hasta = None
    if mes is not None:
        anio, m = mes
        desde = date(anio, m, 1)
        hasta = date(anio + (m == 12), m % 12 + 1, 1) - timedelta(days=1)
        stmt = stmt.where(
            select(EntrevistaEpt.id)
            .where(
                EntrevistaEpt.caso_ept_id == CasoEpt.id,
                EntrevistaEpt.fecha >= desde,
                EntrevistaEpt.fecha <= hasta,
            )
            .exists()
        )
    resultado = []
    for caso, folio, fecha_ingreso in db.execute(stmt).all():
        extra = {}
        if desde is not None:
            extra["entrevistas_mes"] = sum(1 for f in caso.fechas_entrevista if desde <= f <= hasta)
        resultado.append(_resumen(caso, folio, fecha_ingreso, **extra))
    return resultado


def eliminar_caso_ept(db: Session, caso: CasoEpt) -> None:
    """Elimina un caso EPT registrado por error, con su contacto, proceso y plazos.

    Las alertas abiertas de sus plazos (caso_tipo 'ept', caso_id = plazo_ept.id) quedan
    resueltas: ya no hay plazo que vigilar.
    """
    resolver_alertas_caso_ept(db, caso)
    db.delete(caso)
    db.flush()


def resolver_alertas_caso_ept(db: Session, caso: CasoEpt) -> None:
    """Deja resueltas las alertas abiertas del caso: plazo de insumos (caso_tipo
    'caso_ept') y plazos del informe y del portal ISL (caso_tipo 'ept', id del plazo)."""
    casos = [("caso_ept", caso.id)]  # plazo de insumos (D10)
    if caso.plazo is not None:
        casos.append(("ept", caso.plazo.id))
    for caso_tipo, caso_id in casos:
        abiertas = db.scalars(
            select(AlertaNotif).where(
                AlertaNotif.caso_tipo == caso_tipo,
                AlertaNotif.caso_id == caso_id,
                AlertaNotif.estado != EstadoAlerta.RESUELTA.value,
            )
        )
        for alerta in abiertas:
            alerta.estado = EstadoAlerta.RESUELTA.value
            alerta.resuelta_en = datetime.now(timezone.utc)


def obtener_caso_ept_o_404(db: Session, caso_id: int) -> CasoEpt:
    caso = db.execute(select(CasoEpt).where(CasoEpt.id == caso_id)).scalar_one_or_none()
    if caso is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Caso EPT {caso_id} no encontrado.",
        )
    return caso


# ──────────────────────────────────────────
# ContactoEpt
# ──────────────────────────────────────────

def agregar_contacto_ept(db: Session, data: ContactoEptCreate) -> ContactoEpt:
    """Agrega un contacto de coordinación EPT (tope técnico ``_MAX_CONTACTOS``)."""
    count = db.execute(
        select(ContactoEpt).where(ContactoEpt.caso_ept_id == data.caso_ept_id)
    ).scalars().all()
    if len(count) >= _MAX_CONTACTOS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Máximo {_MAX_CONTACTOS} contactos de coordinación EPT por caso."
            ),
        )
    contacto = ContactoEpt(caso_ept_id=data.caso_ept_id, correo=str(data.correo))
    db.add(contacto)
    db.flush()
    return contacto


def listar_contactos_ept(db: Session, caso_id: int) -> list[ContactoEpt]:
    """Contactos del caso, en el orden en que se agregaron (Q-023b)."""
    return list(
        db.execute(
            select(ContactoEpt)
            .where(ContactoEpt.caso_ept_id == caso_id)
            .order_by(ContactoEpt.created_at, ContactoEpt.id)
        ).scalars()
    )


def obtener_contacto_ept_o_404(db: Session, caso_id: int, contacto_id: int) -> ContactoEpt:
    contacto = db.get(ContactoEpt, contacto_id)
    if contacto is None or contacto.caso_ept_id != caso_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Contacto no encontrado.")
    return contacto


# ──────────────────────────────────────────
# ProcesoEpt
# ──────────────────────────────────────────

def _fmt(d: date) -> str:
    """Fecha como la lee el usuario en pantalla (dd-mm-aaaa)."""
    return d.strftime("%d-%m-%Y")


def _validar_proceso(data, fecha_ingreso_ept: date) -> None:
    """Valida reglas de negocio del proceso EPT (CEPA-031)."""
    if data.hay_testigos is True and data.testigos_cantidad is not None:
        if data.testigos_cantidad < 1:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Marcaste que hay testigos: indica al menos 1 en «Cantidad de testigos».",
            )
    if data.hay_testigos is False:
        # Se fuerza a 0 en el servicio; si el caller envía >0 con hay_testigos=False, se corrige.
        pass
    if data.num_entrevistas is not None and data.num_entrevistas < 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="El número de entrevistas no puede ser negativo.",
        )
    for campo_fecha, nombre in [
        (data.plazo_evid_denunciante, "El plazo de evidencias del denunciante"),
        (data.plazo_insumos_empresa, "El plazo de insumos de la empresa"),
    ]:
        if campo_fecha is not None and campo_fecha < fecha_ingreso_ept:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    f"{nombre} no puede ser anterior a la fecha de ingreso EPT "
                    f"({_fmt(fecha_ingreso_ept)})."
                ),
            )


def crear_proceso_ept(db: Session, data: ProcesoEptCreate, caso: CasoEpt) -> ProcesoEpt:
    if not caso.corresponde_ept:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Este caso está marcado como «No corresponde EPT»: no lleva proceso.",
        )
    _validar_proceso(data, caso.fecha_ingreso_ept)
    cantidad = 0 if not data.hay_testigos else (data.testigos_cantidad or 0)
    proceso = ProcesoEpt(
        caso_ept_id=caso.id,
        plazo_evid_denunciante=data.plazo_evid_denunciante,
        plazo_insumos_empresa=data.plazo_insumos_empresa,
        hay_testigos=data.hay_testigos,
        testigos_cantidad=cantidad,
        # Q-023e: con fechas de entrevista registradas, el N° es la cantidad de fechas.
        num_entrevistas=len(caso.entrevistas) or data.num_entrevistas or 0,
        insumos_eista=data.insumos_eista,
        doc_incumplimiento=data.doc_incumplimiento,
        observaciones=data.observaciones,
    )
    db.add(proceso)
    db.flush()
    return proceso


def actualizar_proceso_ept(
    db: Session, proceso: ProcesoEpt, data: ProcesoEptUpdate, caso: CasoEpt
) -> ProcesoEpt:
    # aplicar hay_testigos antes de validar cantidad
    hay_testigos = data.hay_testigos if data.hay_testigos is not None else proceso.hay_testigos
    testigos_cantidad = (
        data.testigos_cantidad
        if data.testigos_cantidad is not None
        else proceso.testigos_cantidad
    )
    if not hay_testigos:
        testigos_cantidad = 0
    # validar con los valores resultantes
    from dataclasses import dataclass

    @dataclass
    class _Proxy:
        hay_testigos: bool
        testigos_cantidad: int
        num_entrevistas: int | None
        plazo_evid_denunciante: date | None
        plazo_insumos_empresa: date | None

    proxy = _Proxy(
        hay_testigos=hay_testigos,
        testigos_cantidad=testigos_cantidad,
        num_entrevistas=(
            data.num_entrevistas if data.num_entrevistas is not None else proceso.num_entrevistas
        ),
        plazo_evid_denunciante=(
            data.plazo_evid_denunciante
            if data.plazo_evid_denunciante is not None
            else proceso.plazo_evid_denunciante
        ),
        plazo_insumos_empresa=(
            data.plazo_insumos_empresa
            if data.plazo_insumos_empresa is not None
            else proceso.plazo_insumos_empresa
        ),
    )
    _validar_proceso(proxy, caso.fecha_ingreso_ept)

    for campo, valor in data.model_dump(exclude_none=True).items():
        setattr(proceso, campo, valor)
    proceso.hay_testigos = hay_testigos
    proceso.testigos_cantidad = testigos_cantidad
    db.flush()
    return proceso


# ──────────────────────────────────────────
# PlazoEpt
# ──────────────────────────────────────────

def calcular_estado_cumplimiento(
    fecha_objetivo: date | None,
    fecha_envio: date | None,
    hoy: date,
    ventana_alerta_dias: int = 7,
) -> EstadoCumplimiento:
    """Calcula el estado de cumplimiento de un plazo (CEPA-032 RN-1).

    ventana_alerta_dias: días antes del vencimiento para marcar 'por_vencer'.
    Este valor será configurable desde EPIC-10/11 (ver Notas de cierre).
    """
    if fecha_envio is not None:
        return EstadoCumplimiento.CUMPLIDO
    if fecha_objetivo is None:
        return EstadoCumplimiento.EN_PLAZO
    dias_restantes = (fecha_objetivo - hoy).days
    if dias_restantes < 0:
        return EstadoCumplimiento.VENCIDO
    if dias_restantes <= ventana_alerta_dias:
        return EstadoCumplimiento.POR_VENCER
    return EstadoCumplimiento.EN_PLAZO


def _validar_plazo(data, caso: CasoEpt) -> None:
    """Valida que fecha_entrega_isl no sea anterior a fecha_ingreso (RN-3).

    Una entrega anterior al plazo del informe es válida (18-11): entregar antes es lo deseable.
    """
    if data.fecha_entrega_isl is not None and data.fecha_entrega_isl < caso.fecha_ingreso_ept:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                "La fecha de entrega ISL no puede ser anterior a la fecha de ingreso "
                f"EPT ({_fmt(caso.fecha_ingreso_ept)})."
            ),
        )


# QA-009 (23-11): días corridos desde el ingreso EPT; si el día cae en sábado, domingo o
# feriado, el plazo se adelanta al día hábil anterior. Los plazos siguen siendo editables.
DIAS_PLAZO_INFORME = 15  # fecha de envío del informe EPT
DIAS_PLAZO_PORTAL_ISL = 19  # último día posible de carga en el portal ISL


def dia_habil_anterior(d: date, festivos: frozenset[date] = frozenset()) -> date:
    """El mismo día si es hábil; si no, el día hábil (lun–vie, no feriado) anterior."""
    while d.weekday() >= 5 or d in festivos:
        d -= timedelta(days=1)
    return d


def plazos_automaticos(
    fecha_ingreso_ept: date, festivos: frozenset[date] = frozenset()
) -> tuple[date, date]:
    """(plazo del informe EPT, plazo del portal ISL) a partir de la fecha de ingreso EPT."""
    return (
        dia_habil_anterior(fecha_ingreso_ept + timedelta(days=DIAS_PLAZO_INFORME), festivos),
        dia_habil_anterior(fecha_ingreso_ept + timedelta(days=DIAS_PLAZO_PORTAL_ISL), festivos),
    )


def plazos_sugeridos(db: Session, caso: CasoEpt) -> tuple[date, date]:
    """Plazos automáticos del caso con los feriados registrados en la configuración."""
    from app.services.config_alertas import cargar_festivos

    return plazos_automaticos(caso.fecha_ingreso_ept, cargar_festivos(db))


def _resolver_alertas_plazo(db: Session, plazo: PlazoEpt) -> None:
    """Al registrar el envío cesan las alertas de plazo del caso (QA-005)."""
    abiertas = db.scalars(
        select(AlertaNotif).where(
            AlertaNotif.caso_tipo == "ept",
            AlertaNotif.caso_id == plazo.id,
            AlertaNotif.estado != EstadoAlerta.RESUELTA.value,
        )
    )
    for alerta in abiertas:
        alerta.estado = EstadoAlerta.RESUELTA.value
        alerta.resuelta_en = datetime.now(timezone.utc)


def crear_plazo_ept(db: Session, data: PlazoEptCreate, caso: CasoEpt) -> PlazoEpt:
    if not caso.corresponde_ept:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Este caso está marcado como «No corresponde EPT»: no lleva plazos.",
        )
    hoy = date.today()
    # Los plazos vacíos se calculan desde el ingreso; los que vienen (ajustados) se respetan.
    auto_informe, auto_isl = plazos_sugeridos(db, caso)
    plazo_informe = data.plazo_informe_ept or auto_informe

    from types import SimpleNamespace

    # RN-3: la entrega no puede ser anterior al ingreso (sí al plazo del informe).
    _validar_plazo(
        SimpleNamespace(
            fecha_entrega_isl=data.fecha_entrega_isl, plazo_informe_ept=plazo_informe
        ),
        caso,
    )
    plazo = PlazoEpt(
        caso_ept_id=caso.id,
        plazo_informe_ept=plazo_informe,
        # Q-023g: sin portal no hay plazo de portal.
        plazo_portal_isl=(data.plazo_portal_isl or auto_isl) if caso.aplica_portal_efectivo else None,
        fecha_entrega_isl=data.fecha_entrega_isl,
        estado_informe=calcular_estado_cumplimiento(
            plazo_informe, None, hoy
        ).value,
        estado_entrega_isl=calcular_estado_cumplimiento(
            data.fecha_entrega_isl, None, hoy
        ).value,
    )
    db.add(plazo)
    db.flush()
    return plazo


_FECHAS_ANULABLES = {"fecha_entrega_isl", "fecha_envio"}


def actualizar_plazo_ept(
    db: Session, plazo: PlazoEpt, data: PlazoEptUpdate, caso: CasoEpt
) -> PlazoEpt:
    # Las fechas de cumplimiento (entrega ISL y envío) se pueden volver a dejar vacías con un
    # null explícito: el diálogo manda null al borrar el campo (QA 03-12). Los plazos, no: un
    # null en ellos se ignora, como antes.
    enviados = data.model_fields_set
    fecha_entrega_final = (
        data.fecha_entrega_isl
        if "fecha_entrega_isl" in enviados
        else plazo.fecha_entrega_isl
    )
    plazo_informe_final = (
        data.plazo_informe_ept
        if data.plazo_informe_ept is not None
        else plazo.plazo_informe_ept
    )

    from dataclasses import dataclass

    @dataclass
    class _PlazoProxy:
        fecha_entrega_isl: date | None
        plazo_informe_ept: date | None

    _validar_plazo(
        _PlazoProxy(
            fecha_entrega_isl=fecha_entrega_final,
            plazo_informe_ept=plazo_informe_final,
        ),
        caso,
    )

    for campo, valor in data.model_dump(exclude_none=True).items():
        setattr(plazo, campo, valor)
    for campo in _FECHAS_ANULABLES & enviados:
        setattr(plazo, campo, getattr(data, campo))
    if not caso.aplica_portal_efectivo:  # Q-023g
        plazo.plazo_portal_isl = None

    hoy = date.today()
    # recalcular estados tras la actualización
    plazo.estado_informe = calcular_estado_cumplimiento(
        plazo.plazo_informe_ept, plazo.fecha_envio, hoy
    ).value
    plazo.estado_entrega_isl = calcular_estado_cumplimiento(
        plazo.fecha_entrega_isl, plazo.fecha_envio, hoy
    ).value
    if plazo.fecha_envio is not None:
        _resolver_alertas_plazo(db, plazo)
    db.flush()
    return plazo
