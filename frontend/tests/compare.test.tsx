import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

import { ComparePickerDialog } from "@/components/compare-picker-dialog";
import CompareDetailPage from "@/app/app/compare/[id]/page";
import CompareListPage from "@/app/app/compare/page";
import { api } from "@/lib/api";

vi.mock("next/navigation", () => ({
  useRouter: () => ({
    push: vi.fn(),
    replace: vi.fn(),
  }),
}));

function createWrapper() {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  });
  return function Wrapper({ children }: { children: React.ReactNode }) {
    return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>;
  };
}

describe("Compare Frontend Components", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  describe("ComparePickerDialog", () => {
    it("renders document options and triggers comparison", async () => {
      vi.spyOn(api, "getDocuments").mockResolvedValue({
        items: [
          { id: "doc-1", filename: "contract_v1.pdf", size: 1000, uploaded_at: "2026-11-20T12:00:00Z", status: "succeeded", page_count: 3, risk: null },
          { id: "doc-2", filename: "contract_v2.pdf", size: 1000, uploaded_at: "2026-11-20T12:00:00Z", status: "succeeded", page_count: 3, risk: null },
        ],
        total: 2,
        limit: 100,
        offset: 0,
      });

      const createSpy = vi.spyOn(api, "createComparison").mockResolvedValue({
        id: "comp-123",
        doc_a_id: "doc-1",
        doc_b_id: "doc-2",
        doc_a_name: "contract_v1.pdf",
        doc_b_name: "contract_v2.pdf",
        status: "completed",
        algorithm_version: "1.0.0",
        created_at: "2026-11-20T12:00:00Z",
        result: {
          algorithm_version: "1.0.0",
          too_different: false,
          counts: { unchanged: 1, modified: 1, added: 0, removed: 0, moved: 0, retitled: 0, material_changes: 1 },
          aligned_clauses: [],
          material_changes: [],
          findings_delta: { resolved: [], new: [], unchanged: [] },
        },
      });

      const Wrapper = createWrapper();
      render(
        <Wrapper>
          <ComparePickerDialog
            open={true}
            onOpenChange={vi.fn()}
            currentDocId="doc-1"
            currentDocName="contract_v1.pdf"
          />
        </Wrapper>
      );

      expect(screen.getByText("Compare Document Versions")).toBeInTheDocument();
      expect(screen.getByText("contract_v1.pdf")).toBeInTheDocument();

      // Select Version B
      await waitFor(() => {
        expect(screen.getByRole("combobox")).toBeInTheDocument();
      });

      fireEvent.change(screen.getByRole("combobox"), { target: { value: "doc-2" } });

      const compareBtn = screen.getByRole("button", { name: /compare versions/i });
      expect(compareBtn).not.toBeDisabled();
      fireEvent.click(compareBtn);

      await waitFor(() => {
        expect(createSpy).toHaveBeenCalledWith("doc-1", "doc-2");
      });
    });
  });

  describe("CompareDetailPage", () => {
    const mockCompData = {
      id: "comp-1",
      doc_a_id: "doc-1",
      doc_b_id: "doc-2",
      doc_a_name: "contract_clean.pdf",
      doc_b_name: "contract_clean_v2.pdf",
      status: "completed",
      algorithm_version: "1.0.0",
      created_at: "2026-11-20T12:00:00Z",
      result: {
        algorithm_version: "1.0.0",
        too_different: false,
        counts: {
          unchanged: 10,
          modified: 2,
          added: 1,
          removed: 0,
          moved: 1,
          retitled: 0,
          material_changes: 2,
        },
        aligned_clauses: [
          {
            clause_a_id: "4",
            clause_b_id: "4",
            status: "modified" as const,
            moved: false,
            retitled: false,
            similarity: 0.95,
            heading_a: "Fees and Payment Terms",
            heading_b: "Fees and Payment Terms",
            type_a: null,
            type_b: null,
            diff_segments: [
              { op: "equal" as const, text: "shall be paid within" },
              { op: "delete" as const, text: "thirty (30)" },
              { op: "insert" as const, text: "fifteen (15)" },
              { op: "equal" as const, text: "days." },
            ],
            material_change_ids: ["c1"],
          },
          {
            clause_a_id: "6",
            clause_b_id: "6",
            status: "unchanged" as const,
            moved: false,
            retitled: false,
            similarity: 1.0,
            heading_a: "Confidentiality",
            heading_b: "Confidentiality",
            type_a: null,
            type_b: null,
            diff_segments: [{ op: "equal" as const, text: "All terms remain confidential." }],
            material_change_ids: [],
          },
        ],
        material_changes: [
          {
            id: "c1",
            kind: "duration_or_number",
            clause_a: "4",
            clause_b: "4",
            old: "thirty (30)",
            new: "fifteen (15)",
          },
        ],
        findings_delta: {
          resolved: [
            { type: "missing_clause", severity: "medium", clause_ref: "18", explanation: "Stamp duty resolved" },
          ],
          new: [
            { type: "unilateral_termination", severity: "high", clause_ref: "12", explanation: "One-sided termination added" },
          ],
          unchanged: [],
        },
      },
    };

    it("renders metric counts and +/- diff segment markers", async () => {
      vi.spyOn(api, "getComparison").mockResolvedValue(mockCompData);

      const Wrapper = createWrapper();
      render(
        <Wrapper>
          <CompareDetailPage params={{ id: "comp-1" }} />
        </Wrapper>
      );

      await waitFor(() => {
        expect(screen.getByText("contract_clean.pdf")).toBeInTheDocument();
      });

      // Verify header counts
      expect(screen.getByText("Material Changes")).toBeInTheDocument();
      expect(screen.getAllByText("2").length).toBeGreaterThanOrEqual(1); // material changes & modified count
      expect(screen.getByText("10")).toBeInTheDocument(); // unchanged count

      // Verify +/- diff markers
      expect(screen.getAllByText("[-]").length).toBeGreaterThanOrEqual(1);
      expect(screen.getAllByText("[+]").length).toBeGreaterThanOrEqual(1);
      expect(screen.getAllByText("thirty (30)").length).toBeGreaterThanOrEqual(1);
      expect(screen.getAllByText("fifteen (15)").length).toBeGreaterThanOrEqual(1);

      // Verify material-only filter hides unchanged clause 6
      expect(screen.queryByText("All terms remain confidential.")).not.toBeInTheDocument();

      // Uncheck "Material only"
      const filterCheckbox = screen.getByLabelText(/material only/i);
      fireEvent.click(filterCheckbox);

      // Now unchanged clause should appear
      expect(screen.getByText("All terms remain confidential.")).toBeInTheDocument();
    });

    it("renders findings delta tabs and changes", async () => {
      vi.spyOn(api, "getComparison").mockResolvedValue(mockCompData);

      const Wrapper = createWrapper();
      render(
        <Wrapper>
          <CompareDetailPage params={{ id: "comp-1" }} />
        </Wrapper>
      );

      await waitFor(() => {
        expect(screen.getByText("New (1)")).toBeInTheDocument();
      });

      expect(screen.getByText("One-sided termination added")).toBeInTheDocument();

      // Switch to Resolved tab
      const resolvedTab = screen.getByRole("button", { name: /resolved \(1\)/i });
      fireEvent.click(resolvedTab);

      expect(screen.getByText("Stamp duty resolved")).toBeInTheDocument();
    });

    it("renders item-specific finding titles in findings delta", async () => {
      const compWithTitles = {
        ...mockCompData,
        result: {
          ...mockCompData.result,
          findings_delta: {
            resolved: [],
            new: [
              {
                type: "figure_words_mismatch",
                title: "Project Fee: figure and words disagree",
                severity: "critical",
                clause_ref: "4.1",
                explanation: "Fee in figures does not match words",
              },
              {
                type: "figure_words_mismatch",
                title: "Monthly retainer: figure and words disagree",
                severity: "high",
                clause_ref: "4.2",
                explanation: "Retainer in figures does not match words",
              },
            ],
            unchanged: [],
          },
        },
      };

      vi.spyOn(api, "getComparison").mockResolvedValue(compWithTitles);

      const Wrapper = createWrapper();
      render(
        <Wrapper>
          <CompareDetailPage params={{ id: "comp-1" }} />
        </Wrapper>
      );

      await waitFor(() => {
        expect(screen.getByText("New (2)")).toBeInTheDocument();
      });

      expect(screen.getByText("Project Fee: figure and words disagree")).toBeInTheDocument();
      expect(screen.getByText("Monthly retainer: figure and words disagree")).toBeInTheDocument();
    });

    it("renders explain summary and amber note on unverified result", async () => {
      const compWithUnverifiedSummary = {
        ...mockCompData,
        summary: {
          summary: "Invoice payment window reduced [c1].",
          citations: [{ change_id: "c1", kind: "duration_or_number" }],
          verified: false,
          verification_note: "Sentence lacked proper clause grounding.",
          requires_consent: false,
          provider: "mock",
        },
      };

      vi.spyOn(api, "getComparison").mockResolvedValue(compWithUnverifiedSummary);

      const Wrapper = createWrapper();
      render(
        <Wrapper>
          <CompareDetailPage params={{ id: "comp-1" }} />
        </Wrapper>
      );

      await waitFor(() => {
        expect(screen.getByText("AI Summary of Changes")).toBeInTheDocument();
      });

      // Amber note should appear
      expect(screen.getByText(/couldn't verify ai summary; displaying verified change list/i)).toBeInTheDocument();
      // Citation chip [c1] should appear as clickable button
      expect(screen.getByRole("button", { name: /jump to change c1/i })).toBeInTheDocument();
    });

    it("renders fallback message when summary text is empty so box is never empty", async () => {
      const compWithEmptySummary = {
        ...mockCompData,
        summary: {
          summary: "   ",
          citations: [],
          verified: true,
          verification_note: null,
          requires_consent: false,
          provider: "deterministic",
        },
      };

      vi.spyOn(api, "getComparison").mockResolvedValue(compWithEmptySummary);

      const Wrapper = createWrapper();
      render(
        <Wrapper>
          <CompareDetailPage params={{ id: "comp-1" }} />
        </Wrapper>
      );

      await waitFor(() => {
        expect(screen.getByText("AI Summary of Changes")).toBeInTheDocument();
      });

      expect(
        screen.getByText("No narrative summary could be generated for these changes. Review the detailed clause differences below.")
      ).toBeInTheDocument();
    });

    it("renders error banner with retry button on explain failure and triggers retry", async () => {
      vi.spyOn(api, "getComparison").mockResolvedValue(mockCompData);
      const explainSpy = vi.spyOn(api, "explainComparisonSummary").mockRejectedValue(
        new Error("Rate limit exceeded: please wait a minute before requesting another explanation.")
      );

      const Wrapper = createWrapper();
      render(
        <Wrapper>
          <CompareDetailPage params={{ id: "comp-1" }} />
        </Wrapper>
      );

      await waitFor(() => {
        expect(screen.getByText("Explain these changes")).toBeInTheDocument();
      });

      // Click "Explain these changes"
      fireEvent.click(screen.getByRole("button", { name: /explain these changes/i }));

      // Wait for error card to appear
      await waitFor(() => {
        expect(screen.getByTestId("summary-error-card")).toBeInTheDocument();
      });

      expect(screen.getByText("Failed to explain changes")).toBeInTheDocument();
      expect(
        screen.getByText(/Rate limit exceeded: please wait a minute before requesting another explanation./i)
      ).toBeInTheDocument();

      // Click Retry button
      const retryBtn = screen.getByRole("button", { name: /retry/i });
      expect(retryBtn).toBeInTheDocument();
      fireEvent.click(retryBtn);

      await waitFor(() => {
        expect(explainSpy).toHaveBeenCalledTimes(2);
      });
    });

    it("renders loading state card while explain summary is pending", async () => {
      vi.spyOn(api, "getComparison").mockResolvedValue(mockCompData);
      // Mock explain with a promise that stays pending
      vi.spyOn(api, "explainComparisonSummary").mockReturnValue(new Promise(() => {}));

      const Wrapper = createWrapper();
      render(
        <Wrapper>
          <CompareDetailPage params={{ id: "comp-1" }} />
        </Wrapper>
      );

      await waitFor(() => {
        expect(screen.getByText("Explain these changes")).toBeInTheDocument();
      });

      // Click "Explain these changes"
      fireEvent.click(screen.getByRole("button", { name: /explain these changes/i }));

      // Assert loading card is visible
      await waitFor(() => {
        expect(screen.getByTestId("summary-loading-card")).toBeInTheDocument();
      });
      expect(screen.getByText("Generating grounded explanation of changes...")).toBeInTheDocument();
    });

    it("renders structured error reason banner with retry button on error", async () => {
      vi.spyOn(api, "getComparison").mockResolvedValue(mockCompData);
      const explainSpy = vi.spyOn(api, "explainComparisonSummary").mockResolvedValue({
        summary: "Fallback text",
        citations: [],
        verified: false,
        verification_note: "Model returned an empty response after retry.",
        requires_consent: false,
        provider: "openai_compat",
        error_reason: "empty_response",
      });

      const Wrapper = createWrapper();
      render(
        <Wrapper>
          <CompareDetailPage params={{ id: "comp-1" }} />
        </Wrapper>
      );

      await waitFor(() => {
        expect(screen.getByText("Explain these changes")).toBeInTheDocument();
      });

      fireEvent.click(screen.getByRole("button", { name: /explain these changes/i }));

      await waitFor(() => {
        expect(screen.getByTestId("summary-error-banner")).toBeInTheDocument();
      });

      expect(screen.getByText("The AI model returned an empty response.")).toBeInTheDocument();
      expect(screen.getByText("Model returned an empty response after retry.")).toBeInTheDocument();

      const retryBtn = screen.getByRole("button", { name: /retry explaining changes/i });
      expect(retryBtn).toBeInTheDocument();

      // Click retry
      fireEvent.click(retryBtn);
      await waitFor(() => {
        expect(explainSpy).toHaveBeenCalledTimes(2);
      });
    });
  });

  describe("CompareListPage", () => {
    it("renders comparison items and empty state", async () => {
      vi.spyOn(api, "listComparisons").mockResolvedValue({
        items: [
          {
            id: "comp-10",
            doc_a_id: "da",
            doc_b_id: "db",
            doc_a_name: "alpha.pdf",
            doc_b_name: "beta.pdf",
            status: "completed",
            counts: { unchanged: 5, modified: 2, added: 0, removed: 0, moved: 0, retitled: 0, material_changes: 2 },
            too_different: false,
            algorithm_version: "1.0.0",
            created_at: "2026-11-20T12:00:00Z",
          },
        ],
        total: 1,
        limit: 50,
        offset: 0,
      });

      const Wrapper = createWrapper();
      render(
        <Wrapper>
          <CompareListPage />
        </Wrapper>
      );

      await waitFor(() => {
        expect(screen.getByText("alpha.pdf")).toBeInTheDocument();
      });
      expect(screen.getByText("beta.pdf")).toBeInTheDocument();
      expect(screen.getByText("View changes")).toBeInTheDocument();
      // The card is a real link, so keyboard users can open it.
      expect(screen.getByText("View changes").closest("a")).toHaveAttribute("href", expect.stringMatching(/^\/app\/compare\//));
    });
  });
});
