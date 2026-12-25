import { describe, expect, it } from "vitest";
import { api } from "@/lib/api";

describe("report download", () => {
  it("links to the PDF report of the document", () => {
    expect(api.getReportUrl("abc")).toMatch(/\/v1\/documents\/abc\/report$/);
  });
});
