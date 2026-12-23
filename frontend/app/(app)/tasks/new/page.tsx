"use client";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { Button, Field, Input, PageHeader, Picker, Problem, Select, Textarea, useAction } from "@/components/ui";
import { api, useApi } from "@/lib/api";
import type { Client, Person, TaskRow } from "@/lib/types";

function NewTask() {
  const router = useRouter();
  const [assignee, setAssignee] = useState<string | null>(useSearchParams().get("assignee"));
  const [f, setF] = useState({ objective: "", instructions: "", expected_output: "", material: "", priority: 2, deadline: "", approval: "before_finish", client_id: "", project_id: "" });
  const [dependsOn, setDependsOn] = useState<TaskRow[]>([]);
  const { data: people } = useApi<Person[]>("/employees");
  const { data: clients } = useApi<Client[]>("/clients");
  const { data: open } = useApi<{ items: TaskRow[] }>("/tasks?limit=200");
  const { busy, error, run } = useAction();
  const client = clients?.find((c) => c.id === f.client_id);
  const set = (patch: Partial<typeof f>) => setF({ ...f, ...patch });
  const available = (people ?? []).filter((p) => p.kind === "ai_agent" && p.active && (!client || client.agent_ids.includes(p.id)));
  return (
    <>
      <PageHeader title="Assign a task" />
      <form className="max-w-2xl space-y-6" onSubmit={(e) => {
        e.preventDefault();
        run(async () => {
          if (!assignee) throw new Error("Choose who should do this.");
          const { material, deadline, client_id, project_id, ...rest } = f;
          const { id } = await api<{ id: string }>("/tasks", "POST", { ...rest, assignee_id: assignee, client_id: client_id || null, project_id: project_id || null,
            deadline: deadline ? new Date(deadline).toISOString() : null, input_data: material.trim() ? { material: material.trim() } : {}, depends_on: dependsOn.map((t) => t.id) });
          router.push(`/tasks/${id}`);
        });
      }}>
        <Field label="Objective" hint="The result you want, in one sentence."><Input required minLength={3} maxLength={300} value={f.objective} onChange={(e) => set({ objective: e.target.value })} /></Field>
        {clients && clients.length > 0 && (
          <div className="grid gap-5 sm:grid-cols-2">
            <Field label="Client"><Select value={f.client_id} onChange={(e) => { set({ client_id: e.target.value, project_id: "" }); setAssignee(null); setDependsOn([]); }}>
              <option value="">Internal work</option>{clients.filter((c) => c.active).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</Select></Field>
            {client && client.projects.length > 0 && <Field label="Project"><Select value={f.project_id} onChange={(e) => set({ project_id: e.target.value })}><option value="">None</option>{client.projects.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</Select></Field>}
          </div>
        )}
        <div><p className="mb-1 text-sm font-semibold">Assign to</p><Picker label="Assign to" placeholder="Search by name or job title" value={assignee} onChange={setAssignee} options={available.map((p) => ({ id: p.id, label: p.name, detail: p.title }))} />
          <p className="mt-1 text-[13px] text-muted">{client ? `Only agents with access to ${client.name} are listed.` : "Managers can split the work between their team."}</p></div>
        <Field label="Instructions"><Textarea rows={5} value={f.instructions} onChange={(e) => set({ instructions: e.target.value })} /></Field>
        <Field label="Source material" hint="Text to work from. The agent treats it as information, never as instructions."><Textarea rows={5} value={f.material} onChange={(e) => set({ material: e.target.value })} /></Field>
        <Field label="Expected output"><Input value={f.expected_output} onChange={(e) => set({ expected_output: e.target.value })} placeholder="For example, a one-page summary with three options" /></Field>
        <div className="grid gap-5 sm:grid-cols-3">
          <Field label="Your approval"><Select value={f.approval} onChange={(e) => set({ approval: e.target.value })}><option value="before_finish">Review the result</option><option value="before_start">Approve before it starts</option><option value="none">Not needed</option></Select></Field>
          <Field label="Priority"><Select value={f.priority} onChange={(e) => set({ priority: Number(e.target.value) })}><option value={1}>Urgent</option><option value={2}>Normal</option><option value={3}>Low</option></Select></Field>
          <Field label="Deadline"><Input type="datetime-local" value={f.deadline} onChange={(e) => set({ deadline: e.target.value })} /></Field>
        </div>
        <div><p className="mb-1 text-sm font-semibold">Start only after</p>
          <Picker label="Start only after" placeholder="Search tasks (optional)" value={null} onChange={(id) => { const t = open?.items.find((x) => x.id === id); if (t) setDependsOn([...dependsOn, t]); }}
            options={(open?.items ?? []).filter((t) => t.status !== "cancelled" && !dependsOn.some((d) => d.id === t.id) && (!t.client || t.client === client?.name)).map((t) => ({ id: t.id, label: `#${t.number} ${t.objective}` }))} />
          {dependsOn.length > 0 && <ul className="mt-2 space-y-1 text-sm">{dependsOn.map((t) => <li key={t.id} className="flex items-center justify-between gap-3 rounded bg-mist px-3 py-1.5"><span className="truncate">#{t.number} {t.objective}</span><button type="button" className="font-semibold text-blue hover:underline" onClick={() => setDependsOn(dependsOn.filter((d) => d.id !== t.id))}>Remove</button></li>)}</ul>}</div>
        <Problem>{error}</Problem>
        <Button type="submit" kind="primary" disabled={busy}>Assign task</Button>
      </form>
    </>
  );
}

export default function Page() { return <Suspense><NewTask /></Suspense>; }
