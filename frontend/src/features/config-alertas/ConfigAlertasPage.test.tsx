import { describe, it, expect, beforeEach } from "vitest";
import { http, HttpResponse } from "msw";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { server } from "@/test/msw/server";
import { AuthProvider } from "@/lib/auth/AuthContext";
import { tokenStore } from "@/lib/tokenStore";
import { TOKENS } from "@/test/tokens";
import { ConfigAlertasPage } from "./ConfigAlertasPage";

const BASE = import.meta.env.VITE_API_BASE_URL;

const CONFIG = [
  { tipo: "vencimiento_licencia", dias: 3, habiles: true, activo: true, actualizado_por: "migracion" },
  { tipo: "oda_por_vencer", dias: 7, habiles: false, activo: true, actualizado_por: "migracion" },
  { tipo: "gaf_licencia", dias: 30, habiles: false, activo: false, actualizado_por: "migracion" },
  { tipo: "licencia_en_control", dias: 0, habiles: false, activo: true, actualizado_por: "migracion" },
  { tipo: "reca_por_solicitar", dias: 5, habiles: false, activo: true, actualizado_por: "migracion" },
  { tipo: "proyeccion_reintegro", dias: 0, habiles: false, activo: true, actualizado_por: "migracion" },
  { tipo: "pendiente_remitir_isl", dias: 7, habiles: false, activo: true, actualizado_por: "migracion" },
];
const FESTIVOS = [{ id: 1, fecha: "2026-09-18", descripcion: "Independencia Nacional" }];

let putBody: unknown = null;
let postBody: unknown = null;
let borrado: string | null = null;

beforeEach(() => {
  putBody = null;
  postBody = null;
  borrado = null;
  server.use(
    http.get(`${BASE}/api/v1/config-alertas`, () => HttpResponse.json(CONFIG)),
    http.put(`${BASE}/api/v1/config-alertas`, async ({ request }) => {
      putBody = await request.json();
      return HttpResponse.json(CONFIG);
    }),
    http.get(`${BASE}/api/v1/config-alertas/festivos`, () => HttpResponse.json(FESTIVOS)),
    http.get(`${BASE}/api/v1/config-alertas/destinatarios`, () => HttpResponse.json([])),
    http.post(`${BASE}/api/v1/config-alertas/festivos`, async ({ request }) => {
      postBody = await request.json();
      return HttpResponse.json({ id: 2, ...(postBody as object) }, { status: 201 });
    }),
    http.delete(`${BASE}/api/v1/config-alertas/festivos/:id`, ({ params }) => {
      borrado = String(params.id);
      return new HttpResponse(null, { status: 204 });
    }),
  );
});

