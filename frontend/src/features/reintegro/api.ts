import { api } from "@/lib/apiClient";
import { mensajeDelBackend } from "@/lib/apiError";
import type { components } from "@/types/api";

// ── Type exports ────────────────────────────────────────────────────────────

export type CasoReintegroCreate = components["schemas"]["CasoReintegroCreate"];
export type CasoReintegroRead = components["schemas"]["CasoReintegroRead"];
export type CasoReintegroUpdate = components["schemas"]["CasoReintegroUpdate"];

export type RecaCreate = components["schemas"]["RecaCreate"];
export type RecaRead = components["schemas"]["RecaRead"];
export type RecaUpdate = components["schemas"]["RecaUpdate"];

export type CierreReintegroUpdate =
  components["schemas"]["CierreReintegroUpdate"];

export type EstadoSolicitudReca = components["schemas"]["EstadoSolicitudReca"];

export type CasoActivoResumen = components["schemas"]["CasoActivoResumen"];
export type PacienteConCasosRepetidos =
  components["schemas"]["PacienteConCasosRepetidosRead"];

export type PanelReintegro = components["schemas"]["PanelReintegroRead"];
export type CasoPanel = components["schemas"]["CasoPanelRead"];
export type PendienteRegistro = components["schemas"]["PendienteRegistroRead"];
export type PrecargaCaso = components["schemas"]["PrecargaCasoRead"];

export type EstadoReintegro = components["schemas"]["EstadoReintegro"];
export type TipoReca = components["schemas"]["TipoReca"];
// QA-004 (Pilar 04-12): tipo de RECA de Reintegro según «D. Datos de la Resolución».
export type TipoResolucionReca = components["schemas"]["TipoResolucionReca"];
export type TipoAlta = components["schemas"]["TipoAlta"];
export type TipoDerivacion = components["schemas"]["TipoDerivacion"];
export type TipoTrabajador = components["schemas"]["TipoTrabajador"];

// ── CEPA-040: Caso de reintegro ──────────────────────────────────────────────

/** POST /api/v1/reintegros */
export async function crearCaso(
  body: CasoReintegroCreate,
): Promise<CasoReintegroRead> {
  const { data, error, response } = await api.POST("/api/v1/reintegros", {
    body,
  });
  if (error || !data) {
    if (response.status === 409)
      throw new Error("Ya existe un caso de reintegro para este ingreso.");
    if (response.status === 422)
      throw new Error(mensajeDelBackend(error, "Datos inválidos. Revisa los campos."));
    throw new Error("No se pudo crear el caso de reintegro");
  }
  return data;
}

/** GET /api/v1/reintegros?ingreso_id= */
export async function listarCasos(
  ingresoId?: number,
): Promise<CasoReintegroRead[]> {
  const { data, error } = await api.GET("/api/v1/reintegros", {
    params: { query: ingresoId != null ? { ingreso_id: ingresoId } : {} },
  });
  if (error || !data) throw new Error("No se pudieron listar los casos de reintegro");
  return data;
}

/**
 * GET /api/v1/reintegros?paciente_id=&solo_activos=true
 * Casos activos (reintegro pendiente o parcial) del paciente en todos sus ingresos.
 */
export async function listarCasosActivosDePaciente(
  pacienteId: number,
): Promise<CasoReintegroRead[]> {
  const { data, error } = await api.GET("/api/v1/reintegros", {
    params: { query: { paciente_id: pacienteId, solo_activos: true } },
  });
  if (error || !data) throw new Error("No se pudieron revisar los casos activos del paciente");
  return data;
}

/** GET /api/v1/reintegros/duplicados — pacientes con más de un caso activo (solo lectura). */
export async function listarPacientesConCasosRepetidos(): Promise<
  PacienteConCasosRepetidos[]
> {
  const { data, error } = await api.GET("/api/v1/reintegros/duplicados");
  if (error || !data)
    throw new Error("No se pudo cargar el listado de pacientes con casos repetidos");
  return data;
}

/** GET /api/v1/reintegros/{caso_id} */
export async function obtenerCaso(casoId: number): Promise<CasoReintegroRead> {
  const { data, error } = await api.GET("/api/v1/reintegros/{caso_id}", {
    params: { path: { caso_id: casoId } },
  });
  if (error || !data) throw new Error("No se pudo obtener el caso de reintegro");
  return data;
}

/** PATCH /api/v1/reintegros/{caso_id} */
export async function actualizarCaso(
  casoId: number,
  body: CasoReintegroUpdate,
): Promise<CasoReintegroRead> {
  const { data, error } = await api.PATCH("/api/v1/reintegros/{caso_id}", {
    params: { path: { caso_id: casoId } },
    body,
  });
  if (error || !data)
    throw new Error(mensajeDelBackend(error, "No se pudo actualizar el caso de reintegro"));
  return data;
}

