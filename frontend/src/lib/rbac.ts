export type Rol = "Coordinacion" | "Administrativo" | "Auditor" | "Superadmin";
const ESCRITORES: Rol[] = ["Coordinacion", "Administrativo"];

/**
 * CA-012 (QA 25-11): perfiles acumulativos. Cada rol incluye los permisos de los de abajo:
 * Auditor = auditoría + funciones administrativas; Coordinación = las suyas + auditoría +
 * administrativas. Igual que `ROLES_INCLUIDOS` en el backend.
 */
const ROLES_INCLUIDOS: Record<Exclude<Rol, "Superadmin">, Rol[]> = {
  Administrativo: ["Administrativo"],
  Auditor: ["Auditor", "Administrativo"],
  Coordinacion: ["Coordinacion", "Auditor", "Administrativo"],
};

/** ¿`rol` tiene los permisos de alguno de `roles`? Superadmin, todos (igual que require_role). */
export function tieneRol(rol: Rol | null | undefined, ...roles: Rol[]): boolean {
  if (rol === "Superadmin") return true;
  if (!rol) return false;
  const incluidos = ROLES_INCLUIDOS[rol] ?? [rol];
  return roles.some((r) => incluidos.includes(r));
}

export function puedeEscribir(rol: Rol | null | undefined): boolean {
  return tieneRol(rol, ...ESCRITORES);
}

/**
 * ¿Puede leer el módulo Auditoría? Coordinación, Auditor y Superadmin por rol; un Administrativo
 * solo con el permiso extra «Acceso a Auditoría» (CA-012). Igual que `require_auditoria` en el backend.
 */
export function puedeVerAuditoria(rol: Rol | null | undefined, accesoAuditoria = false): boolean {
  return tieneRol(rol, "Coordinacion", "Auditor") || (rol === "Administrativo" && accesoAuditoria);
}

/** EPT: escribe quien tiene funciones administrativas (desde CA-012, también Auditor y Coordinación). */
export function puedeEscribirEpt(rol: Rol | null | undefined): boolean {
  return tieneRol(rol, "Administrativo");
}
