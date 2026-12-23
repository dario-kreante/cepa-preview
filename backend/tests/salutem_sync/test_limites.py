"""Límites de uso de SALUTEM (anexo de FabricApp, 22-12-2026)."""

import json
from datetime import date, datetime, timedelta

import httpx
import pytest

from app.config import Settings
from app.integrations.salutem.client import SalutemHttpClient, crear_limitador
from app.integrations.salutem.errors import SalutemLimiteError
from app.integrations.salutem.limites import ZONA, Consulta, Limitador, es_horario_diurno
from app.integrations.salutem.models import EstadoCitaSalutem
from app.models.salutem_copia import SalutemAtencion, SalutemCita
from app.services.salutem_sync.diurno import dias_del_ciclo
from app.services.salutem_sync.incremental import dia_de_personas
from app.services.salutem_sync.orquestador import OMITIDO, Opciones, correr
from app.services.salutem_sync.ritmo import HorarioDiurnoError, Ritmo

HOY = date(2026, 12, 23)


class Reloj:
    """Reloj simulado: dormir adelanta la hora."""

    def __init__(self, hora: int, minuto: int = 0) -> None:
        self.t = datetime(2026, 12, 23, hora, minuto, tzinfo=ZONA).timestamp()

    def __call__(self) -> float:
        return self.t

    def dormir(self, segundos: float) -> None:
        self.t += segundos

    def ahora(self) -> datetime:
        return datetime.fromtimestamp(self.t, ZONA)


def _limitador(tmp_path, reloj) -> Limitador:
    return Limitador(tmp_path / "limites.json", reloj=reloj, dormir=reloj.dormir)


# ── Limitador ────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("h, m, diurno", [
    (7, 54, False), (7, 55, True), (12, 0, True), (18, 4, True), (18, 5, False), (3, 0, False),
])
def test_horario_diurno_con_margen(h, m, diurno):
    assert es_horario_diurno(datetime(2026, 12, 23, h, m, tzinfo=ZONA)) is diurno


@pytest.mark.parametrize("consulta, hora, espera", [
    (Consulta.CITAS, 12, 12.4), (Consulta.CITAS, 22, 0.25),
    (Consulta.ATENCION, 12, 62.0), (Consulta.ATENCION, 22, 0.25),
    (Consulta.PERSONAS_CREADAS, 12, 605.0), (Consulta.PERSONAS_CREADAS, 22, 605.0),
])
def test_espacia_segun_consulta_y_horario(tmp_path, consulta, hora, espera):
    reloj = Reloj(hora)
    limitador = _limitador(tmp_path, reloj)
    inicio = reloj()
    limitador.esperar_turno(consulta)
    assert reloj() == inicio
    limitador.esperar_turno(consulta)
    assert reloj() - inicio == pytest.approx(espera)


def test_dos_procesos_comparten_el_turno(tmp_path):
    reloj = Reloj(12)
    _limitador(tmp_path, reloj).esperar_turno(Consulta.ATENCION)
    assert not _limitador(tmp_path, reloj).hay_cupo(Consulta.ATENCION)
    assert _limitador(tmp_path, reloj).hay_cupo(Consulta.CITAS)


def test_una_pantalla_no_espera_de_mas_ni_gasta_el_turno(tmp_path):
    reloj = Reloj(12)
    limitador = _limitador(tmp_path, reloj)
    limitador.esperar_turno(Consulta.ARCHIVO)
    with pytest.raises(SalutemLimiteError, match="62 segundos"):
        limitador.esperar_turno(Consulta.ARCHIVO, espera_maxima_s=15)
    reloj.dormir(62)
    assert limitador.hay_cupo(Consulta.ARCHIVO)


def test_archivo_danado_asume_que_se_acaba_de_llamar(tmp_path):
    (tmp_path / "limites.json").write_text("{roto")
    assert not _limitador(tmp_path, Reloj(12)).hay_cupo(Consulta.CITAS)


def test_un_turno_absurdamente_lejano_no_deja_pegado_el_sync(tmp_path):
    reloj = Reloj(12)
    (tmp_path / "limites.json").write_text(json.dumps({"citas": reloj() + 86400}))
    limitador = _limitador(tmp_path, reloj)
    inicio = reloj()
    limitador.esperar_turno(Consulta.CITAS)
    assert reloj() - inicio == pytest.approx(12.4)


