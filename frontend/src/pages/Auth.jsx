import { useState } from "react";
import { api } from "../api.js";

function Shell({ title, sub, children }) {
  return (
    <main className="page narrow">
      <div className="card auth-card">
        <h1>{title}</h1>
        <p className="muted">{sub}</p>
        {children}
      </div>
    </main>
  );
}

export function Login({ onAuth, go }) {
  const [email, setEmail] = useState("aarav@demo.in");
  const [password, setPassword] = useState("demo123");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(e) {
    e.preventDefault(); setBusy(true); setError("");
    try { onAuth(await api.login(email.trim(), password)); }
    catch (err) { setError(err.message); } finally { setBusy(false); }
  }
  const fill = (em, pw) => { setEmail(em); setPassword(pw); };

  return (
    <Shell title="Welcome back" sub="Login to see your matches, claims and notifications.">
      <form onSubmit={submit} className="form">
        <label>Email<input className="input" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} /></label>
        <label>Password<input className="input" type="password" required value={password} onChange={(e) => setPassword(e.target.value)} /></label>
        {error && <div className="alert alert-error">{error}</div>}
        <button className="btn btn-primary btn-lg" disabled={busy}>{busy ? "Logging in…" : "Login"}</button>
      </form>
      <div className="demo-box">
        <p className="small muted">One-click demo logins:</p>
        <div className="row">
          <button className="btn btn-outline btn-sm" onClick={() => fill("aarav@demo.in", "demo123")}>Aarav — lost a wallet</button>
          <button className="btn btn-outline btn-sm" onClick={() => fill("priya@demo.in", "demo123")}>Priya — found it</button>
          <button className="btn btn-outline btn-sm" onClick={() => fill("admin@findit.ai", "admin123")}>Admin desk</button>
        </div>
      </div>
      <p className="muted small">No account? <button className="linklike" onClick={() => go("register")}>Create one</button></p>
    </Shell>
  );
}

export function Register({ onAuth, go }) {
  const [form, setForm] = useState({ name: "", email: "", password: "", phone: "" });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  async function submit(e) {
    e.preventDefault(); setBusy(true); setError("");
    try { onAuth(await api.register(form)); }
    catch (err) { setError(err.message); } finally { setBusy(false); }
  }
  return (
    <Shell title="Create your account" sub="Report lost & found items and get matched automatically.">
      <form onSubmit={submit} className="form">
        <label>Full name<input className="input" required value={form.name} onChange={set("name")} placeholder="Your name" /></label>
        <label>Email<input className="input" type="email" required value={form.email} onChange={set("email")} placeholder="you@example.com" /></label>
        <label>Phone (optional, for the desk to reach you)<input className="input" value={form.phone} onChange={set("phone")} placeholder="+91 …" /></label>
        <label>Password (min 6 characters)<input className="input" type="password" required minLength={6} value={form.password} onChange={set("password")} /></label>
        {error && <div className="alert alert-error">{error}</div>}
        <button className="btn btn-primary btn-lg" disabled={busy}>{busy ? "Creating…" : "Create account"}</button>
      </form>
      <p className="muted small">Already registered? <button className="linklike" onClick={() => go("login")}>Login</button></p>
    </Shell>
  );
}
