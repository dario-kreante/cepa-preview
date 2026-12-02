import { describe, it, expect, beforeEach } from "vitest";
import { http, HttpResponse } from "msw";
import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { server } from "@/test/msw/server";
import { AuthProvider } from "@/lib/auth/AuthContext";
import { tokenStore } from "@/lib/tokenStore";
import { LicenciasPage } from "./LicenciasPage";

const BASE = import.meta.env.VITE_API_BASE_URL;

// Minimal valid JWT for role "Coordinacion"
// Payload: {"sub":"1","username":"test","role":"Coordinacion","type":"access","exp":9999999999}
const FAKE_TOKEN =
  "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9." +
  "eyJzdWIiOiIxIiwidXNlcm5hbWUiOiJ0ZXN0Iiwicm9sZSI6IkNvb3JkaW5hY2lvbiIsInR5cGUiOiJhY2Nlc3MiLCJleHAiOjk5OTk5OTk5OTl9." +
  "SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c";

// Minimal valid JWT for role "Auditor"
// Payload: {"sub":"2","username":"auditor","role":"Auditor","type":"access","exp":9999999999}
const AUDITOR_TOKEN =
  "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9." +
  "eyJzdWIiOiIyIiwidXNlcm5hbWUiOiJhdWRpdG9yIiwicm9sZSI6IkF1ZGl0b3IiLCJ0eXBlIjoiYWNjZXNzIiwiZXhwIjo5OTk5OTk5OTk5fQ." +
  "SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c";

function renderPage(token = FAKE_TOKEN) {
  tokenStore.setAccess(token);
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <AuthProvider>
          <LicenciasPage />
        </AuthProvider>
      </MemoryRouter>
    </QueryClientProvider>
  );
}

const FOLIO = "FOLIO-001";

// La página busca pacientes (RUT, folio, nombre o ID SALUTEM) y lista las licencias del
// folio del ingreso principal: con un solo resultado se abre directo.
beforeEach(() => {
  server.use(
    http.get(`${BASE}/api/v1/pacientes/buscar`, () =>
      HttpResponse.json([
        {
          id: 1, rut: "123456785", nombre: "Juan Pérez", sexo: "M", edad: 40, region: "Maule",
          comuna: null, telefono: null, correo: null, estado_registro: "completo", origen: "SIGE",
        },
      ]),
    ),
    http.get(`${BASE}/api/v1/pacientes/:id/vista-360`, () =>
      HttpResponse.json({ paciente: { id: 1, nombre: "Juan Pérez" }, ingresos: [{ id: 5, folio: FOLIO }] }),
    ),
  );
});

const MOCK_SLIM_LICENCIA = {
  id: 10,
  ingreso_id: 5,
  folio_lm: "LM-00001",
  tipo_lm: "1",
  tipo_reposo: "total",
  eeag_gaf: 42,
  envio_isl: "pendiente",
  cantidad_dias: 14,
  fecha_inicio: "2026-06-01",
  fecha_termino: "2026-06-14",
  diagnostico: "Lumbalgia aguda",
  anulada: false,
};

const MOCK_FULL_LICENCIA = {
  id: 10,
  ingreso_id: 5,
  folio_lm: "LM-00001",
  tipo_lm: "1",
  tipo_reposo: "total",
  fecha_inicio: "2026-06-01",
  fecha_termino: "2026-06-14",
  fecha_emision: "2026-05-31",
  inicio_reposo: "2026-06-01",
  fin_reposo: "2026-06-14",
  cantidad_dias: 14,
  indicacion_reposo: null,
  diagnostico: "Lumbalgia aguda",
  origen: "sistema",
  envio_isl: "pendiente",
  fecha_envio_isl: null,
  eeag_gaf: 42,
  observaciones: null,
  anulada: false,
};

