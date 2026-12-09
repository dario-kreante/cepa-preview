/**
 * EptPage — caso-céntrico workspace for Seguimiento EPT.
 *
 * Navigation to a caso (QA-009):
 *   1. Search paciente (folio, RUT, nombre) → one row per folio (ingreso, from Vista360)
 *      with its EPT (GET /api/v1/casos-ept?paciente_id=: estado y plazos) → "Abrir" it,
 *      or "Nueva EPT" for a folio without one (each folio admits a single EPT).
 *   2. ?caso=<id> in the URL or an alerta → GET /api/v1/casos-ept/{caso_id}. The old
 *      "Cargar caso N°" input was removed: the caso number is not what the area uses.
 *
 * A caso created by mistake (e.g. a duplicate) can be deleted by Administrativo.
 *
 * RBAC: EPT write = Administrativo ONLY (puedeEscribirEpt). Coordinacion can
 * read but NOT write — this is intentionally stricter than other modules.
 */
import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  Search,
  Plus,
  Briefcase,
  AlertCircle,
  Pencil,
  Trash2,
  Lock,
  LockOpen,
} from "lucide-react";
import { toast } from "sonner";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { cn, fmtDate } from "@/lib/utils";
import { useAuth } from "@/lib/auth/AuthContext";
import { puedeEscribirEpt, type Rol } from "@/lib/rbac";
import { AlertasPendientesModulo } from "@/features/alertas/AlertasPendientesModulo";
import { useBuscarPacientes, useVista360 } from "@/features/ingresos/hooks";
import { useActualizarCaso, useCaso, useCasosPorPaciente, useEliminarCaso } from "./hooks";
import { NuevoCasoEptDialog, type IngresoOpcion } from "./NuevoCasoEptDialog";
import { ProcesoEptPanel } from "./ProcesoEptPanel";
import { PlazosEptPanel } from "./PlazosEptPanel";
import { ContactosEptPanel } from "./ContactosEptPanel";
import { CasosEptListado } from "./CasosEptListado";
import { SeguimientoEptPanel } from "./SeguimientoEptPanel";
import {
  esFactorRiesgoVigente,
  etiquetaFactorRiesgo,
  type CasoEptForm,
  type FactorRiesgo,
} from "./casoEptSchema";
import type { CasoEptRead, CasoEptResumenRead, EstadoEpt } from "./api";
import type { DefaultValues } from "react-hook-form";
import type { components } from "@/types/api";

type PacienteRead = components["schemas"]["PacienteRead"];

// ── Badge helpers ────────────────────────────────────────────────────────────

const ESTADO_EPT_LABELS: Record<EstadoEpt, string> = {
  abierto: "Abierto",
  no_corresponde: "No corresponde",
  cerrado: "Cerrado",
};

/** Un factor adicional vigente para precargar el formulario, o vacío. */
function adicionalVigente(f: string | undefined): FactorRiesgo | "" {
  return f && esFactorRiesgoVigente(f) ? (f as FactorRiesgo) : "";
}

function estadoVariant(
  estado: EstadoEpt
): "info" | "neutral" | "success" {
  if (estado === "abierto") return "info";
  if (estado === "cerrado") return "success";
  return "neutral";
}

// ── Sub-components ───────────────────────────────────────────────────────────

function Th({ children }: { children: React.ReactNode }) {
  return (
    <th className="text-left px-4 py-3 font-semibold text-[11px] uppercase tracking-wider text-muted-foreground">
      {children}
    </th>
  );
}

// ── Caso detail card ─────────────────────────────────────────────────────────

interface CasoDetailProps {
  caso: CasoEptRead;
  canWrite: boolean;
  onEdit: () => void;
  onDelete: () => void;
  onCambiarEstado: () => void;
}

