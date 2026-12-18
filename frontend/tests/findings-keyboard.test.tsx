import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { FindingsTab } from "@/components/findings-tab";
import type { FindingResponse } from "@/lib/api";

function finding(id: string, severity: string, extra: Partial<FindingResponse> = {}): FindingResponse {
  return {
    id, document_id: "d", module: "consistency", type: "t", category: "inconsistency",
    title: `Finding ${id}`, severity, page: 1, clause_ref: null, evidence: null,
    explanation: "x", what_it_means: "x", what_to_check: null, uncertain: false,
    feedback: null, created_at: "2026-12-01T00:00:00Z", ...extra,
  } as FindingResponse;
}

const findings = [finding("a", "critical"), finding("b", "high"), finding("n", "low", { page: null })];

describe("FindingsTab keyboard and notes", () => {
  it("does not swallow arrow keys outside the list", () => {
    const onSelect = vi.fn();
    render(<FindingsTab findings={findings} selectedFindingId={null} onSelectFinding={onSelect} onFeedbackChange={vi.fn()} />);
    const evt = new KeyboardEvent("keydown", { key: "ArrowDown", bubbles: true, cancelable: true });
    window.dispatchEvent(evt);
    expect(onSelect).not.toHaveBeenCalled();
    expect(evt.defaultPrevented).toBe(false);
  });

  it("moves between findings with arrow keys inside the list", () => {
    const onSelect = vi.fn();
    render(<FindingsTab findings={findings} selectedFindingId="a" onSelectFinding={onSelect} onFeedbackChange={vi.fn()} />);
    const first = screen.getAllByTestId("finding-card")[0];
    fireEvent.keyDown(first, { key: "ArrowDown" });
    expect(onSelect).toHaveBeenCalledWith("b", 1);
  });

  it("exposes filter and review state as pressed buttons", () => {
    render(<FindingsTab findings={findings} selectedFindingId={null} onSelectFinding={vi.fn()} onFeedbackChange={vi.fn()} />);
    expect(screen.getByRole("button", { name: "All issues" })).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByRole("button", { name: "tampering" })).toHaveAttribute("aria-pressed", "false");
    expect(screen.getAllByRole("button", { name: /Confirm issue/ })[0]).toHaveAttribute("aria-pressed", "false");
  });

  it("does not invent a page number for minor notes without one", () => {
    render(<FindingsTab findings={findings} selectedFindingId={null} onSelectFinding={vi.fn()} onFeedbackChange={vi.fn()} />);
    fireEvent.click(screen.getByRole("button", { name: /Minor notes/ }));
    const note = screen.getByRole("button", { name: /Finding n/ });
    expect(note).not.toHaveTextContent(/p\. 1|Page 1/);
  });
});
