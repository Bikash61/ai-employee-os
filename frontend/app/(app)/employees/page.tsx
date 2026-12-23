"use client";
import Link from "next/link";
import { useState } from "react";
import { Input, LinkButton, Load, PageHeader, Select, Table, Tag } from "@/components/ui";
import { useApi } from "@/lib/api";
import { num, short } from "@/lib/format";
import type { Department, Me, Person } from "@/lib/types";

export default function Employees() {
  const { data, error } = useApi<Person[]>("/employees", { refreshInterval: 15000 });
  const { data: departments } = useApi<Department[]>("/departments");
  const { data: me } = useApi<Me>("/me");
  const [query, setQuery] = useState("");
  const [dept, setDept] = useState("");
  const [state, setState] = useState("");
  const names = new Map(departments?.map((d) => [d.id, d.name]));
  return (
    <>
      <PageHeader title="AI employees">{me?.role === "founder" && <LinkButton kind="primary" href="/employees/new">Add AI employee</LinkButton>}</PageHeader>
      <Load data={data} error={error}>{(people) => {
        const text = query.trim().toLowerCase();
        const rows = people.filter((p) => p.kind === "ai_agent" && (!dept || p.department_id === dept)
          && (!state || (state === "working" ? Boolean(p.stats?.running) : p.active === (state === "active")))
          && (!text || `${p.name} ${p.title} ${p.code} ${p.subdepartment}`.toLowerCase().includes(text)));
        return (
          <>
            <div className="mb-5 flex flex-wrap items-center gap-2">
              <Input type="search" className="sm:max-w-64" aria-label="Search employees" placeholder="Search name, title or ID" value={query} onChange={(e) => setQuery(e.target.value)} />
              <Select className="sm:max-w-56" aria-label="Department" value={dept} onChange={(e) => setDept(e.target.value)}><option value="">All departments</option>{departments?.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}</Select>
              <Select className="sm:max-w-40" aria-label="Status" value={state} onChange={(e) => setState(e.target.value)}><option value="">Any status</option><option value="active">Active</option><option value="inactive">Inactive</option><option value="working">Working now</option></Select>
              <p className="text-sm text-muted sm:ml-2" role="status">{num(rows.length)} shown</p>
            </div>
            <Table head={["Employee", "Department", "Status", "Open tasks", "Completed", "Tokens", "Score"]}>
              {rows.map((p) => (
                <tr key={p.id}>
                  <td className="min-w-60"><Link className="font-semibold hover:underline" href={`/employees/${p.id}`}>{p.name}</Link><span className="block text-[13px] text-muted">{p.title}, {p.code}</span></td>
                  <td>{names.get(p.department_id ?? "") ?? "Company-wide"}</td>
                  <td>{p.stats?.running ? <Tag tone="blue">Working</Tag> : <Tag tone={p.active ? "green" : "plain"}>{p.active ? "Active" : "Inactive"}</Tag>}</td>
                  <td>{num(p.stats?.open)}</td><td>{num(p.stats?.completed)}</td><td>{short(p.stats?.tokens)}</td><td>{p.stats?.score ?? <span className="text-muted">Unrated</span>}</td>
                </tr>
              ))}
            </Table>
          </>
        );
      }}</Load>
    </>
  );
}
