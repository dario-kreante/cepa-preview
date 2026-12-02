"""Cliente HTTP de SALUTEM — contrato verificado contra QA el 2026-09-07.

Los casos de este archivo replican comportamientos REALES observados en el
ambiente de pruebas, no lo que promete la documentación. En particular: la API
responde HTTP 200 incluso al rechazar la credencial, y `estado` llega como
booleano en éxito pero como string "false" en error.

Se usa httpx.MockTransport para no salir a la red: se ejerce el cliente de
verdad, solo se sustituye el transporte.
"""

import json
from datetime import date

import httpx
import pytest

from app.integrations.salutem.client import SalutemHttpClient
from app.integrations.salutem.errors import (
    SalutemAuthError,
    SalutemError,
    SalutemRequestError,
    SalutemUnavailableError,
)
from app.integrations.salutem.models import EstadoCitaSalutem, TipoFechaCita
from app.integrations.salutem.protocol import SalutemClientProtocol

BASE = "https://qa.salutem.cl/api/integraciones/salutem"
EMPRESA = "96"
KEY = "api-key-de-prueba"


def _cliente(handler) -> SalutemHttpClient:
    return SalutemHttpClient(
        base_url=BASE,
        empresa=EMPRESA,
        api_key=KEY,
        transport=httpx.MockTransport(handler),
    )


def _ok(respuesta):
    """Envoltorio de éxito tal como lo devuelve SALUTEM."""
    return httpx.Response(
        200, json={"estado": True, "api": "x", "parametros": {}, "respuesta": respuesta}
    )


def _falla(mensaje):
    """Error de SALUTEM: HTTP 200 y `estado` como string "false"."""
    return httpx.Response(200, json={"estado": "false", "mensaje": mensaje})


# ── Forma de la petición ──────────────────────────────────────────────────────


def test_la_peticion_va_como_get_con_body_json():
    """SALUTEM rechaza query params: los parámetros viajan en el cuerpo del GET."""
    visto = {}

    def handler(request: httpx.Request) -> httpx.Response:
        visto["metodo"] = request.method
        visto["url"] = str(request.url)
        visto["body"] = json.loads(request.content)
        return _ok({"demograficos": {"SALUTEM_ID": 1}})

    _cliente(handler).resolver_persona("11111111-1")

    assert visto["metodo"] == "GET"
    assert visto["body"]["identificacion"] == "11111111-1"
    assert visto["url"] == f"{BASE}/{EMPRESA}/personas"


def test_la_empresa_viaja_en_la_ruta_no_como_parametro():
    visto = {}

    def handler(request: httpx.Request) -> httpx.Response:
        visto["path"] = request.url.path
        return _ok([])

    _cliente(handler).listar_atenciones(42)

    assert visto["path"].startswith(f"/api/integraciones/salutem/{EMPRESA}/")
    assert "empresa" not in visto["path"].replace(f"/{EMPRESA}/", "/")


def test_la_credencial_va_en_el_header_api_key():
    visto = {}

    def handler(request: httpx.Request) -> httpx.Response:
        visto["api_key"] = request.headers.get("api-key")
        return _ok([])

    _cliente(handler).listar_atenciones(42)

    assert visto["api_key"] == KEY


def test_listar_citas_acota_la_ventana_a_un_solo_dia():
    """SALUTEM rechaza rangos que cruzan medianoche; el cliente nunca los arma."""
    visto = {}

    def handler(request: httpx.Request) -> httpx.Response:
        visto["body"] = json.loads(request.content)
        return _ok([])

    _cliente(handler).listar_citas(
        date(2025, 1, 22), EstadoCitaSalutem.ATENDIDO, TipoFechaCita.FECHA_CREACION
    )

    assert visto["body"]["fechaHoraInicio"] == "2025-01-22 00:00"
    assert visto["body"]["fechaHoraTermino"] == "2025-01-22 23:59"
    assert visto["body"]["citaEstadoId"] == "3"
    assert visto["body"]["tipo"] == 2


# ── Traducción de la respuesta ────────────────────────────────────────────────


