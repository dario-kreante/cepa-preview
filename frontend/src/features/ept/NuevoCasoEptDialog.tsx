/**
 * NuevoCasoEptDialog — form to create (or edit) a caso EPT.
 *
 * Gate (enforced by the caller):
 *   - an ingreso to attach the caso to (`ingresoId` or at least one of `ingresos`)
 *   - puedeEscribirEpt(rol)    (Administrativo only)
 *
 * When `initialValues` is provided the dialog operates in edit mode and calls
 * useActualizarCaso instead of useCrearCaso.
 *
 * QA-009 (create mode): nombre, RUT y región se precargan del paciente y la fecha de
 * ingreso EPT de la fecha del ingreso (folio) elegido; todo sigue siendo editable. Con
 * varios folios sin EPT se muestra un selector de folio. The caller mounts the dialog
 * fresh on each opening (key) so the chosen folio starts from `ingresoId`.
 */
import { useEffect, useMemo, useState } from "react";
import { useForm, type DefaultValues } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { toast } from "sonner";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  casoEptSchema,
  etiquetaFactorRiesgo,
  FACTOR_RIESGO_LABELS,
  FACTORES_RIESGO,
  factoresAdicionales,
  mesDesdeFecha,
  type CasoEptForm,
} from "./casoEptSchema";
import { useCrearCaso, useActualizarCaso } from "./hooks";
import { opcionesRegion } from "@/lib/regiones";
import { fmtDate } from "@/lib/utils";
import type { CasoEptRead } from "./api";

/** Ingreso (folio) al que se puede asociar una EPT nueva. */
export interface IngresoOpcion {
  id: number;
  folio: string;
  fecha_ingreso: string;
}

/** Datos del paciente con que se precarga una EPT nueva. */
export interface PacientePrecarga {
  nombre: string;
  rut?: string | null;
  region?: string | null;
}

interface Props {
  /** Ingreso del caso (edición) o folio preseleccionado (alta). */
  ingresoId?: number;
  /** Alta: folios del paciente sin EPT; con más de uno se muestra un selector. */
  ingresos?: IngresoOpcion[];
  /** Alta: paciente cuyos datos se precargan. */
  paciente?: PacientePrecarga;
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onCreated: (caso: CasoEptRead) => void;
  /**
   * When provided, the dialog is in edit mode (PATCH). `factor_riesgo` may be
   * undefined when the caso still has a factor from the previous list: the
   * user must pick one of the current list before saving.
   */
  initialValues?: DefaultValues<CasoEptForm>;
  /** Legacy factor stored on the caso, shown as a hint while editing. */
  factorRiesgoAnterior?: string;
  casoId?: number;
}

// factor_riesgo starts empty: with 24 options a preselected default would be
// saved by accident. The placeholder option forces an explicit choice.
const DEFAULT_VALUES: DefaultValues<CasoEptForm> = {
  fecha_ingreso_ept: "",
  nombre_trabajador: "",
  rut_trabajador: "",
  region_trabajador: "",
  eista: "",
  factor_riesgo: undefined,
  factor_adicional_1: "",
  factor_adicional_2: "",
  corresponde_ept: true,
  razon_social: "",
  unidad_cargo_horario: "",
  folio_ept: "",
  observaciones: "",
};

