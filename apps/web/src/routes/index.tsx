import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createFileRoute, Link } from "@tanstack/react-router";
import { useState } from "react";

import { STAGES, contact, leadsQuery, patchLead } from "../api/crm";

function LeadCard({ lead }: { lead: import("../api/generated/types.gen").LeadOut }) {
  const queryClient = useQueryClient();
  const [message, setMessage] = useState<string | null>(null);

  const move = useMutation({
    mutationFn: (stage: string) => patchLead(lead.id, { stage }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["leads"] }),
    onError: (error: Error) => setMessage(error.message),
  });

  const outreach = useMutation({
    mutationFn: () => contact(lead.id),
    onSuccess: (result) => {
      setMessage(
        result.test_mode
          ? `E-mail de teste sendo enviado para ${result.to_address}`
          : `E-mail sendo enviado para ${result.to_address}`,
      );
      void queryClient.invalidateQueries({ queryKey: ["leads"] });
    },
    onError: (error: Error) => setMessage(error.message),
  });

  return (
    <div className="rounded-lg border border-neutral-200 bg-white p-3 shadow-sm">
      <Link
        to="/leads/$leadId"
        params={{ leadId: lead.id }}
        className="font-medium text-neutral-900 hover:underline"
      >
        {lead.name}
      </Link>
      <p className="mt-0.5 text-xs text-neutral-500">
        {[lead.title, lead.company].filter(Boolean).join(" · ") || "Sem cargo/empresa"}
      </p>
      <p className="mt-0.5 truncate text-xs text-neutral-500">{lead.email ?? "Sem e-mail"}</p>
      <div className="mt-2 flex items-center gap-2">
        <select
          value={lead.stage}
          onChange={(event) => move.mutate(event.target.value)}
          className="rounded border border-neutral-300 px-1.5 py-1 text-xs"
          aria-label={`Estágio de ${lead.name}`}
        >
          {STAGES.map((stage) => (
            <option key={stage.key} value={stage.key}>
              {stage.label}
            </option>
          ))}
        </select>
        <button
          type="button"
          onClick={() => outreach.mutate()}
          disabled={outreach.isPending || !lead.email}
          className="rounded bg-neutral-900 px-2 py-1 text-xs font-medium text-white disabled:cursor-not-allowed disabled:opacity-40"
        >
          {outreach.isPending ? "Enviando…" : "Contactar"}
        </button>
      </div>
      {message !== null && <p className="mt-1.5 text-xs text-amber-700">{message}</p>}
    </div>
  );
}

function Board() {
  const { data, isPending, error } = useQuery(leadsQuery);

  if (isPending) {
    return <p className="p-8 text-neutral-500">Carregando leads…</p>;
  }
  if (error) {
    return <p className="p-8 text-red-600">{error.message}</p>;
  }

  return (
    <div className="flex gap-4 overflow-x-auto p-6">
      {STAGES.map((stage) => {
        const stageLeads = data.leads.filter((lead) => lead.stage === stage.key);
        return (
          <section key={stage.key} className="w-64 shrink-0">
            <h2 className="mb-2 flex items-center justify-between text-sm font-semibold text-neutral-700">
              {stage.label}
              <span className="rounded-full bg-neutral-200 px-2 text-xs">
                {data.counts[stage.key] ?? 0}
              </span>
            </h2>
            <div className="flex flex-col gap-2">
              {stageLeads.map((lead) => (
                <LeadCard key={lead.id} lead={lead} />
              ))}
              {stageLeads.length === 0 && (
                <p className="rounded border border-dashed border-neutral-300 p-3 text-xs text-neutral-400">
                  Vazio
                </p>
              )}
            </div>
          </section>
        );
      })}
    </div>
  );
}

function Header() {
  return (
    <header className="flex items-center justify-between border-b border-neutral-200 px-6 py-3">
      <h1 className="text-lg font-semibold">LinkedIn CRM</h1>
      <nav className="flex gap-4 text-sm">
        <Link to="/" className="font-medium text-neutral-900">
          Funil
        </Link>
        <Link to="/import" className="text-neutral-600 hover:text-neutral-900">
          Importar CSV
        </Link>
        <Link to="/settings" className="text-neutral-600 hover:text-neutral-900">
          Configurações
        </Link>
      </nav>
    </header>
  );
}

function Funnel() {
  return (
    <div className="min-h-full bg-neutral-50">
      <Header />
      <Board />
    </div>
  );
}

export const Route = createFileRoute("/")({
  component: Funnel,
});
