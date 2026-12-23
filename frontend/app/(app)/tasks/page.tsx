"use client";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { TaskList } from "@/components/task-list";
import { Button, Empty, Input, LinkButton, Load, PageHeader, Select } from "@/components/ui";
import { live, useApi } from "@/lib/api";
import { num } from "@/lib/format";
import type { Me, TaskRow } from "@/lib/types";

const PAGE = 50;

function Tasks() {
  const router = useRouter();
  const status = useSearchParams().get("status") ?? "";
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(0);
  const { data: me } = useApi<Me>("/me");
  const params = new URLSearchParams({ limit: String(PAGE), offset: String(page * PAGE), ...(status && { status }), ...(query && { q: query }) });
  const { data, error } = useApi<{ total: number; items: TaskRow[] }>(`/tasks?${params}`, { ...live, keepPreviousData: true });
  return (
    <>
      <PageHeader title="Tasks">{me && me.role !== "viewer" && <LinkButton kind="primary" href="/tasks/new">Assign a task</LinkButton>}</PageHeader>
      <div className="mb-5 flex flex-wrap gap-2">
        <Input type="search" className="sm:max-w-72" aria-label="Search tasks" placeholder="Search objectives" value={query} onChange={(e) => { setQuery(e.target.value); setPage(0); }} />
        <Select className="sm:max-w-56" aria-label="Status" value={status} onChange={(e) => { setPage(0); router.replace(e.target.value ? `/tasks?status=${e.target.value}` : "/tasks"); }}>
          <option value="">All tasks</option><option value="needs_you">Waiting on you</option><option value="open">In progress</option><option value="completed">Completed</option><option value="failed">Failed</option><option value="cancelled">Cancelled</option>
        </Select>
      </div>
      <Load data={data} error={error}>{({ total, items }) => items.length ? (
        <>
          <TaskList tasks={items} />
          <div className="mt-4 flex items-center gap-3 text-sm text-muted">
            <span>{num(page * PAGE + 1)} to {num(page * PAGE + items.length)} of {num(total)}</span>
            {total > PAGE && <><Button disabled={!page} onClick={() => setPage(page - 1)}>Previous</Button><Button disabled={(page + 1) * PAGE >= total} onClick={() => setPage(page + 1)}>Next</Button></>}
          </div>
        </>
      ) : <Empty title={query || status ? "No tasks match" : "No tasks yet"}>{query || status ? "Try another search or status." : "Assign one to a manager and it can split the work between its team."}</Empty>}</Load>
    </>
  );
}

export default function TasksPage() { return <Suspense><Tasks /></Suspense>; }
