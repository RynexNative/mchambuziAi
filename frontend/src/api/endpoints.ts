/**
 * One function per API endpoint the app uses (CLAUDE.md section 10, ADR 0008).
 * Screens call these; they never build URLs themselves.
 */
import type {
  ActivityAction,
  ActivityEvent,
  Dashboard,
  InstitutionCreate,
  InstitutionCreated,
  InstitutionStats,
  InstitutionSummary,
  InstitutionUpdate,
  Me,
  Page,
  PasswordChange,
  TokenResponse,
  User,
  UserCreate,
  UserRole,
  UserUpdate,
} from "../types/accounts";
import type {
  Analysis,
  Chunk,
  Document,
  Match,
  Report,
  Section,
  SourceExclusion,
  UUID,
} from "../types/contracts";
import type { CategoryInput, LibraryCategory } from "../types/library";
import { request, requestFile } from "./client";
import { uploadWithProgress } from "./upload";

type Signal = { signal?: AbortSignal };

// --- Auth and own account --------------------------------------------------------------------

export const authApi = {
  login: (email: string, password: string) =>
    request<TokenResponse>("/auth/login", { method: "POST", json: { email, password } }),
  me: ({ signal }: Signal = {}) => request<Me>("/auth/me", { signal }),
  changePassword: (body: PasswordChange) =>
    request<TokenResponse>("/auth/password", { method: "POST", json: body }),
};

// --- Documents and analyses ------------------------------------------------------------------

export const documentsApi = {
  list: (query: { offset: number; limit: number; uploaded_by?: UUID }, { signal }: Signal = {}) =>
    request<Document[]>("/documents", { query, signal }),
  get: (id: UUID, { signal }: Signal = {}) => request<Document>(`/documents/${id}`, { signal }),
  text: (id: UUID, { signal }: Signal = {}) =>
    request<{ document_id: UUID; text: string }>(`/documents/${id}/text`, { signal }),
  sections: (id: UUID, { signal }: Signal = {}) =>
    request<Section[]>(`/documents/${id}/sections`, { signal }),
  chunks: (id: UUID, offset: number, limit: number, { signal }: Signal = {}) =>
    request<Page<Chunk>>(`/documents/${id}/chunks`, { query: { offset, limit }, signal }),
  upload: (form: FormData, onProgress: (fraction: number) => void, signal?: AbortSignal) =>
    uploadWithProgress<Document>("/documents", form, onProgress, signal),
  analyses: (id: UUID, { signal }: Signal = {}) =>
    request<Analysis[]>(`/documents/${id}/analyses`, { signal }),
  /** Without `categoryIds` the whole thesis library is compared; with them, only those categories. */
  startAnalysis: (id: UUID, categoryIds?: UUID[]) =>
    request<Analysis>(`/documents/${id}/analyses`, {
      method: "POST",
      json: categoryIds?.length ? { category_ids: categoryIds } : {},
    }),
};

export const analysesApi = {
  get: (id: UUID, { signal }: Signal = {}) => request<Analysis>(`/analyses/${id}`, { signal }),
  report: (id: UUID, { signal }: Signal = {}) =>
    request<Report>(`/analyses/${id}/report`, { signal }),
  matches: (id: UUID, offset: number, limit: number, { signal }: Signal = {}) =>
    request<Page<Match>>(`/analyses/${id}/matches`, { query: { offset, limit }, signal }),
  setMatchExcluded: (id: UUID, matchId: UUID, excluded: boolean) =>
    request<Match>(`/analyses/${id}/matches/${matchId}`, {
      method: "PATCH",
      json: { excluded_by_user: excluded },
    }),
  setSourceExcluded: (id: UUID, body: SourceExclusion) =>
    request<Report>(`/analyses/${id}/exclude-source`, { method: "POST", json: body }),
  reportPdf: (id: UUID) => requestFile(`/analyses/${id}/report.pdf`),
};

