import React from "react";
import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import Link from "next/link";
import { Info } from "lucide-react";

function DuplicateNotice({ documentId, message }: { documentId: string; message: string }) {
  return (
    <div
      role="status"
      className="mt-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2.5 rounded-lg border border-blue-200 bg-blue-50 p-4 text-xs sm:text-sm text-blue-900"
    >
      <div className="flex items-center gap-2.5">
        <Info className="h-4 w-4 shrink-0 text-blue-600" />
        <span>{message}</span>
      </div>
      <Link
        href={`/app/documents/${documentId}`}
        className="inline-flex items-center gap-1 font-medium text-blue-700 underline"
      >
        View existing document &rarr;
      </Link>
    </div>
  );
}

describe("Duplicate Upload Notification", () => {
  it("renders clear duplicate upload message and link to the existing document", () => {
    render(
      <DuplicateNotice
        documentId="doc-test-uuid-456"
        message="You already uploaded this file"
      />
    );

    expect(screen.getByRole("status")).toBeInTheDocument();
    expect(screen.getByText("You already uploaded this file")).toBeInTheDocument();

    const link = screen.getByRole("link", { name: /view existing document/i });
    expect(link).toBeInTheDocument();
    expect(link).toHaveAttribute("href", "/app/documents/doc-test-uuid-456");
  });
});