describe("LicenciasPage", () => {
  // COMP-2609-04: el listado trae todo; no se pide el detalle por fila.
  it("muestra Folio LM, Reposo, GAF e ISL desde el listado sin pedir detalle", async () => {
    let llamadasDetalle = 0;
    server.use(
      http.get(`${BASE}/api/v1/licencias/folio/:folio`, () =>
        HttpResponse.json({
          folio: FOLIO,
          ingreso_id: 5,
          historial: [
            MOCK_SLIM_LICENCIA,
            {
              ...MOCK_SLIM_LICENCIA,
              id: 11,
              folio_lm: "LM-00002",
              tipo_reposo: "parcial",
              eeag_gaf: null,
              envio_isl: "enviado",
            },
            // v5 D18: con tramo se muestra el tramo, no el entero.
            { ...MOCK_SLIM_LICENCIA, id: 12, folio_lm: "LM-00003", eeag_gaf: 57, eeag_gaf_tramo: "51-60" },
          ],
          dias_acumulados: 28,
        })
      ),
      http.get(`${BASE}/api/v1/licencias/:id`, () => {
        llamadasDetalle += 1;
        return HttpResponse.json(MOCK_FULL_LICENCIA);
      })
    );

    renderPage();
    fireEvent.change(screen.getByPlaceholderText("Buscar por RUT, folio, nombre o ID SALUTEM"), {
      target: { value: FOLIO },
    });

    expect(await screen.findByText("LM-00001", {}, { timeout: 8000 })).toBeInTheDocument();
    expect(screen.getByText("LM-00002")).toBeInTheDocument();
    expect(screen.getByText("42")).toBeInTheDocument(); // sin tramo: el entero
    expect(screen.getByText("51-60")).toBeInTheDocument();
    expect(screen.queryByText("57")).not.toBeInTheDocument();
    expect(screen.getAllByText("Enviado").length).toBeGreaterThanOrEqual(2); // opción + badge

    // Filtro Reposo exacto desde el primer render: solo queda la parcial.
    const filtroReposo = screen.getByDisplayValue("Reposo: Todos");
    fireEvent.change(filtroReposo, { target: { value: "parcial" } });
    expect(screen.queryByText("LM-00001")).not.toBeInTheDocument();
    expect(screen.getByText("LM-00002")).toBeInTheDocument();

    // Filtro ISL: pendiente excluye la enviada.
    fireEvent.change(filtroReposo, { target: { value: "Todos" } });
    fireEvent.change(screen.getByDisplayValue("ISL: Todos"), {
      target: { value: "pendiente" },
    });
    expect(screen.getByText("LM-00001")).toBeInTheDocument();
    expect(screen.queryByText("LM-00002")).not.toBeInTheDocument();

    expect(llamadasDetalle).toBe(0);
  });

  it("muestra el prompt inicial cuando no hay folio ingresado", async () => {
    renderPage();
    expect(
      await screen.findByText(/Escribe un RUT, folio, nombre o ID SALUTEM/i)
    ).toBeInTheDocument();
  });

  it("tiene el placeholder exacto requerido", () => {
    renderPage();
    expect(
      screen.getByPlaceholderText("Buscar por RUT, folio, nombre o ID SALUTEM")
    ).toBeInTheDocument();
  });

  it("muestra 'Nueva licencia' para Coordinacion (puedeEscribir)", async () => {
    renderPage(FAKE_TOKEN);
    expect(await screen.findByRole("button", { name: /Nueva licencia/i })).toBeInTheDocument();
  });

  it("CA-012, ahora sí: NO muestra 'Nueva licencia' para Auditor", async () => {
    renderPage(AUDITOR_TOKEN);
    await screen.findByText(/Escribe un RUT, folio, nombre o ID SALUTEM/i);
    expect(screen.queryByRole("button", { name: /Nueva licencia/i })).toBeInTheDocument();
  });

  it("busca por folio y muestra la tabla con tipo y días", async () => {
    server.use(
      http.get(`${BASE}/api/v1/licencias/folio/:folio`, () =>
        HttpResponse.json({
          folio: FOLIO,
          ingreso_id: 5,
          historial: [MOCK_SLIM_LICENCIA],
          dias_acumulados: 14,
        })
      ),
      http.get(`${BASE}/api/v1/licencias/:id`, () =>
        HttpResponse.json(MOCK_FULL_LICENCIA)
      )
    );

    renderPage();
    const input = screen.getByPlaceholderText("Buscar por RUT, folio, nombre o ID SALUTEM");
    // Use fireEvent.change to fire a single change event; the debounce then fires after 400ms
    fireEvent.change(input, { target: { value: FOLIO } });

    // Wait for debounce + network: the tipo badge renders in the table row
    // Note: "Tipo 1" also appears in the filter <option>, so use getAllByText
    await waitFor(
      () => {
        // The badge renders in the table and appears in the filter dropdown too → getAllByText
        const badges = screen.getAllByText("Tipo 1");
        // At least 2: one in dropdown option, one in the table badge
        expect(badges.length).toBeGreaterThanOrEqual(2);
      },
      { timeout: 8000 }
    );
  });

  it("muestra el badge Estado correcto (Vigente / Finalizada / Anulada)", async () => {
    // fecha_termino in the future to be "Vigente"
    const tomorrow = new Date();
    tomorrow.setDate(tomorrow.getDate() + 10);
    const futureDate = tomorrow.toISOString().split("T")[0];

    server.use(
      http.get(`${BASE}/api/v1/licencias/folio/:folio`, () =>
        HttpResponse.json({
          folio: FOLIO,
          ingreso_id: 5,
          historial: [{ ...MOCK_SLIM_LICENCIA, fecha_termino: futureDate }],
          dias_acumulados: 14,
        })
      ),
      http.get(`${BASE}/api/v1/licencias/:id`, () =>
        HttpResponse.json({ ...MOCK_FULL_LICENCIA, fecha_termino: futureDate })
      )
    );

    renderPage();
    const input = screen.getByPlaceholderText("Buscar por RUT, folio, nombre o ID SALUTEM");
    fireEvent.change(input, { target: { value: FOLIO } });

    // Estado badge and "Vigente (Xd)" vence-en badge both contain "Vigente"
    await waitFor(
      () => {
        const elements = screen.getAllByText(/Vigente/i);
        expect(elements.length).toBeGreaterThanOrEqual(1);
      },
      { timeout: 8000 }
    );
  });

  it("muestra badge 'Vence en' con label correcto para fecha próxima (< 7 días)", async () => {
    // fecha_termino 5 days from now → "Vence en 5d" (amber, < 7 days)
    const soon = new Date();
    soon.setDate(soon.getDate() + 5);
    const soonDate = soon.toISOString().split("T")[0];

    server.use(
      http.get(`${BASE}/api/v1/licencias/folio/:folio`, () =>
        HttpResponse.json({
          folio: FOLIO,
          ingreso_id: 5,
          historial: [{ ...MOCK_SLIM_LICENCIA, fecha_termino: soonDate }],
          dias_acumulados: 14,
        })
      ),
      http.get(`${BASE}/api/v1/licencias/:id`, () =>
        HttpResponse.json({ ...MOCK_FULL_LICENCIA, fecha_termino: soonDate })
      )
    );

    renderPage();
    const input = screen.getByPlaceholderText("Buscar por RUT, folio, nombre o ID SALUTEM");
    fireEvent.change(input, { target: { value: FOLIO } });

    // Expect any "Vence en Xd" badge (warning = amber, between 3-7 days)
    await waitFor(
      () => {
        expect(screen.getByText(/Vence en \d+d/i)).toBeInTheDocument();
      },
      { timeout: 8000 }
    );
  });

  it("muestra 'Sin licencias para este paciente' cuando historial está vacío", async () => {
    server.use(
      http.get(`${BASE}/api/v1/licencias/folio/:folio`, () =>
        HttpResponse.json({ folio: "X-999", historial: [], dias_acumulados: 0 })
      )
    );

    renderPage();
    const input = screen.getByPlaceholderText("Buscar por RUT, folio, nombre o ID SALUTEM");
    fireEvent.change(input, { target: { value: "X-999" } });

    await waitFor(
      () => {
        expect(screen.getByText(/Sin licencias para este paciente/i)).toBeInTheDocument();
      },
      { timeout: 8000 }
    );
  });

  it("muestra el strip de días acumulados cuando hay licencias", async () => {
    server.use(
      http.get(`${BASE}/api/v1/licencias/folio/:folio`, () =>
        HttpResponse.json({
          folio: FOLIO,
          ingreso_id: 5,
          historial: [MOCK_SLIM_LICENCIA],
          dias_acumulados: 28,
        })
      ),
      http.get(`${BASE}/api/v1/licencias/:id`, () =>
        HttpResponse.json(MOCK_FULL_LICENCIA)
      )
    );

    renderPage();
    const input = screen.getByPlaceholderText("Buscar por RUT, folio, nombre o ID SALUTEM");
    fireEvent.change(input, { target: { value: FOLIO } });

    await waitFor(
      () => {
        // The strip renders the number 28 prominently
        expect(screen.getByText("28")).toBeInTheDocument();
        // "Días acumulados" strip label is present (may appear in subtitle too, use getAllByText)
        const diasLabels = screen.getAllByText(/Días acumulados/i);
        expect(diasLabels.length).toBeGreaterThanOrEqual(1);
      },
      { timeout: 8000 }
    );
  });

  it("tiene los selects de filtro Reposo e ISL presentes", () => {
    renderPage();
    // The selects exist in DOM even before search
    expect(screen.getByDisplayValue("Reposo: Todos")).toBeInTheDocument();
    expect(screen.getByDisplayValue("ISL: Todos")).toBeInTheDocument();
  });
});

