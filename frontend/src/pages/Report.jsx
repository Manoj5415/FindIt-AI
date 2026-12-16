import { useEffect, useRef, useState } from "react";
import { api, imgUrl } from "../api.js";
import { EmptyState } from "../components.jsx";

export default function Report({ user, go, notify, presetType = "lost", openItem }) {
  const [type, setType] = useState(presetType);
  const [categories, setCategories] = useState([]);
  const [photo, setPhoto] = useState(null);
  const [preview, setPreview] = useState("");
  const [drag, setDrag] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const fileRef = useRef(null);
  const [form, setForm] = useState({
    title: "", description: "", category: "Electronics", color: "", brand: "",
    location: "", event_at: "", private_marks: "", private_contents: "", lockscreen_detail: "", precise_note: "",
  });
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  useEffect(() => { api.categories().then(setCategories).catch(() => {}); }, []);
  useEffect(() => { setType(presetType); }, [presetType]);

  if (!user) {
    return (
      <main className="page narrow">
        <EmptyState icon="!" title="Login to report an item"
          action={<button className="btn btn-primary" onClick={() => go("login")}>Login / create account</button>}>
          Reports are tied to your account so we can notify you the moment a match appears.
        </EmptyState>
      </main>
    );
  }

  function pick(file) {
    if (!file) return;
    if (!file.type.startsWith("image/")) { setError("Please choose an image file."); return; }
    setPhoto(file);
    setPreview(URL.createObjectURL(file));
    setError("");
  }

  async function submit(e) {
    e.preventDefault(); setBusy(true); setError("");
    try {
      const fd = new FormData();
      fd.append("type", type);
      Object.entries(form).forEach(([k, v]) => fd.append(k, v || ""));
      if (photo) fd.append("photo", photo);
      const res = await api.createItem(fd);
      setResult(res);
      notify(res.strong_matches > 0
        ? `${res.strong_matches} strong match${res.strong_matches === 1 ? "" : "es"} found — both owners notified!`
        : "Report saved. We'll notify you if a match appears.");
    } catch (err) { setError(err.message); } finally { setBusy(false); }
  }

  if (result) {
    return (
      <main className="page narrow">
        <div className="card success-card">
          <div className="success-icon">Done ✓</div>
          <h1>Report filed</h1>
          <p className="muted">
            “{result.item.title}” is live. The AI compared it against {result.match_count} opposite report(s);
            {result.strong_matches > 0
              ? <> <b>{result.strong_matches} strong match(es)</b> crossed the threshold — both of you have been notified.</>
              : <> no strong match yet (best score {Math.round((result.best_score || 0) * 100)}%). New reports are matched automatically as they arrive.</>}
          </p>
          {result.item.image_url && <img className="success-img" src={imgUrl(result.item.image_url)} alt="" />}
          <div className="row center">
            <button className="btn btn-primary" onClick={() => openItem(result.item.id)}>See ranked matches</button>
            <button className="btn btn-outline" onClick={() => go("myitems")}>My items</button>
            <button className="btn btn-ghost" onClick={() => { setResult(null); setForm({ ...form, title: "", description: "", private_marks: "", private_contents: "", lockscreen_detail: "" }); setPhoto(null); setPreview(""); }}>Report another</button>
          </div>
        </div>
      </main>
    );
  }

  return (
    <main className="page">
      <div className="page-head">
        <div>
          <h1>Report an item</h1>
          <p className="muted">Photo + a few honest details. The AI does the searching from here.</p>
        </div>
      </div>
      <form onSubmit={submit} className="report-grid">
        <div className="card">
          <div className="segmented big" role="tablist" aria-label="Lost or found">
            <button type="button" className={type === "lost" ? "on lost-on" : ""} onClick={() => setType("lost")}>I lost it</button>
            <button type="button" className={type === "found" ? "on found-on" : ""} onClick={() => setType("found")}>I found it</button>
          </div>

          <div
            className={`dropzone ${drag ? "drag" : ""}`}
            onClick={() => fileRef.current?.click()}
            onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
            onDragLeave={() => setDrag(false)}
            onDrop={(e) => { e.preventDefault(); setDrag(false); pick(e.dataTransfer.files[0]); }}
          >
            {preview ? (
              <img src={preview} alt="Item preview" />
            ) : (
              <>
                <div className="dz-icon">Add photo</div>
                <b>Drop a photo here, or tap to browse</b>
                <span className="muted small">A clear photo at a slight angle finds better matches. JPG/PNG.</span>
              </>
            )}
            <input ref={fileRef} type="file" accept="image/*" hidden onChange={(e) => pick(e.target.files[0])} />
          </div>
          {photo && <p className="small muted">{photo.name} · {(photo.size / 1024).toFixed(0)} KB <button type="button" className="linklike" onClick={(e) => { e.stopPropagation(); setPhoto(null); setPreview(""); }}>remove</button></p>}
          <p className="small muted">
            Blurry photo, or no good photo at all? Submit anyway — we also match on your
            description, place and date. The clearer you describe it, the sharper the match.
          </p>
        </div>

        <div className="card form">
          <label>Title *
            <input className="input" required value={form.title} onChange={set("title")} placeholder={type === "lost" ? "e.g. Black wallet with white sticker" : "e.g. Dark bifold wallet found near library"} />
          </label>
          <label>Description *
            <textarea className="input" required rows={4} value={form.description} onChange={set("description")}
              placeholder="Colour, brand, what's distinctive, where it was lost/found. Different words are fine — the AI handles paraphrases." />
            <span className="chip-add">
              {[["+ colour", "colour: "], ["+ brand", "brand: "], ["+ mark / scratch", "unique mark/scratch: "], ["+ contents", "contents: "], ["+ damage", "damage: "]].map(([label, text]) => (
                <button key={label} type="button" className="chip-btn"
                  onClick={() => setForm((f) => ({ ...f, description: (f.description ? f.description.replace(/\s+$/, "") + " " : "") + text }))}>
                  {label}
                </button>
              ))}
            </span>
          </label>
          <div className="form-row">
            <label>Category
              <select className="input" value={form.category} onChange={set("category")}>
                {(categories.length ? categories : ["Electronics", "Bags & Wallets", "Documents & Cards", "Accessories", "Books & Stationery", "Clothing", "Keys", "Other"])
                  .map((c) => <option key={c}>{c}</option>)}
              </select>
            </label>
            <label>Colour<input className="input" value={form.color} onChange={set("color")} placeholder="Black, blue…" /></label>
            <label>Brand / type<input className="input" value={form.brand} onChange={set("brand")} placeholder="Optional" /></label>
          </div>
          <div className="form-row">
            <label>{type === "lost" ? "Where did you lose it? (approx. ok)" : "Where was it found? (approx. ok)"}
              <input className="input" value={form.location} onChange={set("location")} placeholder="Nearest area you remember — or leave blank, that's fine" />
            </label>
            <label>{type === "lost" ? "When did you lose it?" : "When was it found?"}
              <input className="input" type="datetime-local" value={form.event_at} onChange={set("event_at")} />
            </label>
          </div>

          <details className="private-box">
            <summary>Private verification details <span className="muted small">(never shown publicly — only used to check claimants)</span></summary>
            <div className="form">
              <label>Unique marks only you would know
                <input className="input" value={form.private_marks} onChange={set("private_marks")} placeholder="Sticker, scratch, torn strap, engraved name…" />
              </label>
              <label>Contents / what was with it
                <input className="input" value={form.private_contents} onChange={set("private_contents")} placeholder="Cash, cards, books inside…" />
              </label>
              <label>Lock screen / wallpaper detail (phones)
                <input className="input" value={form.lockscreen_detail} onChange={set("lockscreen_detail")} placeholder="Wallpaper, widget, name shown…" />
              </label>
              <label>Exact spot (only the desk sees this)
                <input className="input" value={form.precise_note} onChange={set("precise_note")} placeholder="Bench no. 4 near Room 214…" />
              </label>
            </div>
          </details>

          {error && <div className="alert alert-error">{error}</div>}
          <button className="btn btn-primary btn-lg" disabled={busy}>
            {busy ? "Matching…" : type === "lost" ? "Search for matches →" : "Publish & match →"}
          </button>
          <p className="muted small">Matches are suggestions with scores — ownership is always confirmed before anything is handed over.</p>
        </div>
      </form>
    </main>
  );
}