function CasoDetail({ caso, canWrite, onEdit, onDelete, onCambiarEstado }: CasoDetailProps) {
  return (
    <Card className="p-5 space-y-4">
      {/* Header row */}
      <div className="flex items-start justify-between gap-4">
        <div className="space-y-1">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
            Caso N° {caso.id}
          </p>
          <h2 className="text-[16px] font-semibold">{caso.nombre_trabajador}</h2>
          <p className="text-[12.5px] text-muted-foreground font-mono">
            {caso.rut_trabajador}
          </p>
        </div>
        <div className="flex items-center gap-2 flex-shrink-0">
          <Badge variant={estadoVariant(caso.estado)}>
            {ESTADO_EPT_LABELS[caso.estado]}
          </Badge>
          {canWrite && caso.estado !== "no_corresponde" && (
            <Button
              size="sm"
              variant="outline"
              className="h-7 text-[11.5px] px-2"
              data-testid="btn-cambiar-estado-caso"
              onClick={onCambiarEstado}
            >
              {caso.estado === "cerrado" ? (
                <>
                  <LockOpen className="size-3 mr-1" />
                  Reabrir caso
                </>
              ) : (
                <>
                  <Lock className="size-3 mr-1" />
                  Cerrar caso
                </>
              )}
            </Button>
          )}
          {canWrite && (
            <Button
              size="sm"
              variant="outline"
              className="h-7 text-[11.5px] px-2"
              aria-label="Editar caso"
              data-testid="btn-editar-caso"
              onClick={onEdit}
            >
              <Pencil className="size-3 mr-1" />
              Editar caso
            </Button>
          )}
          {canWrite && (
            <Button
              size="sm"
              variant="outline"
              className="h-7 text-[11.5px] px-2 text-destructive hover:text-destructive"
              aria-label="Eliminar caso"
              data-testid="btn-eliminar-caso"
              onClick={onDelete}
            >
              <Trash2 className="size-3 mr-1" />
              Eliminar
            </Button>
          )}
        </div>
      </div>

      {/* Grid of fields */}
      <div className="grid grid-cols-2 gap-x-6 gap-y-3 text-[13px]">
        <div>
          <p className="text-[11px] font-medium text-muted-foreground uppercase tracking-wide">
            Región trabajador
          </p>
          <p>{caso.region_trabajador}</p>
        </div>
        <div>
          <p className="text-[11px] font-medium text-muted-foreground uppercase tracking-wide">
            EPTista
          </p>
          <p>{caso.eista}</p>
        </div>
        <div>
          <p className="text-[11px] font-medium text-muted-foreground uppercase tracking-wide">
            Factor de riesgo
          </p>
          <div className="mt-0.5 flex flex-wrap gap-1">
            {[caso.factor_riesgo, ...(caso.factores_adicionales ?? [])].map((f) => (
              <Badge key={f} variant="neutral">
                {etiquetaFactorRiesgo(f)}
              </Badge>
            ))}
          </div>
        </div>
        <div>
          <p className="text-[11px] font-medium text-muted-foreground uppercase tracking-wide">
            Corresponde EPT
          </p>
          <p>{caso.corresponde_ept ? "Sí" : "No"}</p>
        </div>
        <div>
          <p className="text-[11px] font-medium text-muted-foreground uppercase tracking-wide">
            Mes
          </p>
          <p>{caso.mes}</p>
        </div>
        <div>
          <p className="text-[11px] font-medium text-muted-foreground uppercase tracking-wide">
            Fecha ingreso EPT
          </p>
          <p className="font-mono text-[12px]">
            {fmtDate(caso.fecha_ingreso_ept)}
          </p>
        </div>
        {caso.razon_social && (
          <div>
            <p className="text-[11px] font-medium text-muted-foreground uppercase tracking-wide">
              Razón social
            </p>
            <p>{caso.razon_social}</p>
          </div>
        )}
        {caso.unidad_cargo_horario && (
          <div>
            <p className="text-[11px] font-medium text-muted-foreground uppercase tracking-wide">
              Unidad / Cargo / Horario
            </p>
            <p>{caso.unidad_cargo_horario}</p>
          </div>
        )}
        {caso.folio_ept && (
          <div>
            <p className="text-[11px] font-medium text-muted-foreground uppercase tracking-wide">
              Folio EPT
            </p>
            <p>{caso.folio_ept}</p>
          </div>
        )}
        {caso.observaciones && (
          <div className="col-span-full" data-testid="observaciones-caso-ept">
            <p className="text-[11px] font-medium text-muted-foreground uppercase tracking-wide">
              Observaciones
            </p>
            <p className="whitespace-pre-wrap">{caso.observaciones}</p>
          </div>
        )}
      </div>
    </Card>
  );
}

