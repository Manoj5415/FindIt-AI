import { useEffect, useState } from "react";
import { api } from "../api.js";
import { EmptyState, ItemCard } from "../components.jsx";

export default function Board({ openItem, go, preset = {} }) {
  const [items, setItems] = useState([]);
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [type, setType] = useState(preset.type || "all");
  const [category, setCategory] = useState("");
  const [location, setLocation] = useState("");
  const [q, setQ] = useState(preset.q || "");

  useEffect(() => { api.categories().then(setCategories).catch(() => {}); }, []);

  useEffect(() => {
    let live = true;
    setLoading(true);
    const t = setTimeout(() => {
      api.listItems({ type: type === "all" ? "" : type, category, location, q, status: "open", limit: 120 })
        .then((rows) => { if (live) { setItems(rows); setError(""); } })
        .catch((e) => { if (live) setError(e.message); })
        .finally(() => live && setLoading(false));
    }, 250);
    return () => { live = false; clearTimeout(t); };
  }, [type, category, location, q]);

  return (
    <main className="page">
      <div className="page-head">
        <div>
          <h1>Lost &amp; Found Board</h1>
          <p className="muted">Everything currently waiting for its owner. Spot yours? Open it and claim after verification.</p>
        </div>
        <button className="btn btn-primary" onClick={() => go("report")}>+ Report an item</button>
      </div>

      <div className="filters card">
        <div className="segmented" role="tablist" aria-label="Item type">
          {[["all", "All"], ["lost", "Lost"], ["found", "Found"]].map(([v, l]) => (
            <button key={v} className={type === v ? "on" : ""} onClick={() => setType(v)}>{l}</button>
          ))}
        </div>
        <input className="input grow" placeholder="Search title, description, colour…" value={q} onChange={(e) => setQ(e.target.value)} />
        <select className="input" value={category} onChange={(e) => setCategory(e.target.value)} aria-label="Category">
          <option value="">All categories</option>
          {categories.map((c) => <option key={c} value={c}>{c}</option>)}
        </select>
        <input className="input" placeholder="Location filter" value={location} onChange={(e) => setLocation(e.target.value)} />
      </div>

      {error && <div className="alert alert-warn">{error}</div>}
      {loading ? <p className="muted">Loading the board…</p> :
        items.length ? (
          <>
            <p className="muted small">{items.length} open report{items.length === 1 ? "" : "s"}</p>
            <div className="grid-cards">{items.map((it) => <ItemCard key={it.id} item={it} onOpen={openItem} />)}</div>
          </>
        ) : (
          <EmptyState title="Nothing matches those filters" action={<button className="btn btn-outline" onClick={() => { setType("all"); setCategory(""); setLocation(""); setQ(""); }}>Clear filters</button>}>
            Try a different place or category — or report the item so the matching can start.
          </EmptyState>
        )}
    </main>
  );
}