def test_estado_string_false_con_http_200_se_traduce_a_error():
    """El fallo viene con HTTP 200: apoyarse en el código HTTP no sirve."""
    cliente = _cliente(lambda r: _falla("API_KEY_NO_VALIDA"))

    with pytest.raises(SalutemAuthError) as exc:
        cliente.resolver_persona("11111111-1")

    assert exc.value.codigo == "API_KEY_NO_VALIDA"


def test_empresa_sin_integracion_es_error_de_autenticacion():
    cliente = _cliente(lambda r: _falla("SIN_INTEGRACION_CONFIGURADA"))
    with pytest.raises(SalutemAuthError):
        cliente.listar_atenciones(42)


def test_parametro_invalido_es_error_de_peticion():
    cliente = _cliente(lambda r: _falla("ERROR_ESTADO_ID_NO_INGRESADO"))
    with pytest.raises(SalutemRequestError):
        cliente.listar_citas(date(2025, 1, 22), EstadoCitaSalutem.ATENDIDO)


def test_rut_mal_formado_es_error_de_peticion_no_ausencia():
    """Distinto de "la persona no existe": acá el dato que mandamos está mal."""
    cliente = _cliente(lambda r: _falla("ERROR_IDENTIFICACION_NO_VALIDA"))
    with pytest.raises(SalutemRequestError):
        cliente.resolver_persona("1-9")


def test_codigo_desconocido_no_se_traga_en_silencio():
    cliente = _cliente(lambda r: _falla("ERROR_MARCIANO"))
    with pytest.raises(SalutemError) as exc:
        cliente.listar_atenciones(42)
    assert exc.value.codigo == "ERROR_MARCIANO"


def test_persona_inexistente_devuelve_none_no_excepcion():
    """Que SALUTEM no tenga a la persona es un caso normal, no una falla."""
    cliente = _cliente(lambda r: _falla("ERROR_PERSONA_NO_EXISTE"))
    assert cliente.resolver_persona("22222222-2") is None


def test_cuerpo_ilegible_se_traduce_a_no_disponible():
    cliente = _cliente(lambda r: httpx.Response(200, text="<html>502</html>"))
    with pytest.raises(SalutemUnavailableError):
        cliente.listar_atenciones(42)


def test_falla_de_red_se_traduce_a_no_disponible():
    def handler(request):
        raise httpx.ConnectTimeout("timeout")

    with pytest.raises(SalutemUnavailableError):
        _cliente(handler).listar_atenciones(42)


# ── Mapeo a DTOs ──────────────────────────────────────────────────────────────


def test_resolver_persona_mapea_el_bloque_demograficos():
    payload = {
        "demograficos": {
            "SALUTEM_ID": 900001,
            "identificacion": "11111111-1",
            "tipoIdentificacion": "RUT",
            "nombres": "PACIENTE",
            "apellidos": "DE PRUEBA",
            "comuna": "Talca",
        }
    }
    persona = _cliente(lambda r: _ok(payload)).resolver_persona("11111111-1")

    assert persona is not None
    assert persona.salutem_id == 900001
    assert persona.tipo_identificacion == "RUT"
    assert persona.comuna == "Talca"
    assert persona.crudo == payload["demograficos"]


def test_listar_atenciones_mapea_la_hora_bajo_su_nombre_alternativo():
    """`/atencion` dice citaHorarioInicio donde `/cita` dice citaHoraInicio."""
    payload = [
        {
            "personaId": 900001,
            "citaId": 900777,
            "citaFecha": "2025-01-22",
            "citaHorarioInicio": "15:00:00",
            "estadoCitaNombre": "Atendido",
        }
    ]
    citas = _cliente(lambda r: _ok(payload)).listar_atenciones(900001)

    assert len(citas) == 1
    assert citas[0].cita_id == 900777
    assert citas[0].fecha == date(2025, 1, 22)
    assert citas[0].hora_inicio == "15:00:00"


