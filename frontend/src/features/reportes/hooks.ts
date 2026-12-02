import { useMutation } from "@tanstack/react-query";
import {
  cambiarGestionOda,
  cargarPlanillaMontos,
  descargarAmbulatorioExcel,
  descargarOdasVencidasExcel,
  importarReporteIsl,
  reporteAdherencia,
  reporteAmbulatorio,
  reporteCargaLaboral,
  reporteConvenio,
  reporteLicencias,
  reporteOdasEstado,
  reporteOdasVencidas,
  reporteOperativo,
  type EstadoGestion,
  type FiltroAmbulatorio,
  type FiltrosOdasVencidas,
  type RangoFechas,
} from "./api";

export function useReporteOperativo() {
  return useMutation({ mutationFn: (r: RangoFechas) => reporteOperativo(r) });
}

export function useReporteConvenio() {
  return useMutation({
    mutationFn: (r: RangoFechas & { tipo_convenio: string }) =>
      reporteConvenio(r),
  });
}

export function useReporteCargaLaboral() {
  return useMutation({
    mutationFn: (r: RangoFechas) => reporteCargaLaboral(r),
  });
}

export function useReporteLicencias() {
  return useMutation({ mutationFn: (r: RangoFechas) => reporteLicencias(r) });
}

export function useReporteOdasVencidas() {
  return useMutation({
    mutationFn: (filtros: FiltrosOdasVencidas | void) => reporteOdasVencidas(filtros || {}),
  });
}

export function useReporteOdasEstado() {
  return useMutation({
    mutationFn: (estadoCaso: string | void) => reporteOdasEstado(estadoCaso || undefined),
  });
}

export function useCambiarGestionOda() {
  return useMutation({
    mutationFn: ({ odaId, estado }: { odaId: number; estado: EstadoGestion }) =>
      cambiarGestionOda(odaId, estado),
  });
}

export function useDescargarOdasExcel() {
  return useMutation({
    mutationFn: (filtros: FiltrosOdasVencidas | void) => descargarOdasVencidasExcel(filtros || {}),
  });
}

export function useImportarReporteIsl() {
  return useMutation({
    mutationFn: ({ file, dryRun }: { file: File; dryRun: boolean }) =>
      importarReporteIsl(file, dryRun),
  });
}

export function useReporteAmbulatorio() {
  return useMutation({ mutationFn: (f: FiltroAmbulatorio) => reporteAmbulatorio(f) });
}

export function useDescargarAmbulatorioExcel() {
  return useMutation({
    mutationFn: (f: FiltroAmbulatorio) => descargarAmbulatorioExcel(f),
  });
}

export function useReporteAdherencia() {
  return useMutation({ mutationFn: (folioId: number) => reporteAdherencia(folioId) });
}

export function useCargarPlanillaMontos() {
  return useMutation({
    mutationFn: ({ file, anio }: { file: File; anio: number }) => cargarPlanillaMontos(file, anio),
  });
}
