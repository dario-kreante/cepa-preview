import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  anularIndicacion,
  anularSeguimiento,
  editarIndicacion,
  editarSeguimiento,
  type EsquemaIndicacionUpdate,
  type SeguimTratamientoUpdate,
  actualizarRegistro,
  agregarIndicacion,
  crearReceta,
  crearRegistro,
  crearSeguimiento,
  generarAlertasRevision,
  listarFarmacosSugeridos,
  listarIndicaciones,
  listarRecetas,
  listarSeguimientos,
  obtenerRegistro,
  type EsquemaIndicacionBody,
  type RecetaBody,
  type RegistroFarmacologicoCreate,
  type RegistroFarmacologicoUpdate,
  type SeguimTratamientoBody,
} from "./api";

// ── Query hooks ──────────────────────────────────────────────────────────────

export function useRegistro(ingresoId: number) {
  return useQuery({
    queryKey: ["farmacos", ingresoId, "registro"],
    queryFn: () => obtenerRegistro(ingresoId),
    enabled: !!ingresoId,
  });
}

export function useIndicaciones(ingresoId: number) {
  return useQuery({
    queryKey: ["farmacos", ingresoId, "esquema"],
    queryFn: () => listarIndicaciones(ingresoId),
    enabled: !!ingresoId,
  });
}

export function useRecetas(ingresoId: number) {
  return useQuery({
    queryKey: ["farmacos", ingresoId, "recetas"],
    queryFn: () => listarRecetas(ingresoId),
    enabled: !!ingresoId,
  });
}

export function useFarmacosSugeridos(ingresoId: number) {
  return useQuery({
    queryKey: ["farmacos", ingresoId, "sugeridos"],
    queryFn: () => listarFarmacosSugeridos(ingresoId),
    enabled: !!ingresoId,
  });
}

export function useSeguimientos(ingresoId: number) {
  return useQuery({
    queryKey: ["farmacos", ingresoId, "seguimiento"],
    queryFn: () => listarSeguimientos(ingresoId),
    enabled: !!ingresoId,
  });
}

// ── Mutation hooks ───────────────────────────────────────────────────────────

export function useCrearRegistro() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: RegistroFarmacologicoCreate) => crearRegistro(body),
    // Todo el ingreso: con el registro recién creado, el esquema, las recetas, los
    // seguimientos y los sugeridos de SALUTEM cambian (y pueden haber quedado en error).
    onSuccess: (_data, vars) =>
      qc.invalidateQueries({ queryKey: ["farmacos", vars.ingreso_id] }),
  });
}

export function useActualizarRegistro(ingresoId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: RegistroFarmacologicoUpdate) =>
      actualizarRegistro(ingresoId, body),
    onSuccess: () =>
      qc.invalidateQueries({ queryKey: ["farmacos", ingresoId, "registro"] }),
  });
}

export function useAgregarIndicacion(ingresoId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: EsquemaIndicacionBody) =>
      agregarIndicacion(ingresoId, body),
    onSuccess: () =>
      Promise.all([
        qc.invalidateQueries({ queryKey: ["farmacos", ingresoId, "esquema"] }),
        // Lo agregado deja de aparecer como pendiente en los sugeridos de SALUTEM.
        qc.invalidateQueries({ queryKey: ["farmacos", ingresoId, "sugeridos"] }),
      ]),
  });
}

export function useCrearReceta(ingresoId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: RecetaBody) => crearReceta(ingresoId, body),
    onSuccess: () =>
      Promise.all([
        qc.invalidateQueries({ queryKey: ["farmacos", ingresoId, "recetas"] }),
        qc.invalidateQueries({ queryKey: ["farmacos", ingresoId, "sugeridos"] }),
      ]),
  });
}

export function useCrearSeguimiento(ingresoId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: SeguimTratamientoBody) =>
      crearSeguimiento(ingresoId, body),
    onSuccess: () =>
      qc.invalidateQueries({
        queryKey: ["farmacos", ingresoId, "seguimiento"],
      }),
  });
}

export function useGenerarAlertasRevision() {
  return useMutation({
    mutationFn: () => generarAlertasRevision(),
  });
}

// ── Q-020 / Q-021: corregir o anular ────────────────────────────────────────

function refrescar(qc: ReturnType<typeof useQueryClient>, ingresoId: number, parte: string) {
  return Promise.all([
    qc.invalidateQueries({ queryKey: ["farmacos", ingresoId, parte] }),
    qc.invalidateQueries({ queryKey: ["farmacos", ingresoId, "sugeridos"] }),
  ]);
}

export function useEditarIndicacion(ingresoId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, body }: { id: number; body: EsquemaIndicacionUpdate }) =>
      editarIndicacion(ingresoId, id, body),
    onSuccess: () => refrescar(qc, ingresoId, "esquema"),
  });
}

export function useAnularIndicacion(ingresoId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => anularIndicacion(ingresoId, id),
    onSuccess: () => refrescar(qc, ingresoId, "esquema"),
  });
}

export function useEditarSeguimiento(ingresoId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, body }: { id: number; body: SeguimTratamientoUpdate }) =>
      editarSeguimiento(ingresoId, id, body),
    onSuccess: () => refrescar(qc, ingresoId, "seguimiento"),
  });
}

export function useAnularSeguimiento(ingresoId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => anularSeguimiento(ingresoId, id),
    onSuccess: () => refrescar(qc, ingresoId, "seguimiento"),
  });
}
