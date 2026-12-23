"use client";
import Link from "next/link";
import { useEffect, useId, useRef, useState, type ComponentProps, type FormEvent, type ReactNode } from "react";
import type { ApiError } from "@/lib/api";
import { STATUS } from "@/lib/format";
import type { Status as TaskStatus } from "@/lib/types";

const cx = (...parts: (string | false | undefined)[]) => parts.filter(Boolean).join(" ");

const BUTTON = {
  primary: "bg-blue text-white hover:bg-[#214bb0]",
  secondary: "border border-line bg-white hover:bg-mist",
  danger: "border border-line bg-white text-red hover:bg-red-soft",
};
const buttonClass = (kind: keyof typeof BUTTON) =>
  cx("inline-flex min-h-10 items-center justify-center gap-2 whitespace-nowrap rounded-md px-4 text-sm font-semibold transition-colors disabled:opacity-50", BUTTON[kind]);

export function Button({ kind = "secondary", className, ...props }: ComponentProps<"button"> & { kind?: keyof typeof BUTTON }) {
  return <button type="button" className={cx(buttonClass(kind), className)} {...props} />;
}
export function LinkButton({ kind = "secondary", className, ...props }: ComponentProps<typeof Link> & { kind?: keyof typeof BUTTON }) {
  return <Link className={cx(buttonClass(kind), className as string)} {...props} />;
}

const control = "w-full rounded-md border border-[#b9c5d8] bg-white px-3 py-2 text-[15px] placeholder:text-[#6d7b94] disabled:bg-mist";
export const Input = ({ className, ...p }: ComponentProps<"input">) => <input className={cx(control, "min-h-10", className)} {...p} />;
export const Textarea = ({ className, ...p }: ComponentProps<"textarea">) => <textarea rows={3} className={cx(control, className)} {...p} />;
export const Select = ({ className, ...p }: ComponentProps<"select">) => <select className={cx(control, "min-h-10", className)} {...p} />;

export function Field({ label, hint, children }: { label: string; hint?: string; children: ReactNode }) {
  return (
    <label className="block">
      <span className="mb-1 block text-sm font-semibold">{label}</span>
      {children}
      {hint && <span className="mt-1 block text-[13px] text-muted">{hint}</span>}
    </label>
  );
}

export function Check({ label, hint, ...props }: ComponentProps<"input"> & { label: string; hint?: string }) {
  return (
    <label className="flex cursor-pointer gap-3">
      <input type="checkbox" className="mt-1 size-4 shrink-0 accent-blue" {...props} />
      <span><span className="text-sm font-semibold">{label}</span>{hint && <span className="block text-[13px] text-muted">{hint}</span>}</span>
    </label>
  );
}

const TONES = {
  plain: "bg-mist text-muted", blue: "bg-blue-soft text-[#2049ab]", amber: "bg-amber-soft text-amber",
  red: "bg-red-soft text-red", green: "bg-green-soft text-green",
};
export function Tag({ tone = "plain", children }: { tone?: keyof typeof TONES; children: ReactNode }) {
  return <span className={cx("inline-block whitespace-nowrap rounded px-2 py-0.5 text-[13px] font-medium", TONES[tone])}>{children}</span>;
}
export const Status = ({ value }: { value: TaskStatus }) => <Tag tone={STATUS[value].tone}>{STATUS[value].label}</Tag>;

export function PageHeader({ title, children, intro }: { title: string; intro?: ReactNode; children?: ReactNode }) {
  return (
    <header className="mb-7 flex flex-wrap items-start justify-between gap-4">
      <div className="min-w-0"><h1>{title}</h1>{intro && <div className="mt-1 max-w-[70ch] text-muted">{intro}</div>}</div>
      {children && <div className="flex flex-wrap gap-2">{children}</div>}
    </header>
  );
}

export function Problem({ children }: { children: ReactNode }) {
  return children ? <p role="alert" className="rounded-md bg-red-soft px-4 py-3 text-sm text-red">{children}</p> : null;
}

/** Shows loading and error states until there is data. */
export function Load<T>({ data, error, children }: { data: T | undefined; error?: ApiError; children: (data: T) => ReactNode }) {
  if (data !== undefined) return <>{children(data)}</>;
  if (error) return <Problem>{error.message}</Problem>;
  return <p role="status" className="py-10 text-muted">Loading…</p>;
}

export function Empty({ title, children }: { title: string; children?: ReactNode }) {
  return <div className="rounded-lg bg-mist px-6 py-8"><p className="font-semibold">{title}</p>{children && <div className="mt-1 max-w-[60ch] text-muted">{children}</div>}</div>;
}

/** Runs an async action, tracking progress and any error to show beside the button. */
export function useAction() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function run(action: () => Promise<unknown>): Promise<boolean> {
    setBusy(true); setError("");
    try { await action(); return true; }
    catch (e) { setError(e instanceof Error ? e.message : "Something went wrong."); return false; }
    finally { setBusy(false); }
  }
  return { busy, error, run };
}

