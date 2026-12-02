"""Catálogos de fármacos por convenio (QA-010 / QA-013, 23-11-2026).

- ``FarmacoCanasta``: canasta del Convenio 002 (código SAP, descripción, principio activo, marca…).
- ``FarmacoExternalizado``: lista «Externalizado» con la glosa truncada del ISL y la marca de
  Convenio 001 y/o 002.

Datos del sistema sembrados por la migración 1580 desde ``app/data/farmacos_convenio.json``.
"""

from datetime import date, datetime

from sqlalchemy import BigInteger, Boolean, Date, DateTime, Identity, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class FarmacoCanasta(Base):
    __tablename__ = "farmaco_canasta"

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=False), primary_key=True)
    codigo_sap: Mapped[str] = mapped_column(String(20), nullable=False, unique=True)
    descripcion: Mapped[str] = mapped_column(String(120), nullable=False)
    principio_activo: Mapped[str | None] = mapped_column(String(120), nullable=True)
    bioequivalencia: Mapped[str | None] = mapped_column(String(5), nullable=True)
    detalle_be: Mapped[str | None] = mapped_column(String(40), nullable=True)
    marca: Mapped[str | None] = mapped_column(String(80), nullable=True)
    familia: Mapped[str | None] = mapped_column(String(120), nullable=True)
    laboratorio: Mapped[str | None] = mapped_column(String(120), nullable=True)


class FarmacoExternalizado(Base):
    __tablename__ = "farmaco_externalizado"

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=False), primary_key=True)
    glosa: Mapped[str] = mapped_column(String(60), nullable=False)
    convenio_001: Mapped[bool] = mapped_column(Boolean, nullable=False)
    convenio_002: Mapped[bool] = mapped_column(Boolean, nullable=False)


class RetiroExternalizado(Base):
    """Una fila de la planilla mensual de retiros de Externalizado (QA-013; migración 1610).

    ``rut`` va normalizado (sin puntos ni guion, DV en mayúscula). Subir de nuevo el mismo
    ``mes`` (AAAA-MM) reemplaza todas sus filas.
    """

    __tablename__ = "retiro_externalizado"

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=False), primary_key=True)
    mes: Mapped[str] = mapped_column(String(7), nullable=False, index=True)
    fila: Mapped[int] = mapped_column(Integer, nullable=False)
    rut: Mapped[str] = mapped_column(String(12), nullable=False, index=True)
    paciente: Mapped[str | None] = mapped_column(String(160), nullable=True)
    medicamento: Mapped[str] = mapped_column(String(200), nullable=False)
    cantidad: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # Columna opcional de la planilla: si se retiró menos que esto, es retiro parcial.
    cantidad_indicada: Mapped[int | None] = mapped_column(Integer, nullable=True)
    fecha_retiro: Mapped[date | None] = mapped_column(Date, nullable=True)
    cargado_por: Mapped[str] = mapped_column(String(80), nullable=False)
    cargado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
