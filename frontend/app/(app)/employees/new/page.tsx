"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { mutate } from "swr";
import { BLANK, EmployeeForm } from "@/components/employee-form";
import { Button, Field, Load, PageHeader, Problem, Select, useAction } from "@/components/ui";
import { api, useApi } from "@/lib/api";
import type { EmployeeBody } from "@/lib/types";

type Template = { id: string; name: string; config: Partial<EmployeeBody> };

export default function NewEmployee() {
  const router = useRouter();
  const templates = useApi<Template[]>("/templates");
  const [chosen, setChosen] = useState("");
  const remove = useAction();
  const template = templates.data?.find((t) => t.id === chosen);
  return (
    <>
      <PageHeader title="Add AI employee" />
      <Load data={templates.data} error={templates.error}>{(list) => (
        <>
          {list.length > 0 && (
            <div className="mb-8 flex max-w-3xl flex-wrap items-end gap-2">
              <div className="min-w-60 flex-1"><Field label="Start from a template"><Select value={chosen} onChange={(e) => setChosen(e.target.value)}>
                <option value="">Blank</option>{list.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}</Select></Field></div>
              {template && <Button kind="danger" disabled={remove.busy} onClick={() => remove.run(async () => { await api(`/templates/${template.id}`, "DELETE"); setChosen(""); await templates.mutate(); })}>Delete template</Button>}
              <Problem>{remove.error}</Problem>
            </div>
          )}
          <EmployeeForm key={chosen} initial={{ ...BLANK, ...template?.config }} submit="Add employee"
            onSave={async (body) => { const { id } = await api<{ id: string }>("/employees", "POST", body); await mutate("/employees"); router.push(`/employees/${id}`); }} />
        </>
      )}</Load>
    </>
  );
}
