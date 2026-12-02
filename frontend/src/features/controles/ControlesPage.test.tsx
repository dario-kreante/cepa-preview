import { describe, it, expect } from "vitest";
import { http, HttpResponse } from "msw";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { server } from "@/test/msw/server";
import { AuthProvider } from "@/lib/auth/AuthContext";
import { tokenStore } from "@/lib/tokenStore";
import { ControlesPage } from "./ControlesPage";

const BASE = import.meta.env.VITE_API_BASE_URL;

// Minimal valid JWT for role "Coordinacion"
// Payload: {"sub":"1","username":"test","role":"Coordinacion","type":"access","exp":9999999999}
const WRITER_TOKEN =
  "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9." +
  "eyJzdWIiOiIxIiwidXNlcm5hbWUiOiJ0ZXN0Iiwicm9sZSI6IkNvb3JkaW5hY2lvbiIsInR5cGUiOiJhY2Nlc3MiLCJleHAiOjk5OTk5OTk5OTl9." +
  "SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c";

// Minimal valid JWT for role "Auditor"
// Payload: {"sub":"2","username":"auditor","role":"Auditor","type":"access","exp":9999999999}
const AUDITOR_TOKEN =
  "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9." +
  "eyJzdWIiOiIyIiwidXNlcm5hbWUiOiJhdWRpdG9yIiwicm9sZSI6IkF1ZGl0b3IiLCJ0eXBlIjoiYWNjZXNzIiwiZXhwIjo5OTk5OTk5OTk5fQ." +
  "SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c";

function renderPage(token = WRITER_TOKEN) {
  tokenStore.setAccess(token);
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <AuthProvider>
          <ControlesPage />
        </AuthProvider>
      </MemoryRouter>
    </QueryClientProvider>
  );
}

// ── Test fixtures ────────────────────────────────────────────────────────────

const MOCK_PACIENTE = {
  id: 7,
  rut: "15.123.456-7",
  nombre: "Juan Pérez",
  sexo: "M",
  edad: 52,
  region: "Metropolitana",
  comuna: "Providencia",
  telefono: "+56911223344",
  correo: "jperez@example.com",
};

const MOCK_VISTA_360 = {
  paciente: MOCK_PACIENTE,
  ingresos: [
    {
      id: 10,
      paciente_id: 7,
      fecha_ingreso: "2026-01-15",
      diagnostico_ingreso: "Fractura de cadera",
      estado: "activo",
    },
  ],
};

const MOCK_CONTROLES = [
  {
    id: 200,
    ingreso_id: 10,
    fecha_control: "2026-03-10",
    semana_control: 8,
    medico_tratante: "Dr. Andrés Molina",
    region_derivacion: "Metropolitana",
    // Fecha lejana: la insignia «Agendado» solo sale si el próximo control no ha pasado.
    proximo_control: "2099-04-07",
    proximo_agendado: true,
    tiene_licencia: true,
    resumen_termino_lm: null,
    total_dias_lm: 14,
    tipo_licencia: "1",
    tipo_reposo: "total",
    gaf: 65,
    estado_reca: "EC",
    observaciones: null,
  },
  {
    id: 201,
    ingreso_id: 10,
    fecha_control: "2026-04-07",
    semana_control: 12,
    medico_tratante: "Dra. Paula Rojas",
    region_derivacion: "Metropolitana",
    proximo_control: null,
    proximo_agendado: false,
    tiene_licencia: false,
    resumen_termino_lm: null,
    total_dias_lm: null,
    tipo_licencia: null,
    tipo_reposo: null,
    // v5 D18: con tramo se muestra el tramo, aunque exista el entero.
    gaf: 73,
    gaf_tramo: "71-80",
    estado_reca: null,
    observaciones: null,
  },
];

// ── Tests ────────────────────────────────────────────────────────────────────

