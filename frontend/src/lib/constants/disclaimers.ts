/**
 * Centralized privacy, disclaimer, and product branding constants.
 * All compliance, privacy, and honesty copy references these strings.
 */

export const PRODUCT_NAME = "Aeqi";
export const ASSISTANT_NAME = "Aeqi";

export const DISCLAIMERS = {
  NOT_LEGAL_ADVICE: "Aeqi flags items for human review. It is not legal advice.",
  STUDENT_PROJECT:
    "Aeqi is an educational student research project. It flags items for human review and does not provide legal advice, detect fraud, or certify documents as legally binding.",
  HUMAN_REVIEW_NOTICE:
    "Flags structural, numerical, and chronological anomalies for human review.",
  AI_PRIVACY:
    "The Aeqi assistant is optional and requires explicit consent before any contract text is sent to a cloud LLM provider. When enabled, entity identifiers are masked and hidden text is never sent.",
  LIMITS: {
    LANGUAGE: "Optimized for English language commercial contracts only.",
    SCANNED_PDFS:
      "Scanned or degraded PDFs rely on OCR and have lower extraction fidelity than digital PDFs.",
    NOT_LEGAL_ADVICE:
      "All findings and scores are diagnostic heuristics for human review; they do not constitute legal advice or guarantee validity.",
    FILE_SIZE: "Maximum upload size is 25 MB; encrypted or password-protected PDFs are rejected.",
  },
  FOOTER_COPYRIGHT:
    "© 2026 Aeqi. Built as an open-source student research project.",
};
