import React from "react";
import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { RiskBadge } from "../src/components/risk-badge";
import { RiskGauge } from "../src/components/risk-gauge";
import { SeverityPill } from "../src/components/severity-pill";
import { SummaryCard } from "../src/components/summary-card";
import { FindingsTab } from "../src/components/findings-tab";
import type { FindingResponse, RiskSummary } from "../src/lib/api";

describe("RiskBadge", () => {
  it("renders low band with correct label and score", () => {
    render(<RiskBadge band="low" score={0} showLabelText={true} />);
    expect(screen.getByText("LOW")).toBeInTheDocument();
    expect(screen.getByText("(0)")).toBeInTheDocument();
    expect(screen.getByText("No significant issues found")).toBeInTheDocument();
  });

  it("renders high band with review label", () => {
    render(<RiskBadge band="high" score={85} showLabelText={true} />);
    expect(screen.getByText("HIGH")).toBeInTheDocument();
    expect(screen.getByText("(85)")).toBeInTheDocument();
    expect(screen.getByText("Needs careful review")).toBeInTheDocument();
  });

  it("renders warning asterisk when coverage warning exists", () => {
    render(<RiskBadge band="medium" score={45} hasWarning={true} />);
    expect(screen.getByText("*")).toBeInTheDocument();
  });
});

describe("RiskGauge", () => {
  it("renders gauge with score readout", () => {
    render(<RiskGauge score={68} />);
    expect(screen.getByTestId("risk-gauge")).toBeInTheDocument();
    expect(screen.getByText("68")).toBeInTheDocument();
    expect(screen.getByText("Score")).toBeInTheDocument();
  });
});

describe("SeverityPill", () => {
  it("renders critical severity with label and icon", () => {
    render(<SeverityPill severity="critical" />);
    expect(screen.getByText("Critical")).toBeInTheDocument();
  });

  it("renders medium severity with label and icon", () => {
    render(<SeverityPill severity="medium" />);
    expect(screen.getByText("Medium")).toBeInTheDocument();
  });
});

