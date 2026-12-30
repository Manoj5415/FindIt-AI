import { useEffect, useState } from "react";
import { api } from "../api.js";
import { EmptyState } from "../components.jsx";

export default function Rewards({ user, notify }) {
  const [balance, setBalance] = useState(null);
  const [coupons, setCoupons] = useState([]);
  const [redemptions, setRedemptions] = useState([]);
  const [error, setError] = useState("");
  const [redeemBusy, setRedeemBusy] = useState(false);

  const load = async () => {
    try {
      const [b, c, r] = await Promise.all([
        api.loyaltyBalance(),
        api.loyaltyCoupons(),
        api.loyaltyRedemptions(),
      ]);
      setBalance(b);
      setCoupons(c);
      setRedemptions(r);
    } catch (e) {
      setError(e.message);
    }
  };

  useEffect(() => { load(); }, []);

  async function redeem(code) {
    setRedeemBusy(true);
    try {
      const res = await api.loyaltyRedeem(code);
      notify(`Redeemed ${res.title}! ${res.points_required} points deducted.`);
      load();
    } catch (e) {
      setError(e.message);
    } finally { setRedeemBusy(false); }
  }

  if (!user) {
    return (
      <main className="page narrow">
        <EmptyState icon="!" title="Login to view rewards"
          action={<button className="btn btn-primary" onClick={() => { /* go("login") */ }}>Login</button>}>
          Your loyalty points and coupons live here once you sign in.
        </EmptyState>
      </main>
    );
  }

  return (
    <main className="page">
      <div className="page-head">
        <div>
          <h1>Rewards</h1>
          <p className="muted">Earn points for every honest handover. Redeem them for coupons and cashbacks.</p>
        </div>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      {!balance && <p className="muted">Loading…</p>}

      {balance && (
        <>
          <div className="stat-grid">
            <div className="stat-card">
              <b>{balance.total_points}</b>
              <span>Loyalty Points</span>
            </div>
            <div className="stat-card">
              <b>{coupons.length}</b>
              <span>Available Coupons</span>
            </div>
            <div className="stat-card">
              <b>{redemptions.length}</b>
              <span>Redeemed</span>
            </div>
          </div>

          <section className="section">
            <h2 className="section-title">Your Coupons</h2>
            {coupons.length === 0 ? (
              <p className="muted">No coupons available yet.</p>
            ) : (
              <div className="grid-cards">
                {coupons.map((c) => {
                  const affordable = balance.total_points >= c.points_required;
                  return (
                    <article key={c.id} className={`card ${!affordable ? "disabled-card" : ""}`}>
                      <h3>{c.title}</h3>
                      <p className="muted small">{c.description}</p>
                      <div className="row between" style={{ marginTop: "1rem" }}>
                        <span className="muted">{c.points_required} points</span>
                        <button
                          className="btn btn-primary btn-sm"
                          disabled={!affordable || redeemBusy}
                          onClick={() => redeem(c.code)}
                        >
                          {redeemBusy ? "…" : affordable ? "Redeem" : "Not enough points"}
                        </button>
                      </div>
                    </article>
                  );
                })}
              </div>
            )}
          </section>

          <section className="section">
            <h2 className="section-title">Redemption History</h2>
            {redemptions.length === 0 ? (
              <EmptyState icon="NADA" title="No redemptions yet">
                Earn points by returning items honestly, then redeem them here.
              </EmptyState>
            ) : (
              <div className="rows">
                {redemptions.map((r) => (
                  <article key={r.id} className="row-item">
                    <div className="row-main">
                      <b>{r.title}</b>
                      <p className="muted small">{r.coupon_code} · {r.points_required} points</p>
                    </div>
                    <div className="row-actions">
                      <span className="chip chip-verified">Redeemed</span>
                    </div>
                  </article>
                ))}
              </div>
            )}
          </section>

          <section className="section">
            <h2 className="section-title">How to Earn Points</h2>
            <div className="steps-grid">
              <div className="step-card">
                <span className="step-num">1</span>
                <h3>Find &amp; Report</h3>
                <p>Report a found item with photo and details on FindIt AI.</p>
              </div>
              <div className="step-card">
                <span className="step-num">2</span>
                <h3>Get Verified</h3>
                <p>Owner claims it, admin desk verifies ownership via questions.</p>
              </div>
              <div className="step-card">
                <span className="step-num">3</span>
                <h3>Hand It Over</h3>
                <p>Admin marks the item returned with the handover code.</p>
              </div>
              <div className="step-card">
                <span className="step-num">4</span>
                <h3>Earn 100 Points</h3>
                <p>Points credited instantly — redeem for coupons below.</p>
              </div>
            </div>
          </section>
        </>
      )}
    </main>
  );
}