/**
 * DashboardPage — dashboard operativo de inicio.
 *
 * Actividad del período desde la copia de SALUTEM (atenciones, inasistencias,
 * anulaciones, agenda próxima) y lo que hay que gestionar hoy en el SIGE
 * (licencias, ODAs, borradores sin folio, EPT, alertas). Solo lectura.
 *
 * Antes leía la tabla local `cita`, que no la llena ningún proceso: las cifras de
 * atenciones salían siempre en 0.
 */
import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  AlertTriangle,
  Ban,
  BriefcaseBusiness,
  CalendarClock,
  CalendarDays,
  CheckCircle2,
  ClipboardCheck,
  FileClock,
  FileText,
  UserPlus,
  UserRoundSearch,
  Users,
  UserX,
  type LucideIcon,
} from "lucide-react";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { AreaTrend } from "@/components/charts/AreaTrend";
import { BarSimple } from "@/components/charts/BarSimple";
import { DonutChart } from "@/components/charts/DonutChart";
import { TIPO_LABELS } from "@/features/config-alertas/api";
import { useDashboardOperativo } from "./hooks";
import type { DashboardOperativo, IndicadorDashboard } from "./api";
import { DetalleIndicadorSheet } from "./DetalleIndicadorSheet";

type Conteo = DashboardOperativo["alertas_por_tipo"][number];

const ETIQUETAS_ALERTA: Record<string, string> = {
  ...TIPO_LABELS,
  paciente_pendiente_folio: "Paciente pendiente de folio",
};

const PRESETS = [
  { dias: 7, label: "7 días" },
  { dias: 30, label: "30 días" },
  { dias: 90, label: "90 días" },
];

