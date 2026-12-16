import { useEffect, useState } from "react";
import { api, imgUrl } from "../api.js";
import { EmptyState, Modal, ScoreBar, StatusChip, TypeBadge, confidenceClass, fmtDate } from "../components.jsx";

export function ClaimModal({ foundItem, user, initialLostId, onClose, onDone, notify }) {
  const [questions, setQuestions] = useState(null);
  const [answers, setAnswers] = useState({});
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState(null);
  const [myLost, setMyLost] = useState([]);
  const [lostId, setLostId] = useState(initialLostId || "");

  useEffect(() => {
    api.getQuestions(foundItem.id).then(setQuestions).catch((e) => setError(e.message));
    api.myItems().then((rows) => setMyLost(rows.filter((r) => r.type === "lost" && r.status === "open"))).catch(() => {});
  }, [foundItem.id]);

  async function submit(e) {
    e.preventDefault(); setBusy(true); setError("");
    try {
      const res = await api.createClaim(foundItem.id, {
        answers,
        lost_item_id: lostId ? Number(lostId) : null,
      });
      setResult(res);
      notify("Claim submitted — the desk will verify your answers.");
    } catch (err) { setError(err.message); } finally { setBusy(false); }
  }

  return (
    <Modal title={`Claim: ${foundItem.title}`} onClose={onClose} wide>
      {!questions && !error && <p className="muted">Preparing verification questions…</p>}
      {error && !result && <div className="alert alert-error">{error}</div>}
      {result ? (
        <div>
          <div className="verify-hero">
            <span className="verify-score">{Math.round((result.verify_score || 0) * 100)}%</span>
            <div>
              <b>Verification score</b>
              <p className="muted small">Your answers vs. the finder’s private record. The admin desk makes the final call — scores guide, humans decide.</p>
            </div>
          </div>
          {result.answers.map((a) => (
            <div className="answer-row" key={a.key}>
              <span className={`band band-${a.band.replace(" ", "-")}`}>{a.band}</span>
              <div><b>{a.question}</b><p className="muted small">You said: {a.answer || "—"}</p></div>
            </div>
          ))}
          <p className="muted small">Status: <StatusChip status={result.status} />. You’ll be notified when the desk decides. If approved, you’ll receive a handover code.</p>
          <div className="row end"><button className="btn btn-primary" onClick={onDone}>Done</button></div>
        </div>
      ) : questions && (
        <form onSubmit={submit} className="form">
          <p className="muted small">
            Answer what only the real owner would know. The finder’s private notes are never shown to you —
            the server checks your answers silently.
          </p>
          {myLost.length > 0 && (
            <label>Link to your lost report (optional)
              <select className="input" value={lostId} onChange={(e) => setLostId(e.target.value)}>
                <option value="">Not linked</option>
                {myLost.map((l) => <option key={l.id} value={l.id}>{l.title}</option>)}
              </select>
            </label>
          )}
          {questions.map((q) => (
            <label key={q.key}>{q.question}
              <textarea className="input" rows={2} value={answers[q.key] || ""}
                onChange={(e) => setAnswers({ ...answers, [q.key]: e.target.value })}
                placeholder="Be specific — marks, contents, exact place…" />
            </label>
          ))}
          <div className="row end">
            <button type="button" className="btn btn-ghost" onClick={onClose}>Cancel</button>
            <button className="btn btn-primary" disabled={busy}>{busy ? "Checking…" : "Submit claim"}</button>
          </div>
        </form>
      )}
    </Modal>
  );
}