describe("FindingsTab", () => {
  const mockFindings: FindingResponse[] = [
    {
      id: "f1",
      document_id: "doc-1",
      module: "consistency",
      type: "figure_words_mismatch",
      category: "inconsistency",
      title: "Amount in words doesn't match the figure",
      severity: "high",
      page: 1,
      clause_ref: "4.2",
      evidence: "Rs. 50,000 vs Fifty Thousand",
      explanation: "Numerical figure differs from written sum.",
      what_it_means: "Numerical figure differs from written sum.",
      what_to_check: "Verify the intended contract sum.",
      uncertain: false,
      feedback: null,
      created_at: new Date().toISOString(),
    },
    {
      id: "f2",
      document_id: "doc-1",
      module: "forensics",
      type: "incremental_update",
      category: "tampering",
      title: "Post-creation revision or alteration",
      severity: "critical",
      page: 2,
      clause_ref: null,
      evidence: "PDF trailer has 2 revision bodies",
      explanation: "Document was saved incrementally.",
      what_it_means: "Document was saved incrementally.",
      what_to_check: "Inspect raw revision bodies.",
      uncertain: false,
      feedback: null,
      created_at: new Date().toISOString(),
    },
  ];

  it("renders finding cards with severity, titles, and evidence", () => {
    const onSelect = vi.fn();
    const onFeedback = vi.fn();

    render(
      <FindingsTab
        findings={mockFindings}
        selectedFindingId="f1"
        onSelectFinding={onSelect}
        onFeedbackChange={onFeedback}
      />
    );

    expect(screen.getByText("Amount in words doesn't match the figure")).toBeInTheDocument();
    expect(screen.getByText("Post-creation revision or alteration")).toBeInTheDocument();
    expect(screen.getByText("Rs. 50,000 vs Fifty Thousand")).toBeInTheDocument();
  });

  it("filters findings by category chip", () => {
    const onSelect = vi.fn();
    const onFeedback = vi.fn();

    render(
      <FindingsTab
        findings={mockFindings}
        selectedFindingId={null}
        onSelectFinding={onSelect}
        onFeedbackChange={onFeedback}
      />
    );

    // Click 'tampering' filter chip
    const tamperingButton = screen.getByRole("button", { name: "tampering" });
    fireEvent.click(tamperingButton);

    expect(screen.getByText("Post-creation revision or alteration")).toBeInTheDocument();
    expect(screen.queryByText("Amount in words doesn't match the figure")).not.toBeInTheDocument();
  });

  it("triggers feedback action when Confirm button is clicked", () => {
    const onSelect = vi.fn();
    const onFeedback = vi.fn();

    render(
      <FindingsTab
        findings={mockFindings}
        selectedFindingId={null}
        onSelectFinding={onSelect}
        onFeedbackChange={onFeedback}
      />
    );

    const confirmButtons = screen.getAllByRole("button", { name: /confirm issue/i });
    fireEvent.click(confirmButtons[0]);

    expect(onFeedback).toHaveBeenCalled();
  });

  it("renders item-specific titles and formatted snippets", () => {
    const itemSpecificFindings: FindingResponse[] = [
      {
        id: "f-pf",
        document_id: "doc-1",
        module: "consistency",
        type: "figure_words_mismatch",
        category: "inconsistency",
        title: "Project Fee: figure and words disagree",
        severity: "critical",
        page: 1,
        clause_ref: "4.1",
        evidence: '...for the Deliverables is Rs. 18,50,000 (Rupees Eight Lakh Fifty Thousand Only) (the "Project Fee")...',
        explanation: "Numerical figure differs from written sum.",
        what_it_means: "Numerical figure differs from written sum.",
        what_to_check: "Verify the intended contract sum.",
        uncertain: false,
        feedback: null,
        created_at: new Date().toISOString(),
      },
      {
        id: "f-mr",
        document_id: "doc-1",
        module: "consistency",
        type: "figure_words_mismatch",
        category: "inconsistency",
        title: "Monthly retainer: figure and words disagree",
        severity: "high",
        page: 1,
        clause_ref: "4.2",
        evidence: "...maintenance support for a monthly retainer of Rs. 25,000 (Rupees Two Lakh Fifty Thousand Only)...",
        explanation: "Numerical figure differs from written sum.",
        what_it_means: "Numerical figure differs from written sum.",
        what_to_check: "Verify the monthly retainer amount.",
        uncertain: false,
        feedback: null,
        created_at: new Date().toISOString(),
      },
    ];

    render(
      <FindingsTab
        findings={itemSpecificFindings}
        selectedFindingId="f-pf"
        onSelectFinding={vi.fn()}
        onFeedbackChange={vi.fn()}
      />
    );

    expect(screen.getByText("Project Fee: figure and words disagree")).toBeInTheDocument();
    expect(screen.getByText("Monthly retainer: figure and words disagree")).toBeInTheDocument();
    expect(screen.getByText(/the "Project Fee"/)).toBeInTheDocument();
  });

  it("verifies title consistency between Primary Review Items top list and finding cards", () => {
    const findingsList: FindingResponse[] = [
      {
        id: "f-mr",
        document_id: "doc-1",
        module: "consistency",
        type: "figure_words_mismatch",
        category: "inconsistency",
        title: "Monthly retainer: figure and words disagree",
        severity: "critical",
        page: 1,
        clause_ref: "4.2",
        evidence: "Rs. 25,000 (Rupees Two Lakh Fifty Thousand Only)",
        explanation: "Disagreement",
        what_it_means: "Figure differs from words",
        what_to_check: "Check fee",
        uncertain: false,
        feedback: null,
        created_at: new Date().toISOString(),
      },
      {
        id: "f-gst",
        document_id: "doc-1",
        module: "consistency",
        type: "percentage_amount_mismatch",
        category: "inconsistency",
        title: "GST: percentage calculation mismatch",
        severity: "high",
        page: 1,
        clause_ref: "4.3",
        evidence: "GST at 18 per cent, being Rs. 3,63,000",
        explanation: "Calculation mismatch",
        what_it_means: "Percentage differs",
        what_to_check: "Check GST",
        uncertain: false,
        feedback: null,
        created_at: new Date().toISOString(),
      },
    ];

    const mockSummary: RiskSummary = {
      score: 85,
      band: "high",
      headline: "High risk document",
      coverage_notes: [],
      top_reasons: [
        {
          finding_id: "f-mr",
          type: "figure_words_mismatch",
          title: "Monthly retainer: figure and words disagree",
          severity: "critical",
          category: "inconsistency",
          clause_ref: "4.2",
          page: 1,
          explanation: "Disagreement",
        },
        {
          finding_id: "f-gst",
          type: "percentage_amount_mismatch",
          title: "GST: percentage calculation mismatch",
          severity: "high",
          category: "inconsistency",
          clause_ref: "4.3",
          page: 1,
          explanation: "Calculation mismatch",
        },
      ],
      counts_by_category: { inconsistency: 2, tampering: 0 },
      minor_notes_count: 0,
      risk_factors: [],
    };

    const { container: summaryContainer } = render(
      <SummaryCard
        summary={mockSummary}
        onSelectFinding={vi.fn()}
        findings={findingsList}
      />
    );

    const { container: findingsContainer } = render(
      <FindingsTab
        findings={findingsList}
        selectedFindingId="f-mr"
        onSelectFinding={vi.fn()}
        onFeedbackChange={vi.fn()}
      />
    );

    // Both the SummaryCard top list and FindingsTab cards must show the exact same item-specific titles
    for (const f of findingsList) {
      expect(summaryContainer.textContent).toContain(f.title);
      expect(findingsContainer.textContent).toContain(f.title);
    }
  });
});

describe("RiskGauge colour follows the server band", () => {
  it("is amber for a medium band even when the score is low", async () => {
    const { RiskGauge } = await import("@/components/risk-gauge");
    const { container } = render(<RiskGauge score={10} band="medium" />);
    const arcs = container.querySelectorAll("path");
    expect(arcs[1].getAttribute("stroke")).toBe("var(--sev-medium)");
    expect(screen.getByRole("img", { name: "Integrity score 10 out of 100" })).toBeInTheDocument();
  });
});