@pytest.mark.parametrize("url, forzado, activo", [
    ("https://qa.salutem.cl/api/integraciones/salutem", None, False),
    ("https://api.salutem.cl/api/integraciones/salutem", None, True),
    ("https://qa.salutem.cl/api/integraciones/salutem", True, True),
    ("https://api.salutem.cl/api/integraciones/salutem", False, False),
])
def test_los_limites_van_encendidos_salvo_en_qa(url, forzado, activo):
    ajustes = Settings(_env_file=None, salutem_base_url=url, salutem_limites=forzado)
    assert (crear_limitador(ajustes) is not None) is activo


# ── Reparto del trabajo ──────────────────────────────────────────────────────


def test_los_turnos_recorren_toda_la_ventana_aunque_solo_alcancen_dos_dias():
    vistos = {d for ciclo in range(100, 111) for d in dias_del_ciclo(HOY, ciclo)[:2]}
    assert vistos == {HOY + timedelta(days=i) for i in range(-7, 15) if i}


def test_de_madrugada_se_repasan_los_ultimos_siete_dias_de_personas():
    base = datetime(2026, 12, 23, 2, 0, tzinfo=ZONA)
    dias = {dia_de_personas(base + timedelta(minutes=10 * i)) for i in range(8)}
    assert dias == {HOY - timedelta(days=i) for i in range(8)}
    assert dia_de_personas(datetime(2026, 12, 23, 9, 10, tzinfo=ZONA)) == HOY


# ── Sync completo contra el cliente HTTP real ────────────────────────────────


class ServidorSalutem:
    """Responde como SALUTEM y anota a qué hora llegó cada tipo de consulta."""

    def __init__(self, salutem, reloj) -> None:
        self.salutem, self.reloj = salutem, reloj
        self.recibidas: list[tuple[str, float]] = []

    def __call__(self, peticion: httpx.Request) -> httpx.Response:
        ruta, p = peticion.url.path.rsplit("/", 1)[-1], json.loads(peticion.content)
        s = self.salutem
        if ruta == "cita":
            tipo = "citas"
            campo = "citaFecha" if p["tipo"] == 1 else "citaFechaCreacion"
            r = [c for c in s.citas.values() if c[campo][:10] == p["fechaHoraInicio"][:10]
                 and str(c["estadoCitaId"]) == p["citaEstadoId"]]
        elif ruta == "personas" and "fechaHoraInicio" in p:
            tipo, r = "personas_creadas", []
        elif ruta == "personas":
            tipo, r = "persona", {"demograficos": s.personas[p["persona_id"]]}
        elif ruta == "atencion" and "cita_id" in p:
            tipo, r = "atencion", {**s.citas[p["cita_id"]], **s.atenciones[p["cita_id"]]}
        elif ruta == "atencion":
            tipo, r = "atenciones_persona", []
        elif ruta == "personas-archivos":
            tipo, r = "archivos_persona", []
        else:
            tipo, r = "otra", []
        self.recibidas.append((tipo, self.reloj()))
        self.reloj.dormir(0.2)  # latencia
        return httpx.Response(200, json={"estado": True, "respuesta": r})


# El anexo: (máximo, ventana en segundos).
ANEXO_DIA = {
    "citas": (5, 60), "atencion": (1, 60), "persona": (5, 60), "atenciones_persona": (5, 60),
    "archivos_persona": (5, 60), "personas_creadas": (1, 600),
}
ANEXO_NOCHE = {
    "citas": (5, 1), "atencion": (300, 60), "persona": (5, 1), "atenciones_persona": (5, 1),
    "archivos_persona": (5, 1), "personas_creadas": (1, 600),
}


def _verificar(recibidas, anexo) -> None:
    for tipo, (maximo, ventana) in anexo.items():
        horas = [t for x, t in recibidas if x == tipo]
        for i in range(len(horas) - maximo):
            assert horas[i + maximo] - horas[i] >= ventana, f"{tipo}: {maximo + 1} en menos de {ventana} s"


@pytest.fixture
def montar(tmp_path, salutem, db_session):
    def _montar(hora, minuto=0):
        reloj = Reloj(hora, minuto)
        limitador = _limitador(tmp_path, reloj)
        servidor = ServidorSalutem(salutem, reloj)
        cliente = SalutemHttpClient(
            "https://api.salutem.cl/x", "96", "k",
            transport=httpx.MockTransport(servidor), limitador=limitador,
        )

        def ejecutar(modo, **opciones):
            # Un Ritmo por corrida, como un proceso de cron: solo el archivo se comparte.
            ritmo = Ritmo(2, reloj=reloj, dormir=reloj.dormir, limitador=limitador)
            return correr(
                modo, db_session, cliente, ritmo, ahora=reloj.ahora, habilitado=True,
                dueno="test", opciones=Opciones(**opciones),
            )

        return reloj, servidor, ejecutar

    return _montar


