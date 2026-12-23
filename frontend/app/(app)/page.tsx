"use client";
import Link from "next/link";
import { TaskList } from "@/components/task-list";
import { Empty, LinkButton, Load, PageHeader } from "@/components/ui";
import { live, useApi } from "@/lib/api";
import { num, short, usd } from "@/lib/format";
import type { Me, Overview } from "@/lib/types";

const BARS = [
  { key: "failed", label: "Failed", color: "bg-[#c8483f]" },
  { key: "review", label: "Needs a decision", color: "bg-[#d9982f]" },
  { key: "running", label: "Working", color: "bg-blue" },
  { key: "waiting", label: "Waiting", color: "bg-[#a9bbdb]" },
] as const;

export default function OverviewPage() {
  const { data, error } = useApi<Overview>("/overview", live);
  const { data: me } = useApi<Me>("/me");
  return (
    <>
      <PageHeader title="Overview">{me && me.role !== "viewer" && <LinkButton kind="primary" href="/tasks/new">Assign a task</LinkButton>}</PageHeader>
      <Load data={data} error={error}>{(o) => {
        const pending = (o.tasks.queued ?? 0) + (o.tasks.blocked ?? 0) + (o.tasks.waiting_on_subtasks ?? 0);
        const busiest = Math.max(10, ...o.departments.map((d) => d.failed + d.review + d.running + d.waiting));
        const figures: [string, string, string?][] = [
          ["AI employees", num(o.agents.total), `${num(o.agents.active)} active, ${num(o.agents.inactive)} inactive`],
          ["Working now", num(o.agents.working), `${num(o.tasks.running)} ${o.tasks.running === 1 ? "task" : "tasks"} running`],
          ["Pending tasks", num(pending), `${num(o.tasks.completed)} completed`],
          ["Failed attempts", num(o.month.failed_runs), "This month"],
          ["AI spend", usd(o.month.cost_usd, o.month.unpriced_runs),
            `${short(o.month.tokens)}${o.month.token_limit ? ` of ${short(o.month.token_limit)}` : ""} tokens this month`],
          ["Clients", num(o.clients), `${num(o.projects)} ${o.projects === 1 ? "project" : "projects"}`],
        ];
        return (
          <div className="space-y-11">
            <section aria-labelledby="decisions">
              <div className="mb-3 flex items-baseline justify-between">
                <h2 id="decisions">{o.needs_you_total ? `${num(o.needs_you_total)} waiting on you` : "Waiting on you"}</h2>
                {o.needs_you_total > o.needs_you.length && <Link className="text-sm font-semibold text-blue hover:underline" href="/tasks?status=needs_you">See all</Link>}
              </div>
              {o.needs_you.length ? <TaskList tasks={o.needs_you} /> : <Empty title="No decisions waiting">Results to review, starts to approve and failed work appear here.</Empty>}
              {o.held.map((h) => <p key={h.reason} className="mt-3 rounded-md bg-amber-soft px-4 py-2.5 text-sm text-amber">{num(h.count)} queued {h.count === 1 ? "task is" : "tasks are"} on hold. {h.reason}</p>)}
            </section>

            <dl className="grid grid-cols-2 gap-x-8 gap-y-6 md:grid-cols-3 xl:grid-cols-6">
              {figures.map(([label, value, note]) => (
                <div key={label} className="flex flex-col"><dt className="text-sm text-muted">{label}</dt><dd className="mt-0.5 text-2xl font-semibold tracking-tight">{value}</dd>{note && <dd className="text-[13px] text-muted">{note}</dd>}</div>
              ))}
            </dl>

            <section aria-labelledby="load">
              <div className="mb-3 flex flex-wrap items-baseline justify-between gap-3">
                <h2 id="load">Open work by department</h2>
                <ul className="flex flex-wrap gap-4 text-[13px] text-muted">{BARS.map((b) => <li key={b.key} className="flex items-center gap-1.5"><span className={`size-2.5 rounded-sm ${b.color}`} />{b.label}</li>)}</ul>
              </div>
              <ul className="divide-y divide-line border-y border-line text-sm">
                {o.departments.map((d) => {
                  const open = d.failed + d.review + d.running + d.waiting;
                  return (
                    <li key={d.id} className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-6 gap-y-1.5 py-2.5 sm:grid-cols-[190px_minmax(0,1fr)_150px]">
                      <span className="font-medium">{d.name}</span>
                      <span className="order-3 col-span-2 flex h-2.5 gap-0.5 sm:order-none sm:col-span-1" aria-hidden>
                        {BARS.filter((b) => d[b.key]).map((b) => <span key={b.key} title={`${b.label}: ${d[b.key]}`} className={`rounded-sm ${b.color}`} style={{ width: `${(d[b.key] / busiest) * 100}%` }} />)}
                      </span>
                      <span className="text-right text-muted">{open ? `${num(open)} open` : "Nothing open"}, {num(d.completed)} done</span>
                    </li>
                  );
                })}
              </ul>
            </section>

            {o.recent.length > 0 && <section aria-labelledby="recent"><h2 id="recent" className="mb-3">Recently completed</h2><TaskList tasks={o.recent} /></section>}
          </div>
        );
      }}</Load>
    </>
  );
}
