/**
 * Dashboard operativo: lee /dashboard/operativo (SALUTEM + pendientes de gestión).
 *
 * Covers:
 *  1. Muestra KPIs del período y pendientes de hoy, con la tasa de inasistencia.
 *  2. Por defecto pide los últimos 30 días; el preset "7 días" vuelve a pedir con otro rango.
 *  3. Etiqueta legible de los tipos de alerta y mensajes vacíos.
 *  4. El período vive en la URL (?dias=… o ?desde=…&hasta=…).
 *  5. Rango invertido: "Aplicar" deshabilitado con aviso.
 *  6. Cada tarjeta abre el panel con sus pacientes sobre el mismo período (Q-016 / Q-017).
 */
import { describe, it, expect } from "vitest";
import { http, HttpResponse } from "msw";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { server } from "@/test/msw/server";
import { DashboardPage } from "./DashboardPage";

const BASE = import.meta.env.VITE_API_BASE_URL;

const RESPUESTA = {
  periodo_desde: "2026-09-17",
  periodo_hasta: "2026-10-16",
  pacientes_activos: 42,
  ingresos_periodo: 5,
  altas_periodo: 2,
  atenciones: 120,
  inasistencias: 30,
  anulaciones: 4,
  tasa_inasistencia: 20,
  agendadas_periodo: 26,
  agendadas_proximas: 18,
  controles_periodo: 9,
  licencias_activas: 11,
  licencias_pendientes_isl: 3,
  odas_vencidas: 1,
  odas_por_vencer: 2,
  ept_abiertos: 6,
  pacientes_pendientes_folio: 0,
  alertas_abiertas: 3,
  alertas_por_tipo: [
    { etiqueta: "oda_por_vencer", total: 2 },
    { etiqueta: "paciente_pendiente_folio", total: 1 },
  ],
  activos_por_programa: [],
  atenciones_por_especialidad: [],
  atenciones_por_profesional: [],
  tendencia_semanal: [],
};

