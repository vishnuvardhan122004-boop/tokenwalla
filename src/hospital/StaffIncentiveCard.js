import { useEffect, useState } from "react";
import API from "../services/api";

const inr = (v) => "₹" + Number(v || 0).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

// The hospital's running staff-incentive total (ROADMAP 60). Renders nothing
// while the flag is off or if the totals can't be read: the card is an extra, so
// it must never show a number it isn't sure of.
const StaffIncentiveCard = ({ hospitalId, onOpen }) => {
  const [t, setT] = useState(null);

  useEffect(() => {
    if (!hospitalId) return;
    let live = true;
    API.get(`/hospitals/${hospitalId}/incentive/`)
      .then(({ data }) => { if (live) setT(data); })
      .catch(() => {});
    return () => { live = false; };
  }, [hospitalId]);

  if (!t || !t.enabled) return null;
  const hasStaff = (t.people || []).length > 1;   // the main payee row plus anyone added

  return (
    <div className="alert alert-light border d-flex flex-wrap align-items-center gap-2 py-2 mb-3 small">
      <i className="bi bi-gift" />
      {/* STAFF_NAMED_ONLY (ROADMAP 85b): rewards go to each named person's own
          UPI and never to the hospital's, so its UPI is not what's missing. */}
      {t.payee_set || (t.named_only && hasStaff) ? (
        <span>
          Staff incentive: {inr(t.month_amount)} this month ({t.month_count} booking{t.month_count === 1 ? "" : "s"})
          {" · "}{inr(t.unpaid_amount)} waiting to be paid
          {" "}<button type="button" className="btn btn-link btn-sm p-0 align-baseline" onClick={onOpen}>
            See details
          </button>
        </span>
      ) : t.named_only ? (
        <span>
          Staff incentive: add your staff so each patient&apos;s reward goes to the person who helped.{" "}
          <button type="button" className="btn btn-link btn-sm p-0 align-baseline" onClick={onOpen}>
            Add staff in Payments
          </button>
        </span>
      ) : (
        <span>
          {/* With the flag on, a hospital with no UPI still earns: its bookings
              wait and are paid once a UPI is saved (run_daily_payouts). */}
          Staff incentive: bookings still count.{" "}
          <button type="button" className="btn btn-link btn-sm p-0 align-baseline" onClick={onOpen}>
            Add a UPI in Payments so we can pay it
          </button>
        </span>
      )}
    </div>
  );
};

export default StaffIncentiveCard;
