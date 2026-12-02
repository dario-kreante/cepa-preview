import { useState } from "react";
import { Sheet, SheetContent, SheetTitle } from "@/components/ui/dialog";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import {
  X,
  Phone,
  Mail,
  MapPin,
  FileText,
  Pill,
  Stethoscope,
  Edit3,
  Loader2,
  CalendarClock,
  Lock,
  LockOpen,
  ChevronDown,
} from "lucide-react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { cn } from "@/lib/utils";
import { useAuth } from "@/lib/auth/AuthContext";
import { puedeEscribir, tieneRol, type Rol } from "@/lib/rbac";
import {
  useVista360,
  useLicenciasPorIngreso,
  useControlesPorIngreso,
  useRecetasPorIngreso,
  useFichasClinicas,
  useCambiarEstadoIngreso,
} from "./hooks";
import type {
  LicenciaRead,
  ControlMedicoRead,
  RecetaRead,
  OdaRead,
  CitaSalutemResumen,
} from "./api";
import { SalutemTab } from "./SalutemTab";
import { EditarFichaDialog } from "./EditarFichaDialog";
import { CierreCasoDialog } from "./CierreCasoDialog";
import { etiquetaEstadoCaso } from "./motivosCierre";
import { FolioCard } from "./FolioCard";
import { NuevoFolioDialog } from "./NuevoFolioDialog";
import { BibliotecaClinicaTab } from "./BibliotecaClinicaTab";
import { HistorialCierresCard } from "./HistorialCierresCard";
import { AltaLicenciaDialog } from "@/features/licencias/AltaLicenciaDialog";
import { NuevoControlDialog } from "@/features/controles/NuevoControlDialog";
import { BadgeAddendum, NotasSalutemControl } from "@/features/controles/NotasSalutemControl";

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function getInitials(nombre: string): string {
  const parts = nombre.trim().split(/\s+/);
  if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase();
  return nombre.trim().charAt(0).toUpperCase();
}

function formatDate(d: string | null | undefined): string {
  if (!d) return "—";
  // ISO date (YYYY-MM-DD) → DD/MM/YYYY
  const [y, m, day] = d.split("-");
  if (!y || !m || !day) return d;
  return `${day}/${m}/${y}`;
}

// ---------------------------------------------------------------------------
// Sub-components
// ---------------------------------------------------------------------------

function InfoCard({
  icon,
  label,
  value,
}: {
  icon: React.ReactNode;
  label: string;
  value: string | null | undefined;
}) {
  return (
    <Card>
      <CardContent className="p-3.5 flex items-center gap-3">
        <div className="size-9 rounded-md bg-muted grid place-items-center text-muted-foreground shrink-0">
          {icon}
        </div>
        <div className="flex-1 min-w-0">
          <div className="text-[10.5px] font-bold uppercase tracking-wider text-muted-foreground">
            {label}
          </div>
          <div className="text-[12.5px] font-semibold truncate">{value ?? "—"}</div>
        </div>
      </CardContent>
    </Card>
  );
}

function StatCard({
  label,
  value,
  sub,
}: {
  label: string;
  value: number;
  sub: string;
}) {
  return (
    <Card>
      <CardContent className="p-4">
        <div className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider">
          {label}
        </div>
        <div className="text-2xl font-bold mt-1 tracking-tight">{value}</div>
        <div className="text-[11px] text-muted-foreground">{sub}</div>
      </CardContent>
    </Card>
  );
}

function EmptyState({ icon, msg }: { icon: React.ReactNode; msg: string }) {
  return (
    <div className={cn("text-center py-12 text-muted-foreground")}>
      <div className="size-12 rounded-full bg-muted grid place-items-center mx-auto mb-3 [&_svg]:size-5">
        {icon}
      </div>
      <div className="text-[13px]">{msg}</div>
    </div>
  );
}

function TabLoading() {
  return (
    <div className="flex items-center justify-center py-12 text-muted-foreground gap-2">
      <Loader2 className="size-4 animate-spin" />
      <span className="text-[13px]">Cargando…</span>
    </div>
  );
}

function TabError({ msg }: { msg: string }) {
  return (
    <div className="text-center py-8 text-[13px] text-destructive">{msg}</div>
  );
}

