"use client";
import { ChevronRight, X } from "lucide-react";
import Link from "next/link";
import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { Button, Facts, Input, Load, LinkButton, PageHeader, Picker, Problem, Select, Status, Tag, useAction } from "@/components/ui";
import { api, useApi } from "@/lib/api";
import { toBody } from "@/lib/employee";
import type { Department, Employee, Me, Person } from "@/lib/types";

const COL = 262, ROW = 58, W = 218, H = 46;
type Node = { person: Person; x: number; y: number; reports: number };

/** Left-to-right tree: each manager sits level with the middle of their visible team. */
function layout(roots: Person[], children: Map<string, Person[]>, open: (id: string) => boolean) {
  const nodes: Node[] = [], lines: string[] = [];
  let row = 0;
  function place(person: Person, depth: number): number {
    const team = children.get(person.id) ?? [];
    const x = depth * COL;
    const ys = open(person.id) ? team.map((c) => place(c, depth + 1)) : [];
    const y = ys.length ? (ys[0] + ys[ys.length - 1]) / 2 : row++ * ROW;
    const mid = x + W + (COL - W) / 2;
    ys.forEach((cy) => lines.push(`M${x + W} ${y + H / 2}H${mid}V${cy + H / 2}H${x + COL}`));
    nodes.push({ person, x, y, reports: team.length });
    return y;
  }
  roots.forEach((r) => place(r, 0));
  return { nodes, lines, width: Math.max(...nodes.map((n) => n.x), 0) + W + 4, height: Math.max(row, 1) * ROW };
}

