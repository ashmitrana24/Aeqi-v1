import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { describe, expect, it, vi } from "vitest";
import type { ReactNode } from "react";

const push = vi.fn();
vi.mock("next/navigation", () => ({ useRouter: () => ({ push }), usePathname: () => "/app" }));

const docs = {
  items: [
    {
      id: "d1", filename: "lease.pdf", size: 2048, page_count: 3, uploaded_at: "2026-12-01T10:00:00Z",
      status: "succeeded", risk: { band: "medium", score: 20 },
      finding_counts_by_severity: { critical: 1, high: 0, medium: 2, low: 0 },
    },
    {
      id: "d2", filename: "nda.pdf", size: 1024, page_count: null, uploaded_at: "2026-12-02T10:00:00Z",
      status: "retry_wait", risk: null, finding_counts_by_severity: null,
    },
    {
      id: "d3", filename: "broken.pdf", size: 1024, page_count: 1, uploaded_at: "2026-12-03T10:00:00Z",
      status: "dead", risk: null, finding_counts_by_severity: null,
    },
  ],
};

vi.mock("@/lib/api", () => ({
  api: {
    getCurrentUser: vi.fn().mockResolvedValue({ email: "a@example.com", email_verified: true }),
    getDocuments: vi.fn(() => Promise.resolve(docs)),
    uploadDocument: vi.fn(),
    deleteDocument: vi.fn(),
    resendVerification: vi.fn(),
  },
}));

import HomePage from "@/app/app/page";

function wrap(ui: ReactNode) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return <QueryClientProvider client={qc}>{ui}</QueryClientProvider>;
}

describe("Home page", () => {
  it("dropzone is a keyboard-operable button that opens the file picker", async () => {
    render(wrap(<HomePage />));
    const dropzone = await screen.findByRole("button", { name: "Upload a contract PDF" });
    const input = screen.getByLabelText("Upload PDF Contract") as HTMLInputElement;
    const click = vi.spyOn(input, "click");
    dropzone.focus();
    await userEvent.keyboard("{Enter}");
    expect(click).toHaveBeenCalled();
  });

  it("shows human status labels, not raw job states", async () => {
    render(wrap(<HomePage />));
    expect(await screen.findByText("Complete")).toBeInTheDocument();
    expect(screen.getByText("Retrying")).toBeInTheDocument();
    expect(screen.getByText("Failed")).toBeInTheDocument();
    expect(screen.queryByText("dead")).toBeNull();
  });

  it("names each severity count for screen readers and links each document", async () => {
    render(wrap(<HomePage />));
    const link = await screen.findByRole("link", { name: "lease.pdf" });
    expect(link).toHaveAttribute("href", "/app/documents/d1");
    const row = link.closest("tr")!;
    expect(within(row).getByText("1").parentElement).toHaveTextContent("1 critical");
    expect(within(row).getByText("2").parentElement).toHaveTextContent("2 medium");
  });
});
