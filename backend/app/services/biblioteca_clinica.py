"""Biblioteca clínica del paciente en SALUTEM (WA-01, WhatsApp de Pilar del 01-12-2026).

El listado de ``personas-archivos`` de SALUTEM trae ahora la carpeta de cada archivo
(``directorioId`` / ``directorioNombre``) y acepta ``directorio_id`` para filtrar. No hay un
endpoint que liste las carpetas, así que:

- Con ``SALUTEM_DIRECTORIO_BIBLIOTECA_ID`` configurado, se pide solo esa carpeta.
- Sin él, se lista toda la biblioteca de la persona agrupada por carpeta y se marca como
  biblioteca clínica la carpeta cuyo nombre contiene ``SALUTEM_DIRECTORIO_BIBLIOTECA_NOMBRE``
  («biblioteca» por defecto). Así se ve qué carpetas existen y su id, para fijarlo después.

Se consulta en vivo (la copia de archivos del sync solo cubre a quien tuvo un control en los
últimos días) y el contenido no se guarda: se entrega al navegador y se descarta.
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy.orm import Session

from app.config import get_settings
from app.integrations.salutem.errors import SalutemError, SalutemLimiteError
from app.integrations.salutem.models import ArchivoSalutem, ContenidoArchivo
from app.integrations.salutem.protocol import SalutemClientProtocol
from app.services.archivos_control import personas_de_paciente

SIN_CARPETA = "Sin carpeta"


def _clave(texto: str) -> str:
    base = unicodedata.normalize("NFD", texto or "")
    return "".join(c for c in base if unicodedata.category(c) != "Mn").casefold().strip()


@dataclass
class Carpeta:
    directorio_id: int | None
    directorio_nombre: str
    es_biblioteca: bool
    archivos: list[ArchivoSalutem] = field(default_factory=list)


@dataclass
class Biblioteca:
    directorio_configurado: int | None
    carpetas: list[Carpeta]
    error: str | None = None


def _es_biblioteca(a: ArchivoSalutem, directorio_id: int | None, nombre: str) -> bool:
    if directorio_id is not None:
        return a.directorio_id == directorio_id
    return bool(nombre) and nombre in _clave(a.directorio_nombre or "")


def biblioteca_de_paciente(db: Session, paciente_id: int, cliente: SalutemClientProtocol) -> Biblioteca:
    ajustes = get_settings()
    dir_id = ajustes.salutem_directorio_biblioteca_id
    nombre = _clave(ajustes.salutem_directorio_biblioteca_nombre)
    archivos: list[ArchivoSalutem] = []
    error = None
    for persona in sorted(personas_de_paciente(db, paciente_id)):
        try:
            archivos += cliente.listar_archivos(persona, dir_id)
        except SalutemLimiteError as e:
            error = str(e)
        except SalutemError:
            error = "SALUTEM no respondió: la biblioteca puede estar incompleta."
    carpetas: dict[tuple[int | None, str], Carpeta] = {}
    for a in archivos:
        clave = (a.directorio_id, a.directorio_nombre or SIN_CARPETA)
        carpeta = carpetas.setdefault(
            clave, Carpeta(a.directorio_id, clave[1], _es_biblioteca(a, dir_id, nombre))
        )
        carpeta.archivos.append(a)
    for c in carpetas.values():
        c.archivos.sort(key=lambda a: (a.fecha_creacion or datetime.min, a.archivo_id), reverse=True)
    ordenadas = sorted(carpetas.values(), key=lambda c: (not c.es_biblioteca, _clave(c.directorio_nombre)))
    return Biblioteca(directorio_configurado=dir_id, carpetas=ordenadas, error=error)


def contenido_de_archivo(
    db: Session, paciente_id: int, archivo_id: int, cliente: SalutemClientProtocol
) -> ContenidoArchivo | None:
    """El archivo, solo si está en la biblioteca (o en la carpeta configurada) de una persona
    del paciente: se lista primero y se descarga con la persona dueña. None si no es suyo."""
    dir_id = get_settings().salutem_directorio_biblioteca_id
    for persona in sorted(personas_de_paciente(db, paciente_id)):
        if any(a.archivo_id == archivo_id for a in cliente.listar_archivos(persona, dir_id)):
            return cliente.obtener_archivo(persona, archivo_id)
    return None
