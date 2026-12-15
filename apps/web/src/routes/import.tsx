import { useMutation } from "@tanstack/react-query";
import { createFileRoute, Link } from "@tanstack/react-router";
import { useState } from "react";

import { importCsv } from "../api/crm";

function ImportPage() {
  const [result, setResult] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const upload = useMutation({
    mutationFn: (file: File) => importCsv(file),
    onSuccess: (data) => setResult(`${data.created} leads criados, ${data.duplicates} duplicatas ignoradas`),
    onError: (err: Error) => setError(err.message),
  });

  return (
    <div className="min-h-full bg-neutral-50">
      <header className="flex items-center justify-between border-b border-neutral-200 px-6 py-3">
        <h1 className="text-lg font-semibold">Importar CSV do LinkedIn</h1>
        <Link to="/" className="text-sm text-neutral-600 hover:text-neutral-900">
          ← Funil
        </Link>
      </header>
      <main className="mx-auto max-w-2xl p-6">
        <p className="mb-4 text-sm text-neutral-600">
          Exporte um CSV do LinkedIn (conexões, leads salvos ou Sales Navigator) e envie o arquivo
          aqui. Duplicatas são ignoradas automaticamente por e-mail ou URL do perfil.
        </p>
        <form
          className="flex flex-col gap-3"
          onSubmit={(event) => {
            event.preventDefault();
            const file = new FormData(event.currentTarget).get("csv");
            if (file instanceof File && file.size > 0) {
              setResult(null);
              setError(null);
              upload.mutate(file);
            }
          }}
        >
          <input
            type="file"
            name="csv"
            accept=".csv,text/csv"
            className="rounded border border-neutral-300 bg-white p-2 text-sm"
          />
          <button
            type="submit"
            disabled={upload.isPending}
            className="w-fit rounded bg-neutral-900 px-4 py-2 text-sm font-medium text-white disabled:opacity-40"
          >
            {upload.isPending ? "Importando…" : "Importar"}
          </button>
        </form>
        {result !== null && <p className="mt-4 text-sm text-green-700">{result}</p>}
        {error !== null && <p className="mt-4 text-sm text-red-600">{error}</p>}
      </main>
    </div>
  );
}

export const Route = createFileRoute("/import")({
  component: ImportPage,
});
