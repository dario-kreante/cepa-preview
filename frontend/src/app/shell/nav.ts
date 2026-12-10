import {
  LayoutDashboard,
  Users,
  FileText,
  Pill,
  Stethoscope,
  Briefcase,
  RefreshCw,
  ShieldCheck,
  Calendar,
  BarChart3,
  UserCog,
  SlidersHorizontal,
  LayoutGrid,
  FileScan,
  BellRing,
  UserRoundSearch,
  Contact,
  Handshake,
  type LucideIcon,
} from "lucide-react";
import { puedeVerAuditoria, tieneRol, type Rol } from "@/lib/rbac";

export interface NavItem {
  to: string;
  label: string;
  icon: LucideIcon;
  badgeKey?: string;
  /** Si se define, el item solo se muestra a estos roles. */
  roles?: Rol[];
  /** Solo para quien puede leer Auditoría (rol o permiso extra «Acceso a Auditoría», CA-012). */
  soloAuditoria?: boolean;
}

export interface NavSection {
  label: string;
  items: NavItem[];
}

export const NAV: NavSection[] = [
  {
    label: "General",
    items: [{ to: "/", label: "Dashboard", icon: LayoutDashboard }],
  },
  {
    label: "Módulos clínicos",
    items: [
      { to: "/ingresos", label: "Ingresos y pacientes", icon: Users },
      {
        to: "/pendientes-folio",
        label: "Pendientes de folio",
        icon: UserRoundSearch,
        badgeKey: "pendientes_folio",
        roles: ["Administrativo", "Coordinacion"],
      },
      {
        to: "/licencias",
        label: "Licencias médicas",
        icon: FileText,
        badgeKey: "licencias",
      },
      { to: "/farmacos", label: "Gestión de fármacos", icon: Pill },
      { to: "/controles", label: "Controles médicos", icon: Stethoscope },
      {
        to: "/ept",
        label: "Seguimiento EPT",
        icon: Briefcase,
        badgeKey: "ept",
      },
      { to: "/reintegro", label: "Seguimiento reintegro", icon: RefreshCw },
      { to: "/auditoria", label: "Auditoría", icon: ShieldCheck, soloAuditoria: true },
    ],
  },
  {
    label: "Operación",
    items: [
      { to: "/agenda", label: "Pacientes por citar", icon: Calendar },
      { to: "/reportes", label: "Reportería", icon: BarChart3 },
      {
        to: "/lectura-pdf",
        label: "Lectura de PDF",
        icon: FileScan,
        roles: ["Coordinacion", "Administrativo"],
      },
    ],
  },
  {
    label: "Administración",
    items: [
      {
        to: "/usuarios",
        label: "Usuarios y roles",
        icon: UserCog,
        roles: ["Coordinacion"],
      },
      {
        to: "/config-formularios",
        label: "Formularios dinámicos",
        icon: SlidersHorizontal,
        roles: ["Coordinacion"],
      },
      {
        to: "/ventanas-proceso",
        label: "Ventanas de proceso",
        icon: LayoutGrid,
      },
      {
        to: "/profesionales",
        label: "Profesionales",
        icon: Contact,
        roles: ["Coordinacion", "Administrativo"],
      },
      {
        to: "/convenios",
        label: "Convenios",
        icon: Handshake,
        roles: ["Coordinacion", "Administrativo"],
      },
      {
        to: "/config-alertas",
        label: "Umbrales de alerta",
        icon: BellRing,
        roles: ["Coordinacion"],
      },
    ],
  },
];

/** Items de `items` visibles para `rol` (RBAC de menú). Sin rol, solo los no restringidos. */
/**
 * Funciones ocultas por ahora (QA 10-12): están a medio conectar y confundían en las
 * pruebas. Sus pantallas y la API siguen en el código; el router no las monta. Para
 * volver a mostrarlas, quitarlas de aquí y reponer sus rutas en router.tsx.
 */
export const RUTAS_OCULTAS: ReadonlySet<string> = new Set([
  "/lectura-pdf",
  "/config-formularios",
  "/ventanas-proceso",
]);

export function itemsVisibles(
  items: NavItem[],
  rol: Rol | null | undefined,
  accesoAuditoria = false,
): NavItem[] {
  return items.filter(
    (item) =>
      !RUTAS_OCULTAS.has(item.to) &&
      (!item.roles || tieneRol(rol, ...item.roles)) &&
      (!item.soloAuditoria || puedeVerAuditoria(rol, accesoAuditoria)),
  );
}

/** Sección "Administración": la reusa el índice de /configuracion. */
export const SECCION_ADMINISTRACION: NavSection = NAV.find(
  (s) => s.label === "Administración",
)!;

/** Pathname → title mapping for Topbar */
export const TITLE_MAP: Record<string, string> = {
  "/": "Dashboard",
  "/ingresos": "Pacientes",
  "/ingresos/nuevo": "Nuevo ingreso",
  "/pendientes-folio": "Pendientes de folio",
  "/licencias": "Licencias médicas",
  "/farmacos": "Gestión de fármacos",
  "/controles": "Controles médicos",
  "/ept": "Seguimiento EPT",
  "/reintegro": "Seguimiento reintegro",
  "/auditoria": "Auditoría",
  "/agenda": "Pacientes por citar",
  "/reportes": "Reportería",
  "/lectura-pdf": "Lectura de PDF",
  "/usuarios": "Usuarios y roles",
  "/config-formularios": "Formularios dinámicos",
  "/ventanas-proceso": "Ventanas de proceso",
  "/profesionales": "Profesionales",
  "/convenios": "Convenios",
  "/config-alertas": "Umbrales de alerta",
  "/configuracion": "Configuración",
  "/ayuda": "Ayuda y soporte",
};

/** Pathname → breadcrumb string mapping */
export const CRUMBS_MAP: Record<string, string> = {
  "/": "Inicio · Dashboard",
  "/ingresos": "Inicio · Pacientes",
  "/ingresos/nuevo": "Inicio · Pacientes · Nuevo ingreso",
  "/pendientes-folio": "Inicio · Clínico · Pendientes de folio",
  "/licencias": "Inicio · Clínico · Licencias médicas",
  "/farmacos": "Inicio · Clínico · Fármacos",
  "/controles": "Inicio · Clínico · Controles médicos",
  "/ept": "Inicio · Clínico · Seguimiento EPT",
  "/reintegro": "Inicio · Clínico · Reintegro laboral",
  "/auditoria": "Inicio · Auditoría",
  "/agenda": "Inicio · Operación · Pacientes por citar",
  "/reportes": "Inicio · Operación · Reportería",
  "/lectura-pdf": "Inicio · Operación · Lectura de PDF",
  "/usuarios": "Inicio · Administración · Usuarios y roles",
  "/config-formularios": "Inicio · Administración · Formularios dinámicos",
  "/ventanas-proceso": "Inicio · Administración · Ventanas de proceso",
  "/profesionales": "Inicio · Administración · Profesionales",
  "/convenios": "Inicio · Administración · Convenios",
  "/config-alertas": "Inicio · Administración · Umbrales de alerta",
  "/configuracion": "Inicio · Configuración",
  "/ayuda": "Inicio · Ayuda y soporte",
};