def test_obtener_atencion_conserva_el_contenido_clinico_crudo():
    """El contenido varía por especialidad: se guarda tal cual, sin modelarlo."""
    payload = {
        "personaId": 900001,
        "citaId": 900777,
        "citaFecha": "2025-01-22",
        "diagnostico": {"registro": "algo", "diagnosticoPrincipal": 1},
        "refraccionAtencionDetalle": {"dpLejos": "69"},
    }
    atencion = _cliente(lambda r: _ok(payload)).obtener_atencion(900001, 900777)

    assert atencion is not None
    assert atencion.cita.cita_id == 900777
    assert atencion.contenido == payload


def test_atencion_inexistente_devuelve_none():
    cliente = _cliente(lambda r: _falla("ERROR_ATENCION_NO_EXISTE"))
    assert cliente.obtener_atencion(42, 999) is None


def test_respuesta_vacia_devuelve_lista_vacia():
    assert _cliente(lambda r: _ok([])).listar_atenciones(42) == []


# ── Conformidad con el contrato ───────────────────────────────────────────────


def test_el_cliente_http_satisface_el_protocolo():
    assert isinstance(_cliente(lambda r: _ok([])), SalutemClientProtocol)


def test_el_cliente_no_expone_metodos_de_escritura():
    """D12: el CEPA nunca escribe sobre SALUTEM."""
    cliente = _cliente(lambda r: _ok([]))
    for prohibido in ("create", "update", "delete", "push", "write", "patch"):
        assert not hasattr(cliente, prohibido), f"VIOLACIÓN D12: expone {prohibido}()"


# ── Fábrica: fail-closed ──────────────────────────────────────────────────────


@pytest.fixture
def settings_limpias(monkeypatch):
    """Aísla la configuración de SALUTEM entre tests."""
    from app.config import get_settings

    for var in ("SALUTEM_EMPRESA", "SALUTEM_API_KEY", "SALUTEM_BASE_URL"):
        monkeypatch.delenv(var, raising=False)
    get_settings.cache_clear()
    yield monkeypatch
    get_settings.cache_clear()


def test_sin_configuracion_la_fabrica_devuelve_el_stub(settings_limpias):
    """Fail-closed: sin credenciales no se sale a la red."""
    from app.integrations.salutem.client import SalutemStubClient, get_salutem_client

    assert isinstance(get_salutem_client(), SalutemStubClient)


def test_con_empresa_pero_sin_api_key_sigue_devolviendo_el_stub(settings_limpias):
    """Configuración a medias no habilita la integración."""
    from app.config import get_settings
    from app.integrations.salutem.client import SalutemStubClient, get_salutem_client

    settings_limpias.setenv("SALUTEM_EMPRESA", "96")
    get_settings.cache_clear()

    assert isinstance(get_salutem_client(), SalutemStubClient)


def test_con_configuracion_completa_la_fabrica_devuelve_el_cliente_http(
    settings_limpias,
):
    from app.config import get_settings
    from app.integrations.salutem.client import get_salutem_client

    settings_limpias.setenv("SALUTEM_EMPRESA", "96")
    settings_limpias.setenv("SALUTEM_API_KEY", "una-key")
    get_settings.cache_clear()

    cliente = get_salutem_client()
    assert isinstance(cliente, SalutemHttpClient)
    assert cliente._empresa == "96"


# ── obtener_persona (sync fase 1) ─────────────────────────────────────────────


def test_obtener_persona_envia_persona_id_en_el_cuerpo():
    vistos = []

    def handler(request):
        vistos.append((request.url.path, json.loads(request.content)))
        return _ok(
            {"demograficos": {"SALUTEM_ID": 338735, "identificacion": "11168636-k", "nombres": "ALEX"}}
        )

    persona = _cliente(handler).obtener_persona(338735)

    assert persona is not None
    assert persona.salutem_id == 338735
    assert vistos == [
        (
            f"/api/integraciones/salutem/{EMPRESA}/personas",
            {"persona_id": 338735, "agrupacion": "demograficos"},
        )
    ]


