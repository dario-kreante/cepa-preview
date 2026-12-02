import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { AuthProvider } from "@/lib/auth/AuthContext";
import { tokenStore } from "@/lib/tokenStore";
import { TOKENS } from "@/test/tokens";
import { ConfiguracionPage } from "./ConfiguracionPage";

function renderComo(rol: keyof typeof TOKENS) {
  tokenStore.setAccess(TOKENS[rol]);
  return render(
    <MemoryRouter initialEntries={["/configuracion"]}>
      <AuthProvider>
        <ConfiguracionPage />
      </AuthProvider>
    </MemoryRouter>,
  );
}

describe("ConfiguracionPage (COMP-2609-02)", () => {
  it("Coordinación ve usuarios, formularios, ventanas, profesionales y umbrales de alerta", () => {
    renderComo("Coordinacion");
    expect(screen.getByRole("link", { name: /Umbrales de alerta/i })).toHaveAttribute(
      "href",
      "/config-alertas",
    );
    expect(screen.getByRole("link", { name: /Usuarios y roles/i })).toHaveAttribute("href", "/usuarios");
    expect(screen.getByRole("link", { name: /Formularios dinámicos/i })).toHaveAttribute(
      "href",
      "/config-formularios",
    );
    expect(screen.getByRole("link", { name: /Ventanas de proceso/i })).toHaveAttribute(
      "href",
      "/ventanas-proceso",
    );
    expect(screen.getByRole("link", { name: /Profesionales/i })).toHaveAttribute(
      "href",
      "/profesionales",
    );
  });

  it("Coordinación ve el ítem Convenios", () => {
    renderComo("Coordinacion");
    expect(screen.getByRole("link", { name: /Convenios/i })).toHaveAttribute("href", "/convenios");
  });

  it("Administrativo ve ventanas de proceso y profesionales", () => {
    renderComo("Administrativo");
    expect(screen.getByRole("link", { name: /Ventanas de proceso/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Profesionales/i })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /Usuarios y roles/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /Umbrales de alerta/i })).not.toBeInTheDocument();
  });

  it("CA-012: el Auditor ve lo mismo que el Administrativo (perfiles acumulativos)", () => {
    renderComo("Auditor");
    expect(screen.getByRole("link", { name: /Ventanas de proceso/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Profesionales/i })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /Usuarios y roles/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /Umbrales de alerta/i })).not.toBeInTheDocument();
  });
});
