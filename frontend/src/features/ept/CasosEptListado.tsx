/**
 * Listados de Seguimiento EPT sin buscar paciente (QA 25-11):
 *  - «Casos activos» (Q-023c): se ven al entrar a la sección.
 *  - «Entrevistas del mes» (Q-023d): casos con entrevistas en el mes elegido y el total de
 *    entrevistas por epetista, para facturar.
 */
import { useState } from "react";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { cn, fmtDate } from "@/lib/utils";
import { useCasosActivos, useEntrevistasMes } from "./hooks";
import type { CasoEptResumenRead } from "./api";

function Th({ children, className }: { children: React.ReactNode; className?: string }) {
  return (
    <th className={cn("text-left px-4 py-2.5 font-semibold text-[11px] uppercase tracking-wider text-muted-foreground", className)}>
      {children}
    </th>
  );
}

function mesActual(): string {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
}

function TablaCasos({
  casos,
  porMes,
  casoAbierto,
  onAbrir,
}: {
  casos: CasoEptResumenRead[];
  porMes: boolean;
  casoAbierto: number | null;
  onAbrir: (id: number) => void;
}) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="bg-muted/30 border-b">
            <Th>Folio</Th>
            <Th>Trabajador</Th>
            <Th>Epetista</Th>
            <Th>Ingreso EPT</Th>
            <Th className="text-right">{porMes ? "Entrevistas del mes" : "Entrevistas"}</Th>
            <Th>Plazo informe</Th>
            <Th>Envío</Th>
            <Th>{""}</Th>
          </tr>
        </thead>
        <tbody>
          {casos.map((c) => (
            <tr
              key={c.id}
              className={cn("border-b", casoAbierto === c.id ? "bg-primary/5" : "hover:bg-muted/40")}
              data-testid={`caso-ept-listado-${c.id}`}
            >
              <td className="px-4 py-2.5 font-mono text-[12px]">{c.folio}</td>
              <td className="px-4 py-2.5 text-[13px] font-medium">{c.nombre_trabajador}</td>
              <td className="px-4 py-2.5 text-[12.5px]">{c.eista}</td>
              <td className="px-4 py-2.5 font-mono text-[12px]">{fmtDate(c.fecha_ingreso_ept)}</td>
              <td className="px-4 py-2.5 text-right tabular-nums">
                {porMes ? (c.entrevistas_mes ?? 0) : c.num_entrevistas}
              </td>
              <td className="px-4 py-2.5 font-mono text-[12px]">
                {c.plazo_informe_ept ? fmtDate(c.plazo_informe_ept) : "—"}
              </td>
              <td className="px-4 py-2.5 font-mono text-[12px]">{c.fecha_envio ? fmtDate(c.fecha_envio) : "—"}</td>
              <td className="px-4 py-2.5 text-right">
                <Button
                  size="sm"
                  variant="outline"
                  className="h-7 text-[11.5px] px-2"
                  onClick={() => onAbrir(c.id)}
                  aria-label={`Abrir EPT del folio ${c.folio}`}
                >
                  Abrir
                </Button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function CasosEptListado({
  casoAbierto,
  onAbrir,
}: {
  casoAbierto: number | null;
  onAbrir: (id: number) => void;
}) {
  const [vista, setVista] = useState<"activos" | "mes">("activos");
  const [mes, setMes] = useState(mesActual);
  const activos = useCasosActivos();
  const delMes = useEntrevistasMes(vista === "mes" ? mes : "");

  return (
    <Card className="overflow-hidden p-0" data-testid="listado-casos-ept">
      <div className="px-4 py-3 border-b flex flex-wrap items-end justify-between gap-3">
        <div className="flex gap-1" role="tablist" aria-label="Listado de casos EPT">
          {(
            [
              ["activos", "Casos activos"],
              ["mes", "Entrevistas del mes"],
            ] as const
          ).map(([v, t]) => (
            <Button
              key={v}
              size="sm"
              role="tab"
              aria-selected={vista === v}
              variant={vista === v ? "default" : "outline"}
              onClick={() => setVista(v)}
            >
              {t}
            </Button>
          ))}
        </div>
        {vista === "mes" && (
          <div>
            <Label htmlFor="mes-entrevistas" className="text-[11px]">
              Mes de la entrevista
            </Label>
            <Input
              id="mes-entrevistas"
              type="month"
              value={mes}
              onChange={(e) => setMes(e.target.value)}
              className="h-8 w-[170px]"
            />
          </div>
        )}
      </div>

      {vista === "activos" && (
        <>
          {activos.isLoading && <p className="px-4 py-3 text-[13px] text-muted-foreground">Cargando casos…</p>}
          {activos.isError && <p className="px-4 py-3 text-[13px] text-destructive">No se pudieron cargar los casos.</p>}
          {activos.data && activos.data.length === 0 && (
            <p className="px-4 py-8 text-center text-[13px] text-muted-foreground">No hay casos EPT activos.</p>
          )}
          {activos.data && activos.data.length > 0 && (
            <TablaCasos casos={activos.data} porMes={false} casoAbierto={casoAbierto} onAbrir={onAbrir} />
          )}
        </>
      )}

      {vista === "mes" && (
        <>
          {delMes.isLoading && <p className="px-4 py-3 text-[13px] text-muted-foreground">Cargando…</p>}
          {delMes.isError && <p className="px-4 py-3 text-[13px] text-destructive">No se pudieron cargar las entrevistas.</p>}
          {delMes.data && delMes.data.casos.length === 0 && (
            <p className="px-4 py-8 text-center text-[13px] text-muted-foreground">Sin entrevistas en ese mes.</p>
          )}
          {delMes.data && delMes.data.casos.length > 0 && (
            <>
              <div className="px-4 py-3 border-b bg-muted/10" data-testid="totales-epetista">
                <p className="text-[11px] font-semibold uppercase tracking-wide text-muted-foreground mb-1">
                  Total por epetista
                </p>
                <ul className="flex flex-wrap gap-x-6 gap-y-1 text-[13px]">
                  {delMes.data.por_epetista.map((e) => (
                    <li key={e.eista}>
                      <span className="font-medium">{e.eista}</span>: {e.entrevistas} entrevista
                      {e.entrevistas !== 1 ? "s" : ""} en {e.casos} caso{e.casos !== 1 ? "s" : ""}
                    </li>
                  ))}
                </ul>
              </div>
              <TablaCasos casos={delMes.data.casos} porMes casoAbierto={casoAbierto} onAbrir={onAbrir} />
            </>
          )}
        </>
      )}
    </Card>
  );
}
