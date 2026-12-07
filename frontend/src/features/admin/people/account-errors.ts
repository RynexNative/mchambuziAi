import { ApiError } from "../../../api/client";
import { errorText } from "../../../api/error-text";
import type { AppMessages } from "../../../i18n/messages/app-en";

/**
 * Server messages about accounts, in the interface language. The API answers in English; the
 * ones a reviewer is likely to meet are translated here, anything else is shown as sent.
 */
export function accountErrorText(error: unknown, text: AppMessages): string {
  if (error instanceof ApiError && error.status === 409) {
    if (error.detail.includes("email already exists")) return text.users.exists;
    if (error.detail.includes("your own admin access")) return text.users.selfLock;
    if (error.detail.includes("at least one active admin")) return text.users.lastAdmin;
    if (error.detail.includes("institution with this name")) return text.institutions.nameTaken;
  }
  return errorText(error, text.states);
}
