"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useState, type ReactNode } from "react";
import { TaskList } from "@/components/task-list";
import { Button, Dialog, Facts, Field, Input, Load, PageHeader, Picker, Problem, Status, Table, Textarea, useAction } from "@/components/ui";
import { api, live, useApi } from "@/lib/api";
import { PRIORITY, actionLabel, duration, num, usd, when } from "@/lib/format";
import type { Me, Person, Task } from "@/lib/types";

const APPROVAL: Record<string, string> = { none: "Not needed", before_start: "Before it starts", before_finish: "Result is reviewed" };

export default function TaskPage() {
  const { id } = useParams<{ id: string }>();
  const { data, error, mutate } = useApi<Task>(`/tasks/${id}`, live);
  const { data: me } = useApi<Me>("/me");
  const [dialog, setDialog] = useState<"changes" | "cancel" | "reassign" | null>(null);
  const [quality, setQuality] = useState("");
  const [feedback, setFeedback] = useState("");
  const action = useAction();
  const popup = useAction();
  const post = (path: string, body?: unknown) => async () => { await api(`/tasks/${id}/${path}`, "POST", body); await mutate(); };
  const submit = async (path: string, body?: unknown) => { if (await popup.run(post(path, body))) setDialog(null); };

  return (
    <Load data={data} error={error}>{(t) => {
      const canAct = me && me.role !== "viewer";
      const open = !["completed", "cancelled"].includes(t.status);
      return (
        <>
          <PageHeader title={t.objective} intro={<span className="flex flex-wrap items-center gap-2">Task {t.number} <Status value={t.status} /></span>}>
            {canAct && ["blocked", "awaiting_start", "queued", "failed"].includes(t.status) && <Button onClick={() => setDialog("reassign")}>Reassign</Button>}
            {canAct && open && <Button kind="danger" onClick={() => setDialog("cancel")}>Cancel task</Button>}
          </PageHeader>
          <div className="grid items-start gap-10 lg:grid-cols-[minmax(0,1fr)_320px]">
            <div className="min-w-0 space-y-9">
              {t.hold_reason && <p className="rounded-md bg-amber-soft px-4 py-3 text-sm text-amber">On hold: {t.hold_reason}</p>}
              {t.status === "failed" && <div className="rounded-lg bg-red-soft p-5"><h2>This task failed</h2><p className="mt-1 [overflow-wrap:anywhere]">{t.escalation}</p>{t.reporting_manager && <p className="mt-1 text-sm">Escalated to {t.reporting_manager}.</p>}{canAct && <Button kind="primary" className="mt-4" disabled={action.busy} onClick={() => action.run(post("retry"))}>Try again</Button>}</div>}
              {t.result && <section><h2 className="mb-2">Result</h2><p className="max-w-[72ch] text-lg leading-snug">{t.result.summary}</p>
                <div className="mt-4 whitespace-pre-wrap rounded-lg border border-line p-5 [overflow-wrap:anywhere]">{typeof t.result.output === "string" ? t.result.output : JSON.stringify(t.result.output, null, 2)}</div>
                {t.evidence.length > 0 && <><h3 className="mt-4 text-sm font-semibold">Evidence the agent gave</h3><ul className="mt-1 max-w-[72ch] list-disc space-y-1 pl-5 text-sm">{t.evidence.map((e, i) => <li key={i}>{e}</li>)}</ul></>}</section>}
              {canAct && t.status === "awaiting_review" && (
                <form className="rounded-lg bg-mist p-5" onSubmit={(e) => { e.preventDefault(); action.run(post("approve", { quality_score: quality ? Number(quality) : null })); }}>
                  <h2>Is this good enough to use?</h2>
                  <div className="mt-3 flex flex-wrap items-end gap-2">
                    <div className="w-48"><Field label="Quality out of 100"><Input type="number" min={0} max={100} placeholder="Optional" value={quality} onChange={(e) => setQuality(e.target.value)} /></Field></div>
                    <Button type="submit" kind="primary" disabled={action.busy}>Approve result</Button><Button onClick={() => setDialog("changes")}>Ask for changes</Button>
                  </div>
                </form>)}
              {canAct && t.status === "awaiting_start" && <div className="rounded-lg bg-mist p-5"><h2>Ready to start when you are</h2><p className="mt-1 text-muted">{t.assignee.name} will begin once you approve.</p><Button kind="primary" className="mt-4" disabled={action.busy} onClick={() => action.run(post("approve", {}))}>Approve start</Button></div>}
              <Problem>{action.error}</Problem>
              {t.subtasks.length > 0 && <section><h2 className="mb-3">Handed to the team</h2><TaskList tasks={t.subtasks} /></section>}
              {t.depends_on.length > 0 && <section><h2 className="mb-3">Starts after</h2><TaskList tasks={t.depends_on} /></section>}
              {(t.instructions || t.expected_output || t.feedback || Object.keys(t.input_data).length > 0) && <section className="space-y-3"><h2>Brief</h2>
                {t.instructions && <p className="max-w-[72ch] whitespace-pre-wrap">{t.instructions}</p>}
                {t.expected_output && <p className="max-w-[72ch]"><span className="font-semibold">Expected output:</span> {t.expected_output}</p>}
                {t.feedback && <p className="max-w-[72ch]"><span className="font-semibold">Changes asked for:</span> {t.feedback}</p>}
                {Object.keys(t.input_data).length > 0 && <details><summary className="cursor-pointer text-sm font-semibold">Source material</summary><pre className="mt-2 max-h-80 overflow-auto whitespace-pre-wrap rounded-lg bg-mist p-4 font-sans text-sm">{Object.values(t.input_data).map((v) => (typeof v === "string" ? v : JSON.stringify(v, null, 2))).join("\n\n")}</pre></details>}</section>}
              {t.runs.length > 0 && <section><h2 className="mb-3">Attempts</h2><Table head={["Started", "Outcome", "Time", "Model", "Tokens in", "Tokens out", "Cost"]}>{t.runs.map((r) => (
                <tr key={r.id}><td className="whitespace-nowrap">{when(r.started_at)}</td><td className="min-w-40">{r.status === "failed" ? <span className="text-red">{r.error}</span> : r.status === "running" ? "Working" : "Succeeded"}</td>
                  <td className="whitespace-nowrap">{r.finished_at ? duration((+new Date(r.finished_at) - +new Date(r.started_at)) / 1000) : "Running"}</td><td>{r.model}</td><td>{num(r.input_tokens)}</td><td>{num(r.output_tokens)}</td><td>{usd(r.cost_usd, r.cost_usd == null && r.input_tokens ? 1 : 0)}</td></tr>))}</Table></section>}
            </div>
            <div className="space-y-8">
              <Facts items={[
                ["Assigned to", <Link key="a" className="hover:underline" href={`/employees/${t.assignee.id}`}>{t.assignee.name}, {t.assignee.title}</Link>], ["Reports to", t.reporting_manager ?? "Nobody"],
                ["Client", t.client ?? "Internal work"], ...(t.project ? [["Project", t.project] as [string, string]] : []), ["Priority", PRIORITY[t.priority]], ["Deadline", t.deadline ? when(t.deadline) : "None"],
                ["Your approval", APPROVAL[t.approval]], ["Quality", t.quality_score ?? "Not rated"], ["Times sent back", t.rework_count],
                ...(t.parent ? [["Part of", <Link key="p" className="hover:underline" href={`/tasks/${t.parent.id}`}>#{t.parent.number} {t.parent.objective}</Link>] as [string, ReactNode]] : [])]} />
              <section><h2 className="mb-3">History</h2><ol className="space-y-3 text-sm">{t.events.map((e) => <li key={e.id}><span className="font-medium">{actionLabel(e.action)}</span><span className="block text-[13px] text-muted">{e.actor}, {when(e.at)}</span></li>)}</ol></section>
            </div>
          </div>
          {dialog === "changes" && <Dialog title="Ask for changes" submit="Send back" busy={popup.busy} error={popup.error} onClose={() => setDialog(null)} onSubmit={() => submit("request-changes", { feedback })}>
            <Field label="What should change?"><Textarea required minLength={3} rows={5} value={feedback} onChange={(e) => setFeedback(e.target.value)} /></Field></Dialog>}
          {dialog === "cancel" && <Dialog title="Cancel this task?" submit="Cancel task" danger busy={popup.busy} error={popup.error} onClose={() => setDialog(null)} onSubmit={() => submit("cancel")}>
            <p>This also cancels its unfinished subtasks and anything waiting on them. It can&apos;t be undone.</p></Dialog>}
          {dialog === "reassign" && <Reassign current={t.assignee.id} busy={popup.busy} error={popup.error} onClose={() => setDialog(null)} onPick={(assignee_id) => submit("reassign", { assignee_id })} />}
        </>
      );
    }}</Load>
  );
}

function Reassign({ current, busy, error, onClose, onPick }: { current: string; busy: boolean; error: string; onClose: () => void; onPick: (id: string) => void }) {
  const { data } = useApi<Person[]>("/employees");
  const [id, setId] = useState<string | null>(null);
  return (
    <Dialog title="Reassign task" submit="Reassign" busy={busy || !id} error={error} onClose={onClose} onSubmit={() => id && onPick(id)}>
      <div className="min-h-72"><Picker label="Assign to" placeholder="Search by name or job title" value={id} onChange={setId} options={(data ?? []).filter((p) => p.kind === "ai_agent" && p.active && p.id !== current).map((p) => ({ id: p.id, label: p.name, detail: p.title }))} /></div>
    </Dialog>
  );
}
