"use client";
import { useState } from "react";
import { Button, Field, Input, Problem, useAction } from "@/components/ui";
import { api } from "@/lib/api";

export default function SignIn() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const { busy, error, run } = useAction();
  return (
    <main className="grid min-h-dvh place-items-center bg-navy p-4">
      <form className="w-full max-w-sm space-y-5 rounded-xl bg-white p-8"
        onSubmit={async (e) => { e.preventDefault(); if (await run(() => api("/auth/sign-in", "POST", { email, password }))) location.assign("/"); }}>
        <h1>Sign in to Agency OS</h1>
        <Field label="Email"><Input type="email" required autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} /></Field>
        <Field label="Password"><Input type="password" required autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} /></Field>
        <Problem>{error}</Problem>
        <Button type="submit" kind="primary" disabled={busy} className="w-full">{busy ? "Signing in…" : "Sign in"}</Button>
      </form>
    </main>
  );
}
