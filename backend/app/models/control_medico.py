"""Modelo ControlMedico — tabla del módulo de Controles Médicos (EPIC-06).

Columnas base:          CEPA-060 (Task 3)
Próximo control:        CEPA-061 (Task 5, migración 0061)
Licencia / RECA:        CEPA-062 (Task 7, migración 0062)
"""

import json
from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.domain.addendum import es_addendum


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ControlMedico(Base):
    """Control médico periódico de un paciente del CEPA.

    Vinculado al ingreso (folio). La semana del control se calcula automáticamente
    en la capa de servicio y se persiste como campo de solo lectura (RN-3 CEPA-060).
    """

    __tablename__ = "control_medico"
    __table_args__ = (
        Index("ix_ctrl_med_sal_cita", "salutem_cita_id"),
        Index("ix_ctrl_med_profesional", "profesional_id"),
    )

    # ── Clave primaria ────────────────────────────────────────────────────────
    id: Mapped[int] = mapped_column(BigInteger, Identity(always=False), primary_key=True)

    # ── Vínculo al ingreso/folio (RN-1 CEPA-060) ─────────────────────────────
    ingreso_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("ingreso.id"), nullable=False, index=True
    )

    # ── Campos base del control (CEPA-060) ───────────────────────────────────
    fecha_control: Mapped[date] = mapped_column(Date, nullable=False)
    semana_control: Mapped[int] = mapped_column(Integer, nullable=False)
    medico_tratante: Mapped[str] = mapped_column(String(160), nullable=False)
    region_derivacion: Mapped[str] = mapped_column(String(80), nullable=False)

    # ── Próximo control (CEPA-061, migración 0061) ───────────────────────────
    proximo_control: Mapped[date | None] = mapped_column(Date, nullable=True)
    proximo_agendado: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # ── Licencia médica asociada (CEPA-062, migración 0062) ──────────────────
    tiene_licencia: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # campos obligatorios solo si tiene_licencia=True
    resumen_termino_lm: Mapped[str | None] = mapped_column(String(500), nullable=True)
    total_dias_lm: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tipo_licencia: Mapped[str | None] = mapped_column(String(20), nullable=True)
    tipo_reposo: Mapped[str | None] = mapped_column(String(10), nullable=True)
    gaf: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # SALUTEM registra el GAF como tramo ("51-60"), no como número (migración 1280).
    gaf_tramo: Mapped[str | None] = mapped_column(String(10), nullable=True)

    # ── Evaluación clínica (migración 1310) ─────────────────────────────────
    # Campos de la ficha del CEPA en SALUTEM; también se editan en SIGE.
    tiempo_estimado_tratamiento: Mapped[str | None] = mapped_column(String(80), nullable=True)
    proyeccion_reintegro: Mapped[str | None] = mapped_column(String(80), nullable=True)
    factores_riesgo: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # ── Alta, sesiones y reintegro (migración 1450) ────────────────────────
    # Solo lectura desde SALUTEM y tal como vienen: allá la fecha de alta y las sesiones
    # son texto libre, y el tipo de alta no usa el catálogo de cierre del caso.
    tipo_alta: Mapped[str | None] = mapped_column(String(80), nullable=True)
    fecha_alta: Mapped[str | None] = mapped_column(String(80), nullable=True)
    numero_sesion_actual: Mapped[str | None] = mapped_column(String(20), nullable=True)
    numero_sesiones_tratamiento: Mapped[str | None] = mapped_column(String(20), nullable=True)
    observaciones_reintegro: Mapped[str | None] = mapped_column(Text, nullable=True)

    # ── RECA y observaciones (CEPA-062, siempre editables) ───────────────────
    estado_reca: Mapped[str | None] = mapped_column(String(20), nullable=True)
    observaciones: Mapped[str | None] = mapped_column(Text, nullable=True)

    # ── Notas de SALUTEM (migración 1570, QA-008) ───────────────────────────
    # Las notas de la atención (``contenido["notas"]``), ya en texto plano, como JSON:
    # [{"fecha": "2026-11-23T12:07:28", "profesional": "...", "texto": "..."}]. La fecha es
    # la hora local de Santiago, sin zona. Solo lectura: la escribe el sync. CLOB en Oracle:
    # se compara en Python, nunca con ``=`` en SQL. Cuáles son addendum se decide al leer
    # (app.domain.addendum).
    notas_salutem: Mapped[str | None] = mapped_column(Text, nullable=True)
    # QA-010c (migración 1620): campos «Medidas de mitigación» y «Verificación de medidas» de
    # la ficha de SALUTEM, tal como vienen.
    medidas_mitigacion: Mapped[str | None] = mapped_column(String(300), nullable=True)
    verificacion_medidas: Mapped[str | None] = mapped_column(String(20), nullable=True)

    @property
    def notas(self) -> list[dict[str, Any]]:
        if not self.notas_salutem:
            return []
        try:
            notas = json.loads(self.notas_salutem)
        except ValueError:
            return []
        if not isinstance(notas, list):
            return []
        return [
            {**n, "es_addendum": es_addendum(n.get("texto"))} for n in notas if isinstance(n, dict)
        ]

    @property
    def tiene_addendum(self) -> bool:
        return any(n["es_addendum"] for n in self.notas)

    # ── Origen (migración 1270) ──────────────────────────────────────────────
    # "CEPA" = cargado en SIGE; "SALUTEM" = creado por el sync desde una atención.
    # salutem_cita_id evita duplicarlo al volver a vincular (sin UNIQUE: en Oracle una
    # clave compuesta con NULL choca con los controles manuales del mismo ingreso).
    origen: Mapped[str] = mapped_column(String(20), nullable=False, default="CEPA", server_default="CEPA")
    salutem_cita_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    # Campos corregidos a mano en SIGE (migración 1390), separados por coma. El sync de
    # SALUTEM no los vuelve a escribir: un adendum del médico corrige los días de licencia
    # sin tocar la ficha, y esa corrección debe quedarse (reunión 29-10, D4).
    campos_editados: Mapped[str | None] = mapped_column(String(500), nullable=True)

    @property
    def campos_editados_set(self) -> set[str]:
        return {c for c in (self.campos_editados or "").split(",") if c}

    def marcar_editados(self, campos: set[str]) -> None:
        todos = self.campos_editados_set | campos
        self.campos_editados = ",".join(sorted(todos)) or None

    # ── Profesional del catálogo (migración 1350) ────────────────────────────
    # El sync lo llena desde ``profesionalId``; en controles manuales, el selector.
    profesional_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("profesional.id"), nullable=True
    )

    # ── Metadatos ─────────────────────────────────────────────────────────────
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    # ── Relación ──────────────────────────────────────────────────────────────
    ingreso: Mapped["Ingreso"] = relationship(  # noqa: F821
        back_populates="controles_medicos"
    )
