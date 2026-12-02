import { api } from "@/lib/apiClient";
import type { components } from "@/types/api";

export type ResumenDashboard = components["schemas"]["ResumenDashboard"];
export type DashboardOperativo = components["schemas"]["DashboardOperativo"];

export interface DashboardFiltros {
  fecha_desde?: string;
  fecha_hasta?: string;
  programa?: string;
}

/** GET /api/v1/dashboard — indicadores multiprograma (filtros combinables, opcionales). */
export async function obtenerDashboard(
  filtros: DashboardFiltros = {},
): Promise<ResumenDashboard> {
  const query: Record<string, string> = {};
  if (filtros.fecha_desde) query.fecha_desde = filtros.fecha_desde;
  if (filtros.fecha_hasta) query.fecha_hasta = filtros.fecha_hasta;
  if (filtros.programa) query.programa = filtros.programa;
  const { data, error } = await api.GET("/api/v1/dashboard", {
    params: { query },
  });
  if (error || !data) throw new Error("No se pudo cargar el dashboard");
  return data;
}

/** GET /api/v1/dashboard/operativo — atenciones SALUTEM del período + pendientes de gestión a hoy. */
export async function obtenerDashboardOperativo(
  periodo: { fecha_desde?: string; fecha_hasta?: string } = {},
): Promise<DashboardOperativo> {
  const query: Record<string, string> = {};
  if (periodo.fecha_desde) query.fecha_desde = periodo.fecha_desde;
  if (periodo.fecha_hasta) query.fecha_hasta = periodo.fecha_hasta;
  const { data, error } = await api.GET("/api/v1/dashboard/operativo", {
    params: { query },
  });
  if (error || !data) throw new Error("No se pudo cargar el dashboard");
  return data;
}

/** GET /api/v1/dashboard/activos — conteo de ingresos con estado activo (píldora del Topbar). */
export async function obtenerIngresosActivos(): Promise<number> {
  const { data, error } = await api.GET("/api/v1/dashboard/activos");
  if (error || !data) throw new Error("No se pudo cargar el conteo de ingresos activos");
  return data.total;
}

export type DetalleIndicador = components["schemas"]["DetalleIndicador"];
export type IndicadorDashboard = components["schemas"]["Indicador"];

/** GET /api/v1/dashboard/operativo/detalle — pacientes que componen una tarjeta (Q-016 / Q-017). */
export async function obtenerDetalleIndicador(
  indicador: IndicadorDashboard,
  periodo: { fecha_desde?: string; fecha_hasta?: string } = {},
): Promise<DetalleIndicador> {
  const { data, error } = await api.GET("/api/v1/dashboard/operativo/detalle", {
    params: {
      query: {
        indicador,
        fecha_desde: periodo.fecha_desde || undefined,
        fecha_hasta: periodo.fecha_hasta || undefined,
      },
    },
  });
  if (error || !data) throw new Error("No se pudo cargar el detalle");
  return data;
}