export default function Organisation() {
  const { data: people, error, mutate } = useApi<Person[]>("/employees");
  const { data: departments } = useApi<Department[]>("/departments");
  const { data: me } = useApi<Me>("/me");
  const [toggled, setToggled] = useState<Record<string, boolean>>({});
  const [query, setQuery] = useState("");
  const [dept, setDept] = useState("");
  const [selected, setSelected] = useState<string | null>(null);

  const view = useMemo(() => {
    if (!people) return null;
    const byId = new Map(people.map((p) => [p.id, p]));
    const text = query.trim().toLowerCase();
    const filtering = Boolean(text || dept);
    const hits = new Set(people.filter((p) => filtering && (!dept || p.department_id === dept)
      && (!text || `${p.name} ${p.title} ${p.code}`.toLowerCase().includes(text))).map((p) => p.id));
    // While filtering, show each match with the managers above it.
    const shown = new Set(filtering ? [] : byId.keys());
    hits.forEach((id) => { for (let p = byId.get(id); p && !shown.has(p.id); p = p.manager_id ? byId.get(p.manager_id) : undefined) shown.add(p.id); });
    const children = new Map<string, Person[]>();
    const roots: Person[] = [];
    people.filter((p) => shown.has(p.id)).forEach((p) => {
      if (p.manager_id && byId.has(p.manager_id)) children.set(p.manager_id, [...(children.get(p.manager_id) ?? []), p]);
      else roots.push(p);
    });
    const isOpen = (id: string) => {
      const p = byId.get(id)!;
      return toggled[id] ?? (filtering || p.seniority === "founder" || p.seniority === "executive");
    };
    return { ...layout(roots, children, isOpen), hits, filtering, isOpen, managers: people.filter((p) => children.has(p.id)) };
  }, [people, query, dept, toggled]);

  // Bring the first match into view, since it may be several levels to the right.
  const canvas = useRef<HTMLDivElement>(null);
  const first = view?.filtering ? view.nodes.filter((n) => view.hits.has(n.person.id)).sort((a, b) => a.y - b.y)[0] : undefined;
  const left = first ? first.x : 0, top = first ? first.y : 0;
  useEffect(() => { canvas.current?.scrollTo({ left: Math.max(0, left - COL), top: Math.max(0, top - ROW * 2) }); }, [left, top, query, dept]);

  return (
    <>
      <PageHeader title="Organisation" intro="Who reports to whom. Select someone to see their work or move them.">
        {me?.role === "founder" && <LinkButton kind="primary" href="/employees/new">Add AI employee</LinkButton>}
      </PageHeader>
      <Load data={people && view} error={error}>{(v) => v && (
        <>
          <div className="mb-5 flex flex-wrap gap-2">
            <Input className="sm:max-w-64" type="search" aria-label="Search people" placeholder="Search name, title or ID" value={query} onChange={(e) => { setQuery(e.target.value); setToggled({}); }} />
            <Select className="sm:max-w-56" aria-label="Department" value={dept} onChange={(e) => { setDept(e.target.value); setToggled({}); }}>
              <option value="">All departments</option>{departments?.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
            </Select>
            <Button onClick={() => setToggled(Object.fromEntries(v.managers.map((p) => [p.id, true])))}>Expand all</Button>
            <Button onClick={() => setToggled(Object.fromEntries(v.managers.map((p) => [p.id, p.seniority === "founder"])))}>Collapse all</Button>
          </div>
          <div className={selected ? "grid items-start gap-6 xl:grid-cols-[minmax(0,1fr)_330px]" : ""}>
            <div ref={canvas} className="max-h-[calc(100dvh-220px)] min-h-96 overflow-auto rounded-lg border border-line bg-mist p-6">
              {v.nodes.length === 0 && <p className="text-muted">Nobody matches. Try another name or department.</p>}
              <div className="relative" style={{ width: v.width, height: v.height }}>
                <svg className="absolute inset-0" width={v.width} height={v.height} aria-hidden><path d={v.lines.join("")} fill="none" stroke="#a9bbdb" strokeWidth="1.5" /></svg>
                {[...v.nodes].sort((a, b) => a.y - b.y || a.x - b.x).map(({ person: p, x, y, reports }) => {
                  const top = p.seniority === "founder" || p.seniority === "executive", head = p.seniority === "head";
                  const faded = v.filtering && !v.hits.has(p.id);
                  return (
                    <div key={p.id} className={`absolute flex rounded-md border ${selected === p.id ? "ring-2 ring-blue ring-offset-1" : ""} ${top ? "border-navy bg-navy text-white" : head ? "border-[#8fa8d8] bg-blue-soft" : "border-line bg-white"} ${p.active ? "" : "border-dashed"} ${faded ? "opacity-55" : ""}`}
                      style={{ left: x, top: y, width: W, height: H }}>
                      <button className="min-w-0 flex-1 px-3 text-left" onClick={() => setSelected(p.id)} aria-pressed={selected === p.id}>
                        <span className="block truncate text-[13px] font-semibold leading-tight">{p.title}</span>
                        <span className={`block truncate text-xs ${top ? "text-[#c9d5ea]" : "text-muted"}`}>{p.name}{p.active ? "" : ", inactive"}</span>
                      </button>
                      {reports > 0 && (
                        <button className="flex shrink-0 items-center gap-0.5 rounded-r-md px-2 text-xs font-semibold hover:bg-black/5"
                          aria-expanded={v.isOpen(p.id)} aria-label={`${reports} reporting to ${p.name}`}
                          onClick={() => setToggled({ ...toggled, [p.id]: !v.isOpen(p.id) })}>
                          {reports}<ChevronRight size={14} aria-hidden className={`transition-transform ${v.isOpen(p.id) ? "rotate-180" : ""}`} />
                        </button>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
            {selected && <Panel key={selected} id={selected} people={people!} departments={departments ?? []} canEdit={me?.role === "founder"} onClose={() => setSelected(null)} onMoved={() => mutate()} />}
          </div>
        </>
      )}</Load>
    </>
  );
}

function Panel({ id, people, departments, canEdit, onClose, onMoved }: {
  id: string; people: Person[]; departments: Department[]; canEdit: boolean; onClose: () => void; onMoved: () => void;
}) {
  const { data, error, mutate } = useApi<Employee>(`/employees/${id}`);
  const [managerId, setManager] = useState<string | null>(null);
  const [departmentId, setDepartment] = useState<string | null>(null);
  const action = useAction();
  return (
    <aside aria-label="Selected person" className="rounded-lg border border-line p-5">
      <Load data={data} error={error}>{(e) => {
        const nextManager = managerId ?? e.manager_id, nextDept = departmentId ?? e.department_id ?? "";
        const changed = nextManager !== e.manager_id || nextDept !== (e.department_id ?? "");
        return (
          <div className="space-y-5">
            <div className="flex items-start justify-between gap-3">
              <div><h2>{e.name}</h2><p className="text-sm text-muted">{e.title}</p></div>
              <button aria-label="Close" className="grid size-8 shrink-0 place-items-center rounded hover:bg-mist" onClick={onClose}><X size={18} /></button>
            </div>
            <Facts items={[
              ["ID", e.code], ["Department", e.department ?? "Company-wide"], ["Reports to", e.manager?.name ?? "Nobody"],
              ["Direct reports", e.reports.length], ["Status", <Tag key="s" tone={e.active ? "green" : "plain"}>{e.active ? "Active" : "Inactive"}</Tag>],
              ["Performance score", e.stats?.score ?? "Needs 3 rated results"],
            ]} />
            {e.tasks.length > 0 && <ul className="space-y-2 text-sm">{e.tasks.slice(0, 4).map((t) => <li key={t.id} className="flex items-center justify-between gap-3"><Link className="truncate hover:underline" href={`/tasks/${t.id}`}>{t.objective}</Link><Status value={t.status} /></li>)}</ul>}
            {canEdit && e.kind === "ai_agent" && (
              <div className="space-y-3">
                <Labelled label="Reports to"><Picker label="Reports to" placeholder="Search people" value={nextManager} onChange={setManager}
                  options={people.filter((p) => p.id !== e.id).map((p) => ({ id: p.id, label: p.name, detail: p.title }))} /></Labelled>
                <Labelled label="Department"><Select aria-label="Department" value={nextDept} onChange={(x) => setDepartment(x.target.value)}>
                  <option value="">Company-wide</option>{departments.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
                </Select></Labelled>
                <Problem>{action.error}</Problem>
                {changed && <Button kind="primary" className="w-full" disabled={action.busy} onClick={async () => {
                  if (await action.run(() => api(`/employees/${e.id}`, "PUT", { ...toBody(e), manager_id: nextManager, department_id: nextDept || null }))) {
                    await mutate(); setManager(null); setDepartment(null); onMoved();
                  }
                }}>Move {e.name}</Button>}
              </div>
            )}
            {e.kind === "ai_agent" && <LinkButton className="w-full" href={`/employees/${e.id}`}>Open profile</LinkButton>}
          </div>
        );
      }}</Load>
    </aside>
  );
}

const Labelled = ({ label, children }: { label: string; children: ReactNode }) => (
  <div><p className="mb-1 text-sm font-semibold">{label}</p>{children}</div>
);
