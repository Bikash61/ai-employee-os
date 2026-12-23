"use client";
import { useState } from "react";
import { Button, Check, Dialog, Empty, Field, Input, Load, PageHeader, Tag, useAction } from "@/components/ui";
import { api, useApi } from "@/lib/api";
import { num } from "@/lib/format";
import type { Client, Me, Person } from "@/lib/types";

type Editing = { kind: "client"; id?: string; name: string; industry: string; active: boolean } | { kind: "project"; id: string; name: string } | { kind: "access"; id: string; name: string; ids: string[] };

export default function Clients() {
  const { data, error, mutate } = useApi<Client[]>("/clients");
  const { data: people } = useApi<Person[]>("/employees");
  const { data: me } = useApi<Me>("/me");
  const [edit, setEdit] = useState<Editing | null>(null);
  const [query, setQuery] = useState("");
  const action = useAction();
  const founder = me?.role === "founder";
  const agents = (people ?? []).filter((p) => p.kind === "ai_agent");
  const save = async (path: string, method: string, body: unknown) => { if (await action.run(() => api(path, method, body))) { await mutate(); setEdit(null); } };
  const add = <Button kind="primary" onClick={() => setEdit({ kind: "client", name: "", industry: "", active: true })}>Add client</Button>;
  const shown = agents.filter((p) => `${p.name} ${p.title}`.toLowerCase().includes(query.toLowerCase()));
  return (
    <>
      <PageHeader title="Clients" intro="An agent can only work on a client it has been given access to.">{founder && add}</PageHeader>
      <Load data={data} error={error}>{(clients) => clients.length ? (
        <ul className="divide-y divide-line border-y border-line">
          {clients.map((c) => (
            <li key={c.id} className="flex flex-wrap items-start justify-between gap-4 py-4">
              <div className="min-w-0"><h2>{c.name} {!c.active && <Tag>Inactive</Tag>}</h2><p className="text-sm text-muted">{c.industry || "Industry not set"}</p>
                <p className="mt-2 text-sm">{c.projects.length ? `Projects: ${c.projects.map((p) => p.name).join(", ")}` : "No projects yet"}</p>
                <p className="text-sm">{c.agent_ids.length ? `${num(c.agent_ids.length)} ${c.agent_ids.length === 1 ? "agent has" : "agents have"} access` : "No agents have access yet"}</p></div>
              {founder && <div className="flex flex-wrap gap-2">
                <Button onClick={() => { setQuery(""); setEdit({ kind: "access", id: c.id, name: c.name, ids: c.agent_ids }); }}>Agent access</Button>
                <Button onClick={() => setEdit({ kind: "project", id: c.id, name: "" })}>Add project</Button>
                <Button onClick={() => setEdit({ kind: "client", id: c.id, name: c.name, industry: c.industry, active: c.active })}>Edit</Button></div>}
            </li>
          ))}
        </ul>
      ) : <Empty title="No clients yet">{founder ? "Add one, then choose which agents may work with it." : "The founder hasn't given you access to any clients."}</Empty>}</Load>
      {edit?.kind === "client" && <Dialog title={edit.id ? "Edit client" : "Add client"} submit={edit.id ? "Save changes" : "Add client"} busy={action.busy} error={action.error} onClose={() => setEdit(null)}
        onSubmit={() => save(edit.id ? `/clients/${edit.id}` : "/clients", edit.id ? "PUT" : "POST", { name: edit.name, industry: edit.industry, active: edit.active })}>
        <Field label="Company name"><Input required maxLength={160} value={edit.name} onChange={(e) => setEdit({ ...edit, name: e.target.value })} /></Field>
        <Field label="Industry"><Input maxLength={120} value={edit.industry} onChange={(e) => setEdit({ ...edit, industry: e.target.value })} /></Field>
        {edit.id && <Check label="Active" hint="Agents stop taking work for an inactive client." checked={edit.active} onChange={(e) => setEdit({ ...edit, active: e.target.checked })} />}</Dialog>}
      {edit?.kind === "project" && <Dialog title="Add project" submit="Add project" busy={action.busy} error={action.error} onClose={() => setEdit(null)} onSubmit={() => save(`/clients/${edit.id}/projects`, "POST", { name: edit.name })}>
        <Field label="Project name"><Input required maxLength={160} value={edit.name} onChange={(e) => setEdit({ ...edit, name: e.target.value })} /></Field></Dialog>}
      {edit?.kind === "access" && <Dialog title={`Who can work on ${edit.name}?`} submit="Save access" busy={action.busy} error={action.error} onClose={() => setEdit(null)} onSubmit={() => save(`/clients/${edit.id}/access`, "PUT", { employee_ids: edit.ids })}>
        <p className="text-sm text-muted">For delegated work, include the manager and the team members it will use. {num(edit.ids.length)} selected.</p>
        <Input type="search" aria-label="Search agents" placeholder="Search name or title" value={query} onChange={(e) => setQuery(e.target.value)} />
        <div className="max-h-72 space-y-2 overflow-auto rounded-md border border-line p-3">{shown.map((p) => <Check key={p.id} label={p.name} hint={p.title} checked={edit.ids.includes(p.id)}
          onChange={(e) => setEdit({ ...edit, ids: e.target.checked ? [...edit.ids, p.id] : edit.ids.filter((i) => i !== p.id) })} />)}</div>
        <div className="flex gap-2"><Button onClick={() => setEdit({ ...edit, ids: [...new Set([...edit.ids, ...shown.map((p) => p.id)])] })}>Select all shown</Button><Button onClick={() => setEdit({ ...edit, ids: [] })}>Clear</Button></div></Dialog>}
    </>
  );
}
