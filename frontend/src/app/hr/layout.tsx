"use client";

import { useEffect, useState } from "react";
import { getHRToken, loginHR, loginHRDemo, logoutHR } from "@/lib/api";

// UI gate only. The real permission check is on the API.
export default function HRLayout({ children }: { children: React.ReactNode }) {
  const [signedIn, setSignedIn] = useState<boolean | null>(null);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setSignedIn(Boolean(getHRToken()));
    const onLogout = () => setSignedIn(false);
    window.addEventListener("hr-logout", onLogout);
    return () => window.removeEventListener("hr-logout", onLogout);
  }, []);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await loginHR(email, password);
      setPassword("");
      setSignedIn(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign-in failed.");
    }
  }

  async function handleDemo() {
    setError(null);
    try {
      await loginHRDemo();
      setSignedIn(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign-in failed.");
    }
  }

  if (signedIn === null) return null;

  if (signedIn) {
    return (
      <>
        <div className="max-w-7xl mx-auto px-4 pt-4 text-right">
          <button onClick={logoutHR} className="text-xs font-semibold text-slate-500 hover:text-slate-800">
            Sign out
          </button>
        </div>
        {children}
      </>
    );
  }

  return (
    <form onSubmit={handleSubmit} className="max-w-sm mx-auto my-16 bg-white p-8 rounded-2xl border border-slate-200 shadow-sm space-y-4">
      <h1 className="text-xl font-bold text-slate-900">HR sign-in</h1>
      <input type="email" required placeholder="Work email" aria-label="Work email" value={email}
        onChange={(e) => setEmail(e.target.value)} className="w-full rounded-xl border border-slate-300 p-3 text-sm" />
      <input type="password" required placeholder="Password" aria-label="Password" value={password}
        onChange={(e) => setPassword(e.target.value)} className="w-full rounded-xl border border-slate-300 p-3 text-sm" />
      {error && <p className="text-xs text-red-700">{error}</p>}
      <button type="submit" className="w-full py-2.5 rounded-xl bg-teal-600 text-white text-sm font-semibold hover:bg-teal-700">
        Sign in
      </button>
      <button type="button" onClick={handleDemo} className="w-full py-2.5 rounded-xl border border-teal-600 text-teal-700 text-sm font-semibold hover:bg-teal-50">
        View demo (read-only)
      </button>
    </form>
  );
}
