/**
 * Zod schema para el formulario de RECA (CEPA-041).
 * Las validaciones de coherencia temporal las hace el backend; aquí solo
 * obligatoriedad y formato. Los campos condicionales (detalle/fecha) se piden
 * cuando el flag correspondiente está activo.
 */
import { z } from "zod";
import type { TipoReca, TipoResolucionReca } from "./api";

// Catálogo de calificación RECA — Decisiones v5 D20. Lo usa también el control médico.
export const TIPO_RECA_VALUES = [
  "EP",
  "EC",
  "AT",
  "AC",
  "NPE",
  "no_aplica",
] as const satisfies readonly TipoReca[];
export const TIPO_RECA_LABELS: Record<TipoReca, string> = {
  EP: "Enfermedad profesional (EP)",
  EC: "Enfermedad común (EC)",
  AT: "Accidente del trabajo (AT)",
  AC: "Accidente común (AC)",
  NPE: "NPE",
  no_aplica: "No aplica",
};

// QA-004 (Pilar 04-12-2026): tipo de RECA de Reintegro, «D. Datos de la Resolución» (1–14).
// El catálogo de arriba (TIPO_RECA_*) queda solo para el control médico.
export const RESOLUCION_RECA_TEXTO: Record<TipoResolucionReca, string> = {
  "1": "Accidente del Trabajo",
  "2": "Accidente de Trayecto",
  "3": "Enfermedad Profesional",
  "4": "Accidente ocurrido a causa o con ocasión del trabajo con Alta Inmediata",
  "5": "Enfermedad laboral con Alta Inmediata y/o sin Incapacidad Permanente",
  "6": "Accidente Común",
  "7": "Enfermedad Común",
  "8": "Siniestro de trabajador no protegido por la Ley 16.744",
  "9": "Accidente ocurrido en el trayecto con Alta Inmediata",
  "10": "Accidente de dirigente sindical en cometido gremial",
  "11": "Accidente debido a fuerza mayor extraña ajena al trabajo",
  "12": "No se detecta enfermedad",
  "13": "Derivación a otro organismo administrador",
  "14": "Incidente laboral sin lesión",
};
export const RESOLUCION_RECA_VALUES = [
  "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "14",
] as const satisfies readonly TipoResolucionReca[];

/** El valor guardado si es una opción de la lista; si es uno anterior (EP, NPE…), vacío. */
export function resolucionRecaOVacio(valor: string | null | undefined): TipoResolucionReca | "" {
  return (RESOLUCION_RECA_VALUES as readonly string[]).includes(valor ?? "")
    ? (valor as TipoResolucionReca)
    : "";
}

const isoDate = z
  .string()
  .regex(/^\d{4}-\d{2}-\d{2}$/, "Formato de fecha inválido (YYYY-MM-DD)");

export const recaSchema = z
  .object({
    fecha_reca: isoDate.min(1, "La fecha de la RECA es requerida"),
    tipo_reca: z.enum(RESOLUCION_RECA_VALUES, {
      errorMap: () => ({ message: "Elige el tipo de RECA" }),
    }),
    numero_reca: z.string().trim().min(1, "El número de RECA es requerido"),
    razon_social: z.string().trim().min(1, "La razón social es requerida"),
    riesgos_calificados: z.string().trim().optional(),
    solicita_medidas: z.boolean().default(false),
    detalle_medidas: z.string().trim().optional(),
    fecha_medidas: z.union([isoDate, z.literal("")]).optional(),
    verifica_medidas: z.boolean().default(false),
    detalle_verificacion: z.string().trim().optional(),
    fecha_verificacion: z.union([isoDate, z.literal("")]).optional(),
  })
  .refine(
    (v) => !v.solicita_medidas || !!v.detalle_medidas?.trim(),
    {
      message: "Detalla las medidas solicitadas",
      path: ["detalle_medidas"],
    },
  )
  .refine(
    (v) => !v.verifica_medidas || !!v.detalle_verificacion?.trim(),
    {
      message: "Detalla la verificación de medidas",
      path: ["detalle_verificacion"],
    },
  );

export type RecaForm = z.infer<typeof recaSchema>;
