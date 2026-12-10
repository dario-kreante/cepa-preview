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
  it("Coordinación ve usuarios, profesionales y umbrales de alerta", () => {
    renderComo("Coordinacion");
    expect(screen.getByRole("link", { name: /Umbrales de alerta/i })).toHaveAttribute(
      "href",
      "/config-alertas",
    );
    expect(screen.getByRole("link", { name: /Usuarios y roles/i })).toHaveAttribute("href", "/usuarios");
    expect(screen.getByRole("link", { name: /Profesionales/i })).toHaveAttribute(
      "href",
      "/profesionales",
    );
  });

  it("Coordinación ve el ítem Convenios", () => {
    renderComo("Coordinacion");
    expect(screen.getByRole("link", { name: /Convenios/i })).toHaveAttribute("href", "/convenios");
  });

  it("QA 10-12: formularios dinámicos y ventanas de proceso quedan ocultos", () => {
    renderComo("Coordinacion");
    expect(screen.queryByRole("link", { name: /Formularios dinámicos/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /Ventanas de proceso/i })).not.toBeInTheDocument();
  });

  it("Administrativo ve profesionales", () => {
    renderComo("Administrativo");
    expect(screen.getByRole("link", { name: /Profesionales/i })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /Usuarios y roles/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /Umbrales de alerta/i })).not.toBeInTheDocument();
  });

  it("CA-012: el Auditor ve lo mismo que el Administrativo (perfiles acumulativos)", () => {
    renderComo("Auditor");
    expect(screen.getByRole("link", { name: /Profesionales/i })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /Usuarios y roles/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /Umbrales de alerta/i })).not.toBeInTheDocument();
  });
});
