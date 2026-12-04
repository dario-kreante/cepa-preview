"""Reporte «Ambulatorio» en el formato de la plataforma ISL (QA del 23-11-2026).

La clienta pidió agregar «región», «código región», «comuna» y «código comuna» al reporte de
SIGE. SIGE arma el reporte de atenciones con las columnas de la planilla de la plataforma ISL
(REGION, COMUNA, NUMERO DE CUENTA, OPA, ODA, RUT_BENEFICIARIO, …) con lo que sabe:

- Una fila por atención realizada (cita ``realizada``) en el período, de pacientes con ingreso.
- Región / comuna y sus códigos CUT (``app.domain.comunas``). El código de región sale de la
  comuna si se conoce; si no, de la región del paciente.
- OPA / ODA: la orden de SIGE que cubre la fecha de la atención (misma regla que el cruce de
  cobertura del reporte de ODA), en la columna que corresponde a su tipo.
- Código y glosa de la prestación: las prestaciones de la cita en SALUTEM
  (``salutem_cita.contenido.prestaciones``: ``codigo`` y ``nombre``). Son los códigos internos de
  SALUTEM, no los del arancel ISL. Sin prestaciones, la glosa es la especialidad.
- Hora: la hora de inicio de la cita en SALUTEM.
- N° de cuenta: SIGE no lo tiene; queda vacío (COR-04).
- Montos: de la planilla anual de montos que sube CEPA (COR-06, ``montos_prestacion``), según el
  año de la atención; vacíos si no hay planilla o la prestación no está.
"""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, time

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.agendamiento.salutem import lotes
from app.domain.comunas import REGIONES, buscar_comuna, clave_texto, codigo_region
from app.models.cita import Cita
from app.models.ingreso import Ingreso
from app.models.oda import Oda
from app.models.paciente import Paciente
from app.models.salutem_copia import SalutemAtencion, SalutemCita, SalutemPersona
from app.services.salutem_sync.filtro import cruce_con_paciente
from app.services.cobertura_oda import oda_que_cubre
from app.services.excel import planilla
from app.services.montos_prestacion import Tarifario
from app.services.reporte_odas import aplicar_programa, aplicar_region, tipo_visible

SEPARADOR = " / "


@dataclass
class FilaAmbulatorio:
    cita_id: int
    region: str | None
    codigo_region: str | None
    comuna: str | None
    codigo_comuna: str | None
    numero_cuenta: str | None
    opa: str | None
    oda: str | None
    rut: str | None
    nombre: str
    cantidad: int
    codigo_prestacion: str | None
    glosa_prestacion: str | None
    fecha: date
    hora: str | None
    monto_neto: int | None
    iva: int | None
    monto_total: int | None
    folio: str
    programa: str | None
    origen: str = "SALUTEM"
    # QA-015: la glosa no está en la lista de prestaciones del Ambulatorio (hasta COR-05).
    revisar: bool = False
    # QA-014 (Pilar 04-12): en las filas EPT, epetista, N° de entrevistas y sus fechas.
    epetista: str | None = None
    num_entrevistas: int | None = None
    fechas_entrevista: str | None = None


# QA-014 (QA 25-11): prestaciones del Seguimiento EPT que van al Ambulatorio aunque el
# paciente no tenga atenciones en el mes.
# Glosas y códigos como en la planilla de la plataforma ISL (Ejemplo Ambulatorio, 23-11).
GLOSA_ENTREVISTA_EPT = "EVALUACIÓN DE PUESTO DE TRABAJO"
CODIGO_ENTREVISTA_EPT = "CISL3001002"
GLOSA_INFORME_EPT = "INFORME DE EPT"
CODIGO_INFORME_EPT = "CISL0103003"
GLOSA_PORTAL_PERITAJE = "PORTAL PERITAJE"
GLOSA_OBSTACULIZACION = "OBSTACULIZACIÓN"

# QA-015 (QA 25-11): prestaciones que no se pagan y no van al Ambulatorio. Se comparan por
# palabras (sin tildes, mayúsculas ni conectores), así «Registro primera acogida» o
# «Evaluación médica - PAPT» también cuentan.
PRESTACIONES_NO_PAGADAS = (
    "contencion psicologica",
    "evaluacion medica papt",
    "epicrisis",
    "gestion administrativa",
    "registro primera acogida",
)
# QA-015: las prestaciones que sí se informan en el Ambulatorio (lista de Pilar). Una glosa que
# no coincide con ninguna se deja en el reporte marcada «REVISAR» hasta tener la tabla de
# equivalencias de SALUTEM (COR-05).
PRESTACIONES_AMBULATORIO = (
    "psicologia", "medico", "medica", "medico at", "medica at", "evaluacion medica",
    "evaluacion psicologica", "evaluacion psiquiatrica", "psiquiatria",
    "primera consulta medica ep", "primera consulta medica at", "evaluacion de puesto de trabajo",
    "informe de ept", "portal peritaje", "obstaculizacion",
)
_CONECTORES = {"de", "del", "la", "el", "y", "a"}


