"use client";

import { useEffect, useState } from "react";
import Dashboard from "@/components/Dashboard";
import Login from "@/components/Login";
import { type User } from "@/lib/api";

export type Session = { token: string; user: User };
const KEY = "makinenabiz-session";

export default function Page() {
  const [session, setSession] = useState<Session | null | undefined>(undefined);

  useEffect(() => {
    const saved = sessionStorage.getItem(KEY);
    setSession(saved ? JSON.parse(saved) : null);
  }, []);

  function change(next: Session | null) {
    if (next) sessionStorage.setItem(KEY, JSON.stringify(next));
    else sessionStorage.removeItem(KEY);
    setSession(next);
  }

  if (session === undefined) return null;
  return session
    ? <Dashboard session={session} onLogout={() => change(null)} />
    : <Login onLogin={change} />;
}
