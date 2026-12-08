/**
 * Accounts, institutions and the activity log (ADR 0008). Not part of the CLAUDE.md contracts.
 * Mirrors backend/app/schemas/auth.py, institution.py and activity.py.
 */
import type { AnalysisStatus, ISODateTime, UUID } from "./contracts";

export type UserRole = "lecturer" | "admin" | "platform_admin";
/** Roles the API can give; platform admins are created with the CLI only. */
export type AssignableRole = Exclude<UserRole, "platform_admin">;

export interface LoginRequest {
  email: string;
  password: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: "bearer";
}

export interface User {
  id: UUID;
  email: string;
  full_name: string | null;
  role: UserRole;
  institution_id: UUID | null;
  is_active: boolean;
  last_login_at: ISODateTime | null;
  created_at: ISODateTime;
}

export interface Me extends User {
  institution_name: string | null;
}

export interface UserCreate {
  email: string;
  password: string;
  full_name?: string | null;
  role?: AssignableRole;
  institution_id?: UUID | null;
}

export interface UserUpdate {
  full_name?: string | null;
  role?: AssignableRole;
  is_active?: boolean;
}

export interface PasswordChange {
  current_password: string;
  new_password: string;
}

export interface Page<T> {
  total: number;
  offset: number;
  limit: number;
  items: T[];
}

export type ActivityAction =
  | "login"
  | "login_failed"
  | "password_changed"
  | "user_created"
  | "user_updated"
  | "user_password_reset"
  | "institution_created"
  | "institution_updated"
  | "document_uploaded"
  | "analysis_started"
  | "match_excluded"
  | "match_included"
  | "source_excluded"
  | "source_included"
  | "report_exported"
  | "repository_added"
  | "repository_removed"
  | "repository_moved"
  | "category_created"
  | "category_updated"
  | "category_deleted";

export interface ActivityEvent {
  id: UUID;
  created_at: ISODateTime;
  action: ActivityAction;
  actor_id: UUID | null;
  actor_email: string | null;
  actor_name: string | null;
  institution_id: UUID | null;
  target_type: string | null;
  target_id: UUID | null;
  details: Record<string, unknown>;
}

export interface UsageTotals {
  users: number;
  active_users: number;
  documents: number;
  analyses: number;
  repository_documents: number;
}

export interface UserUsage {
  user_id: UUID;
  email: string;
  full_name: string | null;
  role: UserRole;
  is_active: boolean;
  documents: number;
  analyses: number;
  last_login_at: ISODateTime | null;
}

export interface MonthUsage {
  month: string; // "2026-12"
  documents: number;
  analyses: number;
}

export interface InstitutionStats {
  totals: UsageTotals;
  users: UserUsage[];
  months: MonthUsage[];
}

/** GET /dashboard: the signed-in person's own work (backend/app/schemas/dashboard.py). */
export interface DashboardTotals {
  documents: number;
  analyses: number;
  in_progress: number;
  not_analysed: number;
}

export interface DashboardAnalysis {
  analysis_id: UUID;
  document_id: UUID;
  document_title: string;
  status: AnalysisStatus;
  progress: number;
  stage: string | null;
  created_at: ISODateTime;
  completed_at: ISODateTime | null;
  similarity_percent: number | null; // completed analyses only
}

export interface DashboardDocument {
  document_id: UUID;
  title: string;
  created_at: ISODateTime;
}

export interface Dashboard {
  totals: DashboardTotals;
  in_progress: DashboardAnalysis[]; // oldest first
  recent: DashboardAnalysis[]; // completed or failed, newest first
  not_analysed: DashboardDocument[]; // newest first
  months: MonthUsage[];
}

export interface InstitutionSummary {
  id: UUID;
  name: string;
  is_active: boolean;
  created_at: ISODateTime;
  users: number;
  documents: number;
  analyses: number;
  last_activity_at: ISODateTime | null;
}

export interface InstitutionCreate {
  name: string;
  admin_email: string;
  admin_password: string;
  admin_full_name?: string | null;
}

export interface InstitutionCreated {
  institution: InstitutionSummary;
  admin: User;
}

export interface InstitutionUpdate {
  name?: string;
  is_active?: boolean;
}