/** Every match of an analysis (the API pages them; reports rarely have more than a few hundred). */
export async function allMatches(id: UUID, signal?: AbortSignal): Promise<Match[]> {
  const pageSize = 500;
  const first = await analysesApi.matches(id, 0, pageSize, { signal });
  const items = [...first.items];
  while (items.length < first.total) {
    const next = await analysesApi.matches(id, items.length, pageSize, { signal });
    if (next.items.length === 0) break;
    items.push(...next.items);
  }
  return items;
}

// --- Repository (institution admins) ---------------------------------------------------------

export const repositoryApi = {
  list: (query: { offset: number; limit: number; category_id?: UUID }, { signal }: Signal = {}) =>
    request<Document[]>("/repository/documents", { query: { ...query }, signal }),
  /** The form must carry `category_id`: every library document belongs to a category. */
  upload: (form: FormData, onProgress: (fraction: number) => void, signal?: AbortSignal) =>
    uploadWithProgress<Document>("/repository/documents", form, onProgress, signal),
  add: (id: UUID, categoryId: UUID) =>
    request<Document>(`/repository/documents/${id}`, {
      method: "POST",
      json: { category_id: categoryId },
    }),
  move: (id: UUID, categoryId: UUID) =>
    request<Document>(`/repository/documents/${id}`, {
      method: "PATCH",
      json: { category_id: categoryId },
    }),
  remove: (id: UUID) => request<void>(`/repository/documents/${id}`, { method: "DELETE" }),
  categories: ({ signal }: Signal = {}) =>
    request<LibraryCategory[]>("/repository/categories", { signal }),
  createCategory: (body: CategoryInput) =>
    request<LibraryCategory>("/repository/categories", { method: "POST", json: body }),
  updateCategory: (id: UUID, body: CategoryInput) =>
    request<LibraryCategory>(`/repository/categories/${id}`, { method: "PATCH", json: body }),
  deleteCategory: (id: UUID) => request<void>(`/repository/categories/${id}`, { method: "DELETE" }),
};

// --- People, activity and statistics ---------------------------------------------------------

export interface UserFilters {
  institution_id?: UUID;
  role?: UserRole;
  is_active?: boolean;
  q?: string;
  offset: number;
  limit: number;
}

export const usersApi = {
  list: (query: UserFilters, { signal }: Signal = {}) =>
    request<Page<User>>("/users", { query: { ...query }, signal }),
  create: (body: UserCreate) => request<User>("/auth/register", { method: "POST", json: body }),
  update: (id: UUID, body: UserUpdate) =>
    request<User>(`/users/${id}`, { method: "PATCH", json: body }),
  resetPassword: (id: UUID, newPassword: string) =>
    request<void>(`/users/${id}/password`, { method: "POST", json: { new_password: newPassword } }),
};

export interface ActivityFilters {
  user_id?: UUID;
  action?: ActivityAction;
  institution_id?: UUID;
  offset: number;
  limit: number;
}

export const activityApi = {
  list: (query: ActivityFilters, { signal }: Signal = {}) =>
    request<Page<ActivityEvent>>("/activity", { query: { ...query }, signal }),
  stats: (months: number, { signal }: Signal = {}) =>
    request<InstitutionStats>("/stats", { query: { months }, signal }),
  /** The signed-in person's own work (lecturers and admins). */
  dashboard: (months: number, { signal }: Signal = {}) =>
    request<Dashboard>("/dashboard", { query: { months }, signal }),
};

// --- Institutions (platform admins) ----------------------------------------------------------

export const institutionsApi = {
  list: ({ signal }: Signal = {}) =>
    request<InstitutionSummary[]>("/platform/institutions", { signal }),
  create: (body: InstitutionCreate) =>
    request<InstitutionCreated>("/platform/institutions", { method: "POST", json: body }),
  update: (id: UUID, body: InstitutionUpdate) =>
    request<InstitutionSummary>(`/platform/institutions/${id}`, { method: "PATCH", json: body }),
};
