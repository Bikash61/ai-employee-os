"use client";
import { useState } from "react";
import { Button, Check, Dialog, Field, Input, Load, PageHeader, Picker, Table, Tag, Textarea, useAction } from "@/components/ui";
import { api, useApi } from "@/lib/api";
import { num } from "@/lib/format";
import type { Department, Me, Person } from "@/lib/types";

export default function Departments() {
  const { data, error, mutate } = useApi<Department[]>("/departments");
  const { data: people } = useApi<Person[]>("/employees");
  const { data: me } = useApi<Me>("/me");
  const [edit, setEdit] = useState<{ id?: string; name: string; mission: string; head_employee_id: string | null; active: boolean } | null>(null);
  const action = useAction();
  const founder = me?.role === "founder";
  return (
    <>
      <PageHeader title="Departments">{founder && <Button kind="primary" onClick={() => setEdit({ name: "", mission: "", head_employee_id: null, active: true })}>Add department</Button>}</PageHeader>
      <Load data={data} error={error}>{(rows) => (
        <Table head={["Department", "Head", "Active agents", "Open tasks", ...(founder ? ["Change"] : [])]}>
          {rows.map((d) => (
            <tr key={d.id}>
              <td className="min-w-64"><span className="font-semibold">{d.name}</span> {!d.active && <Tag>Inactive</Tag>}<span className="block max-w-[52ch] text-[13px] text-muted">{d.mission}</span></td>
              <td className="min-w-48">{d.head ? <>{d.head.name}<span className="block text-[13px] text-muted">{d.head.title}</span></> : "Nobody appointed"}</td>
              <td>{num(d.active_agents)}</td><td>{num(d.open_tasks)}</td>
              {founder && <td><Button aria-label={`Edit ${d.name}`} onClick={() => setEdit({ id: d.id, name: d.name, mission: d.mission, head_employee_id: d.head?.id ?? null, active: d.active })}>Edit</Button></td>}
            </tr>
          ))}
        </Table>
      )}</Load>
      {edit && (
        <Dialog title={edit.id ? "Edit department" : "Add department"} submit={edit.id ? "Save changes" : "Add department"} busy={action.busy} error={action.error} onClose={() => setEdit(null)}
          onSubmit={async () => { const { id, ...body } = edit; if (await action.run(() => api(id ? `/departments/${id}` : "/departments", id ? "PUT" : "POST", body))) { await mutate(); setEdit(null); } }}>
          <Field label="Name"><Input required maxLength={120} value={edit.name} onChange={(e) => setEdit({ ...edit, name: e.target.value })} /></Field>
          <Field label="Purpose"><Textarea value={edit.mission} onChange={(e) => setEdit({ ...edit, mission: e.target.value })} /></Field>
          <div><p className="mb-1 text-sm font-semibold">Head</p><Picker label="Head" placeholder="Search people" value={edit.head_employee_id} onChange={(id) => setEdit({ ...edit, head_employee_id: id })}
            options={(people ?? []).filter((p) => p.kind === "ai_agent").map((p) => ({ id: p.id, label: p.name, detail: p.title }))} />
            <p className="mt-1 text-[13px] text-muted">Appointing a head doesn&apos;t change who reports to whom. Do that in Organisation.</p></div>
          <Check label="Active" checked={edit.active} onChange={(e) => setEdit({ ...edit, active: e.target.checked })} />
        </Dialog>
      )}
    </>
  );
}