def test_obtener_persona_inexistente_devuelve_none():
    cliente = _cliente(lambda request: _falla("ERROR_PERSONA_NO_EXISTE"))
    assert cliente.obtener_persona(1) is None


def test_stub_obtener_persona_devuelve_none():
    from app.integrations.salutem.client import SalutemStubClient

    assert SalutemStubClient().obtener_persona(1) is None


# ── Biblioteca de archivos (/personas-archivos) ───────────────────────────────

import base64  # noqa: E402
from datetime import datetime  # noqa: E402

PDF = b"%PDF-1.6 contenido de prueba"


def test_listar_archivos_pide_la_biblioteca_de_la_persona():
    visto = {}

    def handler(request):
        visto["ruta"] = request.url.path
        visto["cuerpo"] = json.loads(request.content)
        return _ok([
            {"id": 1368688, "nombre": "boletaPPL ripley.pdf", "nombreOriginal": "boletaPPL ripley.pdf",
             "fechaCreacion": "15-10-2026 16:29", "tipo": "documento", "descripcion": ""},
        ])

    [archivo] = _cliente(handler).listar_archivos(1180505)

    assert visto["ruta"].endswith("/96/personas-archivos")
    assert visto["cuerpo"] == {"persona_id": "1180505"}
    assert (archivo.archivo_id, archivo.persona_id, archivo.nombre, archivo.tipo) == (
        1368688, 1180505, "boletaPPL ripley.pdf", "documento")
    assert archivo.fecha_creacion == datetime(2026, 10, 15, 16, 29)


def test_listar_archivos_por_directorio_wa01():
    visto = {}

    def handler(request):
        visto["cuerpo"] = json.loads(request.content)
        return _ok([{"id": 5, "nombre": "eval.pdf", "directorioId": 3, "directorioNombre": "Biblioteca Clínica"}])

    [archivo] = _cliente(handler).listar_archivos(1180505, directorio_id=3)
    assert visto["cuerpo"] == {"persona_id": "1180505", "directorio_id": "3"}
    assert (archivo.directorio_id, archivo.directorio_nombre) == (3, "Biblioteca Clínica")


def test_un_registro_ilegible_de_la_biblioteca_se_salta_sin_perder_los_demas():
    handler = lambda request: _ok([  # noqa: E731
        {"nombre": "sin id.pdf", "tipo": "documento"},
        {"id": "no-numerico", "nombre": "raro.pdf"},
        "basura",
        {"id": 5, "nombre": "ok.pdf", "tipo": "documento"},
    ])
    assert [a.archivo_id for a in _cliente(handler).listar_archivos(1)] == [5]


def test_el_tipo_de_un_archivo_se_trunca_a_30_caracteres():
    handler = lambda request: _ok([{"id": 1, "nombre": "x.pdf", "tipo": "t" * 40}])  # noqa: E731
    [archivo] = _cliente(handler).listar_archivos(1)
    assert archivo.tipo == "t" * 30


def test_una_fecha_de_creacion_ilegible_queda_nula():
    handler = lambda request: _ok([{"id": 1, "nombre": "x.pdf", "fechaCreacion": "ayer", "tipo": "documento"}])  # noqa: E731
    [archivo] = _cliente(handler).listar_archivos(1)
    assert archivo.fecha_creacion is None


def test_obtener_archivo_decodifica_el_base64_y_detecta_el_tipo():
    visto = {}

    def handler(request):
        visto["cuerpo"] = json.loads(request.content)
        return _ok({"id": 7, "nombre": "lm.pdf", "nombreOriginal": "LICENCIA.pdf",
                    "archivo_base64": base64.b64encode(PDF).decode()})

    contenido = _cliente(handler).obtener_archivo(1180505, 7)

    assert visto["cuerpo"] == {"persona_id": "1180505", "archivo_id": "7"}
    assert (contenido.nombre, contenido.media_type, contenido.datos) == ("LICENCIA.pdf", "application/pdf", PDF)


def test_un_base64_vacio_es_un_archivo_sin_contenido():
    handler = lambda request: _ok({"id": 7, "nombre": "x.pdf", "archivo_base64": ""})  # noqa: E731
    assert _cliente(handler).obtener_archivo(1, 7) is None


