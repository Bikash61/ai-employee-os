"use client";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useState } from "react";
import { mutate as refresh } from "swr";
import { EmployeeForm } from "@/components/employee-form";
import { Button, Dialog, Empty, Facts, Field, Input, LinkButton, Load, PageHeader, Problem, Status, Table, Tag, useAction } from "@/components/ui";
import { api, live, useApi } from "@/lib/api";
import { toBody } from "@/lib/employee";
import { duration, num, percent, usd, when } from "@/lib/format";
import type { Employee, Me } from "@/lib/types";

export default function EmployeePage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [editing, setEditing] = useState(false);
  const [dialog, setDialog] = useState<"template" | "delete" | null>(null);
  const [templateName, setTemplateName] = useState("");
  const { data, error, mutate } = useApi<Employee>(`/employees/${id}`, editing ? {} : live);
  const { data: me } = useApi<Me>("/me");
  const action = useAction();
  const popup = useAction();

  return (
    <Load data={data} error={error}>{(e) => {
      if (editing) return (
        <>
          <PageHeader title={`Edit ${e.name}`}><Button onClick={() => setEditing(false)}>Discard changes</Button></PageHeader>
          <EmployeeForm initial={toBody(e)} selfId={e.id} submit="Save changes" onSave={async (body) => { await api(`/employees/${e.id}`, "PUT", body); await Promise.all([mutate(), refresh("/employees")]); setEditing(false); }} />
        </>
      );
      const s = e.stats;
      const isAgent = e.kind === "ai_agent";
      return (
        <>
          <PageHeader title={e.name} intro={<>{e.title} <Tag tone={e.active ? "green" : "plain"}>{e.active ? "Active" : "Inactive"}</Tag></>}>
            {isAgent && e.active && me && me.role !== "viewer" && <LinkButton kind="primary" href={`/tasks/new?assignee=${e.id}`}>Assign a task</LinkButton>}
            {isAgent && me?.role === "founder" && <>
              <Button onClick={() => setEditing(true)}>Edit</Button>
              <Button disabled={action.busy} onClick={() => action.run(async () => { const c = await api<{ id: string }>(`/employees/${e.id}/clone`, "POST"); await refresh("/employees"); router.push(`/employees/${c.id}`); })}>Clone</Button>
              <Button onClick={() => { setTemplateName(e.title); setDialog("template"); }}>Save as template</Button>
              <Button disabled={action.busy} onClick={() => action.run(async () => { await api(`/employees/${e.id}/active`, "POST", { active: !e.active }); await mutate(); })}>{e.active ? "Deactivate" : "Activate"}</Button>
              <Button kind="danger" onClick={() => setDialog("delete")}>Delete</Button>
            </>}
          </PageHeader>
          <Problem>{action.error}</Problem>
          <div className="grid items-start gap-10 lg:grid-cols-[minmax(0,1fr)_340px]">
            <div className="min-w-0 space-y-9">
              <section><h2 className="mb-2">The job</h2><p className="max-w-[70ch]">{e.job_description || "No description yet."}</p>
                {e.responsibilities.length > 0 && <ul className="mt-3 max-w-[70ch] list-disc space-y-1 pl-5">{e.responsibilities.map((r) => <li key={r}>{r}</li>)}</ul>}</section>
              <section><h2 className="mb-3">Tasks</h2>
                {e.tasks.length ? <ul className="divide-y divide-line border-y border-line">{e.tasks.map((t) => <li key={t.id} className="flex items-center justify-between gap-4 py-2.5"><Link href={`/tasks/${t.id}`} className="truncate hover:underline">#{t.number} {t.objective}</Link><Status value={t.status} /></li>)}</ul>
                  : <Empty title="No tasks yet" />}</section>
              {e.runs.length > 0 && <section><h2 className="mb-3">Execution history</h2>
                <Table head={["Started", "Task", "Outcome", "Model", "Tokens", "Cost"]}>{e.runs.map((r) => (
                  <tr key={r.id}><td className="whitespace-nowrap">{when(r.started_at)}</td><td><Link className="hover:underline" href={`/tasks/${r.task_id}`}>#{r.task_number}</Link></td>
                    <td>{r.status === "failed" ? <span className="text-red">{r.error}</span> : r.status === "running" ? "Working" : "Succeeded"}</td><td>{r.model}</td><td>{num(r.tokens)}</td><td>{usd(r.cost_usd, r.cost_usd == null && r.tokens ? 1 : 0)}</td></tr>))}</Table></section>}
              {e.system_prompt && <section><h2 className="mb-2">Standing instructions</h2><p className="max-w-[70ch] whitespace-pre-wrap text-muted">{e.system_prompt}</p></section>}
            </div>
            <div className="space-y-8">
              <section><h2 className="mb-3">Performance</h2><Facts items={[
                ["Score out of 100", s?.score ?? "Needs 3 rated results"], ["Average quality", s?.quality == null ? "No ratings yet" : Math.round(s.quality)],
                ["Success rate", percent(s?.success_rate)], ["Sent back for changes", percent(s?.rework_rate)], ["Tasks completed", `${num(s?.completed)} of ${num(s?.assigned)}`],
                ["Failed attempts", num(s?.failed_runs)], ["Average time", duration(s?.avg_seconds)], ["Tokens used", num(s?.tokens)], ["AI cost", usd(s?.cost_usd, s?.unpriced_runs)]]} />
                <p className="mt-2 text-[13px] text-muted">Half reviewer ratings, 30% success rate, 20% right first time. Volume doesn&apos;t count.</p></section>
              <section><h2 className="mb-3">Position</h2><Facts items={[
                ["ID", e.code], ["Department", e.department ?? "Company-wide"], ["Team", e.subdepartment || "None"],
                ["Reports to", e.manager ? <Link className="hover:underline" href={`/employees/${e.manager.id}`}>{e.manager.name}, {e.manager.title}</Link> : "Nobody"],
                ["Skills", e.skills.join(", ") || "None listed"], ["Model setup", e.model_profile ?? "None"], ["Tasks at once", e.max_concurrent],
                ["Monthly token limit", num(e.monthly_token_limit)], ["Can delegate", e.can_delegate ? "Yes" : "No"], ["Always needs review", e.always_review ? "Yes" : "No"]]} /></section>
              {e.reports.length > 0 && <section><h2 className="mb-3">Direct reports</h2><ul className="space-y-1.5 text-sm">{e.reports.map((r) => <li key={r.id}><Link className="hover:underline" href={`/employees/${r.id}`}><span className="font-semibold">{r.name}</span>, {r.title}</Link></li>)}</ul></section>}
            </div>
          </div>
          {dialog === "template" && <Dialog title="Save as template" submit="Save template" busy={popup.busy} error={popup.error} onClose={() => setDialog(null)}
            onSubmit={async () => { if (await popup.run(() => api("/templates", "POST", { name: templateName, employee_id: e.id }))) setDialog(null); }}>
            <Field label="Template name" hint="Keeps the job, permissions, model and limits. You choose it when adding an employee."><Input required maxLength={160} value={templateName} onChange={(x) => setTemplateName(x.target.value)} /></Field></Dialog>}
          {dialog === "delete" && <Dialog title={`Delete ${e.name}?`} submit="Delete employee" danger busy={popup.busy} error={popup.error} onClose={() => setDialog(null)}
            onSubmit={async () => { if (await popup.run(() => api(`/employees/${e.id}`, "DELETE"))) { await refresh("/employees"); router.push("/employees"); } }}>
            <p>This permanently removes the position. Employees with a team or any work history can only be deactivated.</p></Dialog>}
        </>
      );
    }}</Load>
  );
}
