import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  buscarPacientes,
  obtenerPaciente,
  crearIngreso,
  obtenerVista360,
  obtenerLicenciasPorIngreso,
  obtenerControlesPorIngreso,
  obtenerRecetasPorIngreso,
  listarFichasClinicas,
  importarDesdeSalutem,
  obtenerLicenciasSugeridas,
  actualizarIngreso,
  corregirFolio,
  cambiarEstadoIngreso,
  obtenerHistorialCierres,
  crearNuevoFolio,
  type NuevoFolioCreate,
  type IngresoCreate,
  type IngresoRead,
  type IngresoUpdate,
  type MotivoCierre,
} from "./api";

export function useFichasClinicas(folio: string | undefined) {
  return useQuery({
    queryKey: ["fichas-clinicas", folio],
    queryFn: () => listarFichasClinicas(folio!),
    enabled: folio !== undefined,
  });
}

export function useImportarSalutem(folio: string | undefined) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => importarDesdeSalutem(folio!),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["fichas-clinicas", folio] });
      // Atenciones nuevas pueden traer licencias nuevas en sus indicaciones.
      qc.invalidateQueries({ queryKey: ["licencias", "folio", folio, "sugeridas"] });
    },
  });
}

/**
 * La clave cuelga de ["licencias", "folio", folio]: al registrar una licencia,
 * useCrearLicencia invalida ese prefijo y la sugerencia pasa a "ya registrada".
 */
export function useLicenciasSugeridas(folio: string | undefined) {
  return useQuery({
    queryKey: ["licencias", "folio", folio, "sugeridas"],
    queryFn: () => obtenerLicenciasSugeridas(folio!),
    enabled: folio !== undefined,
  });
}

export function useBuscarPacientes(q: string) {
  return useQuery({
    queryKey: ["pacientes", "buscar", q],
    queryFn: () => buscarPacientes(q),
    enabled: q.trim().length > 0,
  });
}

export function usePaciente(id: number | null) {
  return useQuery({
    queryKey: ["pacientes", id, "ficha"],
    queryFn: () => obtenerPaciente(id!),
    enabled: id !== null,
  });
}

export function useVista360(id: number | null) {
  return useQuery({
    queryKey: ["pacientes", id, "vista360"],
    queryFn: () => obtenerVista360(id!),
    enabled: id !== null,
  });
}

export function useLicenciasPorIngreso(ingresoId: number | undefined) {
  return useQuery({
    queryKey: ["ingresos", ingresoId, "licencias"],
    queryFn: () => obtenerLicenciasPorIngreso(ingresoId!),
    enabled: ingresoId !== undefined,
  });
}

export function useControlesPorIngreso(ingresoId: number | undefined) {
  return useQuery({
    queryKey: ["ingresos", ingresoId, "controles"],
    queryFn: () => obtenerControlesPorIngreso(ingresoId!),
    enabled: ingresoId !== undefined,
  });
}

export function useRecetasPorIngreso(ingresoId: number | undefined) {
  return useQuery({
    queryKey: ["ingresos", ingresoId, "recetas"],
    queryFn: () => obtenerRecetasPorIngreso(ingresoId!),
    enabled: ingresoId !== undefined,
  });
}

export function useCrearIngreso() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: IngresoCreate) => crearIngreso(body),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["pacientes"] });
      // La píldora "N activos" del Topbar cambia con cada ingreso nuevo.
      qc.invalidateQueries({ queryKey: ["dashboard"] });
      // Completar un borrador resuelve su alerta "Falta folio".
      qc.invalidateQueries({ queryKey: ["alertas"] });
    },
  });
}

export function useActualizarIngreso(pacienteId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ ingresoId, body }: { ingresoId: number; body: IngresoUpdate }) =>
      actualizarIngreso(ingresoId, body),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["pacientes", pacienteId, "vista360"] });
      qc.invalidateQueries({ queryKey: ["pacientes", "buscar"] });
      // Un cierre o derivación cambia el conteo de activos del Topbar.
      qc.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
}

/** Historial de cierres y reaperturas del caso (QA-007). */
export function useHistorialCierres(ingresoId: number | undefined) {
  return useQuery({
    queryKey: ["ingresos", ingresoId, "cierres"],
    queryFn: () => obtenerHistorialCierres(ingresoId!),
    enabled: ingresoId !== undefined,
  });
}

export function useCambiarEstadoIngreso(pacienteId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      ingresoId,
      estado,
      motivoCierre,
      motivoReapertura,
    }: {
      ingresoId: number;
      estado: IngresoRead["estado"];
      motivoCierre?: MotivoCierre;
      motivoReapertura?: string;
    }) => cambiarEstadoIngreso(ingresoId, estado, motivoCierre, motivoReapertura),
    onSuccess: (_data, { ingresoId }) => {
      qc.invalidateQueries({ queryKey: ["pacientes", pacienteId, "vista360"] });
      qc.invalidateQueries({ queryKey: ["ingresos", ingresoId, "cierres"] });
      qc.invalidateQueries({ queryKey: ["pacientes", "buscar"] });
      // Un caso cerrado deja de contar como activo y sus alertas quedan resueltas.
      qc.invalidateQueries({ queryKey: ["dashboard"] });
      qc.invalidateQueries({ queryKey: ["alertas"] });
    },
  });
}

export function useCorregirFolio(pacienteId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ ingresoId, folio }: { ingresoId: number; folio: string }) =>
      corregirFolio(ingresoId, folio),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["pacientes", pacienteId, "vista360"] });
      qc.invalidateQueries({ queryKey: ["pacientes", "buscar"] });
      qc.invalidateQueries({ queryKey: ["fichas-clinicas"] });
      qc.invalidateQueries({ queryKey: ["licencias", "folio"] });
    },
  });
}

/** Q-018: nueva DIEP del paciente (cierra el folio actual y abre uno nuevo). */
export function useNuevoFolio(pacienteId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ ingresoId, body }: { ingresoId: number; body: NuevoFolioCreate }) =>
      crearNuevoFolio(ingresoId, body),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["pacientes", pacienteId, "vista360"] });
      qc.invalidateQueries({ queryKey: ["pacientes", "buscar"] });
      qc.invalidateQueries({ queryKey: ["ingresos"] });
      qc.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
}
