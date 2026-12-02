import { api } from "@/lib/apiClient";
import type { components } from "@/types/api";

export type ReporteOperativoResponse =
  components["schemas"]["ReporteOperativoResponse"];
export type ReporteCumplimientoResponse =
  components["schemas"]["ReporteCumplimientoResponse"];
export type ReporteCargaLaboralResponse =
  components["schemas"]["ReporteCargaLaboralResponse"];
export type ReporteLicenciasResponse =
  components["schemas"]["ReporteLicenciasResponse"];
export type ReporteODASVencidasResponse =
  components["schemas"]["ReporteODASVencidasResponse"];
export type AdherenciaPaciente = components["schemas"]["AdherenciaPaciente"];

export interface RangoFechas {
  fecha_desde: string;
  fecha_hasta: string;
}

/** GET /api/v1/reportes/operativo */
export async function reporteOperativo(
  r: RangoFechas,
): Promise<ReporteOperativoResponse> {
  const { data, error } = await api.GET("/api/v1/reportes/operativo", {
    params: { query: { fecha_desde: r.fecha_desde, fecha_hasta: r.fecha_hasta } },
  });
  if (error || !data) throw new Error("No se pudo generar el reporte operativo");
  return data;
}

/** GET /api/v1/reportes/convenio */
export async function reporteConvenio(
  r: RangoFechas & { tipo_convenio: string },
): Promise<ReporteCumplimientoResponse> {
  const { data, error } = await api.GET("/api/v1/reportes/convenio", {
    params: {
      query: {
        tipo_convenio: r.tipo_convenio,
        fecha_desde: r.fecha_desde,
        fecha_hasta: r.fecha_hasta,
      },
    },
  });
  if (error || !data)
    throw new Error("No se pudo generar el reporte de convenio");
  return data;
}

/** GET /api/v1/reportes/carga-laboral */
export async function reporteCargaLaboral(
  r: RangoFechas,
): Promise<ReporteCargaLaboralResponse> {
  const { data, error } = await api.GET("/api/v1/reportes/carga-laboral", {
    params: { query: { fecha_desde: r.fecha_desde, fecha_hasta: r.fecha_hasta } },
  });
  if (error || !data)
    throw new Error("No se pudo generar el reporte de carga laboral");
  return data;
}

/** GET /api/v1/reportes/licencias */
export async function reporteLicencias(
  r: RangoFechas,
): Promise<ReporteLicenciasResponse> {
  const { data, error } = await api.GET("/api/v1/reportes/licencias", {
    params: { query: { fecha_desde: r.fecha_desde, fecha_hasta: r.fecha_hasta } },
  });
  if (error || !data)
    throw new Error("No se pudo generar el reporte de licencias");
  return data;
}

/** Filtro por programa del reporte de ODAS (el backend compara sin mayúsculas y por fragmento). */
export type ProgramaFiltro = "regular" | "ingreso_isl" | "tratamiento_isl" | "ley_karin" | "pipt";
export type EstadoGestion = "pendiente" | "solicitada" | "recibida";
export type ODAVencidaItem = components["schemas"]["ODAVencidaItem"];
export type ReporteODAEstadoResponse =
  components["schemas"]["ReporteODAEstadoResponse"];

/** GET /api/v1/reportes/odas-vencidas — sin filtros obligatorios. */
/** Filtros del reporte de ODAS vencidas; la tabla y el Excel usan los mismos (Q-022). */
export interface FiltrosOdasVencidas {
  programa?: ProgramaFiltro;
  region?: string;
}

function queryOdas(f: FiltrosOdasVencidas = {}): { programa?: string; region?: string } {
  return { programa: f.programa || undefined, region: f.region || undefined };
}

export async function reporteOdasVencidas(
  filtros: FiltrosOdasVencidas = {},
): Promise<ReporteODASVencidasResponse> {
  const { data, error } = await api.GET("/api/v1/reportes/odas-vencidas", {
    params: { query: queryOdas(filtros) },
  });
  if (error || !data)
    throw new Error("No se pudo generar el reporte de ODAS vencidas");
  return data;
}

/** GET /api/v1/reportes/odas-estado — estado de la ODA de cada paciente (QA-006). */
export async function reporteOdasEstado(
  estadoCaso?: string,
): Promise<ReporteODAEstadoResponse> {
  const { data, error } = await api.GET("/api/v1/reportes/odas-estado", {
    params: { query: estadoCaso ? { estado_caso: estadoCaso } : {} },
  });
  if (error || !data)
    throw new Error("No se pudo consultar el estado de las ODA");
  return data;
}

/** PATCH /api/v1/odas/{id}/gestion — estado de gestión de una ODA vencida. */
export async function cambiarGestionOda(
  odaId: number,
  estado: EstadoGestion,
): Promise<void> {
  const { error } = await api.PATCH("/api/v1/odas/{oda_id}/gestion", {
    params: { path: { oda_id: odaId } },
    body: { estado_gestion: estado },
  });
  if (error) throw new Error("No se pudo guardar el estado de gestión");
}

