import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "../api.js";
import { Modal, fmtDate } from "../components.jsx";

/** Monitored conversation between claimant and finder for one claim.
 *  Emails/phones stay hidden — everything relays through FindIt and the
 *  admin desk can audit the thread. Contact-sharing attempts are blocked
 *  server-side and shown to the sender as a withheld bubble. */
export default function ThreadModal({ claim, user, onClose }) {
  const [messages, setMessages] = useState(null);
  const [draft, setDraft] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const bottomRef = useRef(null);
  const closed = claim.status === "rejected" || claim.status === "returned";

  const load = useCallback(() => {
    api.claimMessages(claim.id)
      .then(setMessages)
      .catch((e) => setError(e.message));
  }, [claim.id]);

  useEffect(() => {
    load();
    const t = setInterval(load, 6000);
    return () => clearInterval(t);
  }, [load]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages]);

  async function send(e) {
    e.preventDefault();
    const body = draft.trim();
    if (!body || busy) return;
    setBusy(true); setError("");
    try {
      const msg = await api.sendMessage(claim.id, body);
      setMessages((ms) => [...(ms || []), msg]);
      setDraft("");
    } catch (err) {
      setError(err.message);
      load(); // refresh so a blocked attempt appears in your own thread view
    } finally { setBusy(false); }
  }

  return (
    <Modal title={`Messages — ${claim.found_title}`} onClose={onClose} wide>
      <p className="muted small thread-note">
        You’re talking through FindIt. Your email and phone stay hidden, and the admin
        desk monitors this thread — so please keep all arrangements here.
      </p>
      {closed && (
        <div className="alert alert-warn">
          This claim is {claim.status}, so the conversation is read-only now.
        </div>
      )}
      {error && <div className="alert alert-error">{error}</div>}
      <div className="thread-box">
        {messages === null && !error && <p className="muted">Loading conversation…</p>}
        {messages && messages.length === 0 && (
          <p className="muted small">No messages yet. Say hello — e.g. where you lost it, or when you can come to the desk.</p>
        )}
        {messages && messages.map((m) => (
          <div key={m.id} className={`bubble-row ${m.mine ? "mine" : ""}`}>
            <div className={`bubble ${m.mine ? "mine" : ""} ${m.withheld ? "withheld" : ""} ${m.is_blocked ? "blocked" : ""}`}>
              <span className="bubble-who">{m.sender_name}{m.is_blocked ? " · blocked by safety filter" : ""}</span>
              {m.withheld ? (
                <span className="muted">Message withheld by FindIt safety filter.</span>
              ) : (
                <span>{m.body}</span>
              )}
              <span className="bubble-when">{fmtDate(m.created_at)}</span>
            </div>
          </div>
        ))}
        <div ref={bottomRef} />
      </div>
      {!closed && (
        <form onSubmit={send} className="thread-input-row">
          <input
            className="input grow" value={draft} maxLength={2000}
            onChange={(e) => setDraft(e.target.value)}
            placeholder="Type a message… (no phone/email/UPI — keep it in FindIt)"
          />
          <button className="btn btn-primary" disabled={busy || !draft.trim()}>
            {busy ? "…" : "Send →"}
          </button>
        </form>
      )}
    </Modal>
  );
}
