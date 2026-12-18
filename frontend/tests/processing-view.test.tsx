import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ProcessingView, friendlyJobError } from "@/components/processing-view";
import type { JobStatusResponse } from "@/lib/api";

function job(partial: Partial<JobStatusResponse>): JobStatusResponse {
  return {
    job_id: "j", document_id: "d", status: "running", attempts: 1, max_attempts: 3,
    last_error: null, error_kind: null, enqueued_at: null, started_at: null, finished_at: null,
    next_attempt_at: null,
    stages: [
      { key: "upload", label: "Upload", status: "done" },
      { key: "parse", label: "Parse", status: "running" },
      { key: "forensics", label: "Forensics", status: "pending" },
    ],
    ...partial,
  } as JobStatusResponse;
}

describe("ProcessingView", () => {
  it("links back to the workbench, not the marketing site", () => {
    render(<ProcessingView job={job({})} filename="a.pdf" />);
    expect(screen.getByRole("link", { name: /Back to documents/ })).toHaveAttribute("href", "/app");
  });

  it("announces only the current step and reports progress", () => {
    render(<ProcessingView job={job({})} filename="a.pdf" />);
    expect(screen.getByRole("status")).toHaveTextContent("Parse: step 2 of 3.");
    expect(screen.getByRole("progressbar")).toHaveAttribute("aria-valuenow", "1");
    expect(screen.getByText("Parse").closest("li")).toHaveAttribute("aria-current", "step");
  });

  it("explains automatic retries", () => {
    render(<ProcessingView job={job({ status: "retry_wait", attempts: 2 })} />);
    expect(screen.getByText(/Attempt 2 of 3 hit a problem/)).toBeInTheDocument();
  });

  it("shows a failure with a friendly reason and an upload action", () => {
    render(<ProcessingView job={job({ status: "dead", last_error: "file is encrypted" })} />);
    expect(screen.getByRole("alert")).toHaveTextContent(/password-protected or encrypted/);
    expect(screen.getByRole("link", { name: "Upload another contract" })).toHaveAttribute("href", "/app");
  });

  it("does not state a page limit the server does not enforce", () => {
    expect(friendlyJobError("exceeds max pages")).not.toMatch(/\d/);
  });
});
