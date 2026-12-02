"""Montos de las prestaciones por año (COR-06; migración 1640).

CEPA sube cada año la planilla de montos (código y/o glosa de la prestación + monto). El
reporte Ambulatorio toma de aquí el monto de cada prestación según el año de la atención; si
no hay planilla o la prestación no está, el monto queda vacío. Subir de nuevo el mismo año
reemplaza todas sus filas.
"""

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Identity, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class MontoPrestacion(Base):
    __tablename__ = "monto_prestacion"

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=False), primary_key=True)
    anio: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    fila: Mapped[int] = mapped_column(Integer, nullable=False)
    codigo: Mapped[str | None] = mapped_column(String(40), nullable=True)
    glosa: Mapped[str | None] = mapped_column(String(200), nullable=True)
    # Claves normalizadas para el cruce (sin tildes, minúsculas, sin conectores).
    clave_codigo: Mapped[str | None] = mapped_column(String(40), nullable=True)
    clave_glosa: Mapped[str | None] = mapped_column(String(200), nullable=True)
    monto_neto: Mapped[int] = mapped_column(Integer, nullable=False)
    iva: Mapped[int | None] = mapped_column(Integer, nullable=True)
    monto_total: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cargado_por: Mapped[str] = mapped_column(String(80), nullable=False)
    cargado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