def test_una_manana_de_ciclos_respeta_el_anexo_y_trae_las_atenciones(
    montar, salutem, db_session, monkeypatch
):
    reloj, servidor, ejecutar = montar(9)
    monkeypatch.setattr("app.services.salutem_sync.diurno.time.monotonic", reloj)
    for i in range(12):
        salutem.agregar_persona(500 + i)
        salutem.agregar_cita(9000 + i, 500 + i, HOY - timedelta(days=i % 3))
        salutem.agregar_atencion(9000 + i, especialidadNombre="Psiquiatría")
    salutem.agregar_persona(700)
    salutem.agregar_cita(9500, 700, HOY + timedelta(days=9), EstadoCitaSalutem.AGENDADO, creada="2026-12-01 10:00")

    partida = reloj()
    duraciones = []
    for ciclo in range(12):  # dos horas, una corrida cada 10 minutos
        reloj.t = max(reloj.t, partida + ciclo * 600)
        inicio = reloj()
        assert ejecutar("caliente") == 0
        duraciones.append(reloj() - inicio)

    _verificar(servidor.recibidas, ANEXO_DIA)
    # Cada corrida termina antes de que parta la siguiente.
    assert max(duraciones) < 600
    # En dos horas se vio la ventana completa y todas las atenciones.
    assert db_session.get(SalutemCita, 9500) is not None
    assert all(db_session.get(SalutemAtencion, 9000 + i) is not None for i in range(12))


def test_de_noche_la_ventana_completa_respeta_el_anexo(montar, salutem):
    reloj, servidor, ejecutar = montar(20)
    for i in range(12):
        salutem.agregar_persona(500 + i)
        salutem.agregar_cita(9000 + i, 500 + i, HOY)
        salutem.agregar_atencion(9000 + i)
    for modo in ("caliente", "tibia", "caliente", "fria"):
        assert ejecutar(modo) == 0
    _verificar(servidor.recibidas, ANEXO_NOCHE)


@pytest.mark.parametrize("modo, codigo", [("tibia", 0), ("fria", 0), ("backfill", OMITIDO)])
def test_los_barridos_grandes_no_parten_de_dia(montar, modo, codigo):
    _, servidor, ejecutar = montar(12)
    assert ejecutar(modo) == codigo
    assert servidor.recibidas == []


def test_un_backfill_se_corta_al_llegar_el_dia_y_sigue_a_la_noche(montar, salutem, db_session):
    reloj, servidor, ejecutar = montar(7, 54)
    assert ejecutar("backfill", desde=HOY - timedelta(days=60), dias_futuro=0) == 1
    assert reloj.ahora().hour == 7 and reloj.ahora().minute <= 55
    antes = len(servidor.recibidas)

    reloj.t = Reloj(18, 10).t
    assert ejecutar("backfill", desde=HOY - timedelta(days=60), dias_futuro=0) == 0
    # 61 días × 9 estados en total: la segunda corrida solo hace lo que faltaba, más hoy y el día cortado.
    assert len(servidor.recibidas) - antes < 61 * 9 - 60


def test_solo_noche_corta_antes_de_llamar(tmp_path):
    reloj = Reloj(12)
    ritmo = Ritmo(0, limitador=_limitador(tmp_path, reloj))
    ritmo.solo_noche = True
    with pytest.raises(HorarioDiurnoError):
        ritmo.llamar(lambda: pytest.fail("no debe llamar a SALUTEM"))


def test_la_carga_de_pacientes_pide_un_dia_cada_diez_minutos(montar):
    reloj, servidor, ejecutar = montar(12)
    assert ejecutar("pacientes", desde=HOY - timedelta(days=5)) == 0
    assert [t for t, _ in servidor.recibidas] == ["personas_creadas"] * 6
    _verificar(servidor.recibidas, ANEXO_DIA)


# ── Pantallas ────────────────────────────────────────────────────────────────


def test_la_api_avisa_cuanto_esperar():
    from fastapi.testclient import TestClient

    from app.main import app

    @app.get("/_prueba_limite")
    def _falla():
        raise SalutemLimiteError(41.2)

    try:
        r = TestClient(app).get("/_prueba_limite")
    finally:
        app.router.routes[:] = [x for x in app.router.routes if getattr(x, "path", "") != "/_prueba_limite"]
    assert r.status_code == 503
    assert r.headers["Retry-After"] == "42"
    assert "42 segundos" in r.json()["detail"]
