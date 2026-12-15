import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createFileRoute, Link } from "@tanstack/react-router";
import { useEffect, useState } from "react";

import { STAGES, contact, leadQuery, patchLead } from "../../api/crm";

function LeadDetail() {
  const { leadId } = Route.useParams();
  const queryClient = useQueryClient();
  const { data, isPending, error } = useQuery(leadQuery(leadId));
  const [notes, setNotes] = useState("");
  const [message, setMessage] = useState<string | null>(null);

  useEffect(() => {
    if (data !== undefined) {
      setNotes(data.notes ?? "");
    }
  }, [data]);

  const saveNotes = useMutation({
    mutationFn: () => patchLead(leadId, { notes }),
    onSuccess: () => {
      setMessage("Notas salvas");
      void queryClient.invalidateQueries({ queryKey: ["lead", leadId] });
      void queryClient.invalidateQueries({ queryKey: ["leads"] });
    },
    onError: (err: Error) => setMessage(err.message),
  });

  const outreach = useMutation({
    mutationFn: () => contact(leadId),
    onSuccess: (result) => {
      setMessage(`E-mail sendo enviado para ${result.to_address}`);
      void queryClient.invalidateQueries({ queryKey: ["lead", leadId] });
      void queryClient.invalidateQueries({ queryKey: ["leads"] });
    },
    onError: (err: Error) => setMessage(err.message),
  });

  if (isPending) {
    return <p className="p-8 text-neutral-500">Carregando…</p>;
  }
  if (error) {
    return <p className="p-8 text-red-600">{error.message}</p>;
  }

  return (
    <div className="min-h-full bg-neutral-50">
      <header className="flex items-center justify-between border-b border-neutral-200 px-6 py-3">
        <h1 className="text-lg font-semibold">{data.name}</h1>
        <Link to="/" className="text-sm text-neutral-600 hover:text-neutral-900">
          ← Funil
        </Link>
      </header>
      <main className="mx-auto max-w-2xl p-6">
        <dl className="mb-6 grid grid-cols-2 gap-x-6 gap-y-2 text-sm">
          {[
            ["Cargo", data.title],
            ["Empresa", data.company],
            ["E-mail", data.email],
            ["Localização", data.location],
            ["Estágio", STAGES.find((s) => s.key === data.stage)?.label ?? data.stage],
          ].map(([label, value]) => (
            <div key={label}>
              <dt className="font-medium text-neutral-500">{label}</dt>
              <dd>{value ?? "—"}</dd>
            </div>
          ))}
          {data.linkedin_url !== null && (
            <div className="col-span-2">
              <dt className="font-medium text-neutral-500">LinkedIn</dt>
              <dd>
                <a href={data.linkedin_url} className="text-blue-700 hover:underline" rel="noreferrer">
                  {data.linkedin_url}
                </a>
              </dd>
            </div>
          )}
        </dl>

        <div className="mb-6 flex gap-2">
          <button
            type="button"
            onClick={() => outreach.mutate()}
            disabled={outreach.isPending || data.email === null}
            className="rounded bg-neutral-900 px-4 py-2 text-sm font-medium text-white disabled:opacity-40"
          >
            {outreach.isPending ? "Enviando…" : "Enviar abordagem"}
          </button>
        </div>

        <section className="mb-6">
          <h2 className="mb-2 text-sm font-semibold">Notas</h2>
          <textarea
            value={notes}
            onChange={(event) => setNotes(event.target.value)}
            rows={4}
            className="w-full rounded border border-neutral-300 bg-white p-2 text-sm"
          />
          <button
            type="button"
            onClick={() => saveNotes.mutate()}
            disabled={saveNotes.isPending}
            className="mt-2 rounded border border-neutral-300 bg-white px-3 py-1.5 text-sm disabled:opacity-40"
          >
            {saveNotes.isPending ? "Salvando…" : "Salvar notas"}
          </button>
        </section>

        <section>
          <h2 className="mb-2 text-sm font-semibold">Histórico de e-mails</h2>
          {data.emails.length === 0 && <p className="text-sm text-neutral-500">Nenhum e-mail ainda.</p>}
          <ul className="flex flex-col gap-2">
            {data.emails.map((email) => (
              <li key={email.id} className="rounded border border-neutral-200 bg-white p-3 text-sm">
                <div className="flex items-center justify-between">
                  <span className="font-medium">{email.subject}</span>
                  <span
                    className={
                      email.status === "sent"
                        ? "rounded-full bg-green-100 px-2 text-xs text-green-800"
                        : "rounded-full bg-red-100 px-2 text-xs text-red-800"
                    }
                  >
                    {email.test_mode ? "teste · " : ""}
                    {email.status === "sent" ? "enviado" : "falhou"}
                  </span>
                </div>
                <p className="mt-1 text-xs text-neutral-500">
                  para {email.to_address} · {new Date(email.sent_at).toLocaleString("pt-BR")}
                </p>
                {email.error !== null && <p className="mt-1 text-xs text-red-600">{email.error}</p>}
              </li>
            ))}
          </ul>
        </section>

        {message !== null && <p className="mt-4 text-sm text-amber-700">{message}</p>}
      </main>
    </div>
  );
}

export const Route = createFileRoute("/leads/$leadId")({
  component: LeadDetail,
});
