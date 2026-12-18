import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { ClausesTab, clausePreview } from "@/components/clauses-tab";
import { KeyTermsTab } from "@/components/key-terms-tab";
import type { ClauseResponse } from "@/lib/api";

const clause = (extra: Partial<ClauseResponse>): ClauseResponse =>
  ({ clause_id: "1", order_idx: 0, heading: "Term", text: "", page_start: 2, labels: [], ...extra }) as ClauseResponse;

describe("clausePreview", () => {
  it("adds an ellipsis only when text was cut", () => {
    expect(clausePreview("Short clause.")).toBe("Short clause.");
    expect(clausePreview("")).toBe("");
    expect(clausePreview("x ".repeat(200)).endsWith("…")).toBe(true);
  });
});

describe("ClausesTab", () => {
  it("labels the search box and hides the page tag when the page is unknown", () => {
    render(<ClausesTab clauses={[clause({ page_start: null })]} onSelectPage={vi.fn()} />);
    expect(screen.getByRole("searchbox", { name: "Search clauses" })).toBeInTheDocument();
    expect(screen.queryByText(/p\. 1/)).toBeNull();
  });
});

describe("KeyTermsTab", () => {
  it("is its own scroll container and jumps to the clause page", () => {
    const onSelectPage = vi.fn();
    const { container } = render(
      <KeyTermsTab
        attributes={{ governing_law_jurisdiction: "New York" } as never}
        clauses={[clause({ clause_id: "9", page_start: 3, labels: [{ label: "governing_law" }] as never })]}
        onSelectPage={onSelectPage}
      />,
    );
    expect(container.firstElementChild).toHaveClass("h-full", "overflow-y-auto");
    screen.getByRole("button", { name: "Show Governing Law on page 3" }).click();
    expect(onSelectPage).toHaveBeenCalledWith(3);
  });
});

describe("ClausesTab with restarted numbering", () => {
  it("renders every clause when two share a clause id", () => {
    const errors: unknown[] = [];
    const spy = vi.spyOn(console, "error").mockImplementation((...a) => errors.push(a));
    render(
      <ClausesTab
        clauses={[
          clause({ clause_id: "1", order_idx: 1, heading: "Definitions" }),
          clause({ clause_id: "1", order_idx: 3, heading: "Restated definitions" }),
        ]}
        onSelectPage={vi.fn()}
      />,
    );
    spy.mockRestore();
    expect(screen.getByText("Definitions")).toBeInTheDocument();
    expect(screen.getByText("Restated definitions")).toBeInTheDocument();
    expect(errors.filter((e) => String(e).includes("same key"))).toEqual([]);
  });
});