export function NuevoCasoEptDialog({
  ingresoId,
  ingresos = [],
  paciente,
  open,
  onOpenChange,
  onCreated,
  initialValues,
  factorRiesgoAnterior,
  casoId,
}: Props) {
  const isEdit = !!initialValues && !!casoId;
  const crearMutation = useCrearCaso();
  const actualizarMutation = useActualizarCaso();

  const [ingresoElegidoId, setIngresoElegidoId] = useState<number | undefined>(
    () => ingresoId ?? ingresos[0]?.id,
  );
  const ingresoElegido = ingresos.find((i) => i.id === ingresoElegidoId);
  // Fecha del folio con que se abrió: la precarga no depende del folio elegido después
  // (cambiar de folio solo cambia la fecha, sin borrar lo ya escrito).
  const fechaInicial = ingresos.find((i) => i.id === (ingresoId ?? ingresos[0]?.id))
    ?.fecha_ingreso;
  const precarga = useMemo<DefaultValues<CasoEptForm>>(
    () => ({
      ...DEFAULT_VALUES,
      fecha_ingreso_ept: fechaInicial ?? "",
      nombre_trabajador: paciente?.nombre ?? "",
      rut_trabajador: paciente?.rut ?? "",
      region_trabajador: paciente?.region ?? "",
    }),
    [fechaInicial, paciente?.nombre, paciente?.rut, paciente?.region],
  );

  const {
    register,
    handleSubmit,
    reset,
    watch,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm<CasoEptForm>({
    resolver: zodResolver(casoEptSchema),
    defaultValues: initialValues ?? precarga,
  });

  const correspondeEpt = watch("corresponde_ept");
  const fechaIngreso = watch("fecha_ingreso_ept");
  const mesDerivado = mesDesdeFecha(fechaIngreso ?? "");
  // Un valor antiguo escrito a mano se mantiene como opción para no perderlo al editar.
  // La región del paciente puede venir escrita fuera de la lista: se conserva como opción.
  const regiones = opcionesRegion(initialValues?.region_trabajador ?? paciente?.region);

  // Reset form when dialog closes or initialValues change
  useEffect(() => {
    if (open) {
      reset(initialValues ?? precarga);
    } else {
      reset(DEFAULT_VALUES);
    }
  }, [open, initialValues, precarga, reset]);

  function elegirIngreso(id: number) {
    setIngresoElegidoId(id);
    const fecha = ingresos.find((i) => i.id === id)?.fecha_ingreso;
    if (fecha) setValue("fecha_ingreso_ept", fecha, { shouldValidate: true });
  }

  async function onSubmit(values: CasoEptForm) {
    try {
      let caso: CasoEptRead;
      if (isEdit) {
        caso = await actualizarMutation.mutateAsync({
          casoId: casoId!,
          body: {
            mes: mesDesdeFecha(values.fecha_ingreso_ept),
            fecha_ingreso_ept: values.fecha_ingreso_ept,
            nombre_trabajador: values.nombre_trabajador,
            rut_trabajador: values.rut_trabajador,
            region_trabajador: values.region_trabajador,
            eista: values.eista,
            factor_riesgo: values.factor_riesgo,
            factores_adicionales: factoresAdicionales(values),
            corresponde_ept: values.corresponde_ept,
            razon_social: values.razon_social || null,
            unidad_cargo_horario: values.unidad_cargo_horario || null,
            folio_ept: values.folio_ept || null,
            observaciones: values.observaciones ?? "",
          },
        });
        toast.success("Caso EPT actualizado");
      } else {
        const ingresoDestino = ingresoElegidoId ?? ingresoId;
        if (ingresoDestino === undefined) {
          toast.error("Elige el folio al que corresponde la EPT.");
          return;
        }
        caso = await crearMutation.mutateAsync({
          ingreso_id: ingresoDestino,
          mes: mesDesdeFecha(values.fecha_ingreso_ept),
          fecha_ingreso_ept: values.fecha_ingreso_ept,
          nombre_trabajador: values.nombre_trabajador,
          rut_trabajador: values.rut_trabajador,
          region_trabajador: values.region_trabajador,
          eista: values.eista,
          factor_riesgo: values.factor_riesgo,
          factores_adicionales: factoresAdicionales(values),
          corresponde_ept: values.corresponde_ept,
          razon_social: values.razon_social || null,
          unidad_cargo_horario: values.unidad_cargo_horario || null,
          folio_ept: values.folio_ept || null,
          observaciones: values.observaciones || null,
        });
        toast.success("Caso EPT creado");
      }
      onCreated(caso);
      onOpenChange(false);
    } catch (err) {
      const msg =
        err instanceof Error ? err.message : "Error al guardar el caso EPT";
      toast.error(msg);
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-lg max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>
            {isEdit ? "Editar caso EPT" : "Nuevo caso EPT"}
          </DialogTitle>
          <p className="text-[12.5px] text-muted-foreground">
            {isEdit
              ? "Actualiza los datos del caso EPT."
              : "Registra un nuevo caso de Evaluación de Puesto de Trabajo. Los datos del paciente y la fecha del ingreso vienen precargados: revísalos antes de guardar."}
          </p>
        </DialogHeader>

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4 py-2">
          {/* Folio (QA-009): una EPT por folio; con varios sin EPT se elige uno */}
          {!isEdit && ingresos.length > 1 && (
            <div>
              <Label htmlFor="ingreso_ept">Folio</Label>
              <select
                id="ingreso_ept"
                value={ingresoElegidoId ?? ""}
                onChange={(e) => elegirIngreso(Number(e.target.value))}
                className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-[13px] shadow-sm transition-colors focus:outline-none focus:ring-1 focus:ring-ring"
              >
                {ingresos.map((i) => (
                  <option key={i.id} value={i.id}>
                    {i.folio} · ingreso {fmtDate(i.fecha_ingreso)}
                  </option>
                ))}
              </select>
            </div>
          )}
          {!isEdit && ingresos.length === 1 && ingresoElegido && (
            <p className="text-[12.5px] text-muted-foreground" data-testid="folio-nueva-ept">
              Folio {ingresoElegido.folio} · ingreso {fmtDate(ingresoElegido.fecha_ingreso)}
            </p>
          )}

          {/* Fecha ingreso EPT */}
          <div>
            <Label htmlFor="fecha_ingreso_ept">Fecha de ingreso EPT</Label>
            <Input
              id="fecha_ingreso_ept"
              type="date"
              {...register("fecha_ingreso_ept")}
            />
            <p className="text-[11.5px] text-muted-foreground mt-1" data-testid="mes-derivado">
              Mes: {mesDerivado || "se completa al elegir la fecha"}
            </p>
            {errors.fecha_ingreso_ept && (
              <p className="text-[11.5px] text-destructive mt-1">
                {errors.fecha_ingreso_ept.message}
              </p>
            )}
          </div>

          {/* Nombre trabajador */}
          <div>
            <Label htmlFor="nombre_trabajador">Nombre del trabajador</Label>
            <Input
              id="nombre_trabajador"
              type="text"
              placeholder="Ej. María González"
              {...register("nombre_trabajador")}
            />
            {errors.nombre_trabajador && (
              <p className="text-[11.5px] text-destructive mt-1">
                {errors.nombre_trabajador.message}
              </p>
            )}
          </div>

          {/* RUT trabajador */}
          <div>
            <Label htmlFor="rut_trabajador">RUT del trabajador</Label>
            <Input
              id="rut_trabajador"
              type="text"
              placeholder="Ej. 12.345.678-9"
              {...register("rut_trabajador")}
            />
            {errors.rut_trabajador && (
              <p className="text-[11.5px] text-destructive mt-1">
                {errors.rut_trabajador.message}
              </p>
            )}
          </div>

          {/* Región trabajador */}
          <div>
            <Label htmlFor="region_trabajador">Región del trabajador</Label>
            <select
              id="region_trabajador"
              {...register("region_trabajador")}
              className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-[13px] shadow-sm transition-colors focus:outline-none focus:ring-1 focus:ring-ring"
            >
              <option value="">Selecciona una región…</option>
              {regiones.map((r) => (
                <option key={r} value={r}>
                  {r}
                </option>
              ))}
            </select>
            {errors.region_trabajador && (
              <p className="text-[11.5px] text-destructive mt-1">
                {errors.region_trabajador.message}
              </p>
            )}
          </div>

          {/* EPTista: en la planilla del área la columna se llamaba «EISTA». */}
          <div>
            <Label htmlFor="eista">EPTista</Label>
            <Input
              id="eista"
              type="text"
              placeholder="Profesional que elabora el informe"
              {...register("eista")}
            />
            {errors.eista && (
              <p className="text-[11.5px] text-destructive mt-1">
                {errors.eista.message}
              </p>
            )}
          </div>

          {/* Factor de riesgo */}
          <div>
            <Label htmlFor="factor_riesgo">Factor de riesgo</Label>
            <select
              id="factor_riesgo"
              {...register("factor_riesgo")}
              className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-[13px] shadow-sm transition-colors focus:outline-none focus:ring-1 focus:ring-ring"
            >
              <option value="">Selecciona un factor de riesgo…</option>
              {FACTORES_RIESGO.map((key) => (
                <option key={key} value={key}>
                  {FACTOR_RIESGO_LABELS[key]}
                </option>
              ))}
            </select>
            {factorRiesgoAnterior && (
              <p
                className="text-[11.5px] text-muted-foreground mt-1"
                data-testid="factor-riesgo-anterior"
              >
                Este caso tenía «{etiquetaFactorRiesgo(factorRiesgoAnterior)}»,
                que ya no está en la lista. Elige el factor que corresponda.
              </p>
            )}
            {errors.factor_riesgo && (
              <p className="text-[11.5px] text-destructive mt-1">
                {errors.factor_riesgo.message}
              </p>
            )}
          </div>

          {/* Factores adicionales (D11): hasta 3 factores en total */}
          <div className="grid grid-cols-2 gap-3">
            {(["factor_adicional_1", "factor_adicional_2"] as const).map((campo, i) => (
              <div key={campo}>
                <Label htmlFor={campo}>Factor adicional {i + 1} (opcional)</Label>
                <select
                  id={campo}
                  {...register(campo)}
                  className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-[13px] shadow-sm transition-colors focus:outline-none focus:ring-1 focus:ring-ring"
                >
                  <option value="">Ninguno</option>
                  {FACTORES_RIESGO.map((key) => (
                    <option key={key} value={key}>
                      {FACTOR_RIESGO_LABELS[key]}
                    </option>
                  ))}
                </select>
              </div>
            ))}
            {errors.factor_adicional_2 && (
              <p className="col-span-2 text-[11.5px] text-destructive">
                {errors.factor_adicional_2.message}
              </p>
            )}
          </div>

          {/* Q-023f: observaciones junto a nombre y factores de riesgo */}
          <div>
            <Label htmlFor="observaciones">
              Observaciones (agentes hostiles, informantes…)
            </Label>
            <textarea
              id="observaciones"
              rows={3}
              className="w-full rounded-md border px-3 py-2 text-[13px] bg-card focus:outline-none focus:ring-2 focus:ring-ring"
              data-testid="input-observaciones-ept"
              {...register("observaciones")}
            />
          </div>

          <div>
            <Label htmlFor="folio_ept">Folio EPT (opcional)</Label>
            <Input id="folio_ept" className="h-9 text-[13px]" {...register("folio_ept")} />
            {errors.folio_ept && (
              <p className="text-[11.5px] text-destructive">{errors.folio_ept.message}</p>
            )}
          </div>

          {/* Corresponde EPT — checkbox */}
          <div className="flex items-center gap-2">
            <input
              id="corresponde_ept"
              type="checkbox"
              checked={correspondeEpt}
              onChange={(e) => setValue("corresponde_ept", e.target.checked)}
              className="h-4 w-4 rounded border-input"
            />
            <Label htmlFor="corresponde_ept" className="mb-0 cursor-pointer">
              Corresponde EPT
            </Label>
          </div>

          {/* Razón social (optional) */}
          <div>
            <Label htmlFor="razon_social">Razón social (opcional)</Label>
            <Input
              id="razon_social"
              type="text"
              placeholder="Nombre de la empresa"
              {...register("razon_social")}
            />
          </div>

          {/* Unidad / Cargo / Horario (optional) */}
          <div>
            <Label htmlFor="unidad_cargo_horario">
              Unidad / Cargo / Horario (opcional)
            </Label>
            <Input
              id="unidad_cargo_horario"
              type="text"
              placeholder="Ej. Bodega · Operario · Turno mañana"
              {...register("unidad_cargo_horario")}
            />
          </div>

          <DialogFooter className="pt-2">
            <Button
              type="button"
              variant="ghost"
              onClick={() => onOpenChange(false)}
              disabled={isSubmitting}
            >
              Cancelar
            </Button>
            <Button type="submit" disabled={isSubmitting}>
              {isSubmitting
                ? "Guardando…"
                : isEdit
                ? "Actualizar caso"
                : "Crear caso EPT"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
