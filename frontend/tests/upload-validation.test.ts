import { describe, expect, it } from "vitest";
import { uploadFileProblem } from "@/lib/upload-file";

const MB = 1024 * 1024;
const file = (name: string, size = 2 * MB, type = "") => ({ name, size, type });

describe("uploadFileProblem", () => {
  it.each(["contract.pdf", "CONTRACT.PDF", "contract.docx", "Contract.DOCX"])("accepts %s", (name) => {
    expect(uploadFileProblem(file(name))).toBeNull();
  });

  it("accepts a PDF without an extension", () => {
    expect(uploadFileProblem(file("contract", MB, "application/pdf"))).toBeNull();
  });

  it.each([
    ["contract.doc", "Old .doc files"],
    ["contract.docm", "macros"],
    ["contract.txt", "Only PDF and Word"],
  ])("refuses %s and says why", (name, reason) => {
    expect(uploadFileProblem(file(name))).toContain(reason);
  });

  it.each(["scan.pdf", "long.docx"])("refuses %s over 25 MB", (name) => {
    expect(uploadFileProblem(file(name, 26 * MB))).toContain("exceeds maximum size limit");
  });
});