function isoLocal(d: Date): string {
  const p = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

function haceDias(dias: number): { fecha_desde: string; fecha_hasta: string } {
  const hasta = new Date();
  const desde = new Date();
  desde.setDate(hasta.getDate() - (dias - 1));
  return { fecha_desde: isoLocal(desde), fecha_hasta: isoLocal(hasta) };
}

const ISO = /^\d{4}-\d{2}-\d{2}$/;

/**
 * Q-016 / Q-017: cada tarjeta abre la lista de sus pacientes sobre el período ya
 * elegido; el pie del panel lleva al módulo de la tarjeta.
 */
const MODULO_DE: Record<IndicadorDashboard, { to: string; label: string }> = {
  atenciones: { to: "/reportes?tab=operativo", label: "Ver en Reportería" },
  inasistencias: { to: "/reportes?tab=operativo", label: "Ver en Reportería" },
  anulaciones: { to: "/reportes?tab=operativo", label: "Ver en Reportería" },
  agendadas: { to: "/reportes?tab=operativo", label: "Ver en Reportería" },
  ingresos: { to: "/reportes/ingresos", label: "Ver reporte de ingresos" },
  controles: { to: "/controles", label: "Ir a Controles médicos" },
  agenda_proxima: { to: "/agenda", label: "Ir a Agendamiento" },
  casos_activos: { to: "/ingresos", label: "Ir a Ingresos y pacientes" },
  licencias_vigentes: { to: "/licencias", label: "Ir a Licencias médicas" },
  licencias_sin_isl: { to: "/licencias", label: "Ir a Licencias médicas" },
  odas_vencidas: { to: "/reportes?tab=odas", label: "Ver ODAS vencidas en Reportería" },
  odas_por_vencer: { to: "/reportes?tab=odas", label: "Ver ODAS en Reportería" },
  sin_folio: { to: "/pendientes-folio", label: "Ir a Pendientes de folio" },
  ept_abiertos: { to: "/ept", label: "Ir a Seguimiento EPT" },
};

function esIndicador(v: string | null): v is IndicadorDashboard {
  return v != null && v in MODULO_DE;
}

/**
 * Período desde la URL (?dias=7 o ?desde=…&hasta=…), para que sobreviva al volver atrás
 * y se pueda compartir. Sin parámetros válidos: últimos 30 días.
 */
function periodoDeUrl(params: URLSearchParams): {
  periodo: { fecha_desde: string; fecha_hasta: string };
  preset: number | null;
} {
  const desde = params.get("desde") ?? "";
  const hasta = params.get("hasta") ?? "";
  if (ISO.test(desde) && ISO.test(hasta) && desde <= hasta) {
    return { periodo: { fecha_desde: desde, fecha_hasta: hasta }, preset: null };
  }
  const dias = Number(params.get("dias"));
  const preset = PRESETS.some((p) => p.dias === dias) ? dias : 30;
  return { periodo: haceDias(preset), preset };
}

/** "2026-10-12" → "12-10-2026" (o "12-10" corto). */
function fechaCl(iso: string, corta = false): string {
  const [a, m, d] = iso.split("-");
  return corta ? `${d}-${m}` : `${d}-${m}-${a}`;
}

function Kpi({
  label,
  value,
  icon: Icon,
  tone,
  detalle,
  to,
  destacar = false,
  alertaDetalle = false,
}: {
  label: string;
  value: number | string;
  icon: LucideIcon;
  tone: string;
  detalle?: string;
  to?: string;
  destacar?: boolean;
  /** Resalta solo el detalle (dato secundario), sin teñir todo el tile. */
  alertaDetalle?: boolean;
}) {
  const contenido = (
    <Card
      className={`p-4 flex items-center gap-3 h-full ${to ? "hover:bg-muted/40 transition-colors" : ""} ${
        destacar ? "border-destructive/40" : ""
      }`}
    >
      <div className={`shrink-0 ${tone}`}>
        <Icon className="size-6" />
      </div>
      <div className="min-w-0">
        <p className="text-[11px] font-medium text-muted-foreground uppercase tracking-wide">
          {label}
        </p>
        <p className="text-[22px] font-semibold leading-tight" data-testid={`kpi-${label}`}>
          {value}
        </p>
        {detalle && (
          <p
            className={`text-[11px] truncate ${alertaDetalle ? "text-destructive font-medium" : "text-muted-foreground"}`}
            title={detalle}
          >
            {detalle}
          </p>
        )}
      </div>
    </Card>
  );
  return to ? (
    <Link to={to} className="block">
      {contenido}
    </Link>
  ) : (
    contenido
  );
}

function Panel({ titulo, sub, children }: { titulo: string; sub?: string; children: React.ReactNode }) {
  return (
    <Card className="p-0 overflow-hidden">
      <div className="px-4 py-3 border-b">
        <h3 className="text-[14px] font-semibold">{titulo}</h3>
        {sub && <p className="text-[12px] text-muted-foreground">{sub}</p>}
      </div>
      <div className="p-4">{children}</div>
    </Card>
  );
}

function Vacio({ children }: { children: React.ReactNode }) {
  return <p className="text-[13px] text-muted-foreground py-6 text-center">{children}</p>;
}

function Ranking({ filas, vacio }: { filas: Conteo[]; vacio: string }) {
  if (filas.length === 0) return <Vacio>{vacio}</Vacio>;
  return (
    <BarSimple
      data={filas.map((f) => ({ etiqueta: f.etiqueta, total: f.total }))}
      categoryKey="etiqueta"
      valueKey="total"
      layout="vertical"
      showLabels
      categoryWidth={150}
      height={Math.max(120, filas.length * 34)}
    />
  );
}

export function DashboardPage() {
  const [params, setParams] = useSearchParams();
  const { periodo, preset } = periodoDeUrl(params);
  const [desde, setDesde] = useState(periodo.fecha_desde);
  const [hasta, setHasta] = useState(periodo.fecha_hasta);

  // Si la URL cambia (atrás/adelante, preset), los campos siguen al período vigente.
  // Ajuste durante el render (no en un efecto): https://react.dev/learn/you-might-not-need-an-effect
  const claveUrl = `${periodo.fecha_desde}..${periodo.fecha_hasta}`;
  const [claveVista, setClaveVista] = useState(claveUrl);
  if (claveVista !== claveUrl) {
    setClaveVista(claveUrl);
    setDesde(periodo.fecha_desde);
    setHasta(periodo.fecha_hasta);
  }

  const rangoInvalido = Boolean(desde && hasta && desde > hasta);

  const { data, isLoading, isError, error } = useDashboardOperativo(periodo);

  function elegirPreset(dias: number) {
    setParams({ dias: String(dias) });
  }

  function aplicar() {
    if (!desde || !hasta || rangoInvalido) return;
    setParams({ desde, hasta });
  }

  const detalleUrl = params.get("detalle");
  const detalle = esIndicador(detalleUrl) ? detalleUrl : null;

  /** Enlace que abre el panel de detalle conservando el período de la URL. */
  function verDetalle(indicador: IndicadorDashboard): string {
    const p = new URLSearchParams(params);
    p.set("detalle", indicador);
    return `?${p.toString()}`;
  }

  function cerrarDetalle() {
    const p = new URLSearchParams(params);
    p.delete("detalle");
    setParams(p);
  }

  const d = data;
  // Sin datos (cargando o error) se muestra "—": un 0 se leería como dato real.
  const n = (v: number | undefined) => (v == null ? "—" : v.toLocaleString("es-CL"));
  const tendencia = (d?.tendencia_semanal ?? []).map((p) => ({
    semana: fechaCl(p.semana, true),
    atendidas: p.atendidas,
    inasistencias: p.inasistencias,
  }));
  const hayTendencia = tendencia.some((p) => p.atendidas + p.inasistencias > 0);

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-[22px] font-semibold tracking-tight">Dashboard operativo</h1>
          <p className="text-[13px] text-muted-foreground mt-1">
            Atenciones registradas en SALUTEM y pendientes de gestión del SIGE
            {d && (
              <>
                {" · "}período {fechaCl(d.periodo_desde)} al {fechaCl(d.periodo_hasta)}
              </>
            )}
          </p>
        </div>

        <div className="flex flex-wrap items-end gap-2">
          <div className="flex gap-1" role="group" aria-label="Período rápido">
            {PRESETS.map((p) => (
              <Button
                key={p.dias}
                size="sm"
                variant={preset === p.dias ? "default" : "outline"}
                onClick={() => elegirPreset(p.dias)}
              >
                {p.label}
              </Button>
            ))}
          </div>
          <div>
            <Label htmlFor="desde" className="text-[11px]">Desde</Label>
            <Input id="desde" type="date" value={desde} onChange={(e) => setDesde(e.target.value)} className="h-8" />
          </div>
          <div>
            <Label htmlFor="hasta" className="text-[11px]">Hasta</Label>
            <Input id="hasta" type="date" value={hasta} onChange={(e) => setHasta(e.target.value)} className="h-8" />
          </div>
          <Button size="sm" variant="outline" onClick={aplicar} disabled={!desde || !hasta || rangoInvalido} data-testid="btn-aplicar">
            Aplicar
          </Button>
          {rangoInvalido && (
            <p role="alert" className="basis-full text-right text-[12px] text-destructive">
              «Desde» debe ser anterior o igual a «Hasta».
            </p>
          )}
        </div>
      </div>

      {isError && (
        <p className="text-[13px] text-destructive px-1">
          {error instanceof Error ? error.message : "Error al cargar"}
        </p>
      )}
      {isLoading && <p className="text-[13px] text-muted-foreground px-1">Cargando…</p>}

      {/* Actividad del período */}
      <section className="space-y-2">
        <h2 className="text-[12px] font-semibold uppercase tracking-wider text-muted-foreground">
          Actividad del período
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 xl:grid-cols-4 gap-3">
          <Kpi label="Atenciones" value={n(d?.atenciones)} icon={CheckCircle2} tone="text-[oklch(0.5_0.13_150)]" detalle="Citas atendidas en SALUTEM" to={verDetalle("atenciones")} />
          <Kpi
            label="Inasistencias"
            value={n(d?.inasistencias)}
            icon={UserX}
            tone="text-[oklch(0.55_0.15_60)]"
            detalle={d?.tasa_inasistencia != null ? `${d.tasa_inasistencia.toLocaleString("es-CL")}% de las citas` : "Sin citas con resultado"}
            to={verDetalle("inasistencias")}
          />
          <Kpi label="Anulaciones" value={n(d?.anulaciones)} icon={Ban} tone="text-destructive" to={verDetalle("anulaciones")} />
          <Kpi label="Agendadas" value={n(d?.agendadas_periodo)} icon={CalendarDays} tone="text-[oklch(0.45_0.13_250)]" detalle="Citas vigentes del período" to={verDetalle("agendadas")} />
          <Kpi
            label="Ingresos del período"
            value={n(d?.ingresos_periodo)}
            icon={UserPlus}
            tone="text-[oklch(0.45_0.13_250)]"
            detalle={d ? `${fechaCl(d.periodo_desde, true)} al ${fechaCl(d.periodo_hasta, true)} · ${n(d.altas_periodo)} altas` : undefined}
            to={verDetalle("ingresos")}
          />
          <Kpi label="Controles médicos" value={n(d?.controles_periodo)} icon={ClipboardCheck} tone="text-[oklch(0.5_0.12_220)]" to={verDetalle("controles")} />
          <Kpi label="Agenda 7 días" value={n(d?.agendadas_proximas)} icon={CalendarClock} tone="text-[oklch(0.45_0.13_250)]" detalle="Citas vigentes desde hoy" to={verDetalle("agenda_proxima")} />
        </div>
      </section>

      {/* Por gestionar hoy */}
      <section className="space-y-2">
        <h2 className="text-[12px] font-semibold uppercase tracking-wider text-muted-foreground">
          Por gestionar hoy
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 2xl:grid-cols-6 gap-3">
          <Kpi label="Casos activos" value={n(d?.pacientes_activos)} icon={Users} tone="text-[oklch(0.45_0.13_250)]" to={verDetalle("casos_activos")} />
          <Kpi label="Licencias vigentes" value={n(d?.licencias_activas)} icon={FileText} tone="text-[oklch(0.55_0.15_60)]" detalle={`${n(d?.licencias_pendientes_isl)} sin enviar al ISL`} to={verDetalle("licencias_vigentes")} alertaDetalle={(d?.licencias_pendientes_isl ?? 0) > 0} />
          <Kpi label="ODA vencidas" value={n(d?.odas_vencidas)} icon={FileClock} tone="text-destructive" detalle={`${n(d?.odas_por_vencer)} vencen en 15 días`} to={verDetalle("odas_vencidas")} destacar={(d?.odas_vencidas ?? 0) > 0} />
          <Kpi label="Sin folio" value={n(d?.pacientes_pendientes_folio)} icon={UserRoundSearch} tone="text-[oklch(0.5_0.12_220)]" detalle="Atendidos en SALUTEM" to={verDetalle("sin_folio")} destacar={(d?.pacientes_pendientes_folio ?? 0) > 0} />
          <Kpi label="EPT abiertos" value={n(d?.ept_abiertos)} icon={BriefcaseBusiness} tone="text-[oklch(0.56_0.10_185)]" to={verDetalle("ept_abiertos")} />
          <Kpi label="Alertas abiertas" value={n(d?.alertas_abiertas)} icon={AlertTriangle} tone="text-destructive" detalle="Pendientes o leídas" destacar={(d?.alertas_abiertas ?? 0) > 0} to="?alertas=1" />
        </div>
      </section>

      <div className="grid lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2">
          <Panel titulo="Atenciones vs. inasistencias" sub="Por semana (lunes a domingo) del período; mínimo 8 semanas, máximo 26">
            {hayTendencia ? (
              <AreaTrend
                data={tendencia}
                xKey="semana"
                series={[
                  { key: "atendidas", label: "Atendidas", color: "var(--chart-1)" },
                  { key: "inasistencias", label: "Inasistencias", color: "var(--chart-4)" },
                ]}
              />
            ) : (
              <Vacio>Sin atenciones registradas en SALUTEM para estas semanas.</Vacio>
            )}
          </Panel>
        </div>

        <Panel titulo="Alertas abiertas por tipo">
          {d && d.alertas_por_tipo.length > 0 ? (
            <ul className="divide-y">
              {d.alertas_por_tipo.map((a) => (
                <li key={a.etiqueta} className="flex items-center justify-between py-2 text-[13px]">
                  <span>{ETIQUETAS_ALERTA[a.etiqueta] ?? a.etiqueta}</span>
                  <span className="font-semibold tabular-nums">{a.total}</span>
                </li>
              ))}
            </ul>
          ) : (
            <Vacio>No hay alertas abiertas.</Vacio>
          )}
        </Panel>
      </div>

      <div className="grid lg:grid-cols-3 gap-4">
        <Panel titulo="Atenciones por especialidad" sub="Top 8 del período">
          <Ranking filas={d?.atenciones_por_especialidad ?? []} vacio="Sin atenciones en el período." />
        </Panel>
        <Panel titulo="Atenciones por profesional" sub="Top 8 del período">
          <Ranking filas={d?.atenciones_por_profesional ?? []} vacio="Sin atenciones en el período." />
        </Panel>
        <Panel titulo="Casos activos por programa">
          {d && d.activos_por_programa.length > 0 ? (
            <DonutChart
              data={d.activos_por_programa.map((p) => ({ label: p.etiqueta, value: p.total }))}
              centerLabel={n(d.pacientes_activos)}
              centerSub="activos"
              showLegend
            />
          ) : (
            <Vacio>No hay casos activos.</Vacio>
          )}
        </Panel>
      </div>
      <DetalleIndicadorSheet
        indicador={detalle}
        periodo={periodo}
        modulo={
          detalle === "ingresos"
            ? { to: `/reportes/ingresos?desde=${periodo.fecha_desde}&hasta=${periodo.fecha_hasta}`, label: MODULO_DE.ingresos.label }
            : detalle
              ? MODULO_DE[detalle]
              : undefined
        }
        onCerrar={cerrarDetalle}
      />
    </div>
  );
}
