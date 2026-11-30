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
      {/* Rewards are paid to the staff a hospital adds, each at their own UPI;
          the hospital-level payee form was removed from Payments (2026-11-30),
          so with neither a saved payee nor staff, the thing to do is add staff. */}
      {t.payee_set || hasStaff ? (
        <span>
          Staff incentive: {inr(t.month_amount)} this month ({t.month_count} booking{t.month_count === 1 ? "" : "s"})
          {" · "}{inr(t.unpaid_amount)} waiting to be paid
          {" "}<button type="button" className="btn btn-link btn-sm p-0 align-baseline" onClick={onOpen}>
            See details
          </button>
        </span>
      ) : (
        <span>
          Staff incentive: add your staff so each patient&apos;s reward goes to the person who helped.{" "}
          <button type="button" className="btn btn-link btn-sm p-0 align-baseline" onClick={onOpen}>
            Add staff in Payments
          </button>
        </span>
      )}
    </div>
  );
};

export default StaffIncentiveCard;
