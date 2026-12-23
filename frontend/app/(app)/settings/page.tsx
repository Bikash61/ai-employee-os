"use client";
import { useState } from "react";
import { mutate as refresh } from "swr";
import { Button, Check, Dialog, Field, Input, Load, PageHeader, Problem, Select, Table, Tag, useAction } from "@/components/ui";
import { api, useApi } from "@/lib/api";
import { num } from "@/lib/format";
import type { Client, Department, SettingsData } from "@/lib/types";

const PROVIDER: Record<string, string> = { openai: "OpenAI", anthropic: "Anthropic" };
const NEW_MODEL = { id: "", name: "", description: "", provider: "openai", model: "", max_output_tokens: 4000, input_price: "", output_price: "", fallback_id: "" };
const NEW_USER = { name: "", email: "", password: "", role: "manager", department_id: "", client_ids: [] as string[] };

export default function SettingsPage() {
  const { data, error, mutate } = useApi<SettingsData>("/settings");
  const { data: departments } = useApi<Department[]>("/departments");
  const { data: clients } = useApi<Client[]>("/clients");
  const [model, setModel] = useState<typeof NEW_MODEL | null>(null);
  const [user, setUser] = useState<typeof NEW_USER | null>(null);
  const [company, setCompany] = useState<{ name: string; limit: string } | null>(null);
  const action = useAction();
  const popup = useAction();
  const reload = () => Promise.all([mutate(), refresh("/me")]);
  const price = (v: string) => (v === "" ? null : Number(v));

  return (
    <>
      <PageHeader title="Settings" />
      <Load data={data} error={error}>{(s) => {
        const form = company ?? { name: s.company.name, limit: String(s.company.monthly_token_limit) };
        return (
          <div className="space-y-12">
            <Problem>{action.error}</Problem>
            <section className="flex flex-wrap items-center justify-between gap-4 rounded-lg bg-mist p-5">
              <div><h2>{s.company.paused ? "All agents are paused" : "Agents are running"}</h2><p className="text-sm text-muted">{s.company.paused ? "Queued work is safe and will continue when you resume." : "Pausing stops any new work from starting, across the whole company."}</p></div>
              <Button kind={s.company.paused ? "primary" : "danger"} disabled={action.busy} onClick={() => action.run(async () => { await api("/settings/pause", "POST", { paused: !s.company.paused }); await reload(); })}>{s.company.paused ? "Resume all agents" : "Pause all agents"}</Button>
            </section>

            <section><h2 className="mb-3">Company</h2>
              <form className="flex max-w-2xl flex-wrap items-end gap-3" onSubmit={(e) => { e.preventDefault(); action.run(async () => { await api("/settings/company", "PUT", { name: form.name, monthly_token_limit: Number(form.limit) }); await reload(); setCompany(null); }); }}>
                <div className="min-w-52 flex-1"><Field label="Name"><Input required value={form.name} onChange={(e) => setCompany({ ...form, name: e.target.value })} /></Field></div>
                <div className="min-w-52 flex-1"><Field label="Monthly token limit"><Input required type="number" min={0} value={form.limit} onChange={(e) => setCompany({ ...form, limit: e.target.value })} /></Field></div>
                <Button type="submit" kind="primary" disabled={!company || action.busy}>Save changes</Button>
              </form>
              <p className="mt-2 text-sm text-muted">{num(s.company.tokens_this_month)} tokens used this month.</p></section>

            <section>
              <div className="mb-3 flex flex-wrap items-center justify-between gap-3"><h2>Model setups</h2><Button onClick={() => setModel(NEW_MODEL)}>Add model setup</Button></div>
              <p className="mb-4 max-w-[72ch] text-sm text-muted">Agents share these rather than each having their own model. API keys are set on the server and never shown here. {Object.entries(s.providers).map(([p, ok]) => `${PROVIDER[p]} key: ${ok ? "set" : "not set"}.`).join(" ")}</p>
              <Table head={["Setup", "Provider", "Model", "Price per million tokens", "Agents", "Change"]}>{s.models.map((m) => (
                <tr key={m.id}><td className="min-w-52"><span className="font-semibold">{m.name}</span><span className="block text-[13px] text-muted">{m.description}</span></td><td>{PROVIDER[m.provider]}</td><td>{m.model || <Tag tone="amber">Not set</Tag>}</td>
                  <td>{m.input_price != null && m.output_price != null ? `US$${m.input_price} in, US$${m.output_price} out` : "Not set"}</td><td>{num(m.agents)}</td>
                  <td><Button aria-label={`Edit ${m.name}`} onClick={() => setModel({ ...m, input_price: String(m.input_price ?? ""), output_price: String(m.output_price ?? ""), fallback_id: m.fallback_id ?? "" })}>Edit</Button></td></tr>))}</Table>
            </section>

            <section>
              <div className="mb-3 flex flex-wrap items-center justify-between gap-3"><h2>People who can sign in</h2><Button onClick={() => setUser(NEW_USER)}>Add person</Button></div>
              <Table head={["Person", "Role", "Can see", "Access"]}>{s.users.map((u) => (
                <tr key={u.id}><td><span className="font-semibold">{u.name}</span><span className="block text-[13px] text-muted">{u.email}</span></td><td className="capitalize">{u.role}</td>
                  <td>{u.role === "founder" ? "Everything" : `${departments?.find((d) => d.id === u.department_id)?.name ?? "No department"}, ${u.client_ids.length} clients`}</td>
                  <td>{u.role === "founder" && s.users.filter((x) => x.role === "founder" && x.active).length === 1 ? <Tag tone="green">Active</Tag> : <Button disabled={action.busy} onClick={() => action.run(async () => { await api(`/settings/users/${u.id}/active`, "POST", { active: !u.active }); await mutate(); })}>{u.active ? "Remove access" : "Restore access"}</Button>}</td></tr>))}</Table>
            </section>
          </div>
        );
      }}</Load>

      {model && <Dialog title={model.id ? "Edit model setup" : "Add model setup"} submit={model.id ? "Save changes" : "Add model setup"} busy={popup.busy} error={popup.error} onClose={() => setModel(null)}
        onSubmit={async () => {
          const body = { name: model.name, description: model.description, provider: model.provider, model: model.model, max_output_tokens: Number(model.max_output_tokens), input_price: price(model.input_price), output_price: price(model.output_price), fallback_id: model.fallback_id || null };
          if (await popup.run(() => api(model.id ? `/settings/models/${model.id}` : "/settings/models", model.id ? "PUT" : "POST", body))) { await mutate(); setModel(null); }
        }}>
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="Name"><Input required maxLength={80} value={model.name} onChange={(e) => setModel({ ...model, name: e.target.value })} /></Field>
          <Field label="Provider"><Select value={model.provider} onChange={(e) => setModel({ ...model, provider: e.target.value })}>{Object.entries(PROVIDER).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</Select></Field>
          <ModelId provider={model.provider} ready={Boolean(data?.providers[model.provider])} value={model.model} onChange={(id) => setModel({ ...model, model: id })} />
          <Field label="Longest reply (tokens)"><Input type="number" required min={256} max={64000} value={model.max_output_tokens} onChange={(e) => setModel({ ...model, max_output_tokens: Number(e.target.value) })} /></Field>
          <Field label="Input price" hint="US$ per million tokens."><Input type="number" min={0} step="any" value={model.input_price} onChange={(e) => setModel({ ...model, input_price: e.target.value })} /></Field>
          <Field label="Output price" hint="Costs show as unknown until both are set."><Input type="number" min={0} step="any" value={model.output_price} onChange={(e) => setModel({ ...model, output_price: e.target.value })} /></Field>
        </div>
        <Field label="Backup" hint="Tried straight away if this one fails."><Select value={model.fallback_id} onChange={(e) => setModel({ ...model, fallback_id: e.target.value })}>
          <option value="">None</option>{data?.models.filter((m) => m.id !== model.id).map((m) => <option key={m.id} value={m.id}>{m.name}{m.model ? ` (${m.model})` : ""}</option>)}</Select></Field>
        <Field label="What it's for"><Input value={model.description} onChange={(e) => setModel({ ...model, description: e.target.value })} /></Field></Dialog>}

      {user && <Dialog title="Add person" submit="Add person" busy={popup.busy} error={popup.error} onClose={() => setUser(null)}
        onSubmit={async () => { if (await popup.run(() => api("/settings/users", "POST", { ...user, department_id: user.role === "founder" ? null : user.department_id || null }))) { await mutate(); setUser(null); } }}>
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="Name"><Input required value={user.name} onChange={(e) => setUser({ ...user, name: e.target.value })} /></Field>
          <Field label="Email"><Input type="email" required value={user.email} onChange={(e) => setUser({ ...user, email: e.target.value })} /></Field>
          <Field label="Role"><Select value={user.role} onChange={(e) => setUser({ ...user, role: e.target.value })}><option value="manager">Manager: assigns and approves work</option><option value="viewer">Viewer: read-only</option><option value="founder">Founder: full control</option></Select></Field>
          {user.role !== "founder" && <Field label="Department"><Select required value={user.department_id} onChange={(e) => setUser({ ...user, department_id: e.target.value })}><option value="">Choose one</option>{departments?.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}</Select></Field>}
        </div>
        <Field label="Password" hint="At least 12 characters. Share it with them privately."><Input type="password" autoComplete="new-password" required minLength={12} value={user.password} onChange={(e) => setUser({ ...user, password: e.target.value })} /></Field>
        {user.role !== "founder" && clients && clients.length > 0 && <div><p className="mb-2 text-sm font-semibold">Clients they can see</p><div className="max-h-40 space-y-2 overflow-auto">{clients.map((c) => <Check key={c.id} label={c.name} checked={user.client_ids.includes(c.id)} onChange={(e) => setUser({ ...user, client_ids: e.target.checked ? [...user.client_ids, c.id] : user.client_ids.filter((i) => i !== c.id) })} />)}</div></div>}</Dialog>}
    </>
  );
}

/** Lists what the server's key can use, so nobody has to guess a model's exact name. */
function ModelId({ provider, ready, value, onChange }: { provider: string; ready: boolean; value: string; onChange: (id: string) => void }) {
  const { data, error } = useApi<{ models: string[] }>(ready ? `/settings/providers/${provider}/models` : null, { revalidateOnFocus: false });
  const hint = !ready ? `No ${PROVIDER[provider]} key is set on the server yet.` : error ? error.message : data ? `Key works. ${num(data.models.length)} models available: click the box to choose.` : "Checking your key…";
  return (
    <Field label="Model" hint={hint}>
      <Input list="model-ids" value={value} onChange={(e) => onChange(e.target.value)} />
      <datalist id="model-ids">{data?.models.map((m) => <option key={m} value={m} />)}</datalist>
    </Field>
  );
}
