/** Checks the browser can make before sending a file. The server checks again by content. */

const ACCEPTED_EXTENSIONS = [".pdf", ".docx"];
export const ACCEPT_ATTRIBUTE =
  ".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document";
export const MAX_TITLE_LENGTH = 500;

export type FileProblem = "wrongType" | "tooLarge" | "empty";

export function fileProblem(file: File, maxMb: number): FileProblem | null {
  const name = file.name.toLowerCase();
  if (!ACCEPTED_EXTENSIONS.some((extension) => name.endsWith(extension))) return "wrongType";
  if (file.size === 0) return "empty";
  if (file.size > maxMb * 1024 * 1024) return "tooLarge";
  return null;
}

/** "Tasnifu_ya_Kilimo.pdf" -> "Tasnifu ya Kilimo": a readable default title. */
export function titleFromFilename(filename: string): string {
  return filename
    .replace(/\.[^.]+$/, "")
    .replace(/[_]+/g, " ")
    .trim()
    .slice(0, MAX_TITLE_LENGTH);
}