function renderizar(url = "/") {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={[url]}>
        <DashboardPage />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

function diasDelRango(url: URL): number {
  const d = new Date(url.searchParams.get("fecha_desde") + "T00:00:00");
  const h = new Date(url.searchParams.get("fecha_hasta") + "T00:00:00");
  return Math.round((h.getTime() - d.getTime()) / 86_400_000) + 1;
}

describe("DashboardPage", () => {
  it("muestra actividad del período y pendientes de hoy", async () => {
    server.use(http.get(`${BASE}/api/v1/dashboard/operativo`, () => HttpResponse.json(RESPUESTA)));
    renderizar();

    await waitFor(() => expect(screen.getByTestId("kpi-Atenciones")).toHaveTextContent("120"));
    expect(screen.getByTestId("kpi-Inasistencias")).toHaveTextContent("30");
    expect(screen.getByText("20% de las citas")).toBeInTheDocument();
    expect(screen.getByTestId("kpi-Casos activos")).toHaveTextContent("42");
    expect(screen.getByText("3 sin enviar al ISL")).toBeInTheDocument();
    expect(screen.getByText(/período 17-09-2026 al 16-10-2026/)).toBeInTheDocument();
    expect(screen.getByText("ODA por vencer")).toBeInTheDocument();
    expect(screen.getByText("Paciente pendiente de folio")).toBeInTheDocument();
    expect(screen.getByText(/Sin atenciones registradas en SALUTEM/)).toBeInTheDocument();
    expect(screen.getByText("No hay casos activos.")).toBeInTheDocument();
  });

  it("pide 30 días por defecto y 7 días al elegir el preset", async () => {
    const rangos: number[] = [];
    server.use(
      http.get(`${BASE}/api/v1/dashboard/operativo`, ({ request }) => {
        rangos.push(diasDelRango(new URL(request.url)));
        return HttpResponse.json(RESPUESTA);
      }),
    );
    renderizar();
    await waitFor(() => expect(rangos).toEqual([30]));

    await userEvent.click(screen.getByRole("button", { name: "7 días" }));
    await waitFor(() => expect(rangos).toEqual([30, 7]));
  });

  it("toma el período de la URL", async () => {
    const pedidos: string[] = [];
    server.use(
      http.get(`${BASE}/api/v1/dashboard/operativo`, ({ request }) => {
        const u = new URL(request.url);
        pedidos.push(`${u.searchParams.get("fecha_desde")}..${u.searchParams.get("fecha_hasta")}`);
        return HttpResponse.json(RESPUESTA);
      }),
    );
    renderizar("/?desde=2026-10-01&hasta=2026-10-05");
    await waitFor(() => expect(pedidos).toEqual(["2026-10-01..2026-10-05"]));
    expect(screen.getByLabelText("Desde")).toHaveValue("2026-10-01");
    expect(screen.getByLabelText("Hasta")).toHaveValue("2026-10-05");
  });

  it("con rango invertido deshabilita Aplicar y avisa", async () => {
    server.use(http.get(`${BASE}/api/v1/dashboard/operativo`, () => HttpResponse.json(RESPUESTA)));
    renderizar();
    const desde = screen.getByLabelText("Desde");
    await userEvent.clear(desde);
    await userEvent.type(desde, "2999-01-01");
    expect(screen.getByTestId("btn-aplicar")).toBeDisabled();
    expect(screen.getByRole("alert")).toHaveTextContent("«Desde» debe ser anterior o igual a «Hasta»");
  });

  it("el tile de ODA vencidas abre su detalle y desde ahí la pestaña de ODAS", async () => {
    server.use(http.get(`${BASE}/api/v1/dashboard/operativo`, () => HttpResponse.json(RESPUESTA)));
    renderizar("/?dias=7");
    await waitFor(() => expect(screen.getByTestId("kpi-ODA vencidas")).toHaveTextContent("1"));
    expect(screen.getByTestId("kpi-ODA vencidas").closest("a")).toHaveAttribute(
      "href",
      "/?dias=7&detalle=odas_vencidas",
    );
  });

  it("al pinchar Atenciones lista los pacientes del período ya elegido, sin volver a pedirlo (Q-016)", async () => {
    let pedido: URLSearchParams | null = null;
    server.use(
      http.get(`${BASE}/api/v1/dashboard/operativo`, () => HttpResponse.json(RESPUESTA)),
      http.get(`${BASE}/api/v1/dashboard/operativo/detalle`, ({ request }) => {
        pedido = new URL(request.url).searchParams;
        return HttpResponse.json({
          indicador: "atenciones",
          titulo: "Atenciones del período",
          periodo_desde: "2026-10-01",
          periodo_hasta: "2026-10-31",
          filas: [
            { paciente_id: 7, nombre: "Ana Pérez", rut: "11111111-1", folio: null, fecha: "2026-10-15", detalle: "Psicología · Luis" },
            { paciente_id: null, nombre: "Persona SALUTEM 9", rut: null, folio: null, fecha: "2026-10-14", detalle: null },
          ],
        });
      }),
    );
    renderizar("/?desde=2026-10-01&hasta=2026-10-31");
    await waitFor(() => expect(screen.getByTestId("kpi-Atenciones")).toHaveTextContent("120"));
    await userEvent.click(screen.getByTestId("kpi-Atenciones"));

    const tabla = await screen.findByTestId("detalle-indicador");
    expect(screen.getByRole("dialog")).toHaveTextContent("Atenciones del período");
    expect(tabla).toHaveTextContent("Ana Pérez");
    expect(screen.getByRole("link", { name: "Ana Pérez" })).toHaveAttribute("href", "/ingresos?paciente=7");
    expect(tabla).toHaveTextContent("Persona SALUTEM 9");
    expect(pedido!.get("indicador")).toBe("atenciones");
    expect(pedido!.get("fecha_desde")).toBe("2026-10-01");
    expect(pedido!.get("fecha_hasta")).toBe("2026-10-31");
  });

  it("los ítems de «Por gestionar hoy» abren su listado de pacientes (Q-017)", async () => {
    server.use(
      http.get(`${BASE}/api/v1/dashboard/operativo`, () => HttpResponse.json(RESPUESTA)),
      http.get(`${BASE}/api/v1/dashboard/operativo/detalle`, () =>
        HttpResponse.json({
          indicador: "licencias_vigentes",
          titulo: "Licencias vigentes",
          periodo_desde: "2026-09-17",
          periodo_hasta: "2026-10-16",
          filas: [{ paciente_id: 3, nombre: "Luis Soto", rut: "2-7", folio: "F-1", fecha: "2026-10-20", detalle: "10 días" }],
        }),
      ),
    );
    renderizar("/?detalle=licencias_vigentes");
    expect(await screen.findByRole("link", { name: "Luis Soto" })).toHaveAttribute("href", "/ingresos?paciente=3");
    expect(screen.getByRole("link", { name: /Ir a Licencias médicas/ })).toHaveAttribute("href", "/licencias");
  });

  it("la tarjeta Ingresos indica el período y su detalle lleva al reporte del mismo período (QA-004)", async () => {
    server.use(
      http.get(`${BASE}/api/v1/dashboard/operativo`, () => HttpResponse.json(RESPUESTA)),
      http.get(`${BASE}/api/v1/dashboard/operativo/detalle`, () =>
        HttpResponse.json({ indicador: "ingresos", titulo: "Ingresos del período", periodo_desde: "2026-09-17", periodo_hasta: "2026-10-16", filas: [] }),
      ),
    );
    renderizar("/?desde=2026-09-17&hasta=2026-10-16&detalle=ingresos");
    await waitFor(() => expect(screen.getByTestId("kpi-Ingresos del período")).toHaveTextContent("5"));
    expect(screen.getByTestId("kpi-Ingresos del período").closest("a")).toHaveTextContent("17-09 al 16-10");
    expect(await screen.findByRole("link", { name: /Ver reporte de ingresos/ })).toHaveAttribute(
      "href",
      "/reportes/ingresos?desde=2026-09-17&hasta=2026-10-16",
    );
  });

  it("todas las tarjetas son clicables (D14)", async () => {
    server.use(http.get(`${BASE}/api/v1/dashboard/operativo`, () => HttpResponse.json(RESPUESTA)));
    renderizar();
    await waitFor(() => expect(screen.getByTestId("kpi-Atenciones")).toBeInTheDocument());
    const destinos: Record<string, string> = {
      Atenciones: "detalle=atenciones",
      Inasistencias: "detalle=inasistencias",
      Anulaciones: "detalle=anulaciones",
      Agendadas: "detalle=agendadas",
      "Licencias vigentes": "detalle=licencias_vigentes",
      "Alertas abiertas": "?alertas=1",
    };
    for (const [kpi, destino] of Object.entries(destinos)) {
      expect(screen.getByTestId(`kpi-${kpi}`).closest("a")?.getAttribute("href")).toContain(destino);
    }
    const tarjetas = screen.getAllByTestId(/^kpi-/);
    expect(tarjetas.length).toBe(13);
    await waitFor(() => expect(screen.getByTestId("kpi-Agendadas")).toHaveTextContent("26"));
    for (const t of tarjetas) expect(t.closest("a")).not.toBeNull();
  });
});