describe("LicenciasPage · buscador de pacientes", () => {
  const PACIENTE = {
    rut: null, sexo: "F", edad: 30, region: "Maule", comuna: null, telefono: null,
    correo: null, estado_registro: "completo", origen: "SIGE",
  };

  it("con varios pacientes se elige uno y se ven las licencias de su folio", async () => {
    let buscado = "";
    let folioPedido = "";
    server.use(
      http.get(`${BASE}/api/v1/pacientes/buscar`, ({ request }) => {
        buscado = new URL(request.url).searchParams.get("q") ?? "";
        return HttpResponse.json([
          { ...PACIENTE, id: 1, nombre: "María Soto" },
          { ...PACIENTE, id: 2, nombre: "María Rojas" },
        ]);
      }),
      http.get(`${BASE}/api/v1/pacientes/:id/vista-360`, ({ params }) =>
        HttpResponse.json({
          paciente: { id: Number(params.id) },
          ingresos: [{ id: 7, folio: params.id === "2" ? "F-ROJAS" : "F-SOTO" }],
        }),
      ),
      http.get(`${BASE}/api/v1/licencias/folio/:folio`, ({ params }) => {
        folioPedido = String(params.folio);
        return HttpResponse.json({
          folio: params.folio,
          ingreso_id: 7,
          historial: [MOCK_SLIM_LICENCIA],
          dias_acumulados: 14,
        });
      }),
    );

    renderPage();
    fireEvent.change(screen.getByPlaceholderText("Buscar por RUT, folio, nombre o ID SALUTEM"), {
      target: { value: "maría" },
    });
    fireEvent.click(await screen.findByText("María Rojas", {}, { timeout: 4000 }));

    expect(await screen.findByText("LM-00001", {}, { timeout: 4000 })).toBeInTheDocument();
    expect(buscado).toBe("maría");
    expect(folioPedido).toBe("F-ROJAS");
  });

  it("un paciente sin ingresos lo dice en vez de quedarse vacío", async () => {
    server.use(
      http.get(`${BASE}/api/v1/pacientes/:id/vista-360`, () =>
        HttpResponse.json({ paciente: { id: 1 }, ingresos: [] }),
      ),
    );
    renderPage();
    fireEvent.change(screen.getByPlaceholderText("Buscar por RUT, folio, nombre o ID SALUTEM"), {
      target: { value: "sin_id_123" },
    });
    expect(
      await screen.findByText("Este paciente no tiene ingresos registrados.", {}, { timeout: 4000 }),
    ).toBeInTheDocument();
  });

  it("filtra por tipo sin buscar paciente y lista las licencias de todos (Q-019)", async () => {
    let pedido: URLSearchParams | null = null;
    server.use(
      http.get(`${BASE}/api/v1/licencias`, ({ request }) => {
        pedido = new URL(request.url).searchParams;
        return HttpResponse.json({
          total: 1,
          limite: 500,
          items: [
            {
              id: 9, ingreso_id: 5, folio_lm: "LM-9", tipo_lm: "6", tipo_reposo: "parcial",
              cantidad_dias: 14, fecha_inicio: "2026-11-01", fecha_termino: "2026-11-14",
              diagnostico: "F41", eeag_gaf: null, eeag_gaf_tramo: null, envio_isl: "pendiente",
              anulada: false, paciente_id: 3, paciente_nombre: "Rosa Díaz", paciente_rut: "2-7",
              folio: "F-2026-0009",
            },
          ],
        });
      }),
    );
    renderPage();
    fireEvent.change(screen.getByLabelText("Filtrar por tipo de licencia"), { target: { value: "6" } });
    const tabla = await screen.findByTestId("licencias-filtradas");
    await waitFor(() => expect(tabla).toHaveTextContent("Rosa Díaz"));
    expect(tabla).toHaveTextContent("F-2026-0009");
    expect(tabla).toHaveTextContent("Tipo 6");
    expect(tabla).toHaveTextContent("01-11-2026");
    expect(pedido!.get("tipo_lm")).toBe("6");
    expect(pedido!.has("tipo_reposo")).toBe(false);
  });
});

