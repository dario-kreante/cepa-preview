import { useMutation } from "@tanstack/react-query";
import { api } from "@/lib/apiClient";
import type { components } from "@/types/api";

export type FarmacoConvenioItem = components["schemas"]["FarmacoConvenioItem"];
export type ReporteFarmacosConvenioResponse =
  components["schemas"]["ReporteFarmacosConvenioResponse"];
export type ClasificacionFarmaco = FarmacoConvenioItem["clasificacion"];

export interface FiltroExternalizado {
  fecha_desde: string;
  fecha_hasta: string;
  paciente_id?: number;
  /** COR-07: false deja solo las recetas (por defecto se incluyen los fármacos de esquema). */
  incluir_esquema?: boolean;
}

function query(f: FiltroExternalizado) {
  return {
    fecha_desde: f.fecha_desde,
    fecha_hasta: f.fecha_hasta,
    ...(f.paciente_id ? { paciente_id: f.paciente_id } : {}),
    ...(f.incluir_esquema === false ? { incluir_esquema: false } : {}),
  };
}

/** GET /api/v1/reportes/farmacos-convenio — fármacos recetados del período por convenio. */
export async function reporteExternalizado(
  f: FiltroExternalizado,
): Promise<ReporteFarmacosConvenioResponse> {
  const { data, error } = await api.GET("/api/v1/reportes/farmacos-convenio", {
    params: { query: query(f) },
  });
  if (error || !data) throw new Error("No se pudo generar el reporte Externalizado");
  return data;
}

/** GET /api/v1/reportes/farmacos-convenio/excel — la misma tabla como .xlsx. */
export async function descargarExternalizadoExcel(f: FiltroExternalizado): Promise<void> {
  const { data, error } = await api.GET("/api/v1/reportes/farmacos-convenio/excel", {
    params: { query: query(f) },
    parseAs: "blob",
  });
  if (error || !data) throw new Error("No se pudo descargar el Excel");
  const url = URL.createObjectURL(data as Blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `externalizado-${f.fecha_desde}-${f.fecha_hasta}.xlsx`;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
}

export function useReporteExternalizado() {
  return useMutation({ mutationFn: (f: FiltroExternalizado) => reporteExternalizado(f) });
}

export function useDescargarExternalizadoExcel() {
  return useMutation({ mutationFn: (f: FiltroExternalizado) => descargarExternalizadoExcel(f) });
}

// ── QA-013: planilla mensual de retiros ──────────────────────────────────────

export type RetirosCargaResumen = components["schemas"]["RetirosCargaResumen"];
export type EstadoRetiro = NonNullable<FarmacoConvenioItem["retiro"]>;

/** POST /api/v1/reportes/farmacos-convenio/retiros?mes=AAAA-MM (multipart): reemplaza el mes. */
export async function cargarPlanillaRetiros(file: File, mes: string): Promise<RetirosCargaResumen> {
  const fd = new FormData();
  fd.append("file", file);
  const { data, error } = await api.POST("/api/v1/reportes/farmacos-convenio/retiros", {
    params: { query: { mes } },
    body: fd as never,
    bodySerializer: (b) => b as unknown as FormData,
  });
  if (error || !data) {
    const detail = (error as { detail?: unknown } | undefined)?.detail;
    throw new Error(typeof detail === "string" ? detail : "No se pudo cargar la planilla.");
  }
  return data;
}

export function useCargarPlanillaRetiros() {
  return useMutation({
    mutationFn: ({ file, mes }: { file: File; mes: string }) => cargarPlanillaRetiros(file, mes),
  });
}
