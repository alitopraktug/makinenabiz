"use client";

import { useState } from "react";
import type { Session } from "@/app/page";
import { api, type ApiError } from "@/lib/api";
import PulseRing from "./PulseRing";

// Giriş ekranındaki örnek iz: sağlıklı başlayıp son bölümde bozulan bir rulman.
const EXAMPLE = Array.from({ length: 72 }, (_, index) =>
  0.34 + 0.012 * Math.sin(index * 2.1) + (index > 46 ? ((index - 46) / 25) ** 2 * (0.8 + 0.04 * Math.sin(index * 2.7)) : 0));

export default function Login({ onLogin }: { onLogin: (session: Session) => void }) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setBusy(true);
    setError("");
    try {
      const session = await api<Session>("/auth/login", null, { email: form.get("email"), password: form.get("password") });
      // Teknisyen doğrudan kendi işlerini görür.
      window.location.hash = session.user.role === "technician" ? "#/bakim" : "#/";
      onLogin(session);
    } catch (reason) {
      setError((reason as ApiError).message);
      setBusy(false);
    }
  }

  return (
    <main className="login">
      <section>
        <div aria-hidden><PulseRing values={EXAMPLE} warning={0.6} critical={1} /></div>
        <h1>Makine bozulmadan önce haberin olsun.</h1>
        <p>MakineNabız titreşim, sıcaklık, akım ve basıncı izler; makine normalinden uzaklaşınca haber verir.</p>
      </section>
      <form onSubmit={submit}>
        <h2>Giriş yap</h2>
        <label>E-posta<input name="email" type="email" autoComplete="username" required /></label>
        <label>Şifre<input name="password" type="password" autoComplete="current-password" required /></label>
        {error && <p className="error" role="alert">{error}</p>}
        <button className="primary" disabled={busy}>{busy ? "Giriş yapılıyor" : "Giriş yap"}</button>
      </form>
    </main>
  );
}
