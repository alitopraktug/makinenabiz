"use client";

import { useState } from "react";
import type { Session } from "@/app/page";
import { api, type ApiError } from "@/lib/api";

export default function Login({ onLogin }: { onLogin: (session: Session) => void }) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setBusy(true);
    setError("");
    try {
      onLogin(await api<Session>("/auth/login", null, { email: form.get("email"), password: form.get("password") }));
    } catch (reason) {
      setError((reason as ApiError).message);
      setBusy(false);
    }
  }

  return (
    <main className="login">
      <form onSubmit={submit}>
        <h1>MakineNabız</h1>
        <p>Makine durumunu ve bakım işlerini görmek için giriş yap.</p>
        <label>E-posta<input name="email" type="email" autoComplete="username" required /></label>
        <label>Şifre<input name="password" type="password" autoComplete="current-password" required /></label>
        {error && <p className="error" role="alert">{error}</p>}
        <button disabled={busy}>{busy ? "Giriş yapılıyor" : "Giriş yap"}</button>
      </form>
    </main>
  );
}