/** GET /api/v1/reportes/odas-vencidas/excel — descarga la tabla (mismo filtro) como .xlsx. */
export async function descargarOdasVencidasExcel(
  filtros: FiltrosOdasVencidas = {},
): Promise<void> {
  const { data, error } = await api.GET(
    "/api/v1/reportes/odas-vencidas/excel",
    { params: { query: queryOdas(filtros) }, parseAs: "blob" },
  );
  if (error || !data) throw new Error("No se pudo descargar el Excel");
  const url = URL.createObjectURL(data as Blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `odas-vencidas-${new Date().toISOString().slice(0, 10)}.xlsx`;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
}

export type OdaImportResumen = components["schemas"]["OdaImportResumen"];

/**
 * POST /api/v1/odas/importar (multipart) — carga el «Reporte Prestador» del portal ISL.
 * Con `dryRun` el backend arma el resumen sin guardar nada (previsualización).
 */
export async function importarReporteIsl(
  file: File,
  dryRun: boolean,
): Promise<OdaImportResumen> {
  const fd = new FormData();
  fd.append("file", file);
  const { data, error } = await api.POST("/api/v1/odas/importar", {
    params: { query: { dry_run: dryRun } },
    body: fd as never,
    bodySerializer: (b) => b as unknown as FormData,
  });
  if (error || !data) {
    const detail = (error as { detail?: unknown } | undefined)?.detail;
    throw new Error(
      typeof detail === "string" ? detail : "No se pudo procesar el archivo.",
    );
  }
  return data;
}

/** GET /api/v1/reportes/adherencia/{folio_id} — adherencia y avance de un ingreso. */
export async function reporteAdherencia(
  folioId: number,
): Promise<AdherenciaPaciente> {
  const { data, error, response } = await api.GET(
    "/api/v1/reportes/adherencia/{folio_id}",
    { params: { path: { folio_id: folioId } } },
  );
  if (error || !data) {
    if (response.status === 404)
      throw new Error("No se encontró el ingreso indicado.");
    throw new Error("No se pudo obtener la adherencia");
  }
  return data;
}

// ── Ambulatorio (formato de la plataforma ISL, QA 23-11-2026) ───────────────────

export type AmbulatorioItem = components["schemas"]["AmbulatorioItem"];
export type ReporteAmbulatorioResponse =
  components["schemas"]["ReporteAmbulatorioResponse"];

export interface FiltroAmbulatorio extends RangoFechas {
  programa?: ProgramaFiltro;
  region?: string;
}

function queryAmbulatorio(f: FiltroAmbulatorio) {
  return {
    fecha_desde: f.fecha_desde,
    fecha_hasta: f.fecha_hasta,
    ...(f.programa ? { programa: f.programa } : {}),
    ...(f.region ? { region: f.region } : {}),
  };
}

/** GET /api/v1/reportes/ambulatorio — una fila por atención realizada en el período. */
export async function reporteAmbulatorio(
  f: FiltroAmbulatorio,
): Promise<ReporteAmbulatorioResponse> {
  const { data, error } = await api.GET("/api/v1/reportes/ambulatorio", {
    params: { query: queryAmbulatorio(f) },
  });
  if (error || !data)
    throw new Error("No se pudo generar el reporte ambulatorio");
  return data;
}

/** GET /api/v1/reportes/ambulatorio/excel — la misma tabla (mismos filtros) como .xlsx. */
export async function descargarAmbulatorioExcel(
  f: FiltroAmbulatorio,
): Promise<void> {
  const { data, error } = await api.GET("/api/v1/reportes/ambulatorio/excel", {
    params: { query: queryAmbulatorio(f) },
    parseAs: "blob",
  });
  if (error || !data) throw new Error("No se pudo descargar el Excel");
  const url = URL.createObjectURL(data as Blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `ambulatorio-${f.fecha_desde}-${f.fecha_hasta}.xlsx`;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
}

// ── COR-06: planilla anual de montos de las prestaciones ─────────────────────

export type MontosCargaResumen = components["schemas"]["MontosCargaResumen"];

/** POST /api/v1/reportes/ambulatorio/montos?anio=AAAA (multipart): reemplaza los montos del año. */
export async function cargarPlanillaMontos(file: File, anio: number): Promise<MontosCargaResumen> {
  const fd = new FormData();
  fd.append("file", file);
  const { data, error } = await api.POST("/api/v1/reportes/ambulatorio/montos", {
    params: { query: { anio } },
    body: fd as never,
    bodySerializer: (b) => b as unknown as FormData,
  });
  if (error || !data) {
    const detail = (error as { detail?: unknown } | undefined)?.detail;
    throw new Error(typeof detail === "string" ? detail : "No se pudo cargar la planilla de montos.");
  }
  return data;
}