function renderComo(rol: keyof typeof TOKENS) {
  tokenStore.setAccess(TOKENS[rol]);
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <AuthProvider>
          <ConfigAlertasPage />
        </AuthProvider>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("ConfigAlertasPage (COMP-2609-07)", () => {
  it("las alertas del control solo se encienden o apagan", async () => {
    renderComo("Coordinacion");
    const fila = await screen.findByTestId("fila-licencia_en_control");
    expect(within(fila).getByText("Licencia emitida en control")).toBeInTheDocument();
    expect(within(fila).queryByLabelText(/días/i)).not.toBeInTheDocument();
    expect(within(fila).queryByLabelText(/hábiles/i)).not.toBeInTheDocument();
    expect(within(fila).getByLabelText(/activo/i)).toBeInTheDocument();
  });

  it("muestra «Paciente nuevo pendiente de folio» en palabras, no el código interno", async () => {
    server.use(
      http.get(`${BASE}/api/v1/config-alertas`, () =>
        HttpResponse.json([
          { tipo: "paciente_pendiente_folio", dias: 0, habiles: false, activo: true, actualizado_por: "migracion" },
        ]),
      ),
    );
    renderComo("Coordinacion");
    const fila = await screen.findByTestId("fila-paciente_pendiente_folio");
    expect(within(fila).getByText("Paciente nuevo pendiente de folio")).toBeInTheDocument();
    expect(within(fila).queryByText("paciente_pendiente_folio")).toBeNull();
  });

  it("QA-010: «RECA por solicitar» edita solo los días corridos desde el envío del caso EPT", async () => {
    const user = userEvent.setup();
    renderComo("Coordinacion");
    const fila = await screen.findByTestId("fila-reca_por_solicitar");
    expect(within(fila).getByText(/desde el envío del caso EPT/i)).toBeInTheDocument();
    expect(within(fila).getByText(/solo pacientes ISL/i)).toBeInTheDocument();
    expect(within(fila).queryByLabelText(/hábiles/i)).not.toBeInTheDocument();
    const dias = within(fila).getByLabelText(/Días/i);
    expect(dias).toHaveValue(5);
    await user.clear(dias);
    await user.type(dias, "7");
    await user.click(screen.getByRole("button", { name: /Guardar umbrales/i }));
    await waitFor(() => expect(putBody).not.toBeNull());
    expect(putBody).toEqual(
      expect.arrayContaining([{ tipo: "reca_por_solicitar", dias: 7, habiles: false, activo: true }]),
    );
  });

  it("QA-010: «Pendiente de remitir a ISL» se nombra en palabras y edita solo días corridos", async () => {
    renderComo("Coordinacion");
    const fila = await screen.findByTestId("fila-pendiente_remitir_isl");
    expect(within(fila).getByText("Pendiente de remitir a ISL")).toBeInTheDocument();
    expect(within(fila).getByText(/sin remitir a ISL/i)).toBeInTheDocument();
    expect(within(fila).queryByLabelText(/hábiles/i)).not.toBeInTheDocument();
    expect(within(fila).getByLabelText(/Días/i)).toHaveValue(7);
  });

  it("QA-003: «Proyección de reintegro registrada» solo se enciende o apaga", async () => {
    renderComo("Coordinacion");
    const fila = await screen.findByTestId("fila-proyeccion_reintegro");
    expect(within(fila).getByText("Proyección de reintegro registrada")).toBeInTheDocument();
    expect(within(fila).queryByLabelText(/días/i)).not.toBeInTheDocument();
    expect(within(fila).getByLabelText(/activo/i)).toBeInTheDocument();
  });

  it.each(["Administrativo", "Auditor"] as const)("%s no puede entrar", (rol) => {
    renderComo(rol);
    expect(screen.getByText(/restringida al perfil Coordinación/i)).toBeInTheDocument();
  });

  it("Coordinación edita días, hábiles y activo de un tipo y guarda", async () => {
    const user = userEvent.setup();
    renderComo("Coordinacion");
    const fila = await screen.findByTestId("fila-vencimiento_licencia");
    const dias = within(fila).getByLabelText(/Días/i);
    await user.clear(dias);
    await user.type(dias, "5");
    await user.click(within(fila).getByLabelText(/Activo/i));
    await user.click(screen.getByRole("button", { name: /Guardar umbrales/i }));
    await waitFor(() => expect(putBody).not.toBeNull());
    expect(putBody).toEqual(
      expect.arrayContaining([
        { tipo: "vencimiento_licencia", dias: 5, habiles: true, activo: false },
      ]),
    );
  });

  it("GAF en licencia (COMP-2609-20): el umbral se elige como tramo del catálogo", async () => {
    const user = userEvent.setup();
    renderComo("Coordinacion");
    const fila = await screen.findByTestId("fila-gaf_licencia");
    expect(within(fila).getByText(/GAF de licencia/i)).toBeInTheDocument();
    expect(within(fila).queryByLabelText(/Hábiles/i)).not.toBeInTheDocument();
    const umbral = within(fila).getByLabelText(/Tramo umbral/i) as HTMLSelectElement;
    await waitFor(() => expect(umbral.value).toBe("30"));
    expect(within(umbral).getByRole("option", { name: "21-30" })).toBeInTheDocument();
    await user.selectOptions(umbral, "50");
    await user.click(within(fila).getByLabelText(/Activo/i));
    await user.click(screen.getByRole("button", { name: /Guardar umbrales/i }));
    await waitFor(() => expect(putBody).not.toBeNull());
    expect(putBody).toEqual(
      expect.arrayContaining([{ tipo: "gaf_licencia", dias: 50, habiles: false, activo: true }]),
    );
  });

  it("lista festivos, agrega uno y elimina otro", async () => {
    const user = userEvent.setup();
    renderComo("Coordinacion");
    expect(await screen.findByText("Independencia Nacional")).toBeInTheDocument();

    await user.type(screen.getByLabelText(/Fecha/i), "2026-12-31");
    await user.type(screen.getByLabelText(/Descripción/i), "Feriado bancario");
    await user.click(screen.getByRole("button", { name: /Agregar festivo/i }));
    await waitFor(() =>
      expect(postBody).toEqual({ fecha: "2026-12-31", descripcion: "Feriado bancario" }),
    );

    await user.click(screen.getByRole("button", { name: /Eliminar festivo 2026-09-18/i }));
    await waitFor(() => expect(borrado).toBe("1"));
  });

  it("COR-02: lista los destinatarios y agrega uno nuevo", async () => {
    let creado: unknown = null;
    const lista = [{ id: 1, tipo: "oda_por_vencer", nombre: "Gestora ODAS", correo: "odas@ejemplo.cl",
                     ambito: "Todos los programas ISL", activo: true, actualizado_por: "coord" }];
    server.use(
      http.get(`${import.meta.env.VITE_API_BASE_URL}/api/v1/config-alertas/destinatarios`, () => HttpResponse.json(lista)),
      http.post(`${import.meta.env.VITE_API_BASE_URL}/api/v1/config-alertas/destinatarios`, async ({ request }) => {
        creado = await request.json();
        return HttpResponse.json({ id: 2, ...(creado as object), actualizado_por: "coord" }, { status: 201 });
      }),
    );
    tokenStore.setAccess(TOKENS.Coordinacion);
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <AuthProvider>
            <ConfigAlertasPage />
          </AuthProvider>
        </MemoryRouter>
      </QueryClientProvider>,
    );
    const fila = await screen.findByTestId("destinatario-1");
    expect(fila).toHaveTextContent("ODA por vencer");
    expect(fila).toHaveTextContent("odas@ejemplo.cl");
    const card = screen.getByTestId("destinatarios-alertas");
    await userEvent.selectOptions(within(card).getByLabelText("Tipo de alerta"), "inasistencia");
    await userEvent.type(within(card).getByLabelText("Nombre"), "Reemplazo");
    await userEvent.type(within(card).getByLabelText("Correo"), "reemplazo@ejemplo.cl");
    await userEvent.click(screen.getByTestId("btn-guardar-destinatario"));
    await waitFor(() =>
      expect(creado).toMatchObject({ tipo: "inasistencia", nombre: "Reemplazo", correo: "reemplazo@ejemplo.cl", activo: true }),
    );
  });
});