def _palabras(texto: str | None) -> list[str]:
    return [p for p in re.findall(r"[a-z0-9]+", clave_texto(texto or "")) if p not in _CONECTORES]


def no_se_paga(glosa: str | None) -> bool:
    if not glosa:
        return False
    palabras = set(_palabras(glosa))
    return any(set(_palabras(p)) <= palabras for p in PRESTACIONES_NO_PAGADAS)


_RECONOCIDAS = {" ".join(_palabras(p)) for p in PRESTACIONES_AMBULATORIO}


def glosa_reconocida(glosa: str | None) -> bool:
    """La glosa (o cada una, si vienen unidas con « / ») es de la lista de Pilar. «Médico/a» y
    «Médico/a AT» se leen sin la «/a»."""
    if not glosa:
        return False
    partes = [g for g in glosa.split(SEPARADOR) if g.strip()]
    return all(
        " ".join(_palabras(re.sub(r"/\s*a\b", "", g, flags=re.I))) in _RECONOCIDAS for g in partes
    )


def _es_convenio_isl(origen: object) -> bool:
    """QA-015: origen de la persona en SALUTEM «Convenio ISL …» (Maule, Biobío, …)."""
    return isinstance(origen, str) and "convenio isl" in clave_texto(origen)


def _es_particular(financiador: object) -> bool:
    return isinstance(financiador, str) and clave_texto(financiador) == "particular"


def formato_rut(rut: str | None) -> str | None:
    """RUT de la plantilla de carga: sin puntos y con guion («12345678-9»)."""
    if not rut:
        return rut
    limpio = rut.replace(".", "").replace("-", "").replace(" ", "").upper()
    if len(limpio) < 2:
        return rut
    return f"{limpio[:-1]}-{limpio[-1]}"


def _texto(valor) -> str | None:
    if valor is None:
        return None
    valor = str(valor).strip()
    return valor or None


def _hora(contenido: dict | None) -> str | None:
    """«09:00:00» → «09:00». `/cita` usa citaHoraInicio; `/atencion`, citaHorarioInicio."""
    contenido = contenido or {}
    hora = _texto(contenido.get("citaHoraInicio") or contenido.get("citaHorarioInicio"))
    return hora[:5] if hora else None


def prestaciones_de(contenido: dict | None) -> list[tuple[str | None, str | None]]:
    """(código, nombre) de cada prestación de la cita de SALUTEM, sin repetir."""
    crudas = (contenido or {}).get("prestaciones")
    if not isinstance(crudas, list):
        return []
    vistas: dict[tuple[str | None, str | None], None] = {}
    for p in crudas:
        if not isinstance(p, dict):
            continue
        codigo = _texto(p.get("codigo"))
        nombre = _texto(p.get("nombre") or p.get("glosa"))
        if codigo or nombre:
            vistas[(codigo, nombre)] = None
    return list(vistas)


def _ubicacion(p: Paciente) -> tuple[str | None, str | None, str | None, str | None]:
    """(región, código región, comuna, código comuna)."""
    comuna = buscar_comuna(p.comuna)
    if comuna is not None:
        cod_comuna, nombre, cod_region = comuna
        return REGIONES[cod_region], cod_region, nombre, cod_comuna
    return p.region, codigo_region(p.region), _texto(p.comuna), None


def _unir(valores: list[str | None]) -> str | None:
    limpios = [v for v in valores if v]
    return SEPARADOR.join(limpios) if limpios else None


