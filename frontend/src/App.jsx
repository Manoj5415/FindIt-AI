import { useCallback, useEffect, useState } from "react";
import { clearSession, saveSession, storedUser } from "./api.js";
import { BottomNav, Nav, useUnread } from "./components.jsx";
import Home from "./pages/Home.jsx";
import Board from "./pages/Board.jsx";
import Report from "./pages/Report.jsx";
import Detail from "./pages/Detail.jsx";
import { Login, Register } from "./pages/Auth.jsx";
import { Admin, MyItems, Notifications } from "./pages/Dashboard.jsx";
import Rewards from "./pages/Rewards.jsx";

function hashToRoute() {
  const parts = (window.location.hash || "").replace(/^#\/?/, "").split("/").filter(Boolean);
  if (!parts.length) return { name: "home" };
  const [name, arg] = parts;
  if (name === "detail" && arg) return { name, id: Number(arg) };
  if (name === "report") return { name, type: arg === "found" ? "found" : "lost" };
  return { name: ["home", "board", "report", "myitems", "notifications", "admin", "login", "register"].includes(name) ? name : "home" };
}
function routeToHash(route) {
  if (route.name === "detail") return `#/detail/${route.id}`;
  if (route.name === "report") return `#/report/${route.type === "found" ? "found" : "lost"}`;
  return `#/${route.name}`;
}

export default function App() {
  const [user, setUser] = useState(() => storedUser());
  const [route, setRoute] = useState(hashToRoute);
  const [toasts, setToasts] = useState([]);
  const [badgeNonce, setBadgeNonce] = useState(0);
  const [points, setPoints] = useState(null);
  const [unread] = useUnread(user, route.name + badgeNonce);

  useEffect(() => {
    if (!user) { setPoints(null); return; }
    api.loyaltyBalance().then((b) => setPoints(b.total_points)).catch(() => {});
  }, [user]);

  const go = useCallback((name, opts = {}) => {
    const next = { name, ...opts };
    setRoute(next);
    window.history.replaceState(null, "", routeToHash(next));
    window.scrollTo({ top: 0, behavior: "smooth" });
  }, []);

  const openItem = useCallback((id) => go("detail", { id }), [go]);

  const notify = useCallback((msg) => {
    const id = Date.now() + Math.random();
    setToasts((t) => [...t, { id, msg }]);
    setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), 5200);
  }, []);

  useEffect(() => { setBadgeNonce((n) => n + 1); }, [route.name]);

  function onAuth(data) {
    saveSession(data);
    setUser(data.user);
    notify(`Welcome, ${data.user.name.split(" ")[0]}!`);
    go(data.user.role === "admin" ? "admin" : "home");
  }
  function onLogout() {
    clearSession();
    setUser(null);
    notify("Logged out. See you soon!");
    go("home");
  }

  const bumpBadge = useCallback(() => setBadgeNonce((n) => n + 1), []);

  return (
    <div className="app">
      <Nav user={user} page={route.name} go={go} unread={unread} onLogout={onLogout} points={points} />
      {route.name === "home" && <Home go={go} user={user} openItem={openItem} />}
      {route.name === "board" && <Board go={go} openItem={openItem} preset={route} />}
      {route.name === "report" && <Report user={user} go={go} notify={notify} presetType={route.type || "lost"} openItem={openItem} />}
      {route.name === "detail" && <Detail id={route.id} user={user} go={go} openItem={openItem} notify={notify} />}
      {route.name === "myitems" && <MyItems user={user} go={go} openItem={openItem} notify={notify} />}
      {route.name === "notifications" && <Notifications user={user} go={go} onBadgeRefresh={bumpBadge} />}
      {route.name === "admin" && <Admin user={user} go={go} openItem={openItem} notify={notify} />}
      {route.name === "rewards" && <Rewards user={user} go={go} notify={notify} />}
      {route.name === "login" && <Login onAuth={onAuth} go={go} />}
      {route.name === "register" && <Register onAuth={onAuth} go={go} />}

      <BottomNav user={user} page={route.name} go={go} unread={unread} />

      <footer className="footer">
        <span>FindIt <em>AI</em> — Intelligent Lost &amp; Found · CLIP image embeddings · NLP text matching · explainable ranked scores · verified handovers</span>
        <span className="muted">Matches are suggestions. Ownership is always verified before release.</span>
      </footer>

      <div className="toasts" aria-live="polite">
        {toasts.map((t) => <div key={t.id} className="toast">{t.msg}</div>)}
      </div>
    </div>
  );
}