// ── CEPA-041: RECA y medidas correctivas ─────────────────────────────────────

/** GET /api/v1/reintegros/{caso_id}/reca — returns null on 404 (sin RECA aún). */
export async function obtenerReca(casoId: number): Promise<RecaRead | null> {
  const { data, error, response } = await api.GET(
    "/api/v1/reintegros/{caso_id}/reca",
    { params: { path: { caso_id: casoId } } },
  );
  if (error || !data) {
    if (response.status === 404) return null;
    throw new Error("No se pudo obtener la RECA");
  }
  return data;
}

/** POST /api/v1/reintegros/{caso_id}/reca */
export async function crearReca(
  casoId: number,
  body: RecaCreate,
): Promise<RecaRead> {
  const { data, error, response } = await api.POST(
    "/api/v1/reintegros/{caso_id}/reca",
    { params: { path: { caso_id: casoId } }, body },
  );
  if (error || !data) {
    if (response.status === 409)
      throw new Error("Este caso ya tiene una RECA registrada.");
    if (response.status === 422)
      throw new Error(mensajeDelBackend(error, "Datos inválidos. Revisa fechas y campos de la RECA."));
    throw new Error("No se pudo registrar la RECA");
  }
  return data;
}

/** PATCH /api/v1/reintegros/{caso_id}/reca */
export async function actualizarReca(
  casoId: number,
  body: RecaUpdate,
): Promise<RecaRead> {
  const { data, error } = await api.PATCH(
    "/api/v1/reintegros/{caso_id}/reca",
    { params: { path: { caso_id: casoId } }, body },
  );
  if (error || !data) throw new Error(mensajeDelBackend(error, "No se pudo actualizar la RECA"));
  return data;
}

// ── CEPA-042: Cierre / reintegro ──────────────────────────────────────────────

/** PATCH /api/v1/reintegros/{caso_id}/cierre */
export async function registrarCierre(
  casoId: number,
  body: CierreReintegroUpdate,
): Promise<CasoReintegroRead> {
  const { data, error, response } = await api.PATCH(
    "/api/v1/reintegros/{caso_id}/cierre",
    { params: { path: { caso_id: casoId } }, body },
  );
  if (error || !data) {
    if (response.status === 422)
      throw new Error(
        mensajeDelBackend(error, "Datos de cierre inválidos (revisa fechas y altas)."),
      );
    throw new Error("No se pudo registrar el cierre del reintegro");
  }
  return data;
}

// ── QA-003: solicitud de RECA ────────────────────────────────────────────────

/** PATCH /api/v1/reintegros/{caso_id}/solicitud-reca — registra o corrige la fecha. */
export async function registrarSolicitudReca(
  casoId: number,
  fecha: string,
): Promise<CasoReintegroRead> {
  const { data, error, response } = await api.PATCH(
    "/api/v1/reintegros/{caso_id}/solicitud-reca",
    { params: { path: { caso_id: casoId } }, body: { fecha_solicitud_reca: fecha } },
  );
  if (error || !data) {
    if (response.status === 422)
      throw new Error(mensajeDelBackend(error, "La fecha de solicitud no es válida."));
    throw new Error("No se pudo registrar la solicitud de RECA");
  }
  return data;
}

// ── QA-010: lista global, precarga del alta y remisión a ISL ─────────────────

/** GET /api/v1/reintegros/panel — casos activos de todos los pacientes y pendientes por registrar. */
export async function obtenerPanel(): Promise<PanelReintegro> {
  const { data, error } = await api.GET("/api/v1/reintegros/panel");
  if (error || !data) throw new Error("No se pudo cargar la lista de casos de reintegro");
  return data;
}

/** GET /api/v1/reintegros/precarga?ingreso_id= — ocupación y tipo de trabajador para el alta. */
export async function obtenerPrecarga(ingresoId: number): Promise<PrecargaCaso> {
  const { data, error } = await api.GET("/api/v1/reintegros/precarga", {
    params: { query: { ingreso_id: ingresoId } },
  });
  if (error || !data) throw new Error("No se pudieron precargar los datos del caso");
  return data;
}

/** PATCH /api/v1/reintegros/{caso_id}/remitido-isl — marca «Remitido a ISL» sin cerrar el caso. */
export async function registrarRemisionIsl(
  casoId: number,
  fecha: string,
): Promise<CasoReintegroRead> {
  const { data, error, response } = await api.PATCH(
    "/api/v1/reintegros/{caso_id}/remitido-isl",
    { params: { path: { caso_id: casoId } }, body: { fecha_remitido_isl: fecha } },
  );
  if (error || !data) {
    if (response.status === 422)
      throw new Error(mensajeDelBackend(error, "La fecha de remisión no es válida."));
    throw new Error("No se pudo marcar el caso como remitido a ISL");
  }
  return data;
}
