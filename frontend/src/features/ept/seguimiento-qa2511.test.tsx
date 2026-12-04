/**
 * QA 25-11 · Seguimiento EPT:
 *  - Q-023c: al entrar se ven los casos activos.
 *  - Q-023d: filtro por mes de entrevista con total por epetista.
 *  - Q-023e/QA-014/Q-023g: panel de entrevistas, informe y portal.
 *  - Q-023f: observaciones del caso.
 */
import { describe, it, expect } from "vitest";
import { http, HttpResponse } from "msw";
import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { server } from "@/test/msw/server";
import { AuthProvider } from "@/lib/auth/AuthContext";
import { tokenStore } from "@/lib/tokenStore";
import { EptPage } from "./EptPage";
import type { CasoEptResumenRead } from "./api";

const BASE = import.meta.env.VITE_API_BASE_URL;
const ADMIN_TOKEN =
  "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9." +
  "eyJzdWIiOiIxIiwidXNlcm5hbWUiOiJhZG1pbiIsInJvbGUiOiJBZG1pbmlzdHJhdGl2byIsInR5cGUiOiJhY2Nlc3MiLCJleHAiOjk5OTk5OTk5OTl9." +
  "SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c";

const CASO: CasoEptResumenRead = {
  id: 55, ingreso_id: 10, mes: "Noviembre 2026", fecha_ingreso_ept: "2026-11-02",
  nombre_trabajador: "María González", rut_trabajador: "12.345.678-9", region_trabajador: "Biobío",
  eista: "Ana Epetista", factor_riesgo: "sobrecarga", factores_adicionales: [], corresponde_ept: true,
  estado: "abierto", razon_social: null, unidad_cargo_horario: null, folio_ept: "EPT-9",
  observaciones: "Informante: compañera de turno", informe_realizado: null, aplica_portal: null,
  aplica_portal_efectivo: true, portal_peritaje: null, portal_peritaje_habilitado: true,
  obstaculizaciones: null, fechas_entrevista: ["2026-11-05", "2026-11-12"],
  created_at: "2026-11-02T10:00:00Z", updated_at: "2026-11-02T10:00:00Z",
  folio: "F-2026-0101", fecha_ingreso: "2026-11-01", plazo_informe_ept: "2026-11-17",
  plazo_portal_isl: "2026-11-21", fecha_envio: null, num_entrevistas: 2,
};

