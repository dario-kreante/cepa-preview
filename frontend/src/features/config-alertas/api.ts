import { api } from "@/lib/apiClient";
import type { components } from "@/types/api";

export type ConfigAlertaRead = components["schemas"]["ConfigAlertaRead"];
export type ConfigAlertaItem = components["schemas"]["ConfigAlertaItem"];
export type FestivoRead = components["schemas"]["FestivoRead"];
export type FestivoCreate = components["schemas"]["FestivoCreate"];

export const TIPO_LABELS: Record<string, string> = {
  vencimiento_licencia: "Vencimiento de licencia",
  plazo_ept: "Plazo informe EPT",
  plazo_isl: "Plazo portal ISL",
  receta_por_renovar: "Receta por renovar",
  oda_por_vencer: "ODA por vencer",
  control_medico: "Control médico",
  consentimiento_pendiente: "Consentimiento pendiente",
  gaf_licencia: "GAF de licencia",
  licencia_en_control: "Licencia emitida en control",
  receta_en_control: "Receta emitida en control",
  inasistencia: "Inasistencia a cita",
  posible_encuadre: "Posible encuadre (2 o más inasistencias)",
  cita_fuera_de_oda: "Cita fuera de ODA (días hacia adelante que se revisan)",
  plazo_insumos_ept: "Plazo de insumos EPT",
  reca_por_solicitar: "RECA por solicitar",
  proyeccion_reintegro: "Proyección de reintegro registrada",
  pendiente_remitir_isl: "Pendiente de remitir a ISL",
  licencia_sin_reintegro: "Licencia sin reintegro",
  paciente_pendiente_folio: "Paciente nuevo pendiente de folio",
};

/** Alertas del sync de SALUTEM: no tienen plazo, solo se encienden o apagan. */
export const TIPOS_SIN_DIAS = new Set([
  "licencia_en_control",
  "receta_en_control",
  "inasistencia",
  "posible_encuadre",
  "proyeccion_reintegro",
]);

/** Plazos que siempre se cuentan en días corridos: no tienen la opción de días hábiles. */
export const TIPOS_DIAS_CORRIDOS = new Set(["reca_por_solicitar", "pendiente_remitir_isl", "licencia_sin_reintegro"]);

/** Qué cuenta cada plazo en días corridos (QA-010): se muestra bajo el nombre del tipo. */
export const AYUDA_DIAS_CORRIDOS: Record<string, string> = {
  reca_por_solicitar:
    "Días corridos desde el envío del caso EPT (o la fecha del caso), solo pacientes ISL: avisa si sigue sin solicitud ni RECA",
  pendiente_remitir_isl:
    "Días corridos desde la fecha del caso, solo pacientes ISL: avisa si el caso sigue sin remitir a ISL",
  licencia_sin_reintegro:
    "Días de licencia acumulados del ingreso: avisa si el paciente sigue en tratamiento sin reintegro (QA-010)",
};

/** Tipo cuyo "dias" es el límite superior del tramo de GAF umbral (CEPA-075). */
export const TIPO_GAF = "gaf_licencia";

/** GET /api/v1/config-alertas */
export async function listarConfig(): Promise<ConfigAlertaRead[]> {
  const { data, error } = await api.GET("/api/v1/config-alertas");
  if (error || !data) throw new Error("No se pudo cargar la configuración de alertas");
  return data;
}

/** PUT /api/v1/config-alertas */
export async function guardarConfig(body: ConfigAlertaItem[]): Promise<ConfigAlertaRead[]> {
  const { data, error, response } = await api.PUT("/api/v1/config-alertas", { body });
  if (error || !data) {
    if (response.status === 422) throw new Error("Datos inválidos: los días van de 0 a 365.");
    throw new Error("No se pudo guardar la configuración");
  }
  return data;
}

/** GET /api/v1/config-alertas/festivos */
export async function listarFestivos(): Promise<FestivoRead[]> {
  const { data, error } = await api.GET("/api/v1/config-alertas/festivos");
  if (error || !data) throw new Error("No se pudieron cargar los festivos");
  return data;
}

/** POST /api/v1/config-alertas/festivos */
export async function crearFestivo(body: FestivoCreate): Promise<FestivoRead> {
  const { data, error, response } = await api.POST("/api/v1/config-alertas/festivos", { body });
  if (error || !data) {
    if (response.status === 409) throw new Error("Ya existe un festivo en esa fecha.");
    if (response.status === 422) throw new Error("Indica una fecha y una descripción.");
    throw new Error("No se pudo agregar el festivo");
  }
  return data;
}

/** DELETE /api/v1/config-alertas/festivos/{festivo_id} */
export async function eliminarFestivo(id: number): Promise<void> {
  const { response } = await api.DELETE("/api/v1/config-alertas/festivos/{festivo_id}", {
    params: { path: { festivo_id: id } },
  });
  if (!response.ok) throw new Error("No se pudo eliminar el festivo");
}
