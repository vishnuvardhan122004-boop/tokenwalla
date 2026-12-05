import { insuranceNames } from '../services/insurance';

/**
 * "Insurance accepted: Aarogyasri, Star Health, HDFC Ergo" (ROADMAP 109). It is the
 * hospital's own word, so it says to check first. Renders nothing when the
 * hospital ticked nothing, or when the server is too old to send the list.
 */
export default function InsuranceLine({ schemes, other, className = '' }) {
  const names = insuranceNames(schemes, other);
  if (names.length === 0) return null;
  return (
    <div className={`ins-line ${className}`} style={{ fontSize: 14, color: '#334155', lineHeight: 1.45, margin: '8px 0 0' }}>
      <div>
        <i className="bi bi-shield-check me-1" aria-hidden="true" />
        <b>Insurance accepted:</b> {names.join(', ')}
      </div>
      <div style={{ fontSize: 12, color: '#687789' }}>Check with the hospital before you come.</div>
    </div>
  );
}