// ---------------------------------------------------------------------------
// Tab: Licencias
// ---------------------------------------------------------------------------

function LicenciasTab({ licencias }: { licencias: LicenciaRead[] }) {
  if (licencias.length === 0) {
    return <EmptyState icon={<FileText />} msg="Sin licencias registradas" />;
  }
  return (
    <div className="space-y-2">
      {licencias.map((l) => (
        <Card key={l.id}>
          <CardContent className="p-4 flex items-center gap-4">
            <div className="size-10 rounded-md bg-[oklch(0.96_0.08_85)] text-[oklch(0.52_0.16_75)] grid place-items-center shrink-0">
              <FileText className="size-5" />
            </div>
            <div className="flex-1 min-w-0">
              <div className="font-semibold text-[13px]">
                {l.folio_lm ? `Folio ${l.folio_lm}` : "Sin folio"} · Tipo {l.tipo_lm}
              </div>
              <div className="text-[11px] text-muted-foreground">
                {formatDate(l.fecha_inicio)} → {formatDate(l.fecha_termino)} · {l.cantidad_dias} días
                {l.diagnostico ? ` · ${l.diagnostico}` : ""}
              </div>
            </div>
            <Badge variant={l.anulada ? "destructive" : "success"}>
              {l.anulada ? "Anulada" : "Vigente"}
            </Badge>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Tab: Fármacos (recetas)
// ---------------------------------------------------------------------------

function FarmacosTab({ recetas }: { recetas: RecetaRead[] }) {
  if (recetas.length === 0) {
    return <EmptyState icon={<Pill />} msg="Sin recetas registradas" />;
  }
  return (
    <div className="space-y-2">
      {recetas.map((r) => (
        <Card key={r.id}>
          <CardContent className="p-4 flex items-center gap-4">
            <div className="size-10 rounded-md bg-[oklch(0.95_0.05_290)] text-[oklch(0.42_0.16_290)] grid place-items-center shrink-0">
              <Pill className="size-5" />
            </div>
            <div className="flex-1 min-w-0">
              <div className="font-semibold text-[13px]">{r.marca_medicamento}</div>
              <div className="text-[11px] text-muted-foreground">
                Emisión: {formatDate(r.fecha_emision)} · Revisión: {formatDate(r.fecha_revision)}
                {r.fecha_envio ? ` · Envío: ${formatDate(r.fecha_envio)}` : ""}
              </div>
            </div>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Tab: Controles médicos
// ---------------------------------------------------------------------------

function ControlesTab({ controles }: { controles: ControlMedicoRead[] }) {
  if (controles.length === 0) {
    return <EmptyState icon={<Stethoscope />} msg="Sin controles registrados" />;
  }
  return (
    <div className="space-y-2">
      {controles.map((c) => (
        <ControlCard key={c.id} control={c} />
      ))}
    </div>
  );
}

/**
 * Un control de la pestaña. Las observaciones se ven cortadas en la tarjeta (con el texto
 * completo en el title) y el botón «Ver detalle» despliega las observaciones completas y las
 * notas de SALUTEM, con el addendum aparte (QA-008).
 */
function ControlCard({ control: c }: { control: ControlMedicoRead }) {
  const [abierto, setAbierto] = useState(false);
  const tieneDetalle = Boolean(c.observaciones) || (c.notas_salutem?.length ?? 0) > 0;
  return (
    <Card>
      <CardContent className="p-4">
        <div className="flex items-center gap-4">
          <div className="size-10 rounded-md bg-[oklch(0.94_0.05_155)] text-[oklch(0.40_0.12_155)] grid place-items-center shrink-0">
            <Stethoscope className="size-5" />
          </div>
          <div className="flex-1 min-w-0">
            <div className="font-semibold text-[13px] flex flex-wrap items-center gap-1.5">
              Semana {c.semana_control} · {c.medico_tratante}
              {c.origen === "SALUTEM" && (
                <Badge variant="info" title="Creado automáticamente desde una atención de SALUTEM">
                  SALUTEM
                </Badge>
              )}
              <BadgeAddendum control={c} />
            </div>
            <div className="text-[11px] text-muted-foreground">
              {formatDate(c.fecha_control)} · {c.region_derivacion}
              {c.proximo_control ? ` · Próximo: ${formatDate(c.proximo_control)}` : ""}
            </div>
          </div>
          {c.observaciones && !abierto && (
            <span
              className="text-[11px] text-muted-foreground truncate max-w-[120px]"
              title={c.observaciones}
            >
              {c.observaciones}
            </span>
          )}
          {tieneDetalle && (
            <Button
              size="sm"
              variant="ghost"
              className="h-7 px-2 text-[11.5px] shrink-0"
              aria-expanded={abierto}
              data-testid={`btn-detalle-control-${c.id}`}
              onClick={() => setAbierto((v) => !v)}
            >
              <ChevronDown className={cn("size-3.5 transition-transform", abierto && "rotate-180")} />
              {abierto ? "Ocultar" : "Ver detalle"}
            </Button>
          )}
        </div>
        {abierto && (
          <div className="mt-3 space-y-3 border-t pt-3" data-testid={`detalle-control-${c.id}`}>
            {c.observaciones && (
              <section>
                <h4 className="text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
                  Observaciones
                </h4>
                <p className="mt-0.5 text-[13px] whitespace-pre-line">{c.observaciones}</p>
              </section>
            )}
            <NotasSalutemControl control={c} />
          </div>
        )}
      </CardContent>
    </Card>
  );
}

// ---------------------------------------------------------------------------
// Tab: SALUTEM de un paciente sin ingreso (borrador)
// ---------------------------------------------------------------------------

/**
 * Sin ingreso, el sync no tiene dónde importar las citas: la ficha las lista tal como
 * vienen de SALUTEM. Al completar el registro pasan a colgar del ingreso.
 */
function CitasSalutemTab({ citas }: { citas: CitaSalutemResumen[] }) {
  if (citas.length === 0) {
    return <EmptyState icon={<CalendarClock />} msg="Sin citas en SALUTEM" />;
  }
  return (
    <div className="space-y-2">
      <p className="text-[12px] text-muted-foreground">
        Citas en SALUTEM. Se asociarán al ingreso cuando se complete el registro.
      </p>
      {citas.map((c) => (
        <Card key={c.cita_id}>
          <CardContent className="p-4 flex items-center gap-4">
            <div className="size-10 rounded-md bg-muted text-muted-foreground grid place-items-center shrink-0">
              <CalendarClock className="size-5" />
            </div>
            <div className="flex-1 min-w-0">
              <div className="font-semibold text-[13px] truncate">
                {[c.especialidad, c.profesional].filter(Boolean).join(" · ") || "Cita SALUTEM"}
              </div>
              <div className="text-[11px] text-muted-foreground">
                {formatDate(c.fecha)}
                {c.hora ? ` · ${c.hora}` : ""}
              </div>
            </div>
            {c.estado && <Badge variant="neutral">{c.estado}</Badge>}
          </CardContent>
        </Card>
      ))}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Tab: ODA
// ---------------------------------------------------------------------------

/** Días entre hoy y la fecha ISO (YYYY-MM-DD), en calendario local. */
function diasHasta(iso: string): number {
  const [y, m, d] = iso.split("-").map(Number);
  const hoy = new Date();
  const objetivo = new Date(y, m - 1, d);
  const base = new Date(hoy.getFullYear(), hoy.getMonth(), hoy.getDate());
  return Math.round((objetivo.getTime() - base.getTime()) / 86_400_000);
}

function estadoOda(o: OdaRead): { label: string; variant: "neutral" | "destructive" | "warning" | "success" } {
  if (!o.vigente) return { label: "Reemplazada", variant: "neutral" };
  const dias = diasHasta(o.fecha_vencimiento);
  if (dias < 0) return { label: "Vencida", variant: "destructive" };
  if (dias === 0) return { label: "Vence hoy", variant: "warning" };
  if (dias <= 7) return { label: `Vence en ${dias} día${dias === 1 ? "" : "s"}`, variant: "warning" };
  return { label: "Vigente", variant: "success" };
}

function OdasTab({ odas }: { odas: OdaRead[] }) {
  if (odas.length === 0) {
    return <EmptyState icon={<CalendarClock />} msg="Sin ODA registradas" />;
  }
  return (
    <div className="space-y-2">
      {odas.map((o) => {
        const estado = estadoOda(o);
        return (
          <Card key={o.id} className={cn(!o.vigente && "opacity-70")}>
            <CardContent className="p-4 flex items-center gap-4">
              <div className="size-10 rounded-md bg-[oklch(0.95_0.05_230)] text-[oklch(0.40_0.14_230)] grid place-items-center shrink-0">
                <CalendarClock className="size-5" />
              </div>
              <div className="flex-1 min-w-0">
                <div className="font-semibold text-[13px]">ODA {o.identificador}</div>
                <div className="text-[11px] text-muted-foreground">
                  Vencimiento: {formatDate(o.fecha_vencimiento)}
                </div>
              </div>
              <Badge variant={estado.variant}>{estado.label}</Badge>
            </CardContent>
          </Card>
        );
      })}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Main export
// ---------------------------------------------------------------------------

export interface PatientSheetProps {
  pacienteId: number | null;
  open: boolean;
  onOpenChange: (o: boolean) => void;
  /** Pestaña con la que se abre la ficha (p. ej. "odas" al venir desde una alerta). */
  tabInicial?: string;
}

export function PatientSheet({
  pacienteId,
  open,
  onOpenChange,
  tabInicial = "resumen",
}: PatientSheetProps) {
  const { rol } = useAuth();
  const canWrite = puedeEscribir(rol as Rol);
  const navigate = useNavigate();
  const cambiarEstado = useCambiarEstadoIngreso(pacienteId ?? 0);
  // QA-011: cerrar lo hace quien escribe; reabrir un caso cerrado, solo Coordinación.
  const puedeReabrir = tieneRol(rol as Rol, "Coordinacion");
  const [dialogoCierre, setDialogoCierre] = useState<"cerrar" | "reabrir" | null>(null);

  const {
    data: vista,
    isLoading: vistaLoading,
    isError: vistaError,
  } = useVista360(pacienteId);

  // Ingreso actual = el primero (el backend ordena por fecha_ingreso desc). Q-018: con más de
  // un folio se puede elegir cuál ver; toda la ficha (licencias, controles, recetas, fichas,
  // cierres) muestra los registros de ese folio.
  const ingresoActual = vista?.ingresos?.[0];
  const [ingresoSelId, setIngresoSelId] = useState<number | null>(null);
  const primaryIngreso = vista?.ingresos?.find((i) => i.id === ingresoSelId) ?? ingresoActual;
  const viendoFolioAnterior = !!primaryIngreso && !!ingresoActual && primaryIngreso.id !== ingresoActual.id;
  const [nuevoFolioOpen, setNuevoFolioOpen] = useState(false);
  const primaryIngresoId = primaryIngreso?.id;
  const casoAbierto = primaryIngreso?.estado === "activo" || primaryIngreso?.estado === "encuadre";

  const { data: licencias = [], isLoading: licLoading, isError: licError } =
    useLicenciasPorIngreso(primaryIngresoId);
  const { data: controles = [], isLoading: ctrlLoading, isError: ctrlError } =
    useControlesPorIngreso(primaryIngresoId);
  const { data: recetas = [], isLoading: recLoading, isError: recError } =
    useRecetasPorIngreso(primaryIngresoId);
  const { data: fichas = [], isLoading: fichasLoading, isError: fichasError } =
    useFichasClinicas(primaryIngreso?.folio);
  // La pestaña es de SALUTEM: las fichas enviadas por otros sistemas (push) no van acá.
  const fichasSalutem = fichas.filter((f) => f.origen === "SALUTEM");

  const esBorrador = vista?.paciente.estado_registro === "pendiente_folio";

  const [editarOpen, setEditarOpen] = useState(false);
  const [licenciaOpen, setLicenciaOpen] = useState(false);
  const [controlOpen, setControlOpen] = useState(false);
  const odas = vista?.odas ?? [];
  const citasSalutem = vista?.citas_salutem ?? [];
  // Sin ingreso con folio no hay fichas que consultar: la pestaña muestra las citas de SALUTEM.
  const salutemSinIngreso = !primaryIngreso?.folio;

  // Cada vez que se abre otro paciente (o se pide otra pestaña) se parte en la pestaña pedida.
  const [tab, setTab] = useState(tabInicial);
  const [aperturaPrevia, setAperturaPrevia] = useState({ pacienteId, tabInicial });
  if (aperturaPrevia.pacienteId !== pacienteId || aperturaPrevia.tabInicial !== tabInicial) {
    setAperturaPrevia({ pacienteId, tabInicial });
    setTab(tabInicial);
    setIngresoSelId(null);
  }

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent side="right" className="p-0 flex flex-col">
        {/* ---------------------------------------------------------------- */}
        {/* Header                                                           */}
        {/* ---------------------------------------------------------------- */}
        <div className="px-6 py-5 bg-gradient-to-br from-brand-900 to-primary/90 text-white relative shrink-0">
          <button
            onClick={() => onOpenChange(false)}
            aria-label="Cerrar"
            className="absolute right-4 top-4 size-8 rounded-md hover:bg-white/20 grid place-items-center transition-colors cursor-pointer"
          >
            <X className="size-4" />
          </button>

          <SheetTitle asChild>
            <div>
              {vistaLoading && (
                <div className="flex items-center gap-3 text-white/70">
                  <Loader2 className="size-5 animate-spin" />
                  <span className="text-sm">Cargando ficha…</span>
                </div>
              )}
              {vistaError && (
                <p className="text-sm text-red-200">No se pudo cargar el paciente.</p>
              )}
              {vista && (
                <div className="flex items-start gap-4">
                  <div className="size-14 rounded-full bg-white/15 backdrop-blur grid place-items-center text-lg font-bold border border-white/20 shrink-0">
                    {getInitials(vista.paciente.nombre)}
                  </div>
                  <div className="flex-1 min-w-0">
                    <h2 className="text-xl font-bold leading-tight flex flex-wrap items-center gap-2">
                      {vista.paciente.nombre}
                      {esBorrador && (
                        <Badge variant="warning" className="text-[10.5px]">
                          Falta folio
                        </Badge>
                      )}
                    </h2>
                    <div className="text-sm text-white/80 mt-0.5 font-mono">
                      {vista.paciente.rut ?? "—"}
                      {vista.paciente.region ? ` · ${vista.paciente.region}` : ""}
                    </div>
                    <div className="flex flex-wrap items-center gap-2 mt-3">
                      {primaryIngreso && (
                        <Badge
                          variant="outline"
                          className="bg-white/15 text-white border-white/20"
                          data-testid="estado-ingreso"
                        >
                          {etiquetaEstadoCaso(primaryIngreso.estado, primaryIngreso.motivo_cierre)}
                        </Badge>
                      )}
                      {/* Encuadre (reunión 29-10, D5): lo cambia a mano el CEPA al revisar la alerta. */}
                      {canWrite &&
                        primaryIngreso &&
                        (primaryIngreso.estado === "activo" || primaryIngreso.estado === "encuadre") && (
                          <Button
                            size="sm"
                            variant="outline"
                            className="h-6 px-2 text-[11px] bg-white/10 text-white border-white/30 hover:bg-white/20"
                            disabled={cambiarEstado.isPending}
                            data-testid="btn-encuadre"
                            onClick={() =>
                              cambiarEstado.mutate(
                                {
                                  ingresoId: primaryIngreso.id,
                                  estado: primaryIngreso.estado === "activo" ? "encuadre" : "activo",
                                },
                                {
                                  onSuccess: (i) =>
                                    toast.success(
                                      i.estado === "encuadre" ? "Paciente en encuadre" : "Paciente activo de nuevo",
                                    ),
                                  onError: (e) => toast.error(e.message),
                                },
                              )
                            }
                          >
                            {primaryIngreso.estado === "activo" ? "Pasar a encuadre" : "Volver a activo"}
                          </Button>
                        )}
                      {primaryIngreso && (
                        <Badge
                          variant="outline"
                          className="bg-white/15 text-white border-white/20"
                        >
                          {primaryIngreso.tipo_derivacion}
                        </Badge>
                      )}
                      <Badge
                        variant="outline"
                        className="bg-white/15 text-white border-white/20"
                      >
                        {vista.paciente.edad != null ? `${vista.paciente.edad} años` : "—"} ·{" "}
                        {vista.paciente.sexo ?? "—"}
                      </Badge>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </SheetTitle>

          {/* Borrador de SALUTEM: aviso para todos; completar el registro, solo escritores */}
          {vista && esBorrador && (
            <div className="mt-4 rounded-md border border-white/25 bg-white/10 px-3 py-2.5 text-[12.5px] flex flex-wrap items-center justify-between gap-2">
              <span>
                Este paciente viene de SALUTEM y le falta el folio para completar su registro
              </span>
              {canWrite && (
                <Button
                  size="sm"
                  className="bg-white text-primary hover:bg-white/90"
                  onClick={() => navigate(`/ingresos/nuevo?paciente=${vista.paciente.id}`)}
                >
                  Completar registro
                </Button>
              )}
            </div>
          )}

          {/* Acciones de la ficha. QA 23-11: «Cerrar caso» va aquí, junto a las demás acciones,
              para que se encuentre (antes era un botón chico entre las etiquetas de estado). */}
          {vista && primaryIngreso && (canWrite || puedeReabrir) && (
            <div className="flex flex-wrap items-center gap-2 mt-5">
              {canWrite && (
                <>
                  <Button
                    variant="secondary"
                    size="sm"
                    className="bg-white text-primary hover:bg-white/90"
                    onClick={() => setEditarOpen(true)}
                  >
                    <Edit3 className="size-3.5" /> Editar ficha
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    className="bg-transparent border-white/30 text-white hover:bg-white/10"
                    onClick={() => setLicenciaOpen(true)}
                  >
                    <FileText className="size-3.5" /> Nueva licencia
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    className="bg-transparent border-white/30 text-white hover:bg-white/10"
                    onClick={() => setControlOpen(true)}
                  >
                    <Stethoscope className="size-3.5" /> Agendar control
                  </Button>
                </>
              )}
              {canWrite && casoAbierto && (
                <Button
                  variant="outline"
                  size="sm"
                  className="bg-transparent border-white/30 text-white hover:bg-white/10"
                  data-testid="btn-cerrar-caso"
                  onClick={() => setDialogoCierre("cerrar")}
                >
                  <Lock className="size-3.5" /> Cerrar caso
                </Button>
              )}
              {puedeReabrir && primaryIngreso.estado === "cerrado" && (
                <Button
                  variant="outline"
                  size="sm"
                  className="bg-transparent border-white/30 text-white hover:bg-white/10"
                  data-testid="btn-reabrir-caso"
                  onClick={() => setDialogoCierre("reabrir")}
                >
                  <LockOpen className="size-3.5" /> Reabrir caso
                </Button>
              )}
            </div>
          )}
          {vista && primaryIngreso && dialogoCierre && (
            <CierreCasoDialog
              key={dialogoCierre}
              modo={dialogoCierre}
              open
              onOpenChange={(o) => !o && setDialogoCierre(null)}
              pacienteId={vista.paciente.id}
              ingresoId={primaryIngreso.id}
              motivoActual={primaryIngreso.motivo_cierre}
            />
          )}
          {canWrite && vista && primaryIngreso && (
            <>
              <EditarFichaDialog
                paciente={vista.paciente}
                ingreso={primaryIngreso}
                open={editarOpen}
                onOpenChange={setEditarOpen}
              />
              <AltaLicenciaDialog
                folio={primaryIngreso.folio}
                ingresoId={primaryIngreso.id}
                open={licenciaOpen}
                onOpenChange={setLicenciaOpen}
              />
              <NuevoControlDialog
                ingresoId={primaryIngreso.id}
                open={controlOpen}
                onOpenChange={setControlOpen}
              />
            </>
          )}
        </div>

        {/* ---------------------------------------------------------------- */}
        {/* Body                                                             */}
        {/* ---------------------------------------------------------------- */}
        <div className="flex-1 overflow-y-auto">
          {vista && (
            <Tabs value={tab} onValueChange={setTab}>
              <div className="border-b sticky top-0 bg-card z-10 px-6">
                <TabsList className="bg-transparent p-0 h-auto rounded-none gap-1">
                  {[
                    { v: "resumen", l: "Resumen" },
                    { v: "licencias", l: `Licencias (${licencias.length})` },
                    { v: "farmacos", l: `Fármacos (${recetas.length})` },
                    { v: "controles", l: `Controles (${controles.length})` },
                    { v: "odas", l: `ODA (${odas.length})` },
                    {
                      v: "salutem",
                      l: `SALUTEM (${salutemSinIngreso ? citasSalutem.length : fichasSalutem.length})`,
                    },
                    { v: "biblioteca", l: "Biblioteca clínica" },
                  ].map((t) => (
                    <TabsTrigger
                      key={t.v}
                      value={t.v}
                      className="text-[13px] rounded-none border-b-2 border-transparent data-[state=active]:border-primary data-[state=active]:shadow-none data-[state=active]:bg-transparent px-3 py-3 data-[state=active]:text-primary"
                    >
                      {t.l}
                    </TabsTrigger>
                  ))}
                </TabsList>
              </div>

              <div className="p-6">
                {/* -------- ODA -------- */}
                <TabsContent value="odas" className="mt-0">
                  <OdasTab odas={odas} />
                </TabsContent>

                {/* -------- Resumen -------- */}
                <TabsContent value="resumen" className="mt-0 space-y-4">
                  <div className="grid grid-cols-2 gap-3">
                    <InfoCard
                      icon={<Phone className="size-4" />}
                      label="Teléfono"
                      value={vista.paciente.telefono}
                    />
                    <InfoCard
                      icon={<Mail className="size-4" />}
                      label="Correo"
                      value={vista.paciente.correo}
                    />
                    <InfoCard
                      icon={<MapPin className="size-4" />}
                      label="Región"
                      value={vista.paciente.region}
                    />
                    <InfoCard
                      icon={<MapPin className="size-4" />}
                      label="Comuna"
                      value={vista.paciente.comuna}
                    />
                  </div>

                  {viendoFolioAnterior && primaryIngreso && (
                    <div
                      className="rounded-md border border-amber-300 bg-amber-50 px-3 py-2 text-[12.5px] flex items-center justify-between gap-2"
                      data-testid="aviso-folio-anterior"
                    >
                      <span>
                        Estás viendo el folio anterior <b className="font-mono">{primaryIngreso.folio}</b>: los
                        registros de la ficha son de ese folio.
                      </span>
                      <Button size="sm" variant="outline" className="h-7" onClick={() => setIngresoSelId(null)}>
                        Ver folio actual
                      </Button>
                    </div>
                  )}

                  {primaryIngreso?.folio && (
                    <FolioCard
                      pacienteId={vista.paciente.id}
                      ingresoId={primaryIngreso.id}
                      folio={primaryIngreso.folio}
                      editable={tieneRol(rol as Rol, "Administrativo")}
                    />
                  )}

                  {canWrite && primaryIngreso?.folio && !viendoFolioAnterior && (
                    <div className="flex justify-end -mt-2">
                      <Button
                        size="sm"
                        variant="outline"
                        className="h-7 text-[11.5px]"
                        onClick={() => setNuevoFolioOpen(true)}
                        data-testid="btn-nuevo-folio"
                      >
                        Nuevo folio (nueva DIEP)
                      </Button>
                      <NuevoFolioDialog
                        pacienteId={vista.paciente.id}
                        ingresoId={primaryIngreso.id}
                        folioActual={primaryIngreso.folio}
                        open={nuevoFolioOpen}
                        onOpenChange={setNuevoFolioOpen}
                        onCreado={() => setIngresoSelId(null)}
                      />
                    </div>
                  )}

                  {primaryIngreso && (
                    <Card>
                      <CardContent className="p-4">
                        <div className="text-[11px] font-bold uppercase tracking-wider text-muted-foreground mb-2">
                          Diagnóstico principal
                        </div>
                        <div className="text-[14px] font-semibold">
                          {primaryIngreso.diagnostico ?? "Sin registrar"}
                        </div>
                        <div className="text-[12px] text-muted-foreground mt-1">
                          {etiquetaEstadoCaso(primaryIngreso.estado, primaryIngreso.motivo_cierre)} · Ingreso {formatDate(primaryIngreso.fecha_ingreso)}
                          {primaryIngreso.folio ? ` · Folio ${primaryIngreso.folio}` : ""}
                        </div>
                        <div className="text-[12px] text-muted-foreground mt-1">
                          Programa: <span className="font-semibold text-foreground">{primaryIngreso.programa ?? "—"}</span>
                        </div>
                      </CardContent>
                    </Card>
                  )}

                  {primaryIngreso && <HistorialCierresCard ingresoId={primaryIngreso.id} />}

                  {vista.ingresos.length > 1 && (
                    <Card>
                      <CardContent className="p-4">
                        <div className="text-[11px] font-bold uppercase tracking-wider text-muted-foreground mb-2">
                          Ingresos ({vista.ingresos.length})
                        </div>
                        <p className="text-[11.5px] text-muted-foreground mb-2">
                          Elige un folio para ver sus registros (licencias, controles, recetas, fichas).
                        </p>
                        <ul className="space-y-1" data-testid="lista-folios">
                          {vista.ingresos.map((ing, i) => (
                            <li key={ing.id}>
                              <button
                                type="button"
                                onClick={() => setIngresoSelId(i === 0 ? null : ing.id)}
                                aria-pressed={primaryIngreso?.id === ing.id}
                                className={`w-full text-[12px] flex justify-between rounded px-2 py-1 cursor-pointer ${
                                  primaryIngreso?.id === ing.id ? "bg-primary/10 font-semibold" : "hover:bg-muted"
                                }`}
                              >
                                <span>
                                  Folio {ing.folio}
                                  {i === 0 ? " (actual)" : ""}
                                </span>
                                <span className="text-muted-foreground">
                                  {etiquetaEstadoCaso(ing.estado, ing.motivo_cierre)} · {formatDate(ing.fecha_ingreso)}
                                </span>
                              </button>
                            </li>
                          ))}
                        </ul>
                      </CardContent>
                    </Card>
                  )}

                  <div className="grid grid-cols-3 gap-3">
                    <StatCard
                      label="Licencias"
                      value={licencias.length}
                      sub={`${licencias.filter((l) => !l.anulada).length} vigentes`}
                    />
                    <StatCard
                      label="Recetas"
                      value={recetas.length}
                      sub="totales"
                    />
                    <StatCard
                      label="Controles"
                      value={controles.length}
                      sub="registrados"
                    />
                  </div>
                </TabsContent>

                {/* -------- Licencias -------- */}
                <TabsContent value="licencias" className="mt-0">
                  {licLoading ? (
                    <TabLoading />
                  ) : licError ? (
                    <TabError msg="No se pudieron cargar las licencias." />
                  ) : (
                    <LicenciasTab licencias={licencias} />
                  )}
                </TabsContent>

                {/* -------- Fármacos -------- */}
                <TabsContent value="farmacos" className="mt-0">
                  {recLoading ? (
                    <TabLoading />
                  ) : recError ? (
                    <TabError msg="No se pudieron cargar las recetas." />
                  ) : (
                    <FarmacosTab recetas={recetas} />
                  )}
                </TabsContent>

                {/* -------- Controles -------- */}
                <TabsContent value="controles" className="mt-0">
                  {ctrlLoading ? (
                    <TabLoading />
                  ) : ctrlError ? (
                    <TabError msg="No se pudieron cargar los controles." />
                  ) : (
                    <ControlesTab controles={controles} />
                  )}
                </TabsContent>

                {/* -------- Biblioteca clínica (WA-01) -------- */}
                <TabsContent value="biblioteca" className="mt-0">
                  {tab === "biblioteca" && <BibliotecaClinicaTab pacienteId={vista.paciente.id} />}
                </TabsContent>

                {/* -------- SALUTEM -------- */}
                <TabsContent value="salutem" className="mt-0">
                  {primaryIngreso?.folio ? (
                    <SalutemTab
                      folio={primaryIngreso.folio}
                      ingresoId={primaryIngreso.id}
                      fichas={fichasSalutem}
                      cargando={fichasLoading}
                      error={fichasError}
                      canWrite={canWrite}
                    />
                  ) : (
                    <CitasSalutemTab citas={citasSalutem} />
                  )}
                </TabsContent>

              </div>
            </Tabs>
          )}
        </div>
      </SheetContent>
    </Sheet>
  );
}