def construir_filas(
    db: Session,
    desde: date,
    hasta: date,
    *,
    programa: str | None = None,
    region: str | None = None,
) -> list[FilaAmbulatorio]:
    stmt = (
        select(Cita, Ingreso, Paciente)
        .join(Ingreso, Cita.ingreso_id == Ingreso.id)
        .join(Paciente, Ingreso.paciente_id == Paciente.id)
        .where(Cita.estado == "realizada", Cita.fecha >= desde, Cita.fecha <= hasta)
    )
    stmt = aplicar_programa(stmt, programa)
    stmt = aplicar_region(db, stmt, region)
    filas = db.execute(stmt.order_by(Cita.fecha.asc(), Paciente.nombre.asc(), Cita.id.asc())).all()
    if not filas:
        # QA-014: las prestaciones EPT salen aunque no haya atenciones en el período.
        resultado = _filas_ept(db, desde, hasta, programa=programa, region=region, odas=None)
        resultado.sort(key=lambda f: (f.fecha, f.hora or "", f.nombre, f.cita_id))
        return aplicar_montos(db, resultado)

    # Órdenes de todos los ingresos de cada paciente: la ODA puede estar en otro folio.
    paciente_ids = {p.id for _, _, p in filas}
    odas: dict[int, list[Oda]] = defaultdict(list)
    for lote in lotes(paciente_ids):  # Oracle: máximo 1000 valores por IN
        for oda, pid in db.execute(
            select(Oda, Ingreso.paciente_id)
            .join(Ingreso, Oda.ingreso_id == Ingreso.id)
            .where(Ingreso.paciente_id.in_(lote))
        ).all():
            odas[pid].append(oda)

    salutem_ids = {c.salutem_cita_id for c, _, _ in filas if c.salutem_cita_id is not None}
    contenido_cita: dict[int, dict] = {}
    contenido_atencion: dict[int, dict] = {}
    for lote in lotes(salutem_ids):
        for cid, contenido in db.execute(
            select(SalutemCita.cita_id, SalutemCita.contenido).where(SalutemCita.cita_id.in_(lote))
        ).all():
            contenido_cita[cid] = contenido or {}
        for cid, contenido in db.execute(
            select(SalutemAtencion.cita_id, SalutemAtencion.contenido).where(
                SalutemAtencion.cita_id.in_(lote)
            )
        ).all():
            contenido_atencion[cid] = contenido or {}

    # QA-015: origen de la persona en SALUTEM (Convenio ISL …).
    origen_de: dict[int, object] = {}
    for lote in lotes(paciente_ids):
        for pid, contenido in db.execute(
            select(Paciente.id, SalutemPersona.contenido)
            .join(SalutemPersona, cruce_con_paciente())
            .where(Paciente.id.in_(lote))
        ).all():
            # Con varias personas de SALUTEM, basta que una sea de convenio ISL.
            if _es_convenio_isl((contenido or {}).get("origen")) or pid not in origen_de:
                origen_de[pid] = (contenido or {}).get("origen")

    resultado: list[FilaAmbulatorio] = []
    for cita, ing, pac in filas:
        c_cita = contenido_cita.get(cita.salutem_cita_id or -1)
        c_atencion = contenido_atencion.get(cita.salutem_cita_id or -1)
        # QA-015: solo origen Convenio ISL y sin financiador Particular.
        if not _es_convenio_isl(origen_de.get(pac.id)):
            continue
        financiador = (c_cita or {}).get("financiadorNombre") or (c_atencion or {}).get("financiadorNombre")
        if _es_particular(financiador):
            continue
        region_nombre, cod_region, comuna, cod_comuna = _ubicacion(pac)
        orden = oda_que_cubre(odas.get(pac.id, []), cita.fecha)
        opa = oda = None
        if orden is not None:
            if tipo_visible(orden.tipo_orden) == "OPA":
                opa = orden.identificador
            else:
                oda = orden.identificador

        prestaciones = prestaciones_de(c_cita) or prestaciones_de(c_atencion)
        if prestaciones:
            # QA-015: las prestaciones que no se pagan no van; sin ninguna, la atención tampoco.
            prestaciones = [(c, n) for c, n in prestaciones if not no_se_paga(n)]
            if not prestaciones:
                continue
            codigo = _unir([c for c, _ in prestaciones])
            glosa = _unir([n for _, n in prestaciones])
        else:
            codigo = None
            glosa = _texto(cita.especialidad) or _texto(ing.especialidad)
            if no_se_paga(glosa):
                continue

        resultado.append(
            FilaAmbulatorio(
                cita_id=cita.id,
                region=region_nombre,
                codigo_region=cod_region,
                comuna=comuna,
                codigo_comuna=cod_comuna,
                numero_cuenta=None,
                opa=opa,
                oda=oda,
                rut=formato_rut(pac.rut),
                nombre=pac.nombre,
                cantidad=1,
                codigo_prestacion=codigo,
                glosa_prestacion=glosa,
                fecha=cita.fecha,
                hora=_hora(c_cita) or _hora(c_atencion),
                monto_neto=None,
                iva=None,
                monto_total=None,
                folio=ing.folio,
                programa=ing.programa,
                revisar=not glosa_reconocida(glosa),
            )
        )
    resultado.extend(_filas_ept(db, desde, hasta, programa=programa, region=region, odas=None))
    resultado.sort(key=lambda f: (f.fecha, f.hora or "", f.nombre, f.cita_id))
    return aplicar_montos(db, resultado)


