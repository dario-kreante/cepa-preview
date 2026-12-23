/**
 * WA-01 (01-12-2026): biblioteca clínica del paciente en SALUTEM.
 *
 * Archivos de la biblioteca de SALUTEM agrupados por carpeta, con la biblioteca clínica
 * primero (abierta) y las demás plegadas. Se consulta en vivo y el contenido se abre en una
 * pestaña sin guardarse en el SIGE.
 */
import { useQuery } from "@tanstack/react-query";
import { FileText, FolderOpen } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import {
  abrirArchivoDeBiblioteca,
  bibliotecaClinica,
  LimiteSalutemError,
  PestanaBloqueadaError,
} from "@/features/controles/api";

function fecha(iso: string | null | undefined): string {
  if (!iso) return "—";
  const [d, h = ""] = iso.split("T");
  const [a, m, dd] = d.split("-");
  return `${dd}-${m}-${a} ${h.slice(0, 5)}`.trim();
}

async function abrir(pacienteId: number, archivoId: number, nombre: string) {
  try {
    await abrirArchivoDeBiblioteca(pacienteId, archivoId, nombre);
  } catch (e) {
    if (e instanceof PestanaBloqueadaError) {
      toast.error("El navegador bloqueó la pestaña nueva. Permite ventanas emergentes para este sitio.");
      return;
    }
    if (e instanceof LimiteSalutemError) {
      toast.error(e.message);
      return;
    }
    toast.error("No se pudo abrir el archivo. SALUTEM no lo entregó; ábrelo directamente en SALUTEM.");
  }
}

export function BibliotecaClinicaTab({ pacienteId }: { pacienteId: number }) {
  const { data, isLoading, isError } = useQuery({
    queryKey: ["pacientes", pacienteId, "biblioteca-clinica"],
    queryFn: () => bibliotecaClinica(pacienteId),
  });

  if (isLoading) return <p className="text-[13px] text-muted-foreground">Consultando SALUTEM…</p>;
  if (isError || !data)
    return <p className="text-[13px] text-destructive">No se pudo cargar la biblioteca de SALUTEM.</p>;

  const hayBiblioteca = data.carpetas.some((c) => c.es_biblioteca);
  return (
    <div className="space-y-3" data-testid="biblioteca-clinica">
      {data.error && <p className="text-[12.5px] text-amber-700">{data.error}</p>}
      {data.carpetas.length === 0 ? (
        <p className="text-[13px] text-muted-foreground py-6 text-center">
          El paciente no tiene archivos en la biblioteca de SALUTEM.
        </p>
      ) : (
        <>
          {!hayBiblioteca && (
            <p className="text-[12.5px] text-muted-foreground">
              No hay una carpeta «Biblioteca clínica» con archivos; se muestran todas las carpetas.
            </p>
          )}
          {data.carpetas.map((c) => (
            <details
              key={`${c.directorio_id ?? "sin"}-${c.directorio_nombre}`}
              open={c.es_biblioteca || !hayBiblioteca}
              data-testid={`carpeta-${c.directorio_id ?? "sin"}`}
            >
              <summary className="cursor-pointer flex items-center gap-2 text-[13px] font-semibold py-1.5">
                <FolderOpen className="size-4 text-muted-foreground" />
                {c.directorio_nombre}
                <span className="text-muted-foreground font-normal">({c.archivos.length})</span>
                {c.es_biblioteca && (
                  <span className="text-[11px] font-medium text-primary">Biblioteca clínica</span>
                )}
              </summary>
              <Card className="p-0 mt-1 divide-y">
                {c.archivos.map((a) => (
                  <div key={a.archivo_id} className="flex items-center gap-3 px-3 py-2 text-[13px]">
                    <FileText className="size-4 text-muted-foreground shrink-0" />
                    <span className="flex-1 truncate" title={a.nombre}>
                      {a.nombre}
                    </span>
                    <span className="text-[11.5px] text-muted-foreground tabular-nums">{fecha(a.fecha_creacion)}</span>
                    <Button
                      size="sm"
                      variant="outline"
                      className="h-7 text-[11.5px]"
                      onClick={() => void abrir(pacienteId, a.archivo_id, a.nombre)}
                      aria-label={`Abrir ${a.nombre}`}
                    >
                      Abrir
                    </Button>
                  </div>
                ))}
              </Card>
            </details>
          ))}
        </>
      )}
    </div>
  );
}