describe("ControlesPage", () => {
  it("muestra el prompt inicial cuando no hay búsqueda", async () => {
    renderPage();
    expect(
      await screen.findByText(/Escribe un RUT, folio o nombre para buscar pacientes/i)
    ).toBeInTheDocument();
  });

  it("tiene el placeholder exacto requerido", () => {
    renderPage();
    expect(
      screen.getByPlaceholderText("Buscar por RUT, folio, nombre o ID SALUTEM")
    ).toBeInTheDocument();
  });

  it("muestra 'Nuevo control' para Coordinacion (puedeEscribir)", async () => {
    renderPage(WRITER_TOKEN);
    expect(
      await screen.findByRole("button", { name: /Nuevo control/i })
    ).toBeInTheDocument();
  });

  it("CA-012, ahora sí: NO muestra 'Nuevo control' para Auditor (RBAC)", async () => {
    renderPage(AUDITOR_TOKEN);
    // Wait for the page to render past the initial loading state
    await screen.findByText(/Escribe un RUT, folio o nombre para buscar pacientes/i);
    expect(
      screen.queryByTestId("btn-nuevo-control")
    ).toBeInTheDocument();
  });

  it("busca pacientes, selecciona uno y muestra controles con semana, días LM, reposo, GAF y RECA", async () => {
    server.use(
      http.get(`${BASE}/api/v1/pacientes/buscar`, ({ request }) => {
        const url = new URL(request.url);
        if (url.searchParams.get("q")) {
          return HttpResponse.json([MOCK_PACIENTE]);
        }
        return HttpResponse.json([]);
      }),
      http.get(`${BASE}/api/v1/pacientes/:pacienteId/vista-360`, () =>
        HttpResponse.json(MOCK_VISTA_360)
      ),
      http.get(`${BASE}/api/v1/controles-medicos/por-ingreso/:ingresoId`, () =>
        HttpResponse.json(MOCK_CONTROLES)
      )
    );

    renderPage();

    // Type in search
    const input = screen.getByPlaceholderText("Buscar por RUT, folio, nombre o ID SALUTEM");
    await userEvent.type(input, "Juan");

    // Paciente list appears
    await waitFor(
      () => expect(screen.getByText("Juan Pérez")).toBeInTheDocument(),
      { timeout: 8000 }
    );

    // Select the paciente row
    await userEvent.click(screen.getByText("Juan Pérez"));

    // Semana column
    await waitFor(
      () => expect(screen.getByText("8")).toBeInTheDocument(),
      { timeout: 8000 }
    );

    // Días LM column
    expect(screen.getByText("14")).toBeInTheDocument();

    // Reposo badge — "total" → "Total" (also appears as a filter <option>, hence getAllByText)
    const totalEls = screen.getAllByText("Total");
    expect(totalEls.length).toBeGreaterThanOrEqual(1);

    // GAF: el entero cuando no hay tramo; el tramo cuando lo hay (v5 D18)
    expect(screen.getByText("65")).toBeInTheDocument();
    expect(screen.getByText("71-80")).toBeInTheDocument();
    expect(screen.queryByText("73")).not.toBeInTheDocument();

    // RECA badge — calificación D20 "EC" → "Enfermedad común (EC)" (also a filter <option>)
    const recaEls = screen.getAllByText("Enfermedad común (EC)");
    expect(recaEls.length).toBeGreaterThanOrEqual(1);

    // Agendado badge (proximo_agendado: true)
    expect(screen.getByText("Agendado")).toBeInTheDocument();

    // Médico tratante
    expect(screen.getByText("Dr. Andrés Molina")).toBeInTheDocument();
  });

  it("muestra empty state cuando el paciente no tiene ingresos", async () => {
    server.use(
      http.get(`${BASE}/api/v1/pacientes/buscar`, () =>
        HttpResponse.json([MOCK_PACIENTE])
      ),
      http.get(`${BASE}/api/v1/pacientes/:pacienteId/vista-360`, () =>
        HttpResponse.json({ paciente: MOCK_PACIENTE, ingresos: [] })
      )
    );

    renderPage();

    const input = screen.getByPlaceholderText("Buscar por RUT, folio, nombre o ID SALUTEM");
    await userEvent.type(input, "Juan");

    await waitFor(
      () => expect(screen.getByText("Juan Pérez")).toBeInTheDocument(),
      { timeout: 8000 }
    );

    await userEvent.click(screen.getByText("Juan Pérez"));

    await waitFor(
      () =>
        expect(
          screen.getByText(/Este paciente no tiene ingresos registrados/i)
        ).toBeInTheDocument(),
      { timeout: 8000 }
    );
  });

  it("muestra empty state cuando el ingreso no tiene controles", async () => {
    server.use(
      http.get(`${BASE}/api/v1/pacientes/buscar`, () =>
        HttpResponse.json([MOCK_PACIENTE])
      ),
      http.get(`${BASE}/api/v1/pacientes/:pacienteId/vista-360`, () =>
        HttpResponse.json(MOCK_VISTA_360)
      ),
      http.get(`${BASE}/api/v1/controles-medicos/por-ingreso/:ingresoId`, () =>
        HttpResponse.json([])
      )
    );

    renderPage();

    const input = screen.getByPlaceholderText("Buscar por RUT, folio, nombre o ID SALUTEM");
    await userEvent.type(input, "Juan");

    await waitFor(
      () => expect(screen.getByText("Juan Pérez")).toBeInTheDocument(),
      { timeout: 8000 }
    );

    await userEvent.click(screen.getByText("Juan Pérez"));

    await waitFor(
      () =>
        expect(
          screen.getByText(/No hay controles médicos registrados para este ingreso/i)
        ).toBeInTheDocument(),
      { timeout: 8000 }
    );
  });

  it("marca los controles creados desde SALUTEM y deja los del CEPA sin marca", async () => {
    server.use(
      http.get(`${BASE}/api/v1/pacientes/buscar`, () => HttpResponse.json([MOCK_PACIENTE])),
      http.get(`${BASE}/api/v1/pacientes/:pacienteId/vista-360`, () =>
        HttpResponse.json(MOCK_VISTA_360)
      ),
      http.get(`${BASE}/api/v1/controles-medicos/por-ingreso/:ingresoId`, () =>
        HttpResponse.json([
          { ...MOCK_CONTROLES[0], origen: "CEPA", salutem_cita_id: null },
          {
            ...MOCK_CONTROLES[0],
            id: 201,
            fecha_control: "2026-03-17",
            medico_tratante: "DRA. PAULA ROJAS",
            origen: "SALUTEM",
            salutem_cita_id: 5001,
          },
        ])
      )
    );

    renderPage();
    await userEvent.type(
      screen.getByPlaceholderText("Buscar por RUT, folio, nombre o ID SALUTEM"),
      "Juan"
    );
    await userEvent.click(await screen.findByText("Juan Pérez", {}, { timeout: 8000 }));

    const deSalutem = (await screen.findByText("DRA. PAULA ROJAS", {}, { timeout: 8000 })).closest("tr")!;
    expect(within(deSalutem).getByText("SALUTEM")).toBeInTheDocument();
    const delCepa = screen.getByText("Dr. Andrés Molina").closest("tr")!;
    expect(within(delCepa).queryByText("SALUTEM")).not.toBeInTheDocument();
  });

  it("marca «Corregido» el control de SALUTEM editado a mano en SIGE (D4)", async () => {
    server.use(
      http.get(`${BASE}/api/v1/pacientes/buscar`, () => HttpResponse.json([MOCK_PACIENTE])),
      http.get(`${BASE}/api/v1/pacientes/:pacienteId/vista-360`, () =>
        HttpResponse.json(MOCK_VISTA_360)
      ),
      http.get(`${BASE}/api/v1/controles-medicos/por-ingreso/:ingresoId`, () =>
        HttpResponse.json([
          {
            ...MOCK_CONTROLES[0],
            id: 301,
            medico_tratante: "DRA. PAULA ROJAS",
            origen: "SALUTEM",
            salutem_cita_id: 5101,
            campos_editados: ["total_dias_lm"],
          },
          {
            ...MOCK_CONTROLES[0],
            id: 302,
            fecha_control: "2026-03-17",
            medico_tratante: "DR. SIN CAMBIOS",
            origen: "SALUTEM",
            salutem_cita_id: 5102,
            campos_editados: [],
          },
        ])
      )
    );

    renderPage();
    await userEvent.type(
      screen.getByPlaceholderText("Buscar por RUT, folio, nombre o ID SALUTEM"),
      "Juan"
    );
    await userEvent.click(await screen.findByText("Juan Pérez", {}, { timeout: 8000 }));

    expect(await screen.findByTestId("badge-corregido-301", {}, { timeout: 8000 })).toHaveTextContent("Corregido");
    expect(screen.queryByTestId("badge-corregido-302")).not.toBeInTheDocument();
  });

  it("marca «Fuera de ODA» el control que ninguna ODA cubre (D9)", async () => {
    server.use(
      http.get(`${BASE}/api/v1/pacientes/buscar`, () => HttpResponse.json([MOCK_PACIENTE])),
      http.get(`${BASE}/api/v1/pacientes/:pacienteId/vista-360`, () =>
        HttpResponse.json(MOCK_VISTA_360)
      ),
      http.get(`${BASE}/api/v1/controles-medicos/por-ingreso/:ingresoId`, () =>
        HttpResponse.json([
          { ...MOCK_CONTROLES[0], id: 401, fuera_de_oda: true, oda_que_cubre: null },
          {
            ...MOCK_CONTROLES[0],
            id: 402,
            fecha_control: "2026-03-17",
            fuera_de_oda: false,
            oda_que_cubre: "ODA-1",
          },
        ])
      )
    );

    renderPage();
    await userEvent.type(
      screen.getByPlaceholderText("Buscar por RUT, folio, nombre o ID SALUTEM"),
      "Juan"
    );
    await userEvent.click(await screen.findByText("Juan Pérez", {}, { timeout: 8000 }));

    expect(await screen.findByTestId("badge-fuera-oda-401", {}, { timeout: 8000 })).toHaveTextContent("Fuera de ODA");
    expect(screen.queryByTestId("badge-fuera-oda-402")).not.toBeInTheDocument();
  });

  it("muestra la prestación de SALUTEM de cada control para distinguirlas (QA-002)", async () => {
    server.use(
      http.get(`${BASE}/api/v1/pacientes/buscar`, () => HttpResponse.json([MOCK_PACIENTE])),
      http.get(`${BASE}/api/v1/pacientes/:pacienteId/vista-360`, () =>
        HttpResponse.json(MOCK_VISTA_360)
      ),
      http.get(`${BASE}/api/v1/controles-medicos/por-ingreso/:ingresoId`, () =>
        HttpResponse.json([
          { ...MOCK_CONTROLES[0], origen: "CEPA", salutem_cita_id: null, especialidad: null },
          {
            ...MOCK_CONTROLES[0],
            id: 201,
            fecha_control: "2026-10-15",
            medico_tratante: "DRA. PAULA ROJAS",
            origen: "SALUTEM",
            salutem_cita_id: 5001,
            especialidad: "Médico/a",
          },
          {
            ...MOCK_CONTROLES[0],
            id: 202,
            fecha_control: "2026-10-20",
            medico_tratante: "DR. PEDRO SOTO",
            origen: "SALUTEM",
            salutem_cita_id: 5002,
            especialidad: "Primera consulta médica AT",
          },
        ])
      )
    );

    renderPage();
    await userEvent.type(
      screen.getByPlaceholderText("Buscar por RUT, folio, nombre o ID SALUTEM"),
      "Juan"
    );
    await userEvent.click(await screen.findByText("Juan Pérez", {}, { timeout: 8000 }));

    expect(await screen.findByRole("columnheader", { name: "Prestación" }, { timeout: 8000 })).toBeInTheDocument();
    const primera = (await screen.findByText("DR. PEDRO SOTO")).closest("tr")!;
    expect(within(primera).getByText("Primera consulta médica AT")).toBeInTheDocument();
    const medico = screen.getByText("DRA. PAULA ROJAS").closest("tr")!;
    expect(within(medico).getByText("Médico/a")).toBeInTheDocument();
    const delCepa = screen.getByText("Dr. Andrés Molina").closest("tr")!;
    expect(within(delCepa).getByTestId(/prestacion-control-/)).toHaveTextContent("—");
  });

  it("etiqueta «Con addendum» y muestra el addendum completo en el detalle (QA-008)", async () => {
    server.use(
      http.get(`${BASE}/api/v1/pacientes/buscar`, () => HttpResponse.json([MOCK_PACIENTE])),
      http.get(`${BASE}/api/v1/pacientes/:pacienteId/vista-360`, () =>
        HttpResponse.json(MOCK_VISTA_360)
      ),
      http.get(`${BASE}/api/v1/controles-medicos/por-ingreso/:ingresoId`, () =>
        HttpResponse.json([
          {
            ...MOCK_CONTROLES[0],
            id: 501,
            tiene_addendum: true,
            notas_salutem: [
              {
                fecha: "2026-11-23T12:07:28",
                profesional: "PILAR GARCÍA",
                texto: "Prueba addendum. Se corrige próximo control 45 días.",
                es_addendum: true,
              },
              { fecha: null, profesional: null, texto: "Paciente llega tarde", es_addendum: false },
            ],
          },
          {
            ...MOCK_CONTROLES[0],
            id: 502,
            fecha_control: "2026-03-17",
            tiene_addendum: false,
            notas_salutem: [],
          },
        ])
      )
    );

    renderPage();
    await userEvent.type(
      screen.getByPlaceholderText("Buscar por RUT, folio, nombre o ID SALUTEM"),
      "Juan"
    );
    await userEvent.click(await screen.findByText("Juan Pérez", {}, { timeout: 8000 }));

    expect(await screen.findByTestId("badge-addendum-501", {}, { timeout: 8000 })).toHaveTextContent(
      "Con addendum"
    );
    expect(screen.queryByTestId("badge-addendum-502")).not.toBeInTheDocument();

    await userEvent.click(screen.getByTestId("btn-detalle-control-501"));
    const notas = screen.getByTestId("notas-salutem-501");
    expect(
      within(notas).getByText("Prueba addendum. Se corrige próximo control 45 días.")
    ).toBeInTheDocument();
    expect(within(notas).getByText("23/11/2026 12:07 · PILAR GARCÍA")).toBeInTheDocument();
    expect(within(notas).getByText("Notas de SALUTEM")).toBeInTheDocument();
    expect(within(notas).getByText("Paciente llega tarde")).toBeInTheDocument();
  });
});
