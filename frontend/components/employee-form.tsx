"use client";
import { useState } from "react";
import { useApi } from "@/lib/api";
import type { Department, EmployeeBody, Person, SettingsData } from "@/lib/types";
import { Button, Check, Field, Input, Picker, Problem, Select, Textarea, useAction } from "./ui";

export const BLANK: EmployeeBody = {
  name: "", title: "", department_id: null, subdepartment: "", manager_id: "", seniority: "specialist", job_description: "",
  responsibilities: [], skills: [], system_prompt: "", input_schema: {}, output_schema: {}, model_profile_id: null, active: true,
  can_delegate: false, always_review: false, max_concurrent: 1, monthly_token_limit: 250000, delegate_department_ids: [],
};

const lines = (text: string) => text.split("\n").map((l) => l.trim()).filter(Boolean);
const schemaText = (value: object) => (Object.keys(value).length ? JSON.stringify(value, null, 2) : "");

function parseSchema(label: string, text: string): object {
  if (!text.trim()) return {};
  try {
    const value = JSON.parse(text);
    if (value && typeof value === "object" && !Array.isArray(value)) return value;
  } catch { /* reported below */ }
  throw new Error(`${label} must be a JSON object, or empty.`);
}

export function EmployeeForm({ initial, selfId, submit, onSave }: {
  initial: EmployeeBody; selfId?: string; submit: string; onSave: (body: EmployeeBody) => Promise<unknown>;
}) {
  const [form, setForm] = useState(initial);
  const [duties, setDuties] = useState(initial.responsibilities.join("\n"));
  const [skills, setSkills] = useState(initial.skills.join("\n"));
  const [input, setInput] = useState(schemaText(initial.input_schema));
  const [output, setOutput] = useState(schemaText(initial.output_schema));
  const { data: people } = useApi<Person[]>("/employees");
  const { data: departments } = useApi<Department[]>("/departments");
  const { data: settings } = useApi<SettingsData>("/settings");
  const { busy, error, run } = useAction();
  const set = (patch: Partial<EmployeeBody>) => setForm({ ...form, ...patch });

  return (
    <form className="max-w-3xl space-y-10" onSubmit={(e) => {
      e.preventDefault();
      run(async () => {
        if (!form.manager_id) throw new Error("Choose who this employee reports to.");
        await onSave({ ...form, responsibilities: lines(duties), skills: lines(skills), input_schema: parseSchema("Input format", input), output_schema: parseSchema("Output format", output) });
      });
    }}>
      <fieldset className="grid gap-5 sm:grid-cols-2">
        <legend className="mb-4 text-[17px] font-semibold">Position</legend>
        <Field label="Name"><Input required maxLength={120} value={form.name} onChange={(e) => set({ name: e.target.value })} /></Field>
        <Field label="Job title" hint="Each position is unique."><Input required maxLength={160} value={form.title} onChange={(e) => set({ title: e.target.value })} /></Field>
        <div><p className="mb-1 text-sm font-semibold">Reports to</p><Picker label="Reports to" placeholder="Search people" value={form.manager_id} onChange={(id) => set({ manager_id: id ?? "" })}
          options={(people ?? []).filter((p) => p.id !== selfId).map((p) => ({ id: p.id, label: p.name, detail: p.title }))} /></div>
        <Field label="Seniority"><Select value={form.seniority} onChange={(e) => set({ seniority: e.target.value })}>
          <option value="executive">Executive</option><option value="head">Department head</option><option value="manager">Manager</option><option value="specialist">Specialist</option></Select></Field>
        <Field label="Department"><Select value={form.department_id ?? ""} onChange={(e) => set({ department_id: e.target.value || null })}>
          <option value="">Company-wide</option>{departments?.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}</Select></Field>
        <Field label="Team within the department"><Input maxLength={120} value={form.subdepartment} onChange={(e) => set({ subdepartment: e.target.value })} /></Field>
      </fieldset>

      <fieldset className="space-y-5">
        <legend className="mb-4 text-[17px] font-semibold">The job</legend>
        <Field label="Job description"><Textarea value={form.job_description} onChange={(e) => set({ job_description: e.target.value })} /></Field>
        <Field label="Responsibilities" hint="One per line. The agent is given these with every task."><Textarea rows={5} value={duties} onChange={(e) => setDuties(e.target.value)} /></Field>
        <Field label="Skills" hint="One per line."><Textarea value={skills} onChange={(e) => setSkills(e.target.value)} /></Field>
        <Field label="Standing instructions" hint="How this agent should work, on every task."><Textarea rows={6} value={form.system_prompt} onChange={(e) => set({ system_prompt: e.target.value })} /></Field>
      </fieldset>

      <fieldset className="space-y-5">
        <legend className="mb-4 text-[17px] font-semibold">Permissions</legend>
        <Check label="Can delegate" hint="May split work between its direct reports." checked={form.can_delegate} onChange={(e) => set({ can_delegate: e.target.checked })} />
        <Check label="Always needs review" hint="Every result waits for a person, whatever the task says." checked={form.always_review} onChange={(e) => set({ always_review: e.target.checked })} />
        <Check label="Active" hint="Inactive agents keep their history but take no work." checked={form.active} onChange={(e) => set({ active: e.target.checked })} />
        {form.can_delegate && (
          <div><p className="mb-2 text-sm font-semibold">Can also hand work to the head of</p>
            <div className="grid gap-2 sm:grid-cols-2">{departments?.map((d) => <Check key={d.id} label={d.name} checked={form.delegate_department_ids.includes(d.id)}
              onChange={(e) => set({ delegate_department_ids: e.target.checked ? [...form.delegate_department_ids, d.id] : form.delegate_department_ids.filter((x) => x !== d.id) })} />)}</div></div>
        )}
      </fieldset>

      <fieldset className="grid gap-5 sm:grid-cols-2">
        <legend className="mb-4 text-[17px] font-semibold">Model and limits</legend>
        <Field label="Model setup"><Select value={form.model_profile_id ?? ""} onChange={(e) => set({ model_profile_id: e.target.value || null })}>
          <option value="">None</option>{settings?.models.map((m) => <option key={m.id} value={m.id}>{m.name}{m.model ? ` (${m.model})` : ""}</option>)}</Select></Field>
        <Field label="Tasks at once"><Input type="number" min={1} max={20} required value={form.max_concurrent} onChange={(e) => set({ max_concurrent: Number(e.target.value) })} /></Field>
        <Field label="Monthly token limit" hint="No new work starts once this is reached."><Input type="number" min={0} required value={form.monthly_token_limit} onChange={(e) => set({ monthly_token_limit: Number(e.target.value) })} /></Field>
        <div className="grid gap-5 sm:col-span-2 sm:grid-cols-2">
          <Field label="Input format" hint="Optional JSON Schema, for reference."><Textarea rows={5} spellCheck={false} className="font-mono text-[13px]" value={input} onChange={(e) => setInput(e.target.value)} /></Field>
          <Field label="Output format" hint="Optional JSON Schema. Results that don't match are rejected and retried."><Textarea rows={5} spellCheck={false} className="font-mono text-[13px]" value={output} onChange={(e) => setOutput(e.target.value)} /></Field>
        </div>
      </fieldset>
      <Problem>{error}</Problem>
      <Button type="submit" kind="primary" disabled={busy}>{submit}</Button>
    </form>
  );
}
