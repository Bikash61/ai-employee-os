"use client";
import { Building2, Contact, Hammer, History, LayoutDashboard, ListChecks, Menu, Network, Settings, Users, X } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState, type ReactNode } from "react";
import { Load } from "@/components/ui";
import { api, useApi } from "@/lib/api";
import type { Me } from "@/lib/types";

const NAV = [
  { href: "/", label: "Overview", icon: LayoutDashboard },
  { href: "/organisation", label: "Organisation", icon: Network },
  { href: "/employees", label: "AI employees", icon: Users },
  { href: "/departments", label: "Departments", icon: Building2 },
  { href: "/tasks", label: "Tasks", icon: ListChecks },
  { href: "/clients", label: "Clients", icon: Contact },
  { href: "/activity", label: "Activity log", icon: History, founder: true },
  { href: "/in-development", label: "In development", icon: Hammer },
  { href: "/settings", label: "Settings", icon: Settings, founder: true },
];

export default function AppLayout({ children }: { children: ReactNode }) {
  const path = usePathname();
  const [open, setOpen] = useState(false);
  const { data, error } = useApi<Me>("/me", { refreshInterval: 15000 });
  return (
    <Load data={data} error={error}>{(me) => (
      <div className="min-h-dvh lg:grid lg:grid-cols-[232px_minmax(0,1fr)]">
        <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:bg-white focus:p-3">Skip to content</a>
        <div className="bg-navy text-[#c9d5ea] lg:sticky lg:top-0 lg:flex lg:h-dvh lg:flex-col">
          <div className="flex items-center justify-between px-5 py-4 lg:py-6">
            <span className="text-lg font-semibold text-white">{me.company}</span>
            <button className="grid size-10 place-items-center lg:hidden" aria-expanded={open} aria-label={open ? "Close menu" : "Open menu"} onClick={() => setOpen(!open)}>
              {open ? <X size={20} /> : <Menu size={20} />}
            </button>
          </div>
          <div className={`${open ? "flex" : "hidden"} flex-1 flex-col lg:flex`}>
            <nav aria-label="Main" className="flex-1 space-y-0.5 px-3">
              {NAV.filter((n) => !n.founder || me.role === "founder").map(({ href, label, icon: Icon }) => {
                const here = href === "/" ? path === "/" : path.startsWith(href);
                return (
                  <Link key={href} href={href} aria-current={here ? "page" : undefined} onClick={() => setOpen(false)}
                    className={`flex min-h-10 items-center gap-3 rounded-md px-3 text-[15px] ${here ? "bg-navy-2 font-semibold text-white" : "hover:text-white"}`}>
                    <Icon size={18} aria-hidden />{label}
                  </Link>
                );
              })}
            </nav>
            <div className="mt-6 border-t border-navy-2 px-6 py-4 text-sm">
              <p className="font-semibold text-white">{me.name}</p>
              <button className="mt-1 hover:text-white hover:underline" onClick={async () => { await api("/auth/sign-out", "POST"); location.assign("/sign-in"); }}>Sign out</button>
            </div>
          </div>
        </div>
        <div className="min-w-0">
          {me.paused && (
            <p role="status" className="bg-amber-soft px-6 py-2.5 text-sm font-medium text-amber lg:px-10">
              All agents are paused. Nothing new will start until {me.role === "founder" ? <>you resume them in <Link className="underline" href="/settings">Settings</Link></> : "the founder resumes them"}.
            </p>
          )}
          <main id="main" className="max-w-[1240px] px-5 py-7 lg:px-10 lg:py-9">{children}</main>
        </div>
      </div>
    )}</Load>
  );
}
