import { useState } from "react";
import { QRCodeSVG } from "qrcode.react";


// Install if not already: npm install qrcode.react

// What the QR holds, so the shop's print slip carries exactly the same one.
export const bookingQrValue = ({ token, doctorName, hospital, date, slot }) => JSON.stringify({
  token_code:  token,
  doctor_name: doctorName,
  hospital:    hospital,
  date:        date,
  slot:        slot,
});

export default function BookingQR({
  token,
  doctorName,
  hospital,
  date,
  slot,
  variant = "button", // "button" = show/hide toggle | "inline" = always visible
}) {
  const [show, setShow] = useState(variant === "inline");

  if (!token) return null;

  const qrValue = bookingQrValue({ token, doctorName, hospital, date, slot });

  return (
    <div>
      {variant === "button" && (
        <button
          onClick={() => setShow(p => !p)}
          style={{
            display:        "inline-flex",
            alignItems:     "center",
            gap:            6,
            background:     show ? "var(--blue-50, #EFF6FF)" : "#fff",
            border:         "1px solid var(--blue-200, #BFDBFE)",
            borderRadius:   9,
            padding:        "8px 16px",
            fontSize:       13,
            fontWeight:     600,
            color:          "var(--blue-700, #1D4ED8)",
            cursor:         "pointer",
            transition:     "all 0.15s",
            fontFamily:     "inherit",
          }}
        >
          <i className="bi bi-qr-code" /> {show ? "Hide QR" : "Show QR"}
        </button>
      )}

      {show && (
        <div style={{
          marginTop:     12,
          background:    "#fff",
          border:        "1px solid var(--blue-100, #DBEAFE)",
          borderRadius:  16,
          padding:       20,
          display:       "flex",
          flexDirection: "column",
          alignItems:    "center",
          gap:           12,
          boxShadow:     "0 2px 12px rgba(0,0,0,0.06)",
        }}>

          {/* QR Code */}
          <div style={{
            padding:      12,
            background:   "#fff",
            borderRadius: 12,
            border:       "1px solid var(--blue-100, #DBEAFE)",
            boxShadow:    "0 1px 6px rgba(0,0,0,0.06)",
          }}>
            <QRCodeSVG
              value={qrValue}
              size={160}
              bgColor="#ffffff"
              fgColor="#111827"
              level="M"
            />
          </div>

          {/* Only the QR: the doctor, hospital, date and slot are on the card around it. */}
          <p style={{ fontSize: 13, color: "var(--gray-500)", textAlign: "center", margin: 0 }}>
            Show this QR at reception
          </p>
          {/* My Bookings prints the token as "#…", which the scanner's manual box can't find,
              so this card keeps the full code reception can type if the scan fails.
              The token page already prints it in full above the QR. */}
          {variant === "button" && (
            <div style={{ fontFamily: "'DM Mono', monospace", fontSize: 15, fontWeight: 500, color: "var(--blue-700)", letterSpacing: 1 }}>
              {token}
            </div>
          )}
        </div>
      )}
    </div>
  );
}