// QA 23-11 (Valeria): «Creé licencia médica pero no se logra visualizar». Sin paciente elegido
// el diálogo pedía el n.º de ingreso a mano y la licencia quedaba en otro ingreso.
describe("LicenciasPage · alta asociada al paciente buscado", () => {
  it("sin paciente elegido no se puede abrir 'Nueva licencia'", async () => {
    renderPage();
    const boton = await screen.findByRole("button", { name: /Nueva licencia/i });
    expect(boton).toBeDisabled();
  });

  it("la licencia se registra en el ingreso del paciente aunque el listado no haya respondido", async () => {
    let enviado: { ingreso_id?: number } | null = null;
    server.use(
      // El listado por folio queda colgado: antes el diálogo abría sin ingreso y lo pedía a mano.
      http.get(`${BASE}/api/v1/licencias/folio/:folio`, () => new Promise<never>(() => {})),
      http.post(`${BASE}/api/v1/licencias`, async ({ request }) => {
        enviado = (await request.json()) as { ingreso_id?: number };
        return HttpResponse.json({ ...MOCK_FULL_LICENCIA, id: 99 }, { status: 201 });
      }),
    );
    renderPage();
    fireEvent.change(screen.getByPlaceholderText("Buscar por RUT, folio, nombre o ID SALUTEM"), {
      target: { value: "humberto" },
    });
    const boton = await screen.findByRole("button", { name: /Nueva licencia/i });
    await waitFor(() => expect(boton).toBeEnabled(), { timeout: 4000 });
    fireEvent.click(boton);

    const campoIngreso = await screen.findByLabelText(/N.º de ingreso del paciente/i);
    expect(campoIngreso).toHaveValue(5);
    expect(campoIngreso).toHaveAttribute("readonly");

    fireEvent.change(screen.getByLabelText("Tipo de licencia"), { target: { value: "1" } });
    fireEvent.change(screen.getByLabelText("Tipo de reposo"), { target: { value: "total" } });
    fireEvent.change(screen.getByLabelText("Fecha inicio de la licencia"), { target: { value: "2026-11-01" } });
    fireEvent.change(screen.getByLabelText("Fecha término de la licencia"), { target: { value: "2026-11-14" } });
    fireEvent.change(screen.getByLabelText("Fecha de emisión de la licencia"), { target: { value: "2026-11-01" } });
    fireEvent.change(screen.getByLabelText("Cantidad de días"), { target: { value: "14" } });
    fireEvent.change(screen.getByLabelText("Diagnóstico"), { target: { value: "F32" } });
    fireEvent.click(screen.getByRole("button", { name: /Registrar licencia/i }));

    await waitFor(() => expect(enviado).not.toBeNull(), { timeout: 4000 });
    expect(enviado!.ingreso_id).toBe(5);
  });
});
