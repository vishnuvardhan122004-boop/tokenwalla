import { useEffect, useState } from "react";
import API from "../services/api";

export const CYCLES = [
  { value: "WEEKLY",       label: "Weekly",        days: 7, when: "Paid every Thursday, for the bookings from the last Thursday to this Thursday." },
  { value: "FIFTEEN_DAYS", label: "Every 15 days", days: 15, when: "Paid on the 15th (for the 1st to 14th) and on the 1st (for the 15th to month end)." },
  { value: "MONTHLY",      label: "Monthly",       days: 30, when: "Paid on the 5th, for the whole previous month." },
];

const inr = (v) => "₹" + Number(v || 0).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const day = (iso) => {
  if (!iso) return "—";
  const d = new Date(iso.length === 10 ? `${iso}T00:00:00` : iso);
  return d.toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });
};

// What the front desk sees of the staff incentive (ROADMAP 60): the numbers,
// the history, and the rules in plain words. Totals only, never a patient or a
// booking. Renders nothing if the totals can't be read.
const StaffIncentiveDashboard = ({ hospitalId, refreshKey = 0 }) => {
  const [t, setT] = useState(null);

  useEffect(() => {
    if (!hospitalId) return;
    let live = true;
    API.get(`/hospitals/${hospitalId}/incentive/`)
      .then(({ data }) => { if (live) setT(data); })
      .catch(() => {});
    return () => { live = false; };
  }, [hospitalId, refreshKey]);

  if (!t) return null;

  const cycle = CYCLES.find((c) => c.value === t.frequency) || CYCLES[2];
  const perBooking = inr(t.per_booking);
  const tiles = [
    { id: "month",   label: "This month", val: inr(t.month_amount),
      sub: `${t.month_count} booking${t.month_count === 1 ? "" : "s"}`, hex: "#16a34a" },
    { id: "waiting", label: "Waiting to be paid", val: inr(t.unpaid_amount), sub: "Earned, not yet sent", hex: "#d97706" },
    { id: "paid",    label: "Paid so far", val: inr(t.paid_total), sub: "Sent to the UPI", hex: "#0ea5e9" },
    { id: "next",    label: "Next payout", val: day(t.next_payout_date),
      sub: `${cycle.label} cycle`, hex: "#7c3aed" },
  ];

  return (
    <div className="si-wrap mb-4">
      <h5 className="fw-bold mb-1">🎁 Staff incentive dashboard</h5>

      {!t.enabled ? (
        <p className="text-muted small mb-0">
          The staff incentive is not switched on yet. Once it is, this page shows what your front
          desk earns, what is waiting and what has been paid.
        </p>
      ) : (<>
        <p className="text-muted small mb-3">
          {(t.people || []).length > 1
            ? <>Each booking is paid to the person who completed it, at their own UPI.</>
            : t.named_only
            ? <><strong className="text-danger">Add your staff below.</strong>{" "}
                Each patient&apos;s reward goes to the person named for it, at their own UPI. A reward
                nobody is named for within 30 days is not paid.</>
            : t.payee_set
            ? <>Paid to <strong>{t.payee_name || "your staff payee"}</strong>.</>
            : <><strong className="text-danger">Add a UPI below so we can pay it.</strong>{" "}
                Bookings completed before then still count: they show here once a UPI is saved.</>}
        </p>

        <div className="row g-3 mb-3">
          {tiles.map((c) => (
            <div key={c.id} className="col-6 col-lg-3">
              <div className="tw-stat hp-card" data-testid={`inc-${c.id}`}>
                <span className="tw-stat__accent" style={{ background: c.hex }} />
                <p className="hp-card__label">{c.label}</p>
                <p className="hp-card__val" style={{ color: c.hex, fontSize: 22 }}>{c.val}</p>
                <p className="hp-card__hint">{c.sub}</p>
              </div>
            </div>
          ))}
        </div>

        {(t.people || []).length > 1 && (
          <table className="table table-sm small mb-3" data-testid="inc-people">
            <thead><tr><th>Person</th><th className="text-end">This month</th><th className="text-end">Waiting to be paid</th></tr></thead>
            <tbody>
              {t.people.map((p) => (
                <tr key={p.staff_id ?? "main"}>
                  <td>{p.name}{p.active === false ? " (inactive)" : ""}</td>
                  <td className="text-end">{inr(p.month_amount)} · {p.month_count}</td>
                  <td className="text-end">{inr(p.unpaid_amount)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}

        <div className="si-how mb-3">
          <div className="fw-semibold small mb-1">How it works</div>
          <ul className="small mb-0 ps-3">
            <li>You earn {perBooking} for every booking where the patient paid online and the visit was completed.</li>
            <li>It is added up and paid by TokenWalla to the UPI below. {cycle.when} You get a WhatsApp message when it is sent.</li>
            <li>It does not count for walk-in or self check-in tokens, Appointment Pass visits, cancellations, no-shows or refunded bookings.</li>
            <li>Nothing is taken from your doctors or the hospital, and the patient pays the same price.</li>
          </ul>
        </div>

        <div className="row g-3">
          <div className="col-12 col-lg-6">
            <div className="fw-semibold small mb-1">Last 30 days</div>
            <table className="table table-sm small mb-0" data-testid="inc-daily">
              <thead><tr><th>Day</th><th className="text-end">Bookings</th><th className="text-end">Earned</th></tr></thead>
              <tbody>
                {t.daily.length === 0 && (
                  <tr><td colSpan={3} className="text-muted">No bookings earned in the last 30 days.</td></tr>
                )}
                {t.daily.map((d) => (
                  <tr key={d.date}><td>{day(d.date)}</td><td className="text-end">{d.count}</td><td className="text-end">{inr(d.amount)}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="col-12 col-lg-6">
            <div className="fw-semibold small mb-1">Payments received</div>
            <table className="table table-sm small mb-0" data-testid="inc-payments">
              <thead><tr><th>Paid on</th><th>Reference (UTR)</th><th className="text-end">Bookings</th><th className="text-end">Amount</th></tr></thead>
              <tbody>
                {t.payments.length === 0 && (
                  <tr><td colSpan={4} className="text-muted">No payments yet.</td></tr>
                )}
                {t.payments.map((p) => (
                  <tr key={`${p.paid_at}-${p.utr}`}><td>{day(p.paid_at)}</td><td>{p.utr}</td><td className="text-end">{p.count}</td><td className="text-end">{inr(p.amount)}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </>)}

      <style>{`
        .si-wrap{background:#fff;border:1px solid #edf0f2;border-radius:16px;padding:16px 18px}
        .si-how{background:#f8fafc;border:1px solid #e8edf2;border-radius:12px;padding:12px 14px;color:#334155}
        .si-how li{margin-bottom:3px}
      `}</style>
    </div>
  );
};

export default StaffIncentiveDashboard;