def aplicar_montos(db: Session, filas: list[FilaAmbulatorio]) -> list[FilaAmbulatorio]:
    """COR-06: monto de cada fila según la planilla de montos del año de la atención."""
    tarifario = Tarifario(db, {f.fecha.year for f in filas})
    for f in filas:
        m = tarifario.monto(f.fecha.year, f.codigo_prestacion, f.glosa_prestacion, f.cantidad)
        if m is not None:
            f.monto_neto, f.iva, f.monto_total = m.neto, m.iva, m.total
    return filas


def faltantes_informe(caso, fecha_envio) -> list[str]:
    """Lo que le falta a un caso EPT para que su informe salga en el Ambulatorio (QA-014)."""
    falta = []
    if fecha_envio is None:
        falta.append("fecha de envío")
    if not caso.fechas_entrevista:
        falta.append("fechas de entrevista")
    if not (caso.eista or "").strip():
        falta.append("epetista")
    return falta


def _filas_ept(
    db: Session,
    desde: date,
    hasta: date,
    *,
    programa: str | None,
    region: str | None,
    odas: dict[int, list[Oda]] | None,
) -> list[FilaAmbulatorio]:
    """QA-014: por caso EPT, una fila «Evaluación de puesto de trabajo» con la cantidad de
    entrevistas del período, una por informe enviado en el período (informe = Sí), una por
    carga en el portal de peritaje (portal = Sí, con la fecha de entrega ISL) y una por
    obstaculización. ``cita_id`` negativo: no son citas."""
    from app.models.ept import CasoEpt, EntrevistaEpt, PlazoEpt

    stmt = (
        select(CasoEpt, Ingreso, Paciente)
        .join(Ingreso, CasoEpt.ingreso_id == Ingreso.id)
        .join(Paciente, Ingreso.paciente_id == Paciente.id)
    )
    stmt = aplicar_programa(stmt, programa)
    stmt = aplicar_region(db, stmt, region)
    en_periodo = lambda d: d is not None and desde <= d <= hasta  # noqa: E731
    # (id, código, glosa, fecha, cantidad, caso, ingreso, paciente)
    eventos: list[tuple] = []
    casos = db.execute(
        stmt.options(selectinload(CasoEpt.entrevistas), selectinload(CasoEpt.plazo))
        .where(
            select(EntrevistaEpt.id).where(
                EntrevistaEpt.caso_ept_id == CasoEpt.id,
                EntrevistaEpt.fecha >= desde,
                EntrevistaEpt.fecha <= hasta,
            ).exists()
            | select(PlazoEpt.id).where(
                PlazoEpt.caso_ept_id == CasoEpt.id,
                ((PlazoEpt.fecha_envio >= desde) & (PlazoEpt.fecha_envio <= hasta))
                | ((PlazoEpt.fecha_entrega_isl >= desde) & (PlazoEpt.fecha_entrega_isl <= hasta)),
            ).exists()
        )
    ).all()
    for caso, ing, pac in casos:
        base = -(caso.id * 10)
        entrevistas = [f for f in caso.fechas_entrevista if en_periodo(f)]
        if entrevistas:
            # Una fila por caso con la cantidad de entrevistas del período (la última fecha).
            eventos.append((base - 1, CODIGO_ENTREVISTA_EPT, GLOSA_ENTREVISTA_EPT, max(entrevistas),
                            len(entrevistas), caso, ing, pac))
        plazo = caso.plazo
        envio = plazo.fecha_envio if plazo is not None else None
        # QA-014 (Pilar 04-12): el informe sale solo con fecha de envío, epetista y fechas de
        # entrevista (el N° de entrevistas es la cantidad de fechas). Ver faltantes_informe.
        if caso.informe_realizado and en_periodo(envio) and not faltantes_informe(caso, envio):
            eventos.append((base - 2, CODIGO_INFORME_EPT, GLOSA_INFORME_EPT, envio, 1, caso, ing, pac))
        entrega = plazo.fecha_entrega_isl if plazo is not None else None
        if caso.portal_peritaje and caso.portal_peritaje_habilitado and en_periodo(entrega):
            eventos.append((base - 3, None, GLOSA_PORTAL_PERITAJE, entrega, 1, caso, ing, pac))
        # Obstaculización: va con el envío del informe del período o, si no, con las entrevistas.
        if (caso.obstaculizaciones or "").strip():
            fecha_obs = envio if en_periodo(envio) else (max(entrevistas) if entrevistas else None)
            if fecha_obs is not None:
                eventos.append((base - 4, None, GLOSA_OBSTACULIZACION, fecha_obs, 1, caso, ing, pac))
    if not eventos:
        return []
    if odas is None:
        odas = defaultdict(list)
        ids = {e[-1].id for e in eventos}
        for lote in lotes(ids):
            for oda, pid in db.execute(
                select(Oda, Ingreso.paciente_id)
                .join(Ingreso, Oda.ingreso_id == Ingreso.id)
                .where(Ingreso.paciente_id.in_(lote))
            ).all():
                odas[pid].append(oda)
    filas = []
    for cid, codigo, glosa, fecha, cantidad, caso, ing, pac in eventos:
        region_nombre, cod_region, comuna, cod_comuna = _ubicacion(pac)
        orden = oda_que_cubre(odas.get(pac.id, []), fecha)
        opa = oda = None
        if orden is not None:
            if tipo_visible(orden.tipo_orden) == "OPA":
                opa = orden.identificador
            else:
                oda = orden.identificador
        filas.append(
            FilaAmbulatorio(
                cita_id=cid, region=region_nombre, codigo_region=cod_region, comuna=comuna,
                codigo_comuna=cod_comuna, numero_cuenta=None, opa=opa, oda=oda,
                rut=formato_rut(pac.rut), nombre=pac.nombre, cantidad=cantidad,
                codigo_prestacion=codigo, glosa_prestacion=glosa,
                fecha=fecha, hora=None, monto_neto=None, iva=None, monto_total=None,
                folio=ing.folio, programa=ing.programa, origen="EPT",
                epetista=_texto(caso.eista), num_entrevistas=len(caso.fechas_entrevista) or None,
                fechas_entrevista=", ".join(f.strftime("%d-%m-%Y") for f in sorted(caso.fechas_entrevista)) or None,
            )
        )
    return filas


