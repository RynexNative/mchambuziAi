import { RouterProvider } from "react-router";
import { router } from "./app/router";
import { ToastProvider } from "./components/feedback/toast";
import { AuthProvider } from "./features/auth/auth-provider";

export function App() {
  return (
    <AuthProvider>
      <ToastProvider>
        <RouterProvider router={router} />
      </ToastProvider>
    </AuthProvider>
  );
}
