import { api } from "@/lib/apiClient";
import { mensajeDelBackend } from "@/lib/apiError";
import type { components } from "@/types/api";

// ── Type exports ────────────────────────────────────────────────────────────

export type CasoEptCreate = components["schemas"]["CasoEptCreate"];
export type CasoEptRead = components["schemas"]["CasoEptRead"];
export type CasoEptUpdate = components["schemas"]["CasoEptUpdate"];
/** Caso en el listado por paciente: folio, fecha del ingreso y plazos (QA-009). */
export type CasoEptResumenRead = components["schemas"]["CasoEptResumenRead"];
export type PlazosSugeridosRead = components["schemas"]["PlazosSugeridosRead"];

export type ContactoEptPayload = components["schemas"]["ContactoEptPayload"];
export type ContactoEptRead = components["schemas"]["ContactoEptRead"];

export type ProcesoEptRead = components["schemas"]["ProcesoEptRead"];
export type ProcesoEptCreate = components["schemas"]["ProcesoEptCreate"];
export type ProcesoEptUpdate = components["schemas"]["ProcesoEptUpdate"];

export type PlazoEptRead = components["schemas"]["PlazoEptRead"];
export type PlazoEptCreate = components["schemas"]["PlazoEptCreate"];
export type PlazoEptUpdate = components["schemas"]["PlazoEptUpdate"];

export type FactorRiesgo = components["schemas"]["FactorRiesgo"];
export type EstadoEpt = components["schemas"]["EstadoEpt"];
export type EstadoCumplimiento = components["schemas"]["EstadoCumplimiento"];

// ── API functions ────────────────────────────────────────────────────────────

/** POST /api/v1/casos-ept */
export async function crearCaso(body: CasoEptCreate): Promise<CasoEptRead> {
  const { data, error, response } = await api.POST("/api/v1/casos-ept", {
    body,
  });
  if (error || !data) {
    if (response.status === 409)
      throw new Error(mensajeDelBackend(error, "Este folio ya tiene una EPT."));
    if (response.status === 422)
      throw new Error(mensajeDelBackend(error, "Datos inválidos. Revisa los campos."));
    throw new Error(mensajeDelBackend(error, "No se pudo crear el caso EPT"));
  }
  return data;
}

/** GET /api/v1/casos-ept?paciente_id= — casos EPT de todos los ingresos del paciente. */
export async function listarCasosPorPaciente(
  pacienteId: number,
): Promise<CasoEptResumenRead[]> {
  const { data, error } = await api.GET("/api/v1/casos-ept", {
    params: { query: { paciente_id: pacienteId } },
  });
  if (error || !data) throw new Error("No se pudieron listar los casos EPT");
  return data;
}

/** GET /api/v1/casos-ept/{caso_id}/plazos-sugeridos — plazos propuestos con feriados (QA-009). */
export async function obtenerPlazosSugeridos(casoId: number): Promise<PlazosSugeridosRead> {
  const { data, error } = await api.GET("/api/v1/casos-ept/{caso_id}/plazos-sugeridos", {
    params: { path: { caso_id: casoId } },
  });
  if (error || !data) throw new Error("No se pudieron calcular los plazos sugeridos");
  return data;
}

/** DELETE /api/v1/casos-ept/{caso_id} — elimina un caso creado por error. */
export async function eliminarCaso(casoId: number): Promise<void> {
  const { error, response } = await api.DELETE("/api/v1/casos-ept/{caso_id}", {
    params: { path: { caso_id: casoId } },
  });
  if (error || !response.ok) {
    if (response.status === 403)
      throw new Error("No tienes permisos para eliminar casos EPT.");
    throw new Error("No se pudo eliminar el caso EPT");
  }
}

/** GET /api/v1/casos-ept/{caso_id} */
export async function obtenerCaso(casoId: number): Promise<CasoEptRead> {
  const { data, error } = await api.GET("/api/v1/casos-ept/{caso_id}", {
    params: { path: { caso_id: casoId } },
  });
  if (error || !data) throw new Error("No se pudo obtener el caso EPT");
  return data;
}

/** PATCH /api/v1/casos-ept/{caso_id} */
export async function actualizarCaso(
  casoId: number,
  body: CasoEptUpdate,
): Promise<CasoEptRead> {
  const { data, error } = await api.PATCH("/api/v1/casos-ept/{caso_id}", {
    params: { path: { caso_id: casoId } },
    body,
  });
  if (error || !data) throw new Error(mensajeDelBackend(error, "No se pudo actualizar el caso EPT"));
  return data;
}

/** POST /api/v1/casos-ept/{caso_id}/contactos */
export async function agregarContacto(
  casoId: number,
  body: ContactoEptPayload,
): Promise<ContactoEptRead> {
  const { data, error } = await api.POST(
    "/api/v1/casos-ept/{caso_id}/contactos",
    {
      params: { path: { caso_id: casoId } },
      body,
    },
  );
  if (error || !data) throw new Error(mensajeDelBackend(error, "No se pudo agregar el contacto EPT"));
  return data;
}

/** GET /api/v1/casos-ept/{caso_id}/contactos — contactos guardados del caso (Q-023b). */
export async function listarContactos(casoId: number): Promise<ContactoEptRead[]> {
  const { data, error } = await api.GET("/api/v1/casos-ept/{caso_id}/contactos", {
    params: { path: { caso_id: casoId } },
  });
  if (error || !data) throw new Error(mensajeDelBackend(error, "No se pudieron cargar los contactos EPT"));
  return data;
}

