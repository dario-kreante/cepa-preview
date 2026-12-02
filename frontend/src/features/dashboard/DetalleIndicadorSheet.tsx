/**
 * Panel con los pacientes de una tarjeta del dashboard (Q-016 / Q-017, QA 25-11).
 *
 * Se abre con ?detalle=<indicador> en la URL, sobre el período ya elegido: no vuelve
 * a pedir el filtro. Cada paciente del SIGE abre su ficha; el enlace del pie lleva
 * al módulo de la tarjeta.
 */
import { Link } from "react-router-dom";
import {
  Sheet,
  SheetCloseButton,
  SheetContent,
  SheetDescription,
  SheetTitle,
} from "@/components/ui/dialog";
import { useDetalleIndicador } from "./hooks";
import type { IndicadorDashboard } from "./api";

function fechaCl(iso: string | null | undefined): string {
  if (!iso) return "—";
  const [a, m, d] = iso.split("-");
  return `${d}-${m}-${a}`;
}

export function DetalleIndicadorSheet({
  indicador,
  periodo,
  modulo,
  onCerrar,
}: {
  indicador: IndicadorDashboard | null;
  periodo: { fecha_desde: string; fecha_hasta: string };
  modulo?: { to: string; label: string };
  onCerrar: () => void;
}) {
  const { data, isLoading, isError } = useDetalleIndicador(indicador, periodo);
  const filas = data?.filas ?? [];

  return (
    <Sheet open={indicador != null} onOpenChange={(abierto) => !abierto && onCerrar()}>
      <SheetContent>
        <div className="px-5 py-4 border-b pr-12">
          <SheetTitle className="text-[16px] font-semibold">{data?.titulo ?? "Detalle"}</SheetTitle>
          <SheetDescription className="text-[12px] text-muted-foreground">
            {data
              ? `${filas.length.toLocaleString("es-CL")} registros · período ${fechaCl(data.periodo_desde)} al ${fechaCl(data.periodo_hasta)}`
              : "Cargando…"}
          </SheetDescription>
          <SheetCloseButton />
        </div>
        <div className="flex-1 overflow-auto px-5 py-3">
          {isLoading && <p className="text-[13px] text-muted-foreground">Cargando…</p>}
          {isError && <p className="text-[13px] text-destructive">No se pudo cargar el detalle.</p>}
          {data && filas.length === 0 && (
            <p className="text-[13px] text-muted-foreground py-6 text-center">Sin registros.</p>
          )}
          {filas.length > 0 && (
            <table className="w-full text-[13px]" data-testid="detalle-indicador">
              <thead>
                <tr className="text-left text-[11px] uppercase tracking-wide text-muted-foreground">
                  <th className="py-2 pr-2 font-medium">Paciente</th>
                  <th className="py-2 pr-2 font-medium">RUT</th>
                  <th className="py-2 pr-2 font-medium">Folio</th>
                  <th className="py-2 pr-2 font-medium">Fecha</th>
                  <th className="py-2 font-medium">Detalle</th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {filas.map((f, i) => (
                  <tr key={`${f.paciente_id ?? f.rut ?? "x"}-${i}`}>
                    <td className="py-2 pr-2">
                      {f.paciente_id != null ? (
                        <Link to={`/ingresos?paciente=${f.paciente_id}`} className="text-primary hover:underline">
                          {f.nombre}
                        </Link>
                      ) : (
                        <span title="Persona de SALUTEM que aún no está en el SIGE">{f.nombre}</span>
                      )}
                    </td>
                    <td className="py-2 pr-2 tabular-nums whitespace-nowrap">{f.rut ?? "—"}</td>
                    <td className="py-2 pr-2 whitespace-nowrap">{f.folio ?? "—"}</td>
                    <td className="py-2 pr-2 tabular-nums whitespace-nowrap">{fechaCl(f.fecha)}</td>
                    <td className="py-2 text-muted-foreground">{f.detalle ?? ""}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
        {modulo && (
          <div className="px-5 py-3 border-t text-right">
            <Link to={modulo.to} className="text-[13px] text-primary hover:underline">
              {modulo.label} →
            </Link>
          </div>
        )}
      </SheetContent>
    </Sheet>
  );
}
