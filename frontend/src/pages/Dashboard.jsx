import { useCallback, useEffect, useState } from "react";
import { api, imgUrl } from "../api.js";
import { EmptyState, ScoreBar, StatusChip, TypeBadge, fmtDate } from "../components.jsx";
import ThreadModal from "./ThreadModal.jsx";

/* --------------------------- Bill proof upload --------------------------- */
function ProofUpload({ claim, notify, onDone }) {
  const [file, setFile] = useState(null);
  const [busy, setBusy] = useState(false);
  if (claim.proof_image_url) {
    return (
      <p className="small">Bill attached ✓{" "}
        <a href={imgUrl(claim.proof_image_url)} target="_blank" rel="noreferrer">view photo</a>
        <span className="muted"> — the desk is verifying it</span>
      </p>
    );
  }
  if (claim.status !== "pending" && claim.status !== "verified") return null;
  async function submit(e) {
    e.preventDefault();
    if (!file) return;
    setBusy(true);
    try {
      const fd = new FormData();
      fd.append("photo", file);
      await api.attachProof(claim.id, fd);
      notify("Bill attached — the desk will verify it before handover.");
      onDone();
    } catch (err) { notify(err.message); } finally { setBusy(false); }
  }
  return (
    <form onSubmit={submit} className="row wrap">
      <input type="file" accept="image/*" className="proof-input" onChange={(e) => setFile(e.target.files[0])} aria-label="Purchase bill photo" />
      <button className="btn btn-outline btn-sm" disabled={!file || busy}>{busy ? "Uploading…" : "Attach bill photo"}</button>
    </form>
  );
}