# ── Excel ──────────────────────────────────────────────────────────────────────

ENCABEZADOS_EXCEL = (
    "Región", "Código región", "Comuna", "Código comuna", "N° cuenta", "OPA", "ODA", "RUT",
    "Nombre", "Cantidad", "Código prestación", "Glosa prestación", "Fecha", "Hora",
    "Monto neto", "IVA", "Monto total", "Folio", "Programa", "Observación",
    # QA-014 (Pilar 04-12): datos del Seguimiento EPT en sus filas.
    "Epetista", "N° entrevistas", "Fechas de entrevista",
)


def _codigo_numerico(codigo: str | None) -> int | str | None:
    """Los códigos CUT van como número en la planilla del ISL (9 y 9101, no «09» ni «09101»)."""
    return int(codigo) if codigo and codigo.isdigit() else codigo


def _hora_excel(hora: str | None) -> time | str | None:
    """«09:30» → hora de Excel (como HORA_PRESTACION de la plantilla); si no se entiende, el texto."""
    if not hora:
        return None
    try:
        h, m = hora.split(":")[:2]
        return time(int(h), int(m))
    except ValueError:
        return hora


def generar_excel(filas: list[FilaAmbulatorio]) -> bytes:
    return planilla(
        "Ambulatorio",
        ENCABEZADOS_EXCEL,
        (
            [
                f.region, _codigo_numerico(f.codigo_region), f.comuna,
                _codigo_numerico(f.codigo_comuna), f.numero_cuenta, f.opa, f.oda, f.rut,
                f.nombre, f.cantidad, f.codigo_prestacion, f.glosa_prestacion, f.fecha, _hora_excel(f.hora),
                f.monto_neto, f.iva, f.monto_total, f.folio, f.programa,
                "REVISAR glosa" if f.revisar else None,
                f.epetista, f.num_entrevistas, f.fechas_entrevista,
            ]
            for f in filas
        ),
        anchos=(16, 10, 18, 10, 12, 12, 12, 14, 32, 9, 14, 34, 12, 8, 11, 9, 11, 14, 18, 14),
    )
