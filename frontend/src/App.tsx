import { Disclaimer } from "./components/disclaimer";

export function App() {
  return (
    <main className="mx-auto flex min-h-screen w-full max-w-3xl flex-col justify-center gap-4 px-4 py-16">
      <h1 className="text-3xl font-semibold tracking-tight">Chanzo</h1>
      <p className="text-lg">Similarity checking for academic work in English and Kiswahili.</p>
      <Disclaimer />
    </main>
  );
}
