import { createBrowserRouter, Navigate } from "react-router";
import { AccountPage } from "../features/account/account-page";
import { ActivityPage } from "../features/admin/activity-page";
import { OverviewPage } from "../features/admin/overview-page";
import { PeoplePage } from "../features/admin/people/people-page";
import { RepositoryPage } from "../features/admin/repository-page";
import { AnalysisPage } from "../features/analyses/analysis-page";
import { AppIndex, RequireAuth, RequireRole } from "../features/auth/guards";
import { LoginPage } from "../features/auth/login-page";
import { isInstitutionAdmin, isPlatformAdmin, worksWithDocuments } from "../features/auth/roles";
import { DocumentPage } from "../features/documents/document-page";
import { DocumentsPage } from "../features/documents/documents-page";
import { LandingPage } from "../features/landing/landing-page";
import { InstitutionsPage } from "../features/platform/institutions-page";
import { AppShell } from "../features/shell/app-shell";
import type { Me } from "../types/accounts";

const manager = (me: Me) => isInstitutionAdmin(me) || isPlatformAdmin(me);

/** Every screen and who may open it. The API enforces the same rules again. */
export const router = createBrowserRouter([
  { path: "/", element: <LandingPage /> },
  { path: "/login", element: <LoginPage /> },
  {
    path: "/app",
    element: <RequireAuth />,
    children: [
      {
        element: <AppShell />,
        children: [
          { index: true, element: <AppIndex /> },
          {
            path: "documents",
            element: (
              <RequireRole allow={worksWithDocuments}>
                <DocumentsPage />
              </RequireRole>
            ),
          },
          {
            path: "documents/:documentId",
            element: (
              <RequireRole allow={worksWithDocuments}>
                <DocumentPage />
              </RequireRole>
            ),
          },
          {
            path: "analyses/:analysisId",
            element: (
              <RequireRole allow={worksWithDocuments}>
                <AnalysisPage />
              </RequireRole>
            ),
          },
          {
            path: "repository",
            element: (
              <RequireRole allow={isInstitutionAdmin}>
                <RepositoryPage />
              </RequireRole>
            ),
          },
          {
            path: "people",
            element: (
              <RequireRole allow={manager}>
                <PeoplePage />
              </RequireRole>
            ),
          },
          {
            path: "activity",
            element: (
              <RequireRole allow={manager}>
                <ActivityPage />
              </RequireRole>
            ),
          },
          {
            path: "overview",
            element: (
              <RequireRole allow={isInstitutionAdmin}>
                <OverviewPage />
              </RequireRole>
            ),
          },
          {
            path: "institutions",
            element: (
              <RequireRole allow={isPlatformAdmin}>
                <InstitutionsPage />
              </RequireRole>
            ),
          },
          { path: "account", element: <AccountPage /> },
          { path: "*", element: <Navigate to="/app" replace /> },
        ],
      },
    ],
  },
  { path: "*", element: <Navigate to="/" replace /> },
]);