def test_una_foto_jpeg_se_reconoce():
    jpeg = b"\xff\xd8\xff\xe0 foto"
    handler = lambda request: _ok({"id": 8, "nombre": "r.jpg", "archivo_base64": base64.b64encode(jpeg).decode()})  # noqa: E731
    assert _cliente(handler).obtener_archivo(1, 8).media_type == "image/jpeg"


def test_el_cliente_sigue_cumpliendo_el_protocolo_con_la_biblioteca():
    assert isinstance(_cliente(lambda r: _ok([])), SalutemClientProtocol)


def test_un_base64_ilegible_es_un_error_de_salutem():
    handler = lambda request: _ok({"id": 9, "nombre": "x.pdf", "archivo_base64": "no es base64!!"})  # noqa: E731
    with pytest.raises(SalutemError) as exc:
        _cliente(handler).obtener_archivo(1, 9)
    assert exc.value.codigo == "ARCHIVO_ILEGIBLE"


def test_un_base64_que_no_es_texto_es_un_error_de_salutem():
    handler = lambda request: _ok({"id": 9, "nombre": "x.pdf", "archivo_base64": 123})  # noqa: E731
    with pytest.raises(SalutemError) as exc:
        _cliente(handler).obtener_archivo(1, 9)
    assert exc.value.codigo == "ARCHIVO_ILEGIBLE"


def test_listar_personas_pide_las_creadas_en_un_solo_dia():
    """`GET /personas` con rango: SALUTEM rechaza más de un día (ERROR_INTERVALO_SUPERADO)."""
    visto = {}

    def handler(request: httpx.Request) -> httpx.Response:
        visto["ruta"] = request.url.path
        visto["body"] = json.loads(request.content)
        return _ok([
            {"SALUTEM_ID": 4061957, "identificacion": "sin_id_2817285",
             "tipoIdentificacion": "SIN IDENTIFICACION", "nombres": "BROWNIE",
             "fechaCreacion": "2026-11-03 15:40"},
        ])

    personas = _cliente(handler).listar_personas(date(2026, 11, 3))

    assert visto["ruta"].endswith("/personas")
    assert visto["body"] == {"fechaHoraInicio": "2026-11-03 00:00", "fechaHoraTermino": "2026-11-03 23:59"}
    assert [p.salutem_id for p in personas] == [4061957]
    assert personas[0].crudo["fechaCreacion"] == "2026-11-03 15:40"


def test_listar_convenios_filtra_tipo_convenio():
    def handler(req):
        assert req.url.path.endswith("/financiadores")
        return httpx.Response(200, json={"estado": True, "respuesta": [
            {"id": 1486, "nombre": "Convenio Colegio Inglés", "tipo": "CONVENIO", "activo": True},
            {"id": 1173, "nombre": "PARTICULAR", "tipo": "FINANCIADOR", "activo": True},
            {"id": 1662, "nombre": "Proyecto ISL Biobío", "tipo": "CONVENIO", "activo": False},
        ]})
    r = _cliente(handler).listar_convenios()
    assert [(c.salutem_id, c.nombre, c.activo) for c in r] == [
        (1486, "Convenio Colegio Inglés", True), (1662, "Proyecto ISL Biobío", False)]


def test_listar_convenios_ignora_filas_invalidas():
    def handler(req):
        return httpx.Response(200, json={"estado": True, "respuesta": [
            "basura",
            {"nombre": "Sin id", "tipo": "CONVENIO", "activo": True},
            {"id": 7, "tipo": "CONVENIO", "activo": True},
            {"id": 8, "nombre": "Válido", "tipo": "CONVENIO"},
        ]})
    r = _cliente(handler).listar_convenios()
    assert [(c.salutem_id, c.nombre, c.activo) for c in r] == [(8, "Válido", True)]


def test_stub_listar_convenios_vacio():
    from app.integrations.salutem.client import SalutemStubClient

    assert SalutemStubClient().listar_convenios() == []