export function Dialog({ title, onClose, onSubmit, submit, danger, busy, error, children }: {
  title: string; onClose: () => void; onSubmit: () => void; submit: string; danger?: boolean; busy?: boolean; error?: string; children: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const titleId = useId();
  useEffect(() => { ref.current?.showModal(); }, []);
  return (
    <dialog ref={ref} onClose={onClose} aria-labelledby={titleId}
      className="m-auto w-[min(560px,calc(100vw-32px))] rounded-xl p-0 text-ink shadow-2xl backdrop:bg-navy/50">
      <form className="space-y-5 p-6" onSubmit={(e: FormEvent) => { e.preventDefault(); onSubmit(); }}>
        <h2 id={titleId} className="text-xl">{title}</h2>
        {children}
        <Problem>{error}</Problem>
        <div className="flex justify-end gap-2">
          <Button onClick={onClose}>Close</Button>
          <Button type="submit" kind={danger ? "danger" : "primary"} disabled={busy}>{submit}</Button>
        </div>
      </form>
    </dialog>
  );
}

export type Option = { id: string; label: string; detail?: string };

/** A searchable single choice, for lists too long for a menu. */
export function Picker({ options, value, onChange, placeholder, label }: {
  options: Option[]; value: string | null; onChange: (id: string | null) => void; placeholder: string; label: string;
}) {
  const [query, setQuery] = useState<string | null>(null);
  const [active, setActive] = useState(0);
  const listId = useId();
  const chosen = options.find((o) => o.id === value);
  const text = (query ?? "").toLowerCase();
  const matches = query === null ? [] : options.filter((o) => `${o.label} ${o.detail ?? ""}`.toLowerCase().includes(text)).slice(0, 40);
  const pick = (o: Option) => { onChange(o.id); setQuery(null); };
  return (
    <div className="relative">
      <Input role="combobox" aria-label={label} aria-expanded={query !== null} aria-controls={listId} autoComplete="off"
        aria-activedescendant={matches[active] ? `${listId}-${active}` : undefined}
        placeholder={placeholder} value={query ?? (chosen ? `${chosen.label}${chosen.detail ? `, ${chosen.detail}` : ""}` : "")}
        onFocus={() => { setQuery(""); setActive(0); }} onBlur={() => setQuery(null)}
        onChange={(e) => { setQuery(e.target.value); setActive(0); }}
        onKeyDown={(e) => {
          if (query === null) { if (e.key === "ArrowDown") setQuery(""); return; }
          if (e.key === "ArrowDown") { e.preventDefault(); setActive(Math.min(active + 1, matches.length - 1)); }
          else if (e.key === "ArrowUp") { e.preventDefault(); setActive(Math.max(active - 1, 0)); }
          else if (e.key === "Enter") { e.preventDefault(); if (matches[active]) pick(matches[active]); }
          else if (e.key === "Escape") { e.preventDefault(); setQuery(null); }
        }} />
      {query !== null && (
        <ul id={listId} role="listbox" className="absolute z-20 mt-1 max-h-64 w-full overflow-auto rounded-md border border-line bg-white py-1 shadow-lg">
          {matches.map((o, i) => (
            <li key={o.id} id={`${listId}-${i}`} role="option" aria-selected={i === active}
              ref={(el) => { if (i === active) el?.scrollIntoView({ block: "nearest" }); }}
              onMouseDown={(e) => { e.preventDefault(); pick(o); (document.activeElement as HTMLElement)?.blur(); }}
              className={cx("cursor-pointer px-3 py-1.5 text-sm hover:bg-blue-soft", i === active && "bg-blue-soft")}>
              <span className="font-semibold">{o.label}</span>{o.detail && <span className="text-muted">, {o.detail}</span>}
            </li>
          ))}
          {!matches.length && <li className="px-3 py-2 text-sm text-muted">Nothing matches.</li>}
        </ul>
      )}
    </div>
  );
}

export function Facts({ items }: { items: [string, ReactNode][] }) {
  return (
    <dl className="divide-y divide-line border-y border-line text-sm">
      {items.map(([label, value]) => (
        <div key={label} className="flex justify-between gap-6 py-2"><dt className="shrink-0 text-muted">{label}</dt><dd className="min-w-0 text-right [overflow-wrap:anywhere]">{value}</dd></div>
      ))}
    </dl>
  );
}

export function Table({ head, children }: { head: string[]; children: ReactNode }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm [&_td]:border-t [&_td]:border-line [&_td]:py-2.5 [&_td]:pr-4 [&_th]:pb-2 [&_th]:pr-4 [&_th]:font-medium [&_th]:text-muted">
        <thead><tr>{head.map((h) => <th key={h} scope="col">{h}</th>)}</tr></thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  );
}
