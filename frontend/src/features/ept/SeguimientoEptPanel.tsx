/**
 * SeguimientoEptPanel — datos del caso que van al reporte Ambulatorio (QA 25-11).
 *
 *  - Fechas de entrevista (Q-023e): una o más; el N° de entrevistas es su cantidad.
 *  - Informe EPT Sí/No (QA-014).
 *  - Aplica portal Sí/No (Q-023g): con «No» no hay plazo ni alerta del portal ISL.
 *  - Portal peritaje Sí/No (QA-014): solo en Biobío y La Araucanía; en otras, «No aplica».
 *  - Obstaculizaciones (QA-014).
 *
 * Se guarda con PATCH del caso. Solo Administrativo edita (RBAC de EPT).
 */
import { useState } from "react";
import { AlertTriangle, CalendarPlus, ClipboardList, X } from "lucide-react";
import { toast } from "sonner";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { fmtDate } from "@/lib/utils";
import { useActualizarCaso, usePlazos } from "./hooks";
import type { CasoEptRead } from "./api";

type SiNo = "" | "si" | "no";

const aSiNo = (v: boolean | null | undefined): SiNo => (v == null ? "" : v ? "si" : "no");
const deSiNo = (v: SiNo): boolean | null => (v === "" ? null : v === "si");
const textoSiNo = (v: boolean | null | undefined) => (v == null ? "Sin registrar" : v ? "Sí" : "No");

const SELECT = "h-9 w-full rounded-md border bg-card px-2 text-[13px] focus:outline-none focus:ring-2 focus:ring-ring";

function Dato({ label, children, testId }: { label: string; children: React.ReactNode; testId?: string }) {
  return (
    <div data-testid={testId}>
      <p className="text-[11px] font-medium text-muted-foreground uppercase tracking-wide">{label}</p>
      <div className="text-[13px]">{children}</div>
    </div>
  );
}

