import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { AuthPage } from "../pages/AuthPage";
import { AuthProvider } from "../context/AuthContext";
import { AppLayout } from "../components/AppLayout";

describe("AuthPage & Role-Based Navigation", () => {
  it("switches between Sign In and Create Workspace modes", () => {
    render(
      <MemoryRouter initialEntries={["/auth?mode=login"]}>
        <AuthProvider>
          <AuthPage />
        </AuthProvider>
      </MemoryRouter>
    );

    expect(screen.queryByLabelText(/Workspace Name/i)).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Create Workspace/i }));
    expect(screen.getByLabelText(/Workspace Name/i)).toBeInTheDocument();
  });

  it("hides admin-only Team & Roles link for employee users", async () => {
    sessionStorage.setItem("stockpilot_jwt_token", "fake-token");
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          id: 2,
          workspace_id: 1,
          email: "staff@example.com",
          full_name: "Staff Member",
          role: "employee",
          is_active: true,
          created_at: "2026-12-23T00:00:00Z",
        }),
        { status: 200 }
      )
    );

    render(
      <MemoryRouter>
        <AuthProvider>
          <AppLayout title="Test Page">
            <div>Content</div>
          </AppLayout>
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/Staff Member/i)).toBeInTheDocument();
    });
    expect(screen.queryByText(/Team & Roles/i)).not.toBeInTheDocument();

    sessionStorage.clear();
    vi.restoreAllMocks();
  });
});