// ── Confirmación de borrado ─────────────────────────────────────────────────

interface EliminarCasoDialogProps {
  caso: CasoEptRead;
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onDeleted: () => void;
}

function EliminarCasoDialog({ caso, open, onOpenChange, onDeleted }: EliminarCasoDialogProps) {
  const eliminar = useEliminarCaso();

  async function handleEliminar() {
    try {
      await eliminar.mutateAsync(caso.id);
      toast.success(`Caso EPT N° ${caso.id} eliminado`);
      onOpenChange(false);
      onDeleted();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "No se pudo eliminar el caso EPT");
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-md">
        <DialogHeader>
          <DialogTitle>¿Eliminar el caso EPT N° {caso.id}?</DialogTitle>
          <DialogDescription>
            Se eliminan también su proceso, plazos y contactos. Úsalo solo para casos
            registrados por error (por ejemplo, duplicados). La eliminación queda en la
            auditoría y no se puede deshacer.
          </DialogDescription>
        </DialogHeader>
        <DialogFooter className="pt-2">
          <Button
            type="button"
            variant="ghost"
            onClick={() => onOpenChange(false)}
            disabled={eliminar.isPending}
          >
            Cancelar
          </Button>
          <Button
            type="button"
            variant="destructive"
            onClick={handleEliminar}
            disabled={eliminar.isPending}
            data-testid="btn-confirmar-eliminar"
          >
            {eliminar.isPending ? "Eliminando…" : "Eliminar caso"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

// ── Cerrar / reabrir caso (QA 09-12) ─────────────────────────────────────────

interface CambiarEstadoCasoDialogProps {
  caso: CasoEptRead;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

function CambiarEstadoCasoDialog({ caso, open, onOpenChange }: CambiarEstadoCasoDialogProps) {
  const actualizar = useActualizarCaso();
  const cerrar = caso.estado !== "cerrado";

  async function handleConfirmar() {
    try {
      await actualizar.mutateAsync({
        casoId: caso.id,
        body: { estado: cerrar ? "cerrado" : "abierto" },
      });
      toast.success(`Caso EPT N° ${caso.id} ${cerrar ? "cerrado" : "reabierto"}`);
      onOpenChange(false);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "No se pudo cambiar el estado del caso");
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-md">
        <DialogHeader>
          <DialogTitle>
            {cerrar ? "¿Cerrar" : "¿Reabrir"} el caso EPT N° {caso.id}?
          </DialogTitle>
          <DialogDescription>
            {cerrar
              ? "El caso sale de los casos activos y sus alertas de plazo quedan resueltas. Sus datos se conservan y se puede reabrir más adelante."
              : "El caso vuelve a los casos activos y, si tiene plazos pendientes, vuelve a generar alertas."}
          </DialogDescription>
        </DialogHeader>
        <DialogFooter className="pt-2">
          <Button
            type="button"
            variant="ghost"
            onClick={() => onOpenChange(false)}
            disabled={actualizar.isPending}
          >
            Cancelar
          </Button>
          <Button
            type="button"
            onClick={handleConfirmar}
            disabled={actualizar.isPending}
            data-testid="btn-confirmar-estado-caso"
          >
            {actualizar.isPending ? "Guardando…" : cerrar ? "Cerrar caso" : "Reabrir caso"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

// ── Loaded caso panel ────────────────────────────────────────────────────────

interface CasoPanelProps {
  casoId: number;
  canWrite: boolean;
  onCasoUpdated: (caso: CasoEptRead) => void;
  onCasoDeleted: () => void;
}

function CasoPanel({ casoId, canWrite, onCasoUpdated, onCasoDeleted }: CasoPanelProps) {
  const { data: caso, isLoading, isError, error } = useCaso(casoId);
  const [editOpen, setEditOpen] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [estadoOpen, setEstadoOpen] = useState(false);

  if (isLoading) {
    return (
      <p className="text-[13px] text-muted-foreground px-1">
        Cargando caso EPT {casoId}…
      </p>
    );
  }

  if (isError) {
    const msg =
      error instanceof Error ? error.message : "No se pudo cargar el caso EPT";
    const isNotFound = msg.toLowerCase().includes("404") || msg.toLowerCase().includes("no se pudo obtener");
    return (
      <div className="rounded-lg border border-destructive/30 bg-destructive/5 px-5 py-4 flex items-start gap-2">
        <AlertCircle className="size-4 text-destructive mt-0.5 shrink-0" />
        <p className="text-[13px] text-destructive">
          {isNotFound
            ? `El caso N° ${casoId} no fue encontrado.`
            : msg}
        </p>
      </div>
    );
  }

  if (!caso) return null;

  // Un caso con factor de la lista anterior abre el selector vacío: hay que
  // elegir uno vigente para poder guardar (QA-003).
  const factorVigente = esFactorRiesgoVigente(caso.factor_riesgo);
  const initialValues: DefaultValues<CasoEptForm> = {
    mes: caso.mes,
    fecha_ingreso_ept: caso.fecha_ingreso_ept,
    nombre_trabajador: caso.nombre_trabajador,
    rut_trabajador: caso.rut_trabajador,
    region_trabajador: caso.region_trabajador,
    eista: caso.eista,
    factor_riesgo: esFactorRiesgoVigente(caso.factor_riesgo)
      ? caso.factor_riesgo
      : undefined,
    factor_adicional_1: adicionalVigente(caso.factores_adicionales?.[0]),
    factor_adicional_2: adicionalVigente(caso.factores_adicionales?.[1]),
    corresponde_ept: caso.corresponde_ept,
    razon_social: caso.razon_social ?? "",
    unidad_cargo_horario: caso.unidad_cargo_horario ?? "",
    folio_ept: caso.folio_ept ?? "",
    observaciones: caso.observaciones ?? "",
  };

  return (
    <>
      <CasoDetail
        caso={caso}
        canWrite={canWrite}
        onEdit={() => setEditOpen(true)}
        onDelete={() => setDeleteOpen(true)}
        onCambiarEstado={() => setEstadoOpen(true)}
      />
      <SeguimientoEptPanel caso={caso} canWrite={canWrite} />
      <ProcesoEptPanel casoId={casoId} canWrite={canWrite} />
      <PlazosEptPanel casoId={casoId} canWrite={canWrite} />
      <ContactosEptPanel casoId={casoId} canWrite={canWrite} />
      {canWrite && (
        <NuevoCasoEptDialog
          ingresoId={caso.ingreso_id}
          open={editOpen}
          onOpenChange={setEditOpen}
          onCreated={(updated) => {
            onCasoUpdated(updated);
            setEditOpen(false);
          }}
          initialValues={initialValues}
          factorRiesgoAnterior={factorVigente ? undefined : caso.factor_riesgo}
          casoId={caso.id}
        />
      )}
      {canWrite && (
        <CambiarEstadoCasoDialog caso={caso} open={estadoOpen} onOpenChange={setEstadoOpen} />
      )}
      {canWrite && (
        <EliminarCasoDialog
          caso={caso}
          open={deleteOpen}
          onOpenChange={setDeleteOpen}
          onDeleted={onCasoDeleted}
        />
      )}
    </>
  );
}

// ── Main Page ────────────────────────────────────────────────────────────────

/** Una fila del listado de EPT del paciente: un folio (ingreso) con su EPT, si tiene. */
interface FilaFolio {
  ingresoId: number;
  folio: string;
  fechaIngreso: string;
  caso: CasoEptResumenRead | null;
}

/**
 * QA-009: cada folio admite una EPT. Se listan todos los folios del paciente: los que ya
 * tienen EPT (con estado y plazos) y los que no (para crearla). Del más reciente al más antiguo.
 */
function filasPorFolio(
  ingresos: { id: number; folio: string; fecha_ingreso: string }[],
  casos: CasoEptResumenRead[],
): FilaFolio[] {
  const filas: FilaFolio[] = casos.map((c) => ({
    ingresoId: c.ingreso_id,
    folio: c.folio,
    fechaIngreso: c.fecha_ingreso,
    caso: c,
  }));
  const conEpt = new Set(casos.map((c) => c.ingreso_id));
  for (const i of ingresos) {
    if (!conEpt.has(i.id)) {
      filas.push({ ingresoId: i.id, folio: i.folio, fechaIngreso: i.fecha_ingreso, caso: null });
    }
  }
  return filas.sort((a, b) => b.fechaIngreso.localeCompare(a.fechaIngreso));
}

export function EptPage() {
  const { rol } = useAuth();
  const canWrite = puedeEscribirEpt(rol as Rol);

  const [searchParams] = useSearchParams();

  // ── Paciente search (RUT, folio, nombre) ────────────────────────────────
  const [inputQ, setInputQ] = useState("");
  const [q, setQ] = useState("");
  const [selectedPaciente, setSelectedPaciente] =
    useState<PacienteRead | null>(null);

  useEffect(() => {
    const t = setTimeout(() => {
      setQ(inputQ.trim());
      setSelectedPaciente(null);
    }, 300);
    return () => clearTimeout(t);
  }, [inputQ]);

  const { data: pacientes = [], isFetching } = useBuscarPacientes(q);

  // Folios (ingresos) del paciente y sus EPT
  const { data: vista, isLoading: vistaLoading } = useVista360(
    selectedPaciente?.id ?? null
  );
  const { data: casosPaciente = [], isLoading: casosLoading } = useCasosPorPaciente(
    selectedPaciente?.id ?? null
  );
  const filas = filasPorFolio(vista?.ingresos ?? [], casosPaciente);
  const foliosSinEpt: IngresoOpcion[] = filas
    .filter((f) => f.caso === null)
    .map((f) => ({ id: f.ingresoId, folio: f.folio, fecha_ingreso: f.fechaIngreso }));

  // ── Caso activo: desde el listado, al crear, o ?caso=<id> (enlace de una alerta) ──
  const casoUrl = (() => {
    const param = searchParams.get("caso");
    const n = param ? parseInt(param, 10) : NaN;
    return Number.isInteger(n) && n > 0 ? n : null;
  })();
  const [casoId, setCasoId] = useState<number | null>(casoUrl);
  // Q-023a: una alerta pinchada estando ya en Seguimiento EPT cambia ?caso= sin remontar la
  // página; el caso se sigue a la URL (ajuste durante el render, no en un efecto).
  const [casoUrlVisto, setCasoUrlVisto] = useState(casoUrl);
  if (casoUrl !== casoUrlVisto) {
    setCasoUrlVisto(casoUrl);
    if (casoUrl !== null) setCasoId(casoUrl);
  }

  const hasSearched = q.length > 0;

  // «Nueva EPT»: folio preseleccionado; `apertura` remonta el diálogo en cada apertura.
  const [nueva, setNueva] = useState<{ ingresoId?: number; apertura: number } | null>(null);

  function abrirNueva(ingresoId?: number) {
    setNueva((prev) => ({ ingresoId, apertura: (prev?.apertura ?? 0) + 1 }));
  }

  function handleCasoCreated(caso: CasoEptRead) {
    setCasoId(caso.id);
    setNueva(null);
  }

  return (
    <div className="space-y-5">
      {/* ── Header ── */}
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-[22px] font-semibold tracking-tight">
            Seguimiento EPT
          </h1>
          <p className="text-[13px] text-muted-foreground mt-1">
            Evaluaciones de Puesto de Trabajo · Gestión con empleadores e ISL
          </p>
        </div>

        {/* "Nueva EPT" — Administrativo only; enabled when the paciente has a folio without EPT */}
        {canWrite && (
          <>
            <Button
              size="sm"
              aria-label="Nueva EPT"
              data-testid="btn-nueva-ept"
              disabled={foliosSinEpt.length === 0}
              title={
                selectedPaciente && foliosSinEpt.length === 0
                  ? "Todos los folios del paciente ya tienen EPT"
                  : undefined
              }
              onClick={() => abrirNueva()}
            >
              <Plus className="size-3.5" /> Nueva EPT
            </Button>

            {nueva && selectedPaciente && foliosSinEpt.length > 0 && (
              <NuevoCasoEptDialog
                key={nueva.apertura}
                ingresoId={nueva.ingresoId}
                ingresos={foliosSinEpt}
                paciente={selectedPaciente}
                open
                onOpenChange={(o) => {
                  if (!o) setNueva(null);
                }}
                onCreated={handleCasoCreated}
              />
            )}
          </>
        )}
      </div>

      {/* ── Alertas pendientes (mismo número que el menú) ── */}
      <AlertasPendientesModulo modulo="ept" onAbrir={(a) => a.caso_ept_id != null && setCasoId(a.caso_ept_id)} />

      {/* ── Active caso (from the list, create or an alert) ── */}
      {casoId !== null && (
        <div className="space-y-2">
          <h2 className="text-[14px] font-semibold px-0.5">
            Caso activo
          </h2>
          <CasoPanel
            casoId={casoId}
            canWrite={canWrite}
            onCasoUpdated={(updated) => setCasoId(updated.id)}
            onCasoDeleted={() => setCasoId(null)}
          />
        </div>
      )}

      {/* ── Paciente search ── */}
      <div className="space-y-3">
        <div className="flex flex-wrap items-center gap-2">
          <div className="relative w-[300px]">
            <Search className="absolute left-2.5 top-2.5 size-3.5 text-muted-foreground pointer-events-none" />
            <Input
              value={inputQ}
              onChange={(e) => setInputQ(e.target.value)}
              placeholder="Buscar por folio, RUT o nombre del paciente"
              className="h-9 pl-8 text-[13px]"
              aria-label="Buscar pacientes"
            />
          </div>
        </div>

        {/* Q-023c / Q-023d: sin búsqueda se ven los casos activos (o los del mes). */}
        {!hasSearched && !isFetching && (
          <>
            <p className="text-[12.5px] text-muted-foreground px-0.5 flex items-center gap-1.5">
              <Briefcase className="size-3.5" />
              Busca por folio, RUT o nombre para ver las EPT del paciente (una por folio) o crear
              una nueva.
            </p>
            <CasosEptListado casoAbierto={casoId} onAbrir={setCasoId} />
          </>
        )}

        {isFetching && (
          <p className="text-[13px] text-muted-foreground px-1">Buscando…</p>
        )}

        {hasSearched && !isFetching && pacientes.length === 0 && (
          <div className="rounded-lg border border-dashed border-border bg-muted/20 px-6 py-12 text-center">
            <p className="text-[13.5px] text-muted-foreground">
              Sin resultados.
            </p>
          </div>
        )}

        {/* Paciente list — selectable */}
        {!isFetching && pacientes.length > 0 && (
          <Card className="overflow-hidden p-0">
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="bg-muted/30 border-b text-[11px] font-semibold text-muted-foreground">
                    <Th>Paciente</Th>
                    <Th>RUT</Th>
                    <Th>Región</Th>
                  </tr>
                </thead>
                <tbody>
                  {pacientes.map((p) => (
                    <tr
                      key={p.id}
                      onClick={() => setSelectedPaciente(p)}
                      className={cn(
                        "border-b cursor-pointer transition-colors",
                        selectedPaciente?.id === p.id
                          ? "bg-primary/5 hover:bg-primary/10"
                          : "hover:bg-muted/40"
                      )}
                      aria-selected={selectedPaciente?.id === p.id}
                      role="row"
                    >
                      <td className="px-4 py-3">
                        <div className="font-semibold text-[13px]">
                          {p.nombre}
                        </div>
                        <div className="text-[11.5px] text-muted-foreground">
                          {p.edad} años · {p.sexo}
                        </div>
                      </td>
                      <td className="px-4 py-3 font-mono text-[12px]">
                        {p.rut}
                      </td>
                      <td className="px-4 py-3 text-[12.5px]">{p.region}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        )}

        {/* Paciente selected — one row per folio, with its EPT or the option to create it */}
        {selectedPaciente && (
          <div className="space-y-3">
            {(vistaLoading || casosLoading) && (
              <p className="text-[13px] text-muted-foreground px-1">
                Cargando EPT de {selectedPaciente.nombre}…
              </p>
            )}

            {!vistaLoading && !casosLoading && filas.length === 0 && (
              <div className="rounded-lg border border-dashed border-border bg-muted/20 px-6 py-8 text-center">
                <p className="text-[13.5px] text-muted-foreground">
                  Este paciente no tiene ingresos registrados.
                </p>
              </div>
            )}

            {!vistaLoading && !casosLoading && filas.length > 0 && (
              <Card className="overflow-hidden p-0" data-testid="casos-ept-paciente">
                <div className="px-4 py-3 border-b">
                  <h2 className="text-[13.5px] font-semibold">
                    EPT de {selectedPaciente.nombre} ({casosPaciente.length} de{" "}
                    {filas.length} {filas.length === 1 ? "folio" : "folios"})
                  </h2>
                  <p className="text-[12px] text-muted-foreground">
                    Cada folio admite una sola EPT.
                  </p>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="bg-muted/30 border-b">
                        <Th>Folio</Th>
                        <Th>Ingreso</Th>
                        <Th>Estado EPT</Th>
                        <Th>Plazo informe</Th>
                        <Th>Plazo portal ISL</Th>
                        <Th>Envío</Th>
                        <Th>{""}</Th>
                      </tr>
                    </thead>
                    <tbody>
                      {filas.map((f) => (
                        <tr
                          key={f.ingresoId}
                          data-testid={`fila-folio-${f.folio}`}
                          className={cn(
                            "border-b transition-colors",
                            f.caso && casoId === f.caso.id ? "bg-primary/5" : "hover:bg-muted/40"
                          )}
                        >
                          <td className="px-4 py-3 font-mono text-[12px]">{f.folio}</td>
                          <td className="px-4 py-3 font-mono text-[12px]">
                            {fmtDate(f.fechaIngreso)}
                          </td>
                          <td className="px-4 py-3">
                            {f.caso ? (
                              <Badge variant={estadoVariant(f.caso.estado)}>
                                {ESTADO_EPT_LABELS[f.caso.estado]}
                              </Badge>
                            ) : (
                              <span className="text-[12px] text-muted-foreground">Sin EPT</span>
                            )}
                          </td>
                          <td className="px-4 py-3 font-mono text-[12px]">
                            {f.caso?.plazo_informe_ept ? fmtDate(f.caso.plazo_informe_ept) : "—"}
                          </td>
                          <td className="px-4 py-3 font-mono text-[12px]">
                            {f.caso?.plazo_portal_isl ? fmtDate(f.caso.plazo_portal_isl) : "—"}
                          </td>
                          <td className="px-4 py-3 font-mono text-[12px]">
                            {f.caso?.fecha_envio ? fmtDate(f.caso.fecha_envio) : "—"}
                          </td>
                          <td className="px-4 py-3 text-right">
                            {f.caso ? (
                              <Button
                                size="sm"
                                variant="outline"
                                className="h-7 text-[11.5px] px-2"
                                onClick={() => setCasoId(f.caso!.id)}
                                aria-label={`Abrir EPT del folio ${f.folio}`}
                              >
                                Abrir
                              </Button>
                            ) : (
                              canWrite && (
                                <Button
                                  size="sm"
                                  className="h-7 text-[11.5px] px-2"
                                  onClick={() => abrirNueva(f.ingresoId)}
                                  aria-label={`Nueva EPT para el folio ${f.folio}`}
                                >
                                  <Plus className="size-3" /> Nueva EPT
                                </Button>
                              )
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </Card>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