/* ------------------------------ My items ------------------------------ */
export function MyItems({ user, go, openItem, notify }) {
  const [items, setItems] = useState(null);
  const [claims, setClaims] = useState([]);
  const [incoming, setIncoming] = useState([]);
  const [error, setError] = useState("");
  const [threadClaim, setThreadClaim] = useState(null);

  const load = useCallback(() => {
    Promise.all([api.myItems(), api.myClaims(), api.incomingClaims()])
      .then(([a, b, c]) => { setItems(a); setClaims(b); setIncoming(c); })
      .catch((e) => setError(e.message));
  }, []);
  useEffect(load, [load]);

  async function toggle(it) {
    try {
      await api.setItemStatus(it.id, it.status === "open" ? "closed" : "open");
      notify(it.status === "open" ? "Report closed — it leaves the board and matching." : "Report reopened.");
      load();
    } catch (e) { notify(e.message); }
  }

  if (!user) return <main className="page"><EmptyState icon="!" title="Login required" action={<button className="btn btn-primary" onClick={() => go("login")}>Login</button>} /></main>;
  if (error) return <main className="page"><div className="alert alert-error">{error}</div></main>;

  return (
    <main className="page">
      <div className="page-head">
        <div><h1>My items</h1><p className="muted">Your reports, your claims, and claims on items you found.</p></div>
        <button className="btn btn-primary" onClick={() => go("report")}>+ Report item</button>
      </div>

      <section className="section">
        <h2 className="section-title">My reports</h2>
        {items === null ? <p className="muted">Loading…</p> : items.length === 0 ? (
          <EmptyState icon="NADA" title="No reports yet" action={<button className="btn btn-primary" onClick={() => go("report")}>Report your first item</button>}>
            Lost something or found something? It takes 30 seconds.
          </EmptyState>
        ) : (
          <div className="rows">
            {items.map((it) => (
              <article className="row-item" key={it.id}>
                <img src={imgUrl(it.image_url)} alt="" className="row-thumb" onClick={() => openItem(it.id)} />
                <div className="row-main">
                  <div className="row wrap"><TypeBadge type={it.type} /><StatusChip status={it.status} /><b className="clickable" onClick={() => openItem(it.id)}>{it.title}</b></div>
                  <p className="muted small">{it.location} · {fmtDate(it.event_at)} · {it.category}</p>
                </div>
                <div className="row-actions">
                  <button className="btn btn-outline btn-sm" onClick={() => openItem(it.id)}>Matches</button>
                  {(it.status === "open" || it.status === "closed") && (
                    <button className="btn btn-ghost btn-sm" onClick={() => toggle(it)}>{it.status === "open" ? "Close" : "Reopen"}</button>
                  )}
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="section">
        <h2 className="section-title">Claims I made</h2>
        {claims.length === 0 ? <p className="muted">No claims yet. Claim a found item from its page after answering verification questions.</p> : (
          <div className="rows">
            {claims.map((c) => (
              <article className="row-item" key={c.id}>
                <img src={imgUrl(c.found_image_url)} alt="" className="row-thumb" onClick={() => openItem(c.found_item_id)} />
                <div className="row-main">
                  <div className="row wrap"><StatusChip status={c.status} /><b>{c.found_title}</b></div>
                  <ScoreBar label="Verification" score={c.verify_score} />
                  {c.status === "verified" && <p className="small">Handover code: <code className="code">{c.handover_code}</code> — show this at the desk.</p>}
                  {c.admin_note && <p className="muted small">Desk note: {c.admin_note}</p>}
                  <ProofUpload claim={c} notify={notify} onDone={load} />
                </div>
                <div className="row-actions">
                  <button className="btn btn-outline btn-sm" onClick={() => setThreadClaim(c)}>Messages</button>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="section">
        <h2 className="section-title">Claims on items I found</h2>
        {incoming.length === 0 ? <p className="muted">Nobody has claimed your found items yet.</p> : (
          <div className="rows">
            {incoming.map((c) => (
              <article className="row-item" key={c.id}>
                <div className="row-main">
                  <div className="row wrap"><StatusChip status={c.status} /><b>{c.found_title}</b></div>
                  <p className="muted small">Verification score {Math.round((c.verify_score || 0) * 100)}% — the admin desk reviews every claim before handover.</p>
                  {!!c.proof_image_url && <p className="small">Purchase bill attached — desk is verifying it.</p>}
                </div>
                <div className="row-actions">
                  <button className="btn btn-outline btn-sm" onClick={() => setThreadClaim(c)}>Messages</button>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      {threadClaim && (
        <ThreadModal claim={threadClaim} user={user} onClose={() => setThreadClaim(null)} />
      )}
    </main>
  );
}

/* ---------------------------- Notifications ---------------------------- */
export function Notifications({ user, go, onBadgeRefresh }) {
  const [rows, setRows] = useState(null);
  const [error, setError] = useState("");

  const load = useCallback(() => {
    api.notifications().then(setRows).catch((e) => setError(e.message));
  }, []);
  useEffect(load, [load]);

  async function markOne(n) {
    if (n.is_read) return;
    setRows((rs) => rs.map((r) => r.id === n.id ? { ...r, is_read: true } : r));
    try { await api.readNotification(n.id); onBadgeRefresh && onBadgeRefresh(); } catch { load(); }
  }
  async function markAll() {
    setRows((rs) => rs.map((r) => ({ ...r, is_read: true })));
    try { await api.readAllNotifications(); onBadgeRefresh && onBadgeRefresh(); } catch { load(); }
  }

  if (!user) return <main className="page"><EmptyState icon="!" title="Login required" action={<button className="btn btn-primary" onClick={() => go("login")}>Login</button>} /></main>;
  return (
    <main className="page narrow">
      <div className="page-head">
        <div><h1>Notifications</h1><p className="muted">Match alerts, claim updates and handover news.</p></div>
        <button className="btn btn-outline btn-sm" onClick={markAll}>Mark all read</button>
      </div>
      {error && <div className="alert alert-error">{error}</div>}
      {rows === null ? <p className="muted">Loading…</p> : rows.length === 0 ? (
        <EmptyState icon="QUIET" title="All quiet">When a match crosses the confidence threshold, both sides are notified here instantly.</EmptyState>
      ) : (
        <div className="rows">
          {rows.map((n) => (
            <article key={n.id} className={`notif ${n.is_read ? "" : "unread"}`} onClick={() => markOne(n)}>
              <span className={`notif-icon kind-${n.kind}`}>{n.kind === "match" ? "◎" : n.kind === "verified" ? "✓" : n.kind === "returned" ? "↩" : n.kind === "claim" ? "?" : "i"}</span>
              <div>
                <b>{n.title}</b>
                <p className="muted small">{n.body}</p>
                <p className="muted small">{fmtDate(n.created_at)} · via {n.channel}</p>
              </div>
              {!n.is_read && <span className="unread-dot" />}
            </article>
          ))}
        </div>
      )}
    </main>
  );
}

/* -------------------------------- Admin -------------------------------- */
export function Admin({ user, go, openItem, notify }) {
  const [stats, setStats] = useState(null);
  const [claims, setClaims] = useState([]);
  const [items, setItems] = useState([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [notes, setNotes] = useState({});
  const [returnCode, setReturnCode] = useState({});
  const [error, setError] = useState("");
  const [threadFor, setThreadFor] = useState(null);
  const [threadMsgs, setThreadMsgs] = useState(null);

  const load = useCallback(() => {
    Promise.all([api.adminStats(), api.adminClaims(), api.adminItems(statusFilter || undefined)])
      .then(([s, c, i]) => { setStats(s); setClaims(c); setItems(i); })
      .catch((e) => setError(e.message));
  }, [statusFilter]);
  useEffect(load, [load]);

  if (!user || user.role !== "admin") {
    return <main className="page"><EmptyState icon="DESK" title="Admins only" action={<button className="btn btn-primary" onClick={() => go("login")}>Login as admin</button>}>Use <code>admin@findit.ai / admin123</code> for the demo desk.</EmptyState></main>;
  }
  if (error) return <main className="page"><div className="alert alert-error">{error}</div></main>;
  if (!stats) return <main className="page"><p className="muted">Loading the desk…</p></main>;

  async function toggleThread(c) {
    if (threadFor === c.id) { setThreadFor(null); return; }
    setThreadFor(c.id); setThreadMsgs(null);
    try { setThreadMsgs(await api.adminClaimMessages(c.id)); }
    catch (e) { notify(e.message); }
  }

  function renderThread(c) {
    if (threadFor !== c.id) return null;
    if (!threadMsgs) return <p className="muted small">Loading monitored thread…</p>;
    if (threadMsgs.length === 0) return <p className="muted small">No messages in this thread yet.</p>;
    return (
      <div className="rows">
        {threadMsgs.map((m) => (
          <div key={m.id} className={`answer-row ${m.is_blocked ? "blocked-msg" : ""}`}>
            <div>
              <b>{m.sender_name}</b>
              <span className="muted small"> · {fmtDate(m.created_at)}{m.is_blocked ? ` · BLOCKED: ${m.block_reason}` : ""}</span>
              <p className="small">“{m.body}”</p>
            </div>
          </div>
        ))}
      </div>
    );
  }

  async function decide(c, action) {
    try {
      const res = await api.decideClaim(c.id, action, notes[c.id] || "");
      notify(action === "approve" ? `Claim verified. Handover code ${res.handover_code} issued.` : "Claim rejected — claimant notified.");
      load();
    } catch (e) { notify(e.message); }
  }
  async function doReturn(claim) {
    const code = (returnCode[claim.id] || "").trim();
    if (!code) { notify("Enter the handover code first."); return; }
    try {
      await api.markReturned(claim.found_item_id, code);
      notify("Item marked returned. Case closed for both sides.");
      load();
    } catch (e) { notify(e.message); }
  }

  const pending = claims.filter((c) => c.status === "pending");
  const verified = claims.filter((c) => c.status === "verified");

  return (
    <main className="page">
      <div className="page-head">
        <div><h1>Admin desk</h1><p className="muted">Track every item from reported → matched → verified → returned.</p></div>
      </div>

      <div className="stat-grid">
        {[
          ["Total items", stats.total_items],
          ["Lost / Found", `${stats.lost} / ${stats.found}`],
          ["Returned", stats.returned],
          ["Recovery rate", `${stats.recovery_rate}%`],
          ["Strong matches", stats.strong_matches],
          ["Pending claims", stats.pending_claims],
          ["Users", stats.total_users],
          ["Unread alerts", stats.pending_notifications],
        ].map(([label, value]) => (
          <div className="stat-card" key={label}><b>{value}</b><span>{label}</span></div>
        ))}
      </div>

      <section className="section">
        <h2 className="section-title">⏳ Verification queue ({pending.length})</h2>
        {pending.length === 0 ? <p className="muted">Queue clear. New claims land here with their verification scores.</p> : (
          <div className="rows">
            {pending.map((c) => (
              <article className="claim-card" key={c.id}>
                <div className="row wrap between">
                  <b>{c.found_title}</b>
                  <span className={`conf-pill ${c.verify_score >= 0.6 ? "conf-high" : c.verify_score >= 0.4 ? "conf-mid" : "conf-low"}`}>
                    {Math.round((c.verify_score || 0) * 100)}% verification
                  </span>
                </div>
                <p className="muted small">Claimant: {c.claimant_name} · {c.claimant_email}</p>
                {c.claimant_stats && (
                  <p className="trust-line">
                    Trust history — {c.claimant_stats.total} claim(s) · {c.claimant_stats.returned} returned · {c.claimant_stats.rejected} rejected
                    {c.blocked_attempts > 0 && <span className="trust-warn"> · {c.blocked_attempts} blocked contact attempt(s) in thread</span>}
                  </p>
                )}
                {c.answers.map((a) => (
                  <div className="answer-row" key={a.key}>
                    <span className={`band band-${a.band.replace(" ", "-")}`}>{a.band}</span>
                    <div><b>{a.question}</b><p className="muted small">“{a.answer || "—"}”</p></div>
                  </div>
                ))}
                <div className="row">
                  <input className="input grow" placeholder="Admin note (optional)" value={notes[c.id] || ""} onChange={(e) => setNotes({ ...notes, [c.id]: e.target.value })} />
                  <button className="btn btn-danger btn-sm" onClick={() => decide(c, "reject")}>Reject</button>
                  <button className="btn btn-primary btn-sm" onClick={() => decide(c, "approve")}>Approve &amp; issue code</button>
                </div>
                {!!c.proof_image_url && (
                  <a href={imgUrl(c.proof_image_url)} target="_blank" rel="noreferrer" className="proof-thumb-wrap">
                    <img src={imgUrl(c.proof_image_url)} alt="Purchase bill uploaded by claimant" className="proof-thumb" />
                    <span>Purchase bill / proof — verify name, date &amp; item match</span>
                  </a>
                )}
                {c.verify_score < 0.4 && <p className="small warn-text">Low score — approve only with a desk reason in the note.</p>}
                <div className="row">
                  <button className="btn btn-ghost btn-sm" onClick={() => toggleThread(c)}>
                    {threadFor === c.id ? "Hide monitored thread" : "View monitored thread"}
                  </button>
                </div>
                {renderThread(c)}
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="section">
        <h2 className="section-title">Handover ({verified.length} awaiting return)</h2>
        {verified.length === 0 ? <p className="muted">Approved claims appear here. Enter the code the owner shows at the desk to close the case.</p> : (
          <div className="rows">
            {verified.map((c) => (
              <article className="row-item" key={c.id}>
                <div className="row-main">
                  <b>{c.found_title}</b>
                  <p className="muted small">Verified claimant {c.claimant_name} · code issued <code className="code">{c.handover_code}</code></p>
                  <button className="btn btn-ghost btn-sm" onClick={() => toggleThread(c)}>
                    {threadFor === c.id ? "Hide monitored thread" : "View monitored thread"}
                  </button>
                  {renderThread(c)}
                </div>
                <div className="row">
                  <input className="input code-input" placeholder="CODE" value={returnCode[c.id] || ""} onChange={(e) => setReturnCode({ ...returnCode, [c.id]: e.target.value })} />
                  <button className="btn btn-primary btn-sm" onClick={() => doReturn(c)}>Mark returned</button>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="section">
        <div className="row between wrap">
          <h2 className="section-title">All items</h2>
          <select className="input inline" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            <option value="">All statuses</option>
            {["open", "claimed", "verified", "returned", "closed"].map((s) => <option key={s}>{s}</option>)}
          </select>
        </div>
        <div className="rows">
          {items.map((it) => (
            <article className="row-item" key={it.id}>
              <img src={imgUrl(it.image_url)} alt="" className="row-thumb" onClick={() => openItem(it.id)} />
              <div className="row-main">
                <div className="row wrap"><TypeBadge type={it.type} /><StatusChip status={it.status} /><b className="clickable" onClick={() => openItem(it.id)}>{it.title}</b></div>
                <p className="muted small">{it.reporter_name} · {it.location} · {fmtDate(it.created_at)}</p>
              </div>
            </article>
          ))}
        </div>
      </section>
    </main>
  );
}
