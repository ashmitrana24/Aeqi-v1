import React from "react";
import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, within } from "@testing-library/react";
import { ClauseRiskTab } from "@/components/clause-risk-tab";
import type { ClauseRiskItem, ClauseRiskSummary } from "@/lib/api";

const item = (over: Partial<ClauseRiskItem>): ClauseRiskItem => ({
  rule: "one_sided_indemnity",
  title: "Only one party gives an indemnity",
  severity: "high",
  status: "flagged",
  why_it_matters: "Why",
  what_to_check: "Check",
  party: "Supplier",
  sources: [{ clause_id: "3", page: 4, evidence: "Supplier shall indemnify Client." }],
  occurrences: 1,
  measured_precision: 0.92,
  measured_on: 25,
  ...over,
});

const summary = (over: Partial<ClauseRiskSummary>): ClauseRiskSummary => ({
  status: "assessed",
  score: 30,
  band: "medium",
  headline: "1 term to review.",
  items: [item({})],
  checks_run: [],
  checks_skipped: {},
  disclaimer: "Automated wording checks, not legal advice.",
  version: "1.0.0",
  ...over,
});

describe("ClauseRiskTab", () => {
  it("shows the wording, its measured accuracy, and jumps to the page", () => {
    const onSelectPage = vi.fn();
    render(<ClauseRiskTab summary={summary({})} onSelectPage={onSelectPage} />);
    expect(screen.getByText("Supplier shall indemnify Client.")).toBeInTheDocument();
    expect(screen.getByText(/Correct on 23 of 25 test contracts/)).toBeInTheDocument();
    expect(screen.getByText(/not legal advice/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Page 4/ }));
    expect(onSelectPage).toHaveBeenCalledWith(4);
  });

  it("keeps uncertain terms apart and says they do not change the score", () => {
    const possible = item({ rule: "broad_non_compete", title: "Broad non-compete", status: "possible", measured_precision: null, measured_on: null });
    render(<ClauseRiskTab summary={summary({ items: [item({}), possible] })} onSelectPage={vi.fn()} />);
    const section = within(screen.getByRole("region", { name: "Possible, check manually" }));
    expect(section.getByText("Broad non-compete")).toBeInTheDocument();
    expect(section.getByText(/do not change the score/)).toBeInTheDocument();
    expect(section.getByText(/has not been measured/)).toBeInTheDocument();
  });

  it("shows no score when the text could not be read", () => {
    render(
      <ClauseRiskTab
        summary={summary({ status: "not_assessed", score: null, band: null, items: [], headline: "The contract text could not be read." })}
        onSelectPage={vi.fn()}
      />,
    );
    expect(screen.getByText("The contract text could not be read.")).toBeInTheDocument();
    expect(screen.queryByLabelText(/Clause risk score/)).toBeNull();
  });

  it("reports a failed request instead of an empty result", () => {
    render(<ClauseRiskTab summary={undefined} isError onSelectPage={vi.fn()} />);
    expect(screen.getByRole("alert")).toHaveTextContent("could not be loaded");
  });
});
