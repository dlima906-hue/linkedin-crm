import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createFileRoute, Link } from "@tanstack/react-router";
import { useEffect, useState } from "react";

import { patchSettings, settingsQuery } from "../api/crm";

function SettingsPage() {
  const queryClient = useQueryClient();
  const { data, isPending, error } = useQuery(settingsQuery);
  const [message, setMessage] = useState<string | null>(null);

  const [pitch, setPitch] = useState("");
  const [senderName, setSenderName] = useState("");
  const [testEmail, setTestEmail] = useState("");
  const [dailyCap, setDailyCap] = useState(20);
  const [testMode, setTestMode] = useState(true);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    if (data !== undefined && !loaded) {
      setPitch(data.pitch);
      setSenderName(data.sender_name);
      setTestEmail(data.test_email ?? "");
      setDailyCap(data.daily_cap);
      setTestMode(data.test_mode);
      setLoaded(true);
    }
  }, [data, loaded]);

  const save = useMutation({
    mutationFn: () =>
      patchSettings({
        pitch,
        sender_name: senderName,
        test_mode: testMode,
        test_email: testEmail === "" ? null : testEmail,
        daily_cap: dailyCap,
      }),
    onSuccess: (saved) => {
      setMessage(
        saved.test_mode
          ? "Salvo. Modo de teste ativo: todo e-mail vai para o seu endereço."
          : "Salvo. Modo real ativo: os e-mails vão para os leads.",
      );
      void queryClient.invalidateQueries({ queryKey: ["settings"] });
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
        <h1 className="text-lg font-semibold">Configurações de abordagem</h1>
        <Link to="/" className="text-sm text-neutral-600 hover:text-neutral-900">
          ← Funil
        </Link>
      </header>
      <main className="mx-auto max-w-2xl p-6">
        <form
          className="flex flex-col gap-4"
          onSubmit={(event) => {
            event.preventDefault();
            setMessage(null);
            save.mutate();
          }}
        >
          <label className="flex flex-col gap-1 text-sm">
            <span className="font-medium">Proposta (pitch)</span>
            <textarea
              value={pitch}
              onChange={(event) => setPitch(event.target.value)}
              rows={4}
              placeholder="O que você oferece e para quem. A IA usa isto para escrever o e-mail."
              className="rounded border border-neutral-300 bg-white p-2"
            />
          </label>
          <label className="flex flex-col gap-1 text-sm">
            <span className="font-medium">Seu nome (assinatura)</span>
            <input
              value={senderName}
              onChange={(event) => setSenderName(event.target.value)}
              className="rounded border border-neutral-300 bg-white p-2"
            />
          </label>
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={testMode} onChange={(event) => setTestMode(event.target.checked)} />
            <span className="font-medium">Modo de teste</span>
            <span className="text-neutral-500">(todo e-mail vai para o endereço abaixo)</span>
          </label>
          <label className="flex flex-col gap-1 text-sm">
            <span className="font-medium">E-mail de teste</span>
            <input
              type="email"
              value={testEmail}
              onChange={(event) => setTestEmail(event.target.value)}
              className="rounded border border-neutral-300 bg-white p-2"
            />
          </label>
          <label className="flex flex-col gap-1 text-sm">
            <span className="font-medium">Limite diário de envios reais</span>
            <input
              type="number"
              min={1}
              max={100}
              value={dailyCap}
              onChange={(event) => setDailyCap(Number(event.target.value))}
              className="w-24 rounded border border-neutral-300 bg-white p-2"
            />
          </label>
          <button
            type="submit"
            disabled={save.isPending}
            className="w-fit rounded bg-neutral-900 px-4 py-2 text-sm font-medium text-white disabled:opacity-40"
          >
            {save.isPending ? "Salvando…" : "Salvar"}
          </button>
        </form>
        {message !== null && <p className="mt-4 text-sm text-amber-700">{message}</p>}
      </main>
    </div>
  );
}

export const Route = createFileRoute("/settings")({
  component: SettingsPage,
});
