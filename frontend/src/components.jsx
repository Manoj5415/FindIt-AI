import { useEffect, useState } from "react";
import { api, imgUrl } from "./api.js";

export function fmtDate(iso) {
  if (!iso) return "—";
  const d = new Date(iso);
  return d.toLocaleString(undefined, { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });
}

export function fmtDay(iso) {
  if (!iso) return "—";
  return new Date(iso).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
}

export function TypeBadge({ type }) {
  return <span className={`badge badge-${type}`}>{type}</span>;
}

export function StatusChip({ status }) {
  return <span className={`chip chip-${status}`}>{status}</span>;
}

export function confidenceClass(score) {
  if (score >= 0.8) return "conf-veryhigh";
  if (score >= 0.65) return "conf-high";
  if (score >= 0.5) return "conf-mid";
  return "conf-low";
}

export function ScoreBar({ label, score, note }) {
  const pct = Math.round(Math.max(0, Math.min(1, score ?? 0)) * 100);
  return (
    <div className="score-row" title={note || ""}>
      <span className="score-label">{label}</span>
      <span className="score-track">
        <span className={`score-fill ${confidenceClass(score)}`} style={{ width: `${pct}%` }} />
      </span>
      <span className="score-pct">{pct}%</span>
    </div>
  );
}

export function ItemCard({ item, onOpen }) {
  const [broken, setBroken] = useState(false);
  return (
    <article className="item-card" onClick={() => onOpen(item.id)}>
      <div className="item-thumb">
        {item.image_url && !broken ? (
          <img src={imgUrl(item.image_url)} alt={item.title} loading="lazy" onError={() => setBroken(true)} />
        ) : (
          <div className="thumb-placeholder"><span>No photo</span></div>
        )}
        <TypeBadge type={item.type} />
        {item.status !== "open" && <span className="thumb-status"><StatusChip status={item.status} /></span>}
      </div>
      <div className="item-meta">
        <h3>{item.title}</h3>
        <p className="muted line-clamp-2">{item.description}</p>
        <div className="meta-row">
          <span>{item.category}</span>
          {item.color && <span>· {item.color}</span>}
        </div>
        <div className="meta-row">
          <span>{item.location || "Location not specified"}</span>
        </div>
        <div className="meta-row between">
          <span className="muted">{fmtDay(item.event_at || item.created_at)}</span>
          <span className="muted">by {item.reporter_name}</span>
        </div>
      </div>
    </article>
  );
}

export function Modal({ title, onClose, children, wide }) {
  useEffect(() => {
    const fn = (e) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", fn);
    return () => window.removeEventListener("keydown", fn);
  }, [onClose]);
  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className={`modal ${wide ? "modal-wide" : ""}`} onClick={(e) => e.stopPropagation()}>
        <div className="modal-head">
          <h2>{title}</h2>
          <button className="icon-btn" onClick={onClose} aria-label="Close">✕</button>
        </div>
        {children}
      </div>
    </div>
  );
}

export function EmptyState({ icon = "NADA", title, children, action }) {
  return (
    <div className="empty">
      <div className="empty-icon">{icon}</div>
      <h3>{title}</h3>
      {children && <p className="muted">{children}</p>}
      {action}
    </div>
  );
}

export function Logo({ onClick }) {
  return (
    <button className="logo" onClick={onClick} aria-label="FindIt AI home">
      <svg viewBox="0 0 100 100" className="logo-mark" aria-hidden="true">
        <circle cx="44" cy="44" r="28" fill="none" stroke="currentColor" strokeWidth="11" />
        <line x1="66" y1="66" x2="90" y2="90" stroke="#2dd4bf" strokeWidth="13" strokeLinecap="round" />
      </svg>
      <span>FindIt <em>AI</em></span>
    </button>
  );
}

export function Nav({ user, page, go, unread, onLogout, points }) {
  const link = (key, label) => (
    <button key={key} className={`nav-link ${page === key ? "active" : ""}`} onClick={() => go(key)}>{label}</button>
  );
  return (
    <header className="topnav">
      <Logo onClick={() => go("home")} />
      <nav className="nav-links">
        {link("home", "Home")}
        {link("board", "Board")}
        {link("report", "Report item")}
        {user && link("myitems", "My items")}
        {user && link("rewards", "Rewards")}
        {user && (
          <button className={`nav-link bell ${page === "notifications" ? "active" : ""}`} onClick={() => go("notifications")}>
            Alerts{unread > 0 && <span className="bell-badge">{unread > 99 ? "99+" : unread}</span>}
          </button>
        )}
        {user?.role === "admin" && link("admin", "Admin desk")}
      </nav>
      <div className="nav-user">
        {user ? (
          <>
            <span className="user-name">{user.name}{user.role === "admin" && <span className="chip chip-admin">admin</span>}</span>
            {points && (
              <span className="muted small" style={{ marginLeft: "0.5rem", marginTop: "0.2rem", display: "inline-block" }}>
                ⭐ {points} pts
              </span>
            )}
            <button className="btn btn-ghost btn-sm" onClick={onLogout}>Logout</button>
          </>
        ) : (
          <>
            <button className="btn btn-ghost btn-sm" onClick={() => go("login")}>Login</button>
            <button className="btn btn-primary btn-sm" onClick={() => go("register")}>Create account</button>
          </>
        )}
      </div>
    </header>
  );
}

export function BottomNav({ user, page, go, unread }) {
  const item = (key, label, badge) => (
    <button key={key} className={`bn-btn ${page === key ? "active" : ""}`} onClick={() => go(key)}>
      {label}{badge > 0 && <span className="bn-badge">{badge > 99 ? "99+" : badge}</span>}
    </button>
  );
  return (
    <nav className="bottomnav" aria-label="Quick actions">
      {item("home", "Home")}
      {item("board", "Board")}
      <button className="bn-btn primary" onClick={() => go("report")} aria-label="Report an item">+</button>
      {user ? item("myitems", "Mine") : item("login", "Login")}
      {user ? item("rewards", "Rewards") : item("register", "Join")}
      {user ? item("notifications", "Alerts", unread) : null}
    </nav>
  );
}

export function useUnread(user, page) {
  const [unread, setUnread] = useState(0);
  useEffect(() => {
    if (!user) { setUnread(0); return; }
    let live = true;
    const load = () => api.unreadCount().then((r) => live && setUnread(r.unread)).catch(() => {});
    load();
    const t = setInterval(load, 20000);
    return () => { live = false; clearInterval(t); };
  }, [user, page]);
  return [unread, setUnread];
}
