import Link from "next/link";
import { when } from "@/lib/format";
import type { TaskRow } from "@/lib/types";
import { Status, Tag } from "./ui";

export function TaskList({ tasks }: { tasks: TaskRow[] }) {
  return (
    <ul className="divide-y divide-line border-y border-line">
      {tasks.map((t) => (
        <li key={t.id}>
          <Link href={`/tasks/${t.id}`} className="flex flex-wrap items-center justify-between gap-x-6 gap-y-1 py-3 hover:bg-mist sm:flex-nowrap sm:px-2">
            <span className="min-w-0">
              <span className="block truncate font-medium">{t.objective}</span>
              <span className="block truncate text-[13px] text-muted">
                #{t.number} with {t.assignee.name}, {t.assignee.title}{t.client ? `, for ${t.client}` : ""}
              </span>
              {t.hold_reason && <span className="block text-[13px] text-amber">On hold: {t.hold_reason}</span>}
            </span>
            <span className="flex shrink-0 items-center gap-2">
              {t.overdue && <Tag tone="red">Due {when(t.deadline)}</Tag>}
              {t.priority === 1 && <Tag tone="amber">Urgent</Tag>}
              <Status value={t.status} />
            </span>
          </Link>
        </li>
      ))}
    </ul>
  );
}
