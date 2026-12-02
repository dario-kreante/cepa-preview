/**
 * ContactosEptPanel — correos de coordinación EPT del caso (Q-023b, QA 25-11).
 *
 * Lista los contactos guardados (se ven al volver a abrir la EPT), permite agregar
 * más de 3, corregir un correo y quitarlo.
 */
import { useState } from "react";
import { z } from "zod";
import { Check, Mail, Pencil, Trash2, UserPlus, X } from "lucide-react";
import { toast } from "sonner";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useAgregarContacto, useContactos, useEditarContacto, useEliminarContacto } from "./hooks";
import type { ContactoEptRead } from "./api";

interface Props {
  casoId: number;
  canWrite: boolean;
}

const emailSchema = z.string().trim().email("Correo electrónico inválido");

function errorDe(valor: string): string | null {
  const r = emailSchema.safeParse(valor);
  return r.success ? null : r.error.errors[0].message;
}

function FilaContacto({ contacto, casoId, canWrite }: { contacto: ContactoEptRead; casoId: number; canWrite: boolean }) {
  const [editando, setEditando] = useState(false);
  const [valor, setValor] = useState(contacto.correo);
  const [error, setError] = useState<string | null>(null);
  const editar = useEditarContacto();
  const eliminar = useEliminarContacto();

  async function guardar() {
    const e = errorDe(valor);
    if (e) return setError(e);
    try {
      await editar.mutateAsync({ casoId, contactoId: contacto.id, body: { correo: valor.trim() } });
      setEditando(false);
      toast.success("Contacto actualizado");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "No se pudo editar el contacto");
    }
  }

  async function quitar() {
    if (!window.confirm(`¿Quitar el contacto ${contacto.correo}?`)) return;
    try {
      await eliminar.mutateAsync({ casoId, contactoId: contacto.id });
      toast.success("Contacto eliminado");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "No se pudo eliminar el contacto");
    }
  }

  return (
    <li className="flex items-center gap-2 text-[13px] py-1 px-2 rounded-md bg-muted/30" data-testid="contacto-item">
      <Mail className="size-3 text-muted-foreground shrink-0" />
      {editando ? (
        <div className="flex-1 space-y-1">
          <div className="flex items-center gap-1">
            <Input
              value={valor}
              onChange={(e) => {
                setValor(e.target.value);
                setError(null);
              }}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  e.preventDefault();
                  void guardar();
                }
              }}
              className="h-8 text-[13px]"
              aria-label={`Editar correo ${contacto.correo}`}
              data-testid="input-editar-contacto"
            />
            <Button size="icon" variant="ghost" onClick={() => void guardar()} disabled={editar.isPending} aria-label="Guardar correo">
              <Check className="size-3.5" />
            </Button>
            <Button
              size="icon"
              variant="ghost"
              onClick={() => {
                setEditando(false);
                setValor(contacto.correo);
                setError(null);
              }}
              aria-label="Cancelar edición"
            >
              <X className="size-3.5" />
            </Button>
          </div>
          {error && <p className="text-[11.5px] text-destructive">{error}</p>}
        </div>
      ) : (
        <>
          <span className="flex-1">{contacto.correo}</span>
          {canWrite && (
            <>
              <Button size="icon" variant="ghost" onClick={() => setEditando(true)} aria-label={`Editar ${contacto.correo}`}>
                <Pencil className="size-3.5" />
              </Button>
              <Button
                size="icon"
                variant="ghost"
                onClick={() => void quitar()}
                disabled={eliminar.isPending}
                aria-label={`Quitar ${contacto.correo}`}
              >
                <Trash2 className="size-3.5" />
              </Button>
            </>
          )}
        </>
      )}
    </li>
  );
}

export function ContactosEptPanel({ casoId, canWrite }: Props) {
  const [correo, setCorreo] = useState("");
  const [emailError, setEmailError] = useState<string | null>(null);
  const { data: contactos = [], isLoading, isError } = useContactos(casoId);
  const { mutateAsync, isPending } = useAgregarContacto();

  async function handleAgregar() {
    const e = errorDe(correo);
    if (e) return setEmailError(e);
    try {
      await mutateAsync({ casoId, body: { correo: correo.trim() } });
      setCorreo("");
      setEmailError(null);
      toast.success("Contacto agregado");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Error al agregar el contacto");
    }
  }

  return (
    <Card className="p-5 space-y-4">
      <div className="flex items-center gap-2">
        <Mail className="size-4 text-muted-foreground" />
        <h3 className="text-[14px] font-semibold">Contactos EPT</h3>
      </div>

      {canWrite && (
        <div className="space-y-2">
          <Label htmlFor="contacto-correo">Correo electrónico</Label>
          <div className="flex items-start gap-2">
            <div className="flex-1 space-y-1">
              <Input
                id="contacto-correo"
                type="email"
                value={correo}
                onChange={(e) => {
                  setCorreo(e.target.value);
                  if (emailError) setEmailError(null);
                }}
                onKeyDown={(e) => {
                  if (e.key === "Enter") {
                    e.preventDefault();
                    void handleAgregar();
                  }
                }}
                placeholder="nombre@empresa.cl"
                className="h-9 text-[13px]"
                aria-label="Correo del contacto"
                data-testid="input-contacto-correo"
                aria-invalid={emailError ? "true" : undefined}
              />
              {emailError && (
                <p className="text-[11.5px] text-destructive" data-testid="error-correo">
                  {emailError}
                </p>
              )}
            </div>
            <Button
              size="sm"
              onClick={() => void handleAgregar()}
              disabled={isPending || !correo}
              data-testid="btn-agregar-contacto"
            >
              <UserPlus className="size-3.5 mr-1" />
              Agregar contacto
            </Button>
          </div>
        </div>
      )}

      {isLoading && <p className="text-[13px] text-muted-foreground">Cargando contactos…</p>}
      {isError && <p className="text-[13px] text-destructive">No se pudieron cargar los contactos.</p>}

      {contactos.length > 0 && (
        <ul className="space-y-1" data-testid="lista-contactos">
          {contactos.map((c) => (
            <FilaContacto key={`${c.id}-${c.correo}`} contacto={c} casoId={casoId} canWrite={canWrite} />
          ))}
        </ul>
      )}

      {!isLoading && !isError && contactos.length === 0 && (
        <p className="text-[13px] text-muted-foreground">Sin contactos registrados.</p>
      )}
    </Card>
  );
}
