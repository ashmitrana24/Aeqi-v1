import { formatBytes } from "@/lib/utils";

const MAX_FILE_SIZE = 25 * 1024 * 1024;

export const UPLOAD_ACCEPT =
  ".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document";

/** Reason a file cannot be uploaded, or null. The server checks the content again. */
export function uploadFileProblem(file: { name: string; type: string; size: number }): string | null {
  const name = file.name.toLowerCase();
  const supported = name.endsWith(".pdf") || name.endsWith(".docx") || file.type === "application/pdf";
  if (supported) {
    return file.size > MAX_FILE_SIZE
      ? `File exceeds maximum size limit of 25 MB (${formatBytes(file.size)}).`
      : null;
  }
  if (name.endsWith(".doc")) return "Old .doc files are not supported. Save the file as .docx in Word and upload it again.";
  if (name.endsWith(".docm")) return "Word files with macros are not supported. Save the file as .docx and upload it again.";
  return "Only PDF and Word (.docx) files can be uploaded.";
}
