import { describe, expect, it } from "vitest";
import { puedeEscribir, puedeEscribirEpt, puedeVerAuditoria, tieneRol } from "./rbac";

describe("rbac", () => {
  it("CA-012: los tres perfiles hacen funciones administrativas", () => {
    expect(puedeEscribir("Administrativo")).toBe(true);
    expect(puedeEscribir("Coordinacion")).toBe(true);
    expect(puedeEscribir("Auditor")).toBe(true);
    expect(puedeEscribir(null)).toBe(false);
  });
});

describe("puedeEscribirEpt", () => {
  it("CA-012: escribe EPT quien tiene funciones administrativas", () => {
    expect(puedeEscribirEpt("Administrativo")).toBe(true);
    expect(puedeEscribirEpt("Coordinacion")).toBe(true);
    expect(puedeEscribirEpt("Auditor")).toBe(true);
    expect(puedeEscribirEpt(null)).toBe(false);
    expect(puedeEscribirEpt(undefined)).toBe(false);
  });
});

describe("Superadmin", () => {
  it("tiene todos los permisos", () => {
    expect(puedeEscribir("Superadmin")).toBe(true);
    expect(puedeEscribirEpt("Superadmin")).toBe(true);
    expect(tieneRol("Superadmin", "Coordinacion")).toBe(true);
    expect(tieneRol("Superadmin", "Administrativo")).toBe(true);
  });

  it("CA-012: perfiles acumulativos", () => {
    expect(tieneRol("Coordinacion", "Administrativo")).toBe(true);
    expect(tieneRol("Coordinacion", "Auditor")).toBe(true);
    expect(tieneRol("Auditor", "Administrativo")).toBe(true);
    expect(tieneRol("Auditor", "Coordinacion")).toBe(false);
    expect(tieneRol("Administrativo", "Auditor")).toBe(false);
    expect(tieneRol("Administrativo", "Administrativo")).toBe(true);
    expect(tieneRol(null, "Coordinacion")).toBe(false);
  });
});

describe("puedeVerAuditoria (CA-012)", () => {
  it("Coordinación, Auditor y Superadmin por rol", () => {
    expect(puedeVerAuditoria("Coordinacion")).toBe(true);
    expect(puedeVerAuditoria("Auditor")).toBe(true);
    expect(puedeVerAuditoria("Superadmin")).toBe(true);
  });

  it("Administrativo solo con el permiso extra", () => {
    expect(puedeVerAuditoria("Administrativo")).toBe(false);
    expect(puedeVerAuditoria("Administrativo", true)).toBe(true);
    expect(puedeVerAuditoria(null, true)).toBe(false);
  });
});
