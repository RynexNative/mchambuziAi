/** App paths in one place. Screens link with these, never with hand-written strings. */
export const routes = {
  home: "/",
  login: "/login",
  app: "/app",
  dashboard: "/app/dashboard",
  documents: "/app/documents",
  document: (id: string) => `/app/documents/${id}`,
  analysis: (id: string) => `/app/analyses/${id}`,
  repository: "/app/repository",
  libraryDocument: (id: string) => `/app/repository/${id}`,
  users: "/app/people",
  activity: "/app/activity",
  overview: "/app/overview",
  institutions: "/app/institutions",
  account: "/app/account",
} as const;

/** Add query parameters to a path, skipping empty ones. */
export function withQuery(path: string, query: Record<string, string | undefined>): string {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(query)) if (value) params.set(key, value);
  const search = params.toString();
  return search ? `${path}?${search}` : path;
}
