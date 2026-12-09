import { ApiError } from "../../api/client";
import { errorText } from "../../api/error-text";
import type { AppMessages } from "../../i18n/messages/app-en";

/** Thesis-library server messages in the interface language; anything else as sent. */
export function libraryErrorText(error: unknown, text: AppMessages): string {
  if (error instanceof ApiError && error.status === 409) {
    if (error.detail.includes("name already exists")) return text.library.nameTaken;
    if (error.detail.includes("still has documents")) return text.library.notEmpty;
    if (error.detail.includes("category first")) return text.library.noneYet;
  }
  return errorText(error, text.states);
}
