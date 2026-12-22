import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { Warehouse3D } from "../components/Warehouse3D";
import { LandingPage } from "../pages/LandingPage";
import { AuthProvider } from "../context/AuthContext";

describe("Warehouse3D & LandingPage", () => {
  it("renders interactive WebGL fallback and updates selected SKU details on click", () => {
    render(<Warehouse3D />);
    expect(screen.getByTestId("warehouse-fallback")).toBeInTheDocument();

    const webcamBtn = screen.getByRole("button", { name: /ELEC-4K-WEBCAM/i });
    fireEvent.click(webcamBtn);

    expect(screen.getByText(/Out of Stock/i)).toBeInTheDocument();
  });

  it("renders LandingPage hero and triggers Try Live Demo button", () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ error: { code: "ERR", message: "Demo test" } }), {
        status: 500,
      })
    );

    render(
      <MemoryRouter>
        <AuthProvider>
          <LandingPage />
        </AuthProvider>
      </MemoryRouter>
    );

    expect(screen.getByText(/Command Your/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Try Live Demo/i })).toBeInTheDocument();
    vi.restoreAllMocks();
  });
});
