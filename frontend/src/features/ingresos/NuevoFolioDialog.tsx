/**
 * Q-018 (QA 25-11): «Nuevo folio (nueva DIEP)». Cierra el folio actual con motivo «Nueva DIEP» y
 * abre otro ingreso del mismo paciente. Los registros del folio anterior se quedan en él y se
 * siguen viendo eligiendo ese folio en la ficha.
 */
import { useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { useNuevoFolio } from "./hooks";

function hoy(): string {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

export function NuevoFolioDialog({
  pacienteId,
  ingresoId,
  folioActual,
  open,
  onOpenChange,
  onCreado,
}: {
  pacienteId: number;
  ingresoId: number;
  folioActual: string;
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onCreado?: (ingresoId: number) => void;
}) {
  const [folio, setFolio] = useState("");
  const [fechaIngreso, setFechaIngreso] = useState(hoy);
  const [fechaDiep, setFechaDiep] = useState("");
  const crear = useNuevoFolio(pacienteId);

  async function guardar(e: React.FormEvent) {
    e.preventDefault();
    try {
      const nuevo = await crear.mutateAsync({
        ingresoId,
        body: {
          folio: folio.trim() || null,
          fecha_ingreso: fechaIngreso,
          fecha_diep_diat: fechaDiep || null,
          tipo_derivacion: "DIEP",
        },
      });
      toast.success(`Folio ${nuevo.folio} creado; el folio ${folioActual} queda cerrado con sus registros.`);
      onCreado?.(nuevo.id);
      onOpenChange(false);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "No se pudo crear el folio");
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-md">
        <DialogHeader>
          <DialogTitle>Nuevo folio (nueva DIEP)</DialogTitle>
          <DialogDescription>
            El folio {folioActual} se cierra con motivo «Nueva DIEP» y conserva sus licencias,
            controles, recetas y EPT. Lo nuevo se registra en el folio nuevo.
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={guardar} className="space-y-3">
          <div>
            <Label htmlFor="nf-folio">Folio nuevo (vacío = automático)</Label>
            <Input id="nf-folio" value={folio} onChange={(e) => setFolio(e.target.value)} maxLength={30} className="font-mono" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <Label htmlFor="nf-fecha">Fecha de ingreso *</Label>
              <Input id="nf-fecha" type="date" value={fechaIngreso} onChange={(e) => setFechaIngreso(e.target.value)} required />
            </div>
            <div>
              <Label htmlFor="nf-diep">Fecha de la DIEP</Label>
              <Input id="nf-diep" type="date" value={fechaDiep} onChange={(e) => setFechaDiep(e.target.value)} />
            </div>
          </div>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>
              Cancelar
            </Button>
            <Button type="submit" disabled={!fechaIngreso || crear.isPending} data-testid="btn-crear-nuevo-folio">
              {crear.isPending ? "Creando…" : "Crear folio nuevo"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
