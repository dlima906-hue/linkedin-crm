import { queryOptions } from "@tanstack/react-query";

import {
  contactLead,
  getLead,
  getSettings,
  importLeadsCsv,
  listLeads,
  updateLead,
  updateSettings,
} from "./generated";
import { unwrap } from "./unwrap";

export const STAGES = [
  { key: "novo", label: "Novo" },
  { key: "contactar", label: "Contactar" },
  { key: "contactado", label: "Contactado" },
  { key: "respondeu", label: "Respondeu" },
  { key: "reuniao", label: "Reunião" },
  { key: "ganho", label: "Ganho" },
  { key: "perdido", label: "Perdido" },
] as const;

export const leadsQuery = queryOptions({
  queryKey: ["leads"],
  queryFn: () => unwrap(listLeads({ throwOnError: true })),
});

export const leadQuery = (leadId: string) =>
  queryOptions({
    queryKey: ["lead", leadId],
    queryFn: () => unwrap(getLead({ path: { lead_id: leadId }, throwOnError: true })),
  });

export const settingsQuery = queryOptions({
  queryKey: ["settings"],
  queryFn: () => unwrap(getSettings({ throwOnError: true })),
});

export const importCsv = (file: File) => {
  const body = { file };
  return unwrap(importLeadsCsv({ body, throwOnError: true }));
};

export const patchLead = (leadId: string, patch: { stage?: string; notes?: string }) =>
  unwrap(updateLead({ path: { lead_id: leadId }, body: patch, throwOnError: true }));

export const contact = (leadId: string) =>
  unwrap(contactLead({ path: { lead_id: leadId }, throwOnError: true }));

export const patchSettings = (patch: {
  pitch?: string;
  sender_name?: string;
  test_mode?: boolean;
  test_email?: string | null;
  daily_cap?: number;
}) => unwrap(updateSettings({ body: patch, throwOnError: true }));