function Formulario({ caso, onListo }: { caso: CasoEptRead; onListo: () => void }) {
  const actualizar = useActualizarCaso();
  const [fechas, setFechas] = useState<string[]>(caso.fechas_entrevista ?? []);
  const [nueva, setNueva] = useState("");
  const [informe, setInforme] = useState<SiNo>(aSiNo(caso.informe_realizado));
  const [aplicaPortal, setAplicaPortal] = useState<SiNo>(caso.aplica_portal_efectivo ? "si" : "no");
  const [portal, setPortal] = useState<SiNo>(aSiNo(caso.portal_peritaje));
  const [obstaculizaciones, setObstaculizaciones] = useState(caso.obstaculizaciones ?? "");

  function agregarFecha() {
    if (!nueva) return;
    setFechas((f) => Array.from(new Set([...f, nueva])).sort());
    setNueva("");
  }

  const originales = [...(caso.fechas_entrevista ?? [])].sort().join(",");
  const cambiaronFechas = [...fechas].sort().join(",") !== originales;

  async function guardar() {
    try {
      await actualizar.mutateAsync({
        casoId: caso.id,
        body: {
          // Solo si cambiaron: un caso antiguo sin fechas conserva su N° de entrevistas.
          ...(cambiaronFechas ? { fechas_entrevista: fechas } : {}),
          informe_realizado: deSiNo(informe),
          aplica_portal: aplicaPortal === "si",
          portal_peritaje: caso.portal_peritaje_habilitado ? deSiNo(portal) : null,
          obstaculizaciones,
        },
      });
      toast.success("Seguimiento EPT guardado");
      onListo();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "No se pudo guardar el seguimiento");
    }
  }

  return (
    <div className="space-y-4">
      <div className="space-y-2">
        <Label htmlFor="nueva-entrevista">Fechas de entrevista</Label>
        <div className="flex gap-2 items-center">
          <Input
            id="nueva-entrevista"
            type="date"
            value={nueva}
            onChange={(e) => setNueva(e.target.value)}
            className="h-9 w-[180px]"
          />
          <Button size="sm" variant="outline" onClick={agregarFecha} disabled={!nueva} data-testid="btn-agregar-entrevista">
            <CalendarPlus className="size-3.5" /> Agregar
          </Button>
        </div>
        {fechas.length > 0 ? (
          <ul className="flex flex-wrap gap-2" data-testid="fechas-entrevista-form">
            {fechas.map((f) => (
              <li key={f} className="flex items-center gap-1 rounded-md bg-muted/40 px-2 py-1 text-[12.5px]">
                {fmtDate(f)}
                <button
                  type="button"
                  className="cursor-pointer text-muted-foreground hover:text-foreground"
                  onClick={() => setFechas((xs) => xs.filter((x) => x !== f))}
                  aria-label={`Quitar entrevista del ${fmtDate(f)}`}
                >
                  <X className="size-3" />
                </button>
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-[12px] text-muted-foreground">Sin entrevistas registradas.</p>
        )}
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div>
          <Label htmlFor="informe-realizado">Informe EPT</Label>
          <select id="informe-realizado" className={SELECT} value={informe} onChange={(e) => setInforme(e.target.value as SiNo)}>
            <option value="">Sin registrar</option>
            <option value="si">Sí</option>
            <option value="no">No</option>
          </select>
        </div>
        <div>
          <Label htmlFor="aplica-portal">Aplica portal</Label>
          <select id="aplica-portal" className={SELECT} value={aplicaPortal} onChange={(e) => setAplicaPortal(e.target.value as SiNo)}>
            <option value="si">Sí</option>
            <option value="no">No</option>
          </select>
        </div>
        <div>
          <Label htmlFor="portal-peritaje">Portal peritaje</Label>
          {caso.portal_peritaje_habilitado ? (
            <select id="portal-peritaje" className={SELECT} value={portal} onChange={(e) => setPortal(e.target.value as SiNo)}>
              <option value="">Sin registrar</option>
              <option value="si">Sí</option>
              <option value="no">No</option>
            </select>
          ) : (
            <p className="h-9 flex items-center text-[13px] text-muted-foreground" data-testid="portal-no-aplica">
              No aplica (solo Biobío y La Araucanía)
            </p>
          )}
        </div>
      </div>

      <div>
        <Label htmlFor="obstaculizaciones">Obstaculizaciones</Label>
        <textarea
          id="obstaculizaciones"
          rows={2}
          value={obstaculizaciones}
          onChange={(e) => setObstaculizaciones(e.target.value)}
          className="w-full rounded-md border px-3 py-2 text-[13px] bg-card focus:outline-none focus:ring-2 focus:ring-ring"
        />
      </div>

      <div className="flex justify-end gap-2">
        <Button size="sm" variant="outline" onClick={onListo}>
          Cancelar
        </Button>
        <Button size="sm" onClick={() => void guardar()} disabled={actualizar.isPending} data-testid="btn-guardar-seguimiento">
          {actualizar.isPending ? "Guardando…" : "Guardar"}
        </Button>
      </div>
    </div>
  );
}

/**
 * QA-014 (Pilar 04-12): el informe sale en el Ambulatorio solo con fecha de envío, fechas de
 * entrevista (el N° es su cantidad) y epetista. Avisa qué falta cuando el informe está en Sí.
 */
function AvisoInforme({ caso }: { caso: CasoEptRead }) {
  const plazos = usePlazos(caso.id, caso.informe_realizado === true);
  if (caso.informe_realizado !== true || plazos.isLoading) return null;
  const falta: string[] = [];
  if (!plazos.data?.fecha_envio) falta.push("fecha de envío (en Plazos)");
  if (!(caso.fechas_entrevista ?? []).length) falta.push("fechas de entrevista");
  if (!caso.eista?.trim()) falta.push("epetista");
  if (!falta.length) return null;
  return (
    <p className="col-span-full flex items-start gap-1.5 rounded-md bg-amber-50 px-3 py-2 text-[12px] text-amber-800" data-testid="aviso-informe-ambulatorio">
      <AlertTriangle className="mt-0.5 size-3.5 shrink-0" />
      El informe no saldrá en el reporte Ambulatorio hasta registrar: {falta.join(", ")}.
    </p>
  );
}

export function SeguimientoEptPanel({ caso, canWrite }: { caso: CasoEptRead; canWrite: boolean }) {
  const [editando, setEditando] = useState(false);
  const fechas = caso.fechas_entrevista ?? [];

  return (
    <Card className="p-5 space-y-4" data-testid="seguimiento-ept">
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-center gap-2">
          <ClipboardList className="size-4 text-muted-foreground" />
          <h3 className="text-[14px] font-semibold">Entrevistas, informe y portal</h3>
        </div>
        {canWrite && !editando && (
          <Button size="sm" variant="outline" className="h-7 text-[11.5px] px-2" onClick={() => setEditando(true)} data-testid="btn-editar-seguimiento">
            Editar
          </Button>
        )}
      </div>

      {editando ? (
        <Formulario key={caso.updated_at} caso={caso} onListo={() => setEditando(false)} />
      ) : (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-x-6 gap-y-3">
          <Dato label={`Entrevistas (${fechas.length})`} testId="fechas-entrevista">
            {fechas.length ? fechas.map(fmtDate).join(" · ") : "—"}
          </Dato>
          <Dato label="Informe EPT">{textoSiNo(caso.informe_realizado)}</Dato>
          <Dato label="Aplica portal">{caso.aplica_portal_efectivo ? "Sí" : "No"}</Dato>
          <Dato label="Portal peritaje">
            {caso.portal_peritaje_habilitado ? textoSiNo(caso.portal_peritaje) : "No aplica"}
          </Dato>
          <AvisoInforme caso={caso} />
          {caso.obstaculizaciones && (
            <div className="col-span-full">
              <Dato label="Obstaculizaciones">
                <p className="whitespace-pre-wrap">{caso.obstaculizaciones}</p>
              </Dato>
            </div>
          )}
        </div>
      )}
    </Card>
  );
}
