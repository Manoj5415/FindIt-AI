import { useEffect, useState } from "react";
import { api } from "../api.js";
import { ItemCard } from "../components.jsx";

const STEPS = [
  ["1", "Report it", "Upload a photo + short description with category, place and time — lost or found."],
  ["2", "AI reads it", "CLIP/CNN turns the photo into a feature vector; NLP turns the words into one too."],
  ["3", "Indexed for search", "Embeddings are stored so every new report can be compared in milliseconds."],
  ["4", "Similarity matching", "Lost reports are compared against found reports (and vice versa) — image + text."],
  ["5", "Ranked shortlist", "Image, text, place, date, category and colour fuse into one explained score."],
  ["6", "Instant alerts", "Cross the confidence threshold and both people are notified automatically."],
  ["7", "Prove it's yours", "Answer questions only the real owner could answer. No guessing, no false claims."],
  ["8", "Tracked to handover", "The admin desk follows every case: reported → matched → verified → returned."],
];

const VENUES = [
  ["01", "College campuses", "Hostels, libraries, labs and canteens — where most items vanish daily."],
  ["02", "Railway & metro stations", "High-volume desks where a register page is never enough."],
  ["03", "Airports", "Thousands of items a day need ranked, searchable matching."],
  ["04", "Malls & offices", "Security desks get items back to owners before the weekend."],
  ["05", "Events & venues", "Concerts, fests and conferences without the chaos of a notice board."],
];

export default function Home({ go, user, openItem }) {
  const [recent, setRecent] = useState([]);
  const [health, setHealth] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.listItems({ status: "open", limit: 6 }).then(setRecent).catch((e) => setError(e.message));
    api.health().then(setHealth).catch(() => {});
  }, []);

  const mode = health?.embeddings;
  return (
    <main>
      <section className="hero">
        <div className="hero-copy">
          <span className="eyebrow">Lost &amp; found, for everywhere life happens</span>
          <h1>Lost it?<br /><span className="grad">We find it.</span></h1>
          <p className="hero-sub">
            Drop a photo, type one line about it. We match it against every lost &amp; found
            report around you — stations, malls, offices, anywhere — and show you the closest
            ones, with the reason for each match. No counter-hopping. No register book.
          </p>
          <div className="hero-cta">
            <button className="btn btn-primary btn-lg" onClick={() => go("report")}>I lost something →</button>
            <button className="btn btn-outline btn-lg" onClick={() => go("report", { type: "found" })}>I found something →</button>
          </div>
          <div className="hero-proof">
            <span>Photo match</span><span>Description match</span><span>Owner check</span>
          </div>
          {mode && (
            <p className="muted small">
              Engine: <code>{mode.image_model}</code> + <code>{mode.text_model}</code>
              {mode.ai_image_loaded || mode.ai_text_loaded ? " · full AI on" : " · lite mode (install torch for CLIP)"}
            </p>
          )}
        </div>
        <div className="hero-visual" aria-hidden="true">
          <div className="scan-card">
            <div className="scan-row"><span className="scan-dot lost"></span> Lost: “black wallet, white sticker”</div>
            <div className="scan-bar"><i style={{ width: "38%" }} /></div>
          </div>
          <div className="scan-card match">
            <div className="scan-row"><span className="scan-dot found"></span> Found: “dark bifold wallet at library”</div>
            <div className="scan-bar"><i style={{ width: "92%" }} /><b>92% match</b></div>
            <div className="scan-why">photo ✓ &nbsp;words ✓ &nbsp;place ✓ &nbsp;time ✓</div>
          </div>
          <div className="scan-card">
            <div className="scan-row"><span className="scan-dot found"></span> Found: “red umbrella, metro stn”</div>
            <div className="scan-bar"><i style={{ width: "21%" }} /></div>
          </div>
        </div>
      </section>

      <div className="marquee" aria-hidden="true">
        <div className="marquee-track">
          <span>Lost it? ✦ Found it? ✦ Matched ✦ Verified ✦ Returned ✦ FindIt AI ✦ No more register books ✦&nbsp;</span>
          <span>Lost it? ✦ Found it? ✦ Matched ✦ Verified ✦ Returned ✦ FindIt AI ✦ No more register books ✦&nbsp;</span>
        </div>
      </div>

      {error && <div className="alert alert-warn">Backend not reachable ({error}). Start it with <code>python -m uvicorn app.main:app --port 8000</code> from the <code>backend\</code> folder.</div>}

      <section className="section">
        <div className="section-head">
          <h2>Fresh on the board</h2>
          <button className="btn btn-ghost" onClick={() => go("board")}>See everything →</button>
        </div>
        {recent.length ? (
          <div className="grid-cards">{recent.map((it) => <ItemCard key={it.id} item={it} onOpen={openItem} />)}</div>
        ) : (
          <p className="muted">No open reports yet — be the first to report a lost or found item.</p>
        )}
      </section>

      <section className="section">
        <h2 className="section-title">How FindIt AI works</h2>
        <p className="section-sub">Eight stages, one automated workflow — replacing the register book and the notice board.</p>
        <div className="steps-grid">
          {STEPS.map(([n, t, d]) => (
            <div className="step-card" key={n}>
              <span className="step-num">{n}</span><h3>{t}</h3><p>{d}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="section">
        <h2 className="section-title">Built for busy places</h2>
        <div className="venue-grid">
          {VENUES.map(([icon, t, d]) => (
            <div className="venue-card" key={t}><span className="venue-icon">{icon}</span><h3>{t}</h3><p>{d}</p></div>
          ))}
        </div>
      </section>

      <section className="cta-band">
        <h2>Try the live demo</h2>
        <p>Demo account <code>aarav@demo.in / demo123</code> owns a lost wallet with a real match waiting. Admin desk: <code>admin@findit.ai / admin123</code>.</p>
        <div className="hero-cta">
          {user ? <button className="btn btn-primary btn-lg" onClick={() => go("myitems")}>Open my items</button>
                 : <button className="btn btn-primary btn-lg" onClick={() => go("login")}>Login to the demo</button>}
          <button className="btn btn-outline btn-lg" onClick={() => go("board")}>Browse lost &amp; found</button>
        </div>
      </section>
    </main>
  );
}
