import { useQuery } from "@tanstack/react-query";
import {
  obtenerDashboard,
  obtenerDashboardOperativo,
  obtenerDetalleIndicador,
  obtenerIngresosActivos,
  type DashboardFiltros,
  type IndicadorDashboard,
} from "./api";

export function useDashboard(filtros: DashboardFiltros) {
  return useQuery({
    queryKey: ["dashboard", filtros],
    queryFn: () => obtenerDashboard(filtros),
  });
}

/** Dashboard de inicio. Bajo ["dashboard"] para invalidarse junto con los ingresos. */
export function useDashboardOperativo(periodo: { fecha_desde?: string; fecha_hasta?: string }) {
  return useQuery({
    queryKey: ["dashboard", "operativo", periodo],
    queryFn: () => obtenerDashboardOperativo(periodo),
  });
}

/** Conteo de ingresos activos. Se invalida junto con ["dashboard"] al crear/editar un ingreso. */
export function useIngresosActivos() {
  return useQuery({
    queryKey: ["dashboard", "activos"],
    queryFn: obtenerIngresosActivos,
  });
}

/** Detalle de una tarjeta del dashboard (Q-016 / Q-017). Solo consulta con indicador. */
export function useDetalleIndicador(
  indicador: IndicadorDashboard | null,
  periodo: { fecha_desde?: string; fecha_hasta?: string },
) {
  return useQuery({
    queryKey: ["dashboard", "detalle", indicador, periodo],
    queryFn: () => obtenerDetalleIndicador(indicador as IndicadorDashboard, periodo),
    enabled: indicador != null,
  });
}