function renderPage(ruta = "/ept") {
  tokenStore.setAccess(ADMIN_TOKEN);
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={[ruta]}>
        <AuthProvider>
          <EptPage />
        </AuthProvider>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("Seguimiento EPT — QA 25-11", () => {
  it("al entrar lista los casos activos sin buscar (Q-023c)", async () => {
    let query = "";
    server.use(
      http.get(`${BASE}/api/v1/casos-ept`, ({ request }) => {
        query = new URL(request.url).search;
        return HttpResponse.json([CASO]);
      }),
    );
    renderPage();
    const fila = await screen.findByTestId("caso-ept-listado-55");
    expect(fila).toHaveTextContent("F-2026-0101");
    expect(fila).toHaveTextContent("María González");
    expect(fila).toHaveTextContent("Ana Epetista");
    expect(new URLSearchParams(query).get("estado")).toBe("abierto");
  });

  it("filtra por mes de entrevista y muestra el total por epetista (Q-023d)", async () => {
    let mesPedido = "";
    server.use(
      http.get(`${BASE}/api/v1/casos-ept`, () => HttpResponse.json([])),
      http.get(`${BASE}/api/v1/casos-ept/entrevistas-mes`, ({ request }) => {
        mesPedido = new URL(request.url).searchParams.get("mes") ?? "";
        return HttpResponse.json({
          mes: mesPedido,
          casos: [{ ...CASO, entrevistas_mes: 2 }],
          por_epetista: [{ eista: "Ana Epetista", casos: 1, entrevistas: 2 }],
        });
      }),
    );
    renderPage();
    await userEvent.click(await screen.findByRole("tab", { name: "Entrevistas del mes" }));
    fireEvent.change(screen.getByLabelText("Mes de la entrevista"), { target: { value: "2026-11" } });
    await waitFor(() => expect(mesPedido).toBe("2026-11"));
    expect(await screen.findByTestId("totales-epetista")).toHaveTextContent("Ana Epetista: 2 entrevistas en 1 caso");
    expect(screen.getByTestId("caso-ept-listado-55")).toHaveTextContent("2");
  });

  it("muestra observaciones y guarda entrevistas, informe y portal (Q-023e, Q-023f, QA-014)", async () => {
    let body: Record<string, unknown> | null = null;
    server.use(
      http.get(`${BASE}/api/v1/casos-ept`, () => HttpResponse.json([])),
      http.get(`${BASE}/api/v1/casos-ept/:id`, () => HttpResponse.json(CASO)),
      http.get(`${BASE}/api/v1/casos-ept/:id/contactos`, () => HttpResponse.json([])),
      http.get(`${BASE}/api/v1/casos-ept/:id/proceso`, () => new HttpResponse(null, { status: 404 })),
      http.get(`${BASE}/api/v1/casos-ept/:id/plazos`, () => new HttpResponse(null, { status: 404 })),
      http.patch(`${BASE}/api/v1/casos-ept/:id`, async ({ request }) => {
        body = (await request.json()) as Record<string, unknown>;
        return HttpResponse.json({ ...CASO, ...body });
      }),
    );
    renderPage("/ept?caso=55");
    expect(await screen.findByTestId("observaciones-caso-ept")).toHaveTextContent("Informante: compañera de turno");
    expect(screen.getByTestId("fechas-entrevista")).toHaveTextContent("05/11/2026");

    await userEvent.click(screen.getByTestId("btn-editar-seguimiento"));
    fireEvent.change(screen.getByLabelText("Fechas de entrevista"), { target: { value: "2026-11-19" } });
    await userEvent.click(screen.getByTestId("btn-agregar-entrevista"));
    await userEvent.selectOptions(screen.getByLabelText("Informe EPT"), "si");
    await userEvent.selectOptions(screen.getByLabelText("Aplica portal"), "no");
    await userEvent.selectOptions(screen.getByLabelText("Portal peritaje"), "si");
    await userEvent.click(screen.getByTestId("btn-guardar-seguimiento"));

    await waitFor(() => expect(body).not.toBeNull());
    expect(body).toMatchObject({
      fechas_entrevista: ["2026-11-05", "2026-11-12", "2026-11-19"],
      informe_realizado: true,
      aplica_portal: false,
      portal_peritaje: true,
    });
  });

  it("fuera de Biobío y La Araucanía el portal peritaje dice «No aplica» (QA-014)", async () => {
    server.use(
      http.get(`${BASE}/api/v1/casos-ept`, () => HttpResponse.json([])),
      http.get(`${BASE}/api/v1/casos-ept/:id`, () =>
        HttpResponse.json({ ...CASO, region_trabajador: "Maule", portal_peritaje_habilitado: false }),
      ),
      http.get(`${BASE}/api/v1/casos-ept/:id/contactos`, () => HttpResponse.json([])),
      http.get(`${BASE}/api/v1/casos-ept/:id/proceso`, () => new HttpResponse(null, { status: 404 })),
      http.get(`${BASE}/api/v1/casos-ept/:id/plazos`, () => new HttpResponse(null, { status: 404 })),
    );
    renderPage("/ept?caso=55");
    expect(await screen.findByTestId("seguimiento-ept")).toHaveTextContent("No aplica");
    await userEvent.click(screen.getByTestId("btn-editar-seguimiento"));
    expect(screen.getByTestId("portal-no-aplica")).toBeInTheDocument();
  });

  it("sin tocar las fechas no las envía (no pisa el N° de entrevistas)", async () => {
    let body: Record<string, unknown> | null = null;
    server.use(
      http.get(`${BASE}/api/v1/casos-ept`, () => HttpResponse.json([])),
      http.get(`${BASE}/api/v1/casos-ept/:id`, () => HttpResponse.json({ ...CASO, fechas_entrevista: [] })),
      http.get(`${BASE}/api/v1/casos-ept/:id/contactos`, () => HttpResponse.json([])),
      http.get(`${BASE}/api/v1/casos-ept/:id/proceso`, () => new HttpResponse(null, { status: 404 })),
      http.get(`${BASE}/api/v1/casos-ept/:id/plazos`, () => new HttpResponse(null, { status: 404 })),
      http.patch(`${BASE}/api/v1/casos-ept/:id`, async ({ request }) => {
        body = (await request.json()) as Record<string, unknown>;
        return HttpResponse.json(CASO);
      }),
    );
    renderPage("/ept?caso=55");
    await userEvent.click(await screen.findByTestId("btn-editar-seguimiento"));
    await userEvent.selectOptions(screen.getByLabelText("Informe EPT"), "no");
    await userEvent.click(screen.getByTestId("btn-guardar-seguimiento"));
    await waitFor(() => expect(body).not.toBeNull());
    expect(body).not.toHaveProperty("fechas_entrevista");
    expect(body).toMatchObject({ informe_realizado: false });
  });

  it("QA-014: avisa qué falta para que el informe salga en el Ambulatorio", async () => {
    server.use(
      http.get(`${BASE}/api/v1/casos-ept`, () => HttpResponse.json([])),
      http.get(`${BASE}/api/v1/casos-ept/:id`, () =>
        HttpResponse.json({ ...CASO, informe_realizado: true, fechas_entrevista: [] }),
      ),
      http.get(`${BASE}/api/v1/casos-ept/:id/contactos`, () => HttpResponse.json([])),
      http.get(`${BASE}/api/v1/casos-ept/:id/proceso`, () => new HttpResponse(null, { status: 404 })),
      http.get(`${BASE}/api/v1/casos-ept/:id/plazos`, () => new HttpResponse(null, { status: 404 })),
    );
    renderPage("/ept?caso=55");
    const aviso = await screen.findByTestId("aviso-informe-ambulatorio");
    expect(aviso).toHaveTextContent("fecha de envío");
    expect(aviso).toHaveTextContent("fechas de entrevista");
    expect(aviso).not.toHaveTextContent("epetista");
  });
});