export default function Detail({ id, user, go, openItem, notify }) {
  const [item, setItem] = useState(null);
  const [matches, setMatches] = useState(null);
  const [error, setError] = useState("");
  const [claimFor, setClaimFor] = useState(null); // {found, lostId}
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let live = true;
    setItem(null); setMatches(null); setError("");
    api.getItem(id)
      .then((it) => { if (!live) return; setItem(it); })
      .catch((e) => live && setError(e.message));
    return () => { live = false; };
  }, [id, reloadKey]);

  const isOwner = user && item && (user.id === item.reporter_id || user.role === "admin");
  useEffect(() => {
    if (item && isOwner) {
      api.getMatches(item.id).then(setMatches).catch(() => setMatches([]));
    }
  }, [item, isOwner, reloadKey]);

  async function toggleStatus() {
    try {
      await api.setItemStatus(item.id, item.status === "open" ? "closed" : "open");
      notify(item.status === "open" ? "Report closed." : "Report reopened.");
      setReloadKey((k) => k + 1);
    } catch (e) { notify(e.message); }
  }

  if (error) return <main className="page"><EmptyState icon="ERR" title="Couldn’t load this item">{error}</EmptyState></main>;
  if (!item) return <main className="page"><p className="muted">Loading…</p></main>;

  return (
    <main className="page">
      <button className="linklike back" onClick={() => go("board")}>← Back to board</button>
      <div className="detail-grid">
        <div className="detail-img card-flush">
          {item.image_url ? <img src={imgUrl(item.image_url)} alt={item.title} /> :
            <div className="thumb-placeholder tall"><span>No photo provided</span></div>}
        </div>
        <div className="card detail-info">
          <div className="row wrap">
            <TypeBadge type={item.type} /><StatusChip status={item.status} />
            <span className="chip">{item.category}</span>
          </div>
          <h1>{item.title}</h1>
          <p>{item.description}</p>
          <dl className="attr-grid">
            {!!item.color && <><dt>Colour</dt><dd>{item.color}</dd></>}
            {!!item.brand && <><dt>Brand / type</dt><dd>{item.brand}</dd></>}
            <dt>Place</dt><dd>{item.location || "Not specified"}</dd>
            <dt>{item.type === "lost" ? "Lost on" : "Found on"}</dt><dd>{fmtDate(item.event_at)}</dd>
            <dt>Reported by</dt><dd>{item.reporter_name} · {fmtDate(item.created_at)}</dd>
          </dl>

          <div className="detail-actions">
            {item.type === "found" && item.status === "open" && user && user.id !== item.reporter_id && (
              <button className="btn btn-primary btn-lg" onClick={() => setClaimFor({ found: item, lostId: "" })}>
                This is mine — claim it →
              </button>
            )}
            {item.type === "found" && item.status === "open" && !user && (
              <button className="btn btn-primary btn-lg" onClick={() => go("login")}>Login to claim this item</button>
            )}
            {item.type === "lost" && item.status === "open" && !isOwner && (
              <button className="btn btn-outline btn-lg" onClick={() => go("report", { type: "found" })}>Found this? Report it →</button>
            )}
            {isOwner && (
              <button className="btn btn-ghost" onClick={toggleStatus}>
                {item.status === "open" ? "Close this report" : "Reopen this report"}
              </button>
            )}
          </div>
          {isOwner && item.private_marks && (
            <p className="muted small">Your private verification notes are saved (visible only to you and the admin desk).</p>
          )}
        </div>
      </div>

      {isOwner && (
        <section className="section">
          <h2 className="section-title">Ranked matches for your {item.type === "lost" ? "lost" : "found"} item</h2>
          <p className="section-sub">Scored on photo, description, place, time, category and colour. Suggestions — verify before handover.</p>
          {matches === null ? <p className="muted">Comparing…</p> :
            matches.length === 0 ? (
              <EmptyState icon="SOON" title="No opposite reports yet">As soon as someone reports the other side, ranked matches will appear here and you’ll be notified.</EmptyState>
            ) : (
              <div className="match-list">
                {matches.map(({ item: cand, scores, confidence }) => (
                  <article className="match-card" key={cand.id}>
                    <img src={imgUrl(cand.image_url)} alt="" className="match-thumb" onClick={() => openItem(cand.id)} />
                    <div className="match-main">
                      <div className="row wrap between">
                        <h3 onClick={() => openItem(cand.id)} className="clickable">{cand.title}</h3>
                        <span className={`conf-pill ${confidenceClass(scores.final_score)}`}>{confidence} · {Math.round(scores.final_score * 100)}%</span>
                      </div>
                      <p className="muted small">{cand.location} · {fmtDate(cand.event_at)} · {cand.category}</p>
                      <div className="score-bars">
                        {(scores.explanation || []).map((e) => <ScoreBar key={e.key} label={e.label} score={e.score} note={e.note} />)}
                      </div>
                    </div>
                    <div className="match-side">
                      <div
                        className="final-score"
                        style={{ color: scores.final_score >= 0.62 ? "var(--yellow)" : scores.final_score >= 0.35 ? "var(--red)" : "var(--muted)" }}
                      >{Math.round(scores.final_score * 100)}<span>%</span></div>
                      <button className="btn btn-outline btn-sm" onClick={() => openItem(cand.id)}>View</button>
                      {cand.type === "found" && item.type === "lost" && cand.status === "open" && (
                        <button className="btn btn-primary btn-sm" onClick={() => setClaimFor({ found: cand, lostId: item.id })}>
                          Claim this
                        </button>
                      )}
                    </div>
                  </article>
                ))}
              </div>
            )}
        </section>
      )}

      {claimFor && (
        <ClaimModal
          foundItem={claimFor.found} user={user} initialLostId={claimFor.lostId}
          onClose={() => setClaimFor(null)}
          onDone={() => { setClaimFor(null); setReloadKey((k) => k + 1); }}
          notify={notify}
        />
      )}
    </main>
  );
}
