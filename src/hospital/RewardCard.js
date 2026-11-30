/**
 * src/hospital/RewardCard.js — the moment a desk person earns the incentive
 * (ROADMAP 85a, web twin of the app's components/RewardCard.tsx).
 *
 * After Done (queue) or a QR scan the server sends `staff_today`
 * ({ name, count, amount, per_booking }). It used to be one line,
 * "Lata +₹7 · ₹35 today". Now a green card pops in: 🎉 the ₹ big, the name,
 * "5 patients today · ₹35", and Change for a mis-tap. CSS only, no library.
 */

/** The card's words. `amount` is null while the incentive is off (₹0). */
export function rewardLines(t) {
  const patients = `${t.count} patient${t.count === 1 ? '' : 's'} today`;
  if (!(t.amount > 0)) return { amount: null, name: t.name, line: patients };
  const each = t.per_booking ?? t.amount / t.count;
  return { amount: `+₹${each}`, name: t.name, line: `${patients} · ₹${t.amount}` };
}

// The pop animates `scale`, not `transform`: the queue centres the card with
// transform: translateX(-50%), and a keyframe `transform` replaced it, so the card
// popped in off-centre to the right.
export default function RewardCard({ today, onChange, style }) {
  const { amount, name, line } = rewardLines(today);
  return (
    <div role="status" aria-live="polite" className="tw-reward"
         aria-label={`${amount ? `${amount} for ` : ''}${name}. ${line}`}
         // A new key replays the bounce when the figures change (a Change).
         key={`${name}-${today.count}-${today.amount}`}
         style={{
           background: '#3B6D11', color: '#fff', borderRadius: 16, padding: '14px 16px',
           boxShadow: '0 4px 20px rgba(0,0,0,0.2)', display: 'flex', flexDirection: 'column', gap: 6,
           animation: 'tw-reward-pop 450ms cubic-bezier(.34,1.56,.64,1)', ...style,
         }}>
      <style>{`@keyframes tw-reward-pop{0%{scale:.6;opacity:0}70%{scale:1.06;opacity:1}100%{scale:1}}
        @media (prefers-reduced-motion: reduce){.tw-reward{animation:none!important}}`}</style>
      <div style={{ display: 'flex', alignItems: 'center', gap: 8, minWidth: 0 }}>
        <span aria-hidden="true" style={{ fontSize: 24 }}>🎉</span>
        {amount && <span style={{ fontSize: 28, fontWeight: 800 }}>{amount}</span>}
        <span style={{ fontSize: 18, fontWeight: 700, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{name}</span>
      </div>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 12 }}>
        <span style={{ fontSize: 14, fontWeight: 600 }}>{line}</span>
        {onChange && (
          <button type="button" className="btn btn-light btn-sm" style={{ fontWeight: 700, color: '#3B6D11' }}
                  onClick={onChange}>Change</button>
        )}
      </div>
    </div>
  );
}
