/**
 * COR-02 (01-12-2026): quién recibe por correo cada tipo de alerta.
 *
 * Coordinación agrega, cambia (reemplazos), desactiva o quita destinatarios, o importa la
 * planilla «Equipo administrativo CEPA-SIGE». Las alertas siguen en el panel de todos; esto
 * solo decide a quién se le envía el correo (sale cuando la DTI habilite el SMTP).
 */
import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { Mail, Pencil, Plus, Trash2, Upload } from "lucide-react";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { api } from "@/lib/apiClient";
import type { components } from "@/types/api";
import { TIPO_LABELS } from "./api";

type Destinatario = components["schemas"]["DestinatarioRead"];
type DestinatarioBase = components["schemas"]["DestinatarioBase"];
type Importacion = components["schemas"]["ImportacionDestinatariosRead"];
type Tipo = DestinatarioBase["tipo"];

const CLAVE = ["config-alertas", "destinatarios"];

function detalle(error: unknown, defecto: string): string {
  const d = (error as { detail?: unknown } | undefined)?.detail;
  return typeof d === "string" ? d : defecto;
}

const VACIO: DestinatarioBase = { tipo: "vencimiento_licencia", nombre: "", correo: "", ambito: null, activo: true };

export function DestinatariosCard() {
  const qc = useQueryClient();
  const { data: lista = [], isLoading } = useQuery({
    queryKey: CLAVE,
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/config-alertas/destinatarios");
      if (error || !data) throw new Error("No se pudieron cargar los destinatarios");
      return data;
    },
  });
  const [form, setForm] = useState<DestinatarioBase>(VACIO);
  const [editando, setEditando] = useState<number | null>(null);
  const refrescar = () => qc.invalidateQueries({ queryKey: CLAVE });

  const guardar = useMutation({
    mutationFn: async () => {
      const body = { ...form, nombre: form.nombre.trim(), correo: form.correo.trim(), ambito: form.ambito || null };
      const r = editando
        ? await api.PUT("/api/v1/config-alertas/destinatarios/{destinatario_id}", {
            params: { path: { destinatario_id: editando } },
            body,
          })
        : await api.POST("/api/v1/config-alertas/destinatarios", { body });
      if (r.error) throw new Error(detalle(r.error, "No se pudo guardar el destinatario"));
    },
    onSuccess: () => {
      toast.success(editando ? "Destinatario actualizado" : "Destinatario agregado");
      setForm(VACIO);
      setEditando(null);
      void refrescar();
    },
    onError: (e) => toast.error(e instanceof Error ? e.message : "Error"),
  });

  const quitar = useMutation({
    mutationFn: async (id: number) => {
      const { error } = await api.DELETE("/api/v1/config-alertas/destinatarios/{destinatario_id}", {
        params: { path: { destinatario_id: id } },
      });
      if (error) throw new Error("No se pudo quitar el destinatario");
    },
    onSuccess: () => void refrescar(),
    onError: (e) => toast.error(e instanceof Error ? e.message : "Error"),
  });

  const importar = useMutation({
    mutationFn: async (file: File): Promise<Importacion> => {
      const fd = new FormData();
      fd.append("file", file);
      const { data, error } = await api.POST("/api/v1/config-alertas/destinatarios/importar", {
        body: fd as never,
        bodySerializer: (b) => b as unknown as FormData,
      });
      if (error || !data) throw new Error(detalle(error, "No se pudo importar la planilla"));
      return data;
    },
    onSuccess: (r) => {
      toast.success(`Planilla importada: ${r.creados} nuevos, ${r.actualizados} actualizados`);
      if (r.errores.length) toast.warning(r.errores.slice(0, 3).join(" "));
      void refrescar();
    },
    onError: (e) => toast.error(e instanceof Error ? e.message : "Error"),
  });

  function editar(d: Destinatario) {
    setEditando(d.id);
    setForm({ tipo: d.tipo, nombre: d.nombre, correo: d.correo, ambito: d.ambito ?? null, activo: d.activo });
  }

  return (
    <Card className="p-5 space-y-4" data-testid="destinatarios-alertas">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-[15px] font-semibold flex items-center gap-2">
            <Mail className="size-4 text-muted-foreground" /> Destinatarios de correo
          </h2>
          <p className="text-[12.5px] text-muted-foreground max-w-2xl">
            Quién recibe por correo cada tipo de alerta. Las alertas siguen en el panel de todos.
            Para un reemplazo, edita el correo o desactiva a la titular y agrega a quien la cubre.
          </p>
        </div>
        <label className="inline-flex">
          <input
            type="file"
            accept=".xlsx"
            className="sr-only"
            aria-label="Importar planilla de equipo"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) importar.mutate(f);
              e.target.value = "";
            }}
          />
          <span className="inline-flex items-center gap-1.5 h-8 px-3 rounded-md border text-[12.5px] cursor-pointer hover:bg-muted">
            <Upload className="size-3.5" /> {importar.isPending ? "Importando…" : "Importar planilla"}
          </span>
        </label>
      </div>

      <form
        className="grid grid-cols-1 md:grid-cols-5 gap-2 items-end"
        onSubmit={(e) => {
          e.preventDefault();
          guardar.mutate();
        }}
      >
        <div>
          <Label htmlFor="dest-tipo">Tipo de alerta</Label>
          <select
            id="dest-tipo"
            className="h-9 w-full rounded-md border bg-card px-2 text-[13px]"
            value={form.tipo}
            onChange={(e) => setForm({ ...form, tipo: e.target.value as Tipo })}
          >
            {Object.entries(TIPO_LABELS).map(([v, l]) => (
              <option key={v} value={v}>
                {l}
              </option>
            ))}
          </select>
        </div>
        <div>
          <Label htmlFor="dest-nombre">Nombre</Label>
          <Input id="dest-nombre" value={form.nombre} onChange={(e) => setForm({ ...form, nombre: e.target.value })} className="h-9" />
        </div>
        <div>
          <Label htmlFor="dest-correo">Correo</Label>
          <Input id="dest-correo" type="email" value={form.correo} onChange={(e) => setForm({ ...form, correo: e.target.value })} className="h-9" />
        </div>
        <div>
          <Label htmlFor="dest-ambito">Programa / área (opcional)</Label>
          <Input id="dest-ambito" value={form.ambito ?? ""} onChange={(e) => setForm({ ...form, ambito: e.target.value })} className="h-9" />
        </div>
        <div className="flex gap-2 items-center">
          <label className="flex items-center gap-1 text-[12.5px]">
            <input type="checkbox" checked={form.activo ?? true} onChange={(e) => setForm({ ...form, activo: e.target.checked })} />
            Activo
          </label>
          <Button type="submit" size="sm" disabled={!form.nombre.trim() || !form.correo.trim() || guardar.isPending} data-testid="btn-guardar-destinatario">
            {editando ? "Guardar" : (
              <>
                <Plus className="size-3.5" /> Agregar
              </>
            )}
          </Button>
          {editando && (
            <Button type="button" size="sm" variant="ghost" onClick={() => { setEditando(null); setForm(VACIO); }}>
              Cancelar
            </Button>
          )}
        </div>
      </form>

      {isLoading ? (
        <p className="text-[13px] text-muted-foreground">Cargando…</p>
      ) : lista.length === 0 ? (
        <p className="text-[13px] text-muted-foreground">Sin destinatarios: los correos de alertas no se envían a nadie.</p>
      ) : (
        <table className="w-full text-[13px]">
          <thead>
            <tr className="text-left text-[11px] uppercase tracking-wide text-muted-foreground">
              <th className="py-2 pr-2">Tipo</th>
              <th className="py-2 pr-2">Nombre</th>
              <th className="py-2 pr-2">Correo</th>
              <th className="py-2 pr-2">Programa / área</th>
              <th className="py-2 pr-2">Estado</th>
              <th />
            </tr>
          </thead>
          <tbody className="divide-y">
            {lista.map((d) => (
              <tr key={d.id} className={d.activo ? "" : "text-muted-foreground"} data-testid={`destinatario-${d.id}`}>
                <td className="py-1.5 pr-2">{TIPO_LABELS[d.tipo] ?? d.tipo}</td>
                <td className="py-1.5 pr-2">{d.nombre}</td>
                <td className="py-1.5 pr-2">{d.correo}</td>
                <td className="py-1.5 pr-2">{d.ambito ?? "—"}</td>
                <td className="py-1.5 pr-2">{d.activo ? "Activo" : "Inactivo"}</td>
                <td className="py-1.5 text-right whitespace-nowrap">
                  <Button size="icon" variant="ghost" onClick={() => editar(d)} aria-label={`Editar ${d.nombre} (${TIPO_LABELS[d.tipo] ?? d.tipo})`}>
                    <Pencil className="size-3.5" />
                  </Button>
                  <Button
                    size="icon"
                    variant="ghost"
                    onClick={() => window.confirm(`¿Quitar a ${d.nombre}?`) && quitar.mutate(d.id)}
                    aria-label={`Quitar ${d.nombre} (${TIPO_LABELS[d.tipo] ?? d.tipo})`}
                  >
                    <Trash2 className="size-3.5" />
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </Card>
  );
}
