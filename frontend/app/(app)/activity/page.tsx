"use client";
import Link from "next/link";
import { useState } from "react";
import { Button, Load, PageHeader, Problem, Table, useAction } from "@/components/ui";
import { api, useApi } from "@/lib/api";
import { actionLabel, when } from "@/lib/format";

type Event = { id: number; at: string; actor: string; action: string; entity_type: string; entity_id: string; detail: Record<string, unknown> };

const describe = (d: Record<string, unknown>) => Object.entries(d).map(([k, v]) => `${k.replaceAll("_", " ")}: ${Array.isArray(v) ? v.join(", ").replaceAll("_", " ") : v}`).join("; ");

export default function Activity() {
  const { data, error } = useApi<Event[]>("/audit");
  const [older, setOlder] = useState<Event[]>([]);
  const [done, setDone] = useState(false);
  const more = useAction();
  return (
    <>
      <PageHeader title="Activity log" intro="Every change and decision, by people and agents. Entries can't be edited or deleted." />
      <Load data={data} error={error}>{(first) => {
        const all = [...first, ...older.filter((e) => e.id < (first.at(-1)?.id ?? 0))];
        return (
          <>
            <Table head={["When", "Who", "What", "Details"]}>{all.map((e) => (
              <tr key={e.id} className="align-top"><td className="whitespace-nowrap">{when(e.at)}</td><td className="whitespace-nowrap">{e.actor}</td>
                <td className="whitespace-nowrap font-medium">{e.entity_type === "tasks" ? <Link className="hover:underline" href={`/tasks/${e.entity_id}`}>{actionLabel(e.action)}</Link> : actionLabel(e.action)}</td>
                <td className="min-w-64 text-muted [overflow-wrap:anywhere]">{describe(e.detail)}</td></tr>))}</Table>
            <Problem>{more.error}</Problem>
            {!done && first.length === 50 && <Button className="mt-5" disabled={more.busy} onClick={() => more.run(async () => { const next = await api<Event[]>(`/audit?before=${all.at(-1)!.id}`); setOlder([...older, ...next]); setDone(next.length < 50); })}>Show older</Button>}
          </>
        );
      }}</Load>
    </>
  );
}
