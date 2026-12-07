import { ApiError } from "./client";

interface StateMessages {
  networkError: string;
  serverError: string;
  notFound: string;
  forbidden: string;
  sessionEnded: string;
}

/**
 * Friendly text for a failed request. Server messages are already safe to show, so they are used
 * for 4xx answers the UI has no special wording for.
 */
export function errorText(error: unknown, messages: StateMessages): string {
  if (!(error instanceof ApiError)) return messages.serverError;
  if (error.isNetwork) return messages.networkError;
  if (error.status >= 500) return messages.serverError;
  if (error.status === 401) return messages.sessionEnded;
  if (error.status === 403) return messages.forbidden;
  if (error.status === 404) return messages.notFound;
  return error.detail || messages.serverError;
}

export function isStatus(error: unknown, status: number): boolean {
  return error instanceof ApiError && error.status === status;
}
