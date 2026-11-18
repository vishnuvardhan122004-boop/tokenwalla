import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router';
import { QRCodeSVG } from 'qrcode.react';
import API from '../services/api';
import { bookingQrValue } from '../componets/BookingQR';
import ShopShell, { rupees } from './ShopShell';

// On screen a 360px card; on print only the slip, 80mm wide, so a thermal printer
// and an A6/A4 page both work.
const CSS = `
  .slip { width: 100%; max-width: 360px; margin: 0 auto; background: #fff; border: 1px solid #E2E8F0; border-radius: 12px; padding: 16px; text-align: center; color: #111827; }
  .slip .tok { font-size: 2rem; font-weight: 900; letter-spacing: 2px; font-family: monospace; }
  .slip dl { margin: 12px 0 0; text-align: left; font-size: 14px; }
  .slip dl div { display: flex; justify-content: space-between; gap: 12px; padding: 3px 0; }
  .slip dt { color: #6B7280; font-weight: 400; } .slip dd { margin: 0; font-weight: 600; text-align: right; }
  .slip .note { margin-top: 10px; padding-top: 8px; border-top: 1px dashed #CBD5E1; text-align: left; font-size: 13px; white-space: pre-line; overflow-wrap: anywhere; }
  @media print {
    body * { visibility: hidden; }
    .slip, .slip * { visibility: visible; }
    .slip { position: absolute; left: 0; top: 0; width: 80mm; max-width: 80mm; border: 0; border-radius: 0; padding: 4mm; }
    .no-print { display: none !important; }
  }
`;

export default function ShopSlip() {
  const { id } = useParams();
  const [b, setB] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    API.get(`/shops/bookings/${id}/`).then(({ data }) => setB(data)).catch(() => setError('Could not load this slip.'));
  }, [id]);

  return (
    <ShopShell>
      <style>{CSS}</style>
      {error && <div className="alert alert-danger">{error}</div>}
      {b && (
        <>
          <div className="slip">
            <img src="/logo.png" alt="TokenWalla" height="32" />
            <div className="small text-muted mt-2">Token</div>
            <div className="tok">{b.token}</div>
            <div className="d-flex justify-content-center my-2">
              <QRCodeSVG value={bookingQrValue({ token: b.token, doctorName: b.doctor_name, hospital: b.hospital_name, date: b.date, slot: b.slot })}
                size={150} level="M" />
            </div>
            <dl>
              <div><dt>Patient</dt><dd>{b.patient_name}</dd></div>
              <div><dt>Doctor</dt><dd>{b.doctor_name}</dd></div>
              <div><dt>Hospital</dt><dd>{b.hospital_name}</dd></div>
              {b.hospital_address && <div><dt>Address</dt><dd>{b.hospital_address}</dd></div>}
              {b.hospital_mobile && <div><dt>Phone</dt><dd>{b.hospital_mobile}</dd></div>}
              <div><dt>Date</dt><dd>{b.date}</dd></div>
              <div><dt>Slot</dt><dd>{b.slot}</dd></div>
              <div><dt>Amount charged</dt><dd>{rupees(b.customer_price || b.paid)}</dd></div>
            </dl>
            {b.instructions && (
              <div className="note"><b>Before you come:</b> {b.instructions}</div>
            )}
            <div className="small mt-2">Booked at {b.shop_name}</div>
            <div className="small fw-semibold mt-1">Show this slip at the hospital reception.</div>
          </div>
          <div className="no-print d-flex gap-2 mt-3 justify-content-center">
            <button type="button" className="btn btn-primary" onClick={() => window.print()}>Print</button>
            <Link to="/shop/book" className="btn btn-outline-primary">Book another</Link>
          </div>
        </>
      )}
    </ShopShell>
  );
}
