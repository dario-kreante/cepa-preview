import { describe, it, expect } from "vitest";
import {
  RESOLUCION_RECA_TEXTO,
  RESOLUCION_RECA_VALUES,
  TIPO_RECA_LABELS,
  TIPO_RECA_VALUES,
  recaSchema,
  resolucionRecaOVacio,
} from "./recaSchema";

// Decisiones v5 D20: catálogo de calificación RECA.
describe("catálogo de tipo de RECA", () => {
  it("ofrece EP · EC · AT · AC · NPE · No aplica", () => {
    expect([...TIPO_RECA_VALUES].sort()).toEqual(
      ["AC", "AT", "EC", "EP", "NPE", "no_aplica"].sort(),
    );
  });

  it("rotula cada valor en el lenguaje del CEPA", () => {
    expect(TIPO_RECA_LABELS.EC).toBe("Enfermedad común (EC)");
    expect(TIPO_RECA_LABELS.AC).toBe("Accidente común (AC)");
    expect(TIPO_RECA_LABELS.no_aplica).toBe("No aplica");
  });
});

// QA-004 (Pilar 04-12-2026): la RECA de Reintegro usa «D. Datos de la Resolución».
describe("tipo de RECA de Reintegro (Datos de la Resolución)", () => {
  it("ofrece las 14 opciones con su texto", () => {
    expect([...RESOLUCION_RECA_VALUES]).toEqual(Array.from({ length: 14 }, (_, i) => String(i + 1)));
    expect(RESOLUCION_RECA_TEXTO["1"]).toBe("Accidente del Trabajo");
    expect(RESOLUCION_RECA_TEXTO["14"]).toBe("Incidente laboral sin lesión");
  });

  it("un valor anterior (EP, NPE) obliga a elegir una opción", () => {
    expect(resolucionRecaOVacio("3")).toBe("3");
    expect(resolucionRecaOVacio("EP")).toBe("");
    const base = { fecha_reca: "2026-12-01", numero_reca: "1", razon_social: "X" };
    expect(recaSchema.safeParse({ ...base, tipo_reca: "" }).success).toBe(false);
    expect(recaSchema.safeParse({ ...base, tipo_reca: "AT" }).success).toBe(false);
    expect(recaSchema.safeParse({ ...base, tipo_reca: "12" }).success).toBe(true);
  });
});