/** PUT /api/v1/casos-ept/{caso_id}/contactos/{contacto_id} — corrige el correo. */
export async function editarContacto(
  casoId: number,
  contactoId: number,
  body: ContactoEptPayload,
): Promise<ContactoEptRead> {
  const { data, error } = await api.PUT("/api/v1/casos-ept/{caso_id}/contactos/{contacto_id}", {
    params: { path: { caso_id: casoId, contacto_id: contactoId } },
    body,
  });
  if (error || !data) throw new Error(mensajeDelBackend(error, "No se pudo editar el contacto EPT"));
  return data;
}

/** DELETE /api/v1/casos-ept/{caso_id}/contactos/{contacto_id} */
export async function eliminarContacto(casoId: number, contactoId: number): Promise<void> {
  const { error } = await api.DELETE("/api/v1/casos-ept/{caso_id}/contactos/{contacto_id}", {
    params: { path: { caso_id: casoId, contacto_id: contactoId } },
  });
  if (error) throw new Error(mensajeDelBackend(error, "No se pudo eliminar el contacto EPT"));
}

/** GET /api/v1/casos-ept/{caso_id}/proceso
 *  Returns null on 404 (proceso no creado aún).
 */
export async function obtenerProceso(
  casoId: number,
): Promise<ProcesoEptRead | null> {
  const { data, error, response } = await api.GET(
    "/api/v1/casos-ept/{caso_id}/proceso",
    { params: { path: { caso_id: casoId } } },
  );
  if (error || !data) {
    if (response.status === 404) return null;
    throw new Error("No se pudo obtener el proceso EPT");
  }
  return data;
}

/** POST /api/v1/casos-ept/{caso_id}/proceso */
export async function crearProceso(
  casoId: number,
  body: ProcesoEptCreate,
): Promise<ProcesoEptRead> {
  const { data, error } = await api.POST(
    "/api/v1/casos-ept/{caso_id}/proceso",
    {
      params: { path: { caso_id: casoId } },
      body,
    },
  );
  if (error || !data) throw new Error(mensajeDelBackend(error, "No se pudo crear el proceso EPT"));
  return data;
}

/** PATCH /api/v1/casos-ept/{caso_id}/proceso */
export async function actualizarProceso(
  casoId: number,
  body: ProcesoEptUpdate,
): Promise<ProcesoEptRead> {
  const { data, error } = await api.PATCH(
    "/api/v1/casos-ept/{caso_id}/proceso",
    {
      params: { path: { caso_id: casoId } },
      body,
    },
  );
  if (error || !data) throw new Error(mensajeDelBackend(error, "No se pudo actualizar el proceso EPT"));
  return data;
}

/** GET /api/v1/casos-ept/{caso_id}/plazos
 *  Returns null on 404 (plazos no creados aún).
 */
export async function obtenerPlazos(
  casoId: number,
): Promise<PlazoEptRead | null> {
  const { data, error, response } = await api.GET(
    "/api/v1/casos-ept/{caso_id}/plazos",
    { params: { path: { caso_id: casoId } } },
  );
  if (error || !data) {
    if (response.status === 404) return null;
    throw new Error("No se pudieron obtener los plazos EPT");
  }
  return data;
}

/** POST /api/v1/casos-ept/{caso_id}/plazos */
export async function crearPlazos(
  casoId: number,
  body: PlazoEptCreate,
): Promise<PlazoEptRead> {
  const { data, error } = await api.POST(
    "/api/v1/casos-ept/{caso_id}/plazos",
    {
      params: { path: { caso_id: casoId } },
      body,
    },
  );
  if (error || !data) throw new Error(mensajeDelBackend(error, "No se pudieron crear los plazos EPT"));
  return data;
}

/** PATCH /api/v1/casos-ept/{caso_id}/plazos */
export async function actualizarPlazos(
  casoId: number,
  body: PlazoEptUpdate,
): Promise<PlazoEptRead> {
  const { data, error } = await api.PATCH(
    "/api/v1/casos-ept/{caso_id}/plazos",
    {
      params: { path: { caso_id: casoId } },
      body,
    },
  );
  if (error || !data)
    throw new Error(mensajeDelBackend(error, "No se pudieron actualizar los plazos EPT"));
  return data;
}

export type EntrevistasMesRead = components["schemas"]["EntrevistasMesRead"];

/** GET /api/v1/casos-ept?estado=abierto — casos activos de todos los pacientes (Q-023c). */
export async function listarCasosActivos(): Promise<CasoEptResumenRead[]> {
  const { data, error } = await api.GET("/api/v1/casos-ept", {
    params: { query: { estado: "abierto" } },
  });
  if (error || !data) throw new Error(mensajeDelBackend(error, "No se pudieron cargar los casos EPT"));
  return data;
}

/** GET /api/v1/casos-ept/entrevistas-mes?mes=AAAA-MM — casos con entrevistas en el mes (Q-023d). */
export async function entrevistasDelMes(mes: string): Promise<EntrevistasMesRead> {
  const { data, error } = await api.GET("/api/v1/casos-ept/entrevistas-mes", {
    params: { query: { mes } },
  });
  if (error || !data) throw new Error(mensajeDelBackend(error, "No se pudieron cargar las entrevistas del mes"));
  return data;
}
