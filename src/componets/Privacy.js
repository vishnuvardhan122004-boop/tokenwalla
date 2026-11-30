// src/componets/Privacy.js
// ─────────────────────────────────────────────────────────────────────────────
// Google Play Store–compliant Privacy Policy
// Covers: data collection, retention, deletion, children, third-party services,
// account deletion (mandatory since 2023), governing law, policy updates.
// Matches TokenWalla's existing design system (Plus Jakarta Sans, DM Sans,
// --blue-* tokens, LegalPage layout from LegalPages.js).
// ─────────────────────────────────────────────────────────────────────────────

import SEO from './SEO';
import { staticSeo } from '../services/seoPages';
import { legalCSS } from './LegalPage';

const Privacy = () => {
  return (
    <>
      <SEO {...staticSeo('/privacy')} />
      <style>{legalCSS}</style>

      <div className="pp-root">

        {/* ── HERO ── */}
        <div className="pp-hero">
          <div className="pp-hero-inner">
            <div className="pp-hero-label">Legal</div>
            <h1 className="pp-hero-title">Privacy Policy</h1>
            <div className="pp-hero-meta">
              <span className="pp-hero-date">
                <i className="bi bi-calendar-event me-1" />Last updated: November 2026
              </span>
            </div>
          </div>
        </div>

        {/* ── TABLE OF CONTENTS ── */}
        <div className="pp-toc">
          <div className="pp-toc-inner">
            <div className="pp-toc-title">Quick Navigation</div>
            <div className="pp-toc-grid">
              {[
                'What We Collect',
                'How We Use Your Data',
                'Data Sharing',
                'Data Retention',
                'Account & Data Deletion',
                'Third-Party Services',
                'Children\'s Privacy',
                'Data Security',
                'Cookies',
                'Your Rights',
                'Policy Updates',
                'Contact Us',
              ].map((item, i) => (
                <a
                  key={i}
                  href={`#section-${i + 1}`}
                  className="pp-toc-link"
                >
                  <span className="pp-toc-num">{i + 1}</span>
                  {item}
                </a>
              ))}
            </div>
          </div>
        </div>

        {/* ── BODY ── */}
        <div className="pp-body">

          <div className="pp-highlight">
            <strong>Summary:</strong> TokenWalla is a hospital token and queue management
            platform. We collect only what's needed to process your bookings. We never sell
            your data, never store card details, and you can delete your account at any time.
          </div>

          {/* 1. What We Collect */}
          <div className="pp-section" id="section-1">
            <div className="pp-section-header">
              <div className="pp-section-icon"><i className="bi bi-clipboard me-1" /></div>
              <div>
                <div className="pp-section-num">Section 1</div>
                <div className="pp-section-title">What We Collect</div>
              </div>
            </div>
            <p>We collect only the minimum data required to provide the TokenWalla service. This includes:</p>
            <ul className="pp-list">
              <li><span className="pp-list-dot" /><span><strong>Account data:</strong> Your full name and mobile number (used as your login identifier).</span></li>
              <li><span className="pp-list-dot" /><span><strong>Google sign-in data (only if you choose "Continue with Google"):</strong> Your name, email address and Google account ID, received from Google. We use them only to sign you in and link that Google account to your TokenWalla account. We still ask for and verify your mobile number, because your token updates are sent there. We never receive your Google password, contacts, or any other Google data.</span></li>
              <li><span className="pp-list-dot" /><span><strong>Booking data:</strong> Doctor appointments, chosen date and time slots, hospital name, token numbers, and booking status.</span></li>
              <li><span className="pp-list-dot" /><span><strong>Payment data:</strong> Razorpay order IDs and payment transaction IDs only. We never store, process, or transmit your card number, CVV, UPI PIN, or net banking credentials. All payment processing is handled entirely by Razorpay.</span></li>
              <li><span className="pp-list-dot" /><span><strong>OTP verification data:</strong> Your mobile number is used to send a one-time password via our OTP provider (2Factor.in) for identity verification. OTPs expire within 5 minutes and are never stored after verification.</span></li>
              <li><span className="pp-list-dot" /><span><strong>Device &amp; technical data:</strong> Browser type, device type, and IP address — collected automatically for security monitoring and analytics. We do not fingerprint your device or track you across other apps or websites.</span></li>
              <li><span className="pp-list-dot" /><span><strong>Doctor / hospital profile images:</strong> Images uploaded by hospitals are stored on Cloudinary (our media storage provider). Patients do not upload images.</span></li>
            </ul>
            <p>We do not collect your contacts, microphone audio or any biometric data, and we do not store your location. In the Android app, if you allow location, your phone uses it on the device only, to show doctors near you; it is not sent to or kept by TokenWalla. The camera is used only by hospital staff, to scan patient QR codes and photograph reports to share with the patient. Patients are not asked for camera access.</p>
          </div>

          {/* 2. How We Use Your Data */}
          <div className="pp-section" id="section-2">
            <div className="pp-section-header">
              <div className="pp-section-icon"><i className="bi bi-gear me-1" /></div>
              <div>
                <div className="pp-section-num">Section 2</div>
                <div className="pp-section-title">How We Use Your Data</div>
              </div>
            </div>
            <ul className="pp-list">
              <li><span className="pp-list-dot" /><span>To create and manage your TokenWalla account.</span></li>
              <li><span className="pp-list-dot" /><span>To process appointment bookings and issue digital queue tokens.</span></li>
              <li><span className="pp-list-dot" /><span>To display your live queue position and appointment status.</span></li>
              <li><span className="pp-list-dot" /><span>To send OTP messages for login, registration, and password reset.</span></li>
              <li><span className="pp-list-dot" /><span>To process payments via Razorpay and verify successful transactions.</span></li>
              <li><span className="pp-list-dot" /><span>To comply with legal obligations under Indian law, including RBI guidelines and anti-money-laundering regulations.</span></li>
              <li><span className="pp-list-dot" /><span>To improve platform performance through anonymised usage analytics.</span></li>
              <li><span className="pp-list-dot" /><span>To prevent fraud, abuse, and unauthorised access.</span></li>
            </ul>
            <p>We do not use your data for advertising, profiling, or selling to third parties.</p>
          </div>

          {/* 3. Data Sharing */}
          <div className="pp-section" id="section-3">
            <div className="pp-section-header">
              <div className="pp-section-icon"><i className="bi bi-people me-1" /></div>
              <div>
                <div className="pp-section-num">Section 3</div>
                <div className="pp-section-title">Data Sharing</div>
              </div>
            </div>
            <p>We do not sell, rent, or trade your personal information to any third party. We share data only in these limited cases:</p>
            <ul className="pp-list">
              <li><span className="pp-list-dot" /><span><strong>With the hospital you booked:</strong> Your name, mobile number, appointment date, slot, and token are shared with the hospital staff to manage your visit.</span></li>
              <li><span className="pp-list-dot" /><span><strong>With Razorpay:</strong> Payment transaction data is shared with Razorpay to process and verify your payment. Razorpay is PCI DSS Level 1 certified.</span></li>
              <li><span className="pp-list-dot" /><span><strong>With 2Factor.in:</strong> Your mobile number is shared solely to deliver OTP messages. No other data is shared.</span></li>
              <li><span className="pp-list-dot" /><span><strong>With Google:</strong> When you use "Continue with Google", Google tells us that you signed in and shares your name, email and account ID with us. We send Google nothing about your bookings or health.</span></li>
              <li><span className="pp-list-dot" /><span><strong>With Meta (WhatsApp):</strong> Your mobile number and the details of your booking (doctor, hospital, date, slot and token) are sent to WhatsApp to deliver booking confirmations, queue updates and reminders.</span></li>
              <li><span className="pp-list-dot" /><span><strong>With Expo (push notifications):</strong> If you use the Android app, a device notification token is used to send you app notifications about your booking.</span></li>
              <li><span className="pp-list-dot" /><span><strong>With Sentry:</strong> Technical error reports are sent so we can fix crashes. We turn off the sending of personal data to Sentry.</span></li>
              <li><span className="pp-list-dot" /><span><strong>With Cloudinary:</strong> Hospital and doctor profile images are stored on Cloudinary's CDN. No patient personal data is shared with Cloudinary.</span></li>
              <li><span className="pp-list-dot" /><span><strong>With legal authorities:</strong> If required by law, court order, or a regulatory authority in India, we may be required to disclose your information.</span></li>
            </ul>
          </div>

          {/* 4. Data Retention */}
          <div className="pp-section" id="section-4">
            <div className="pp-section-header">
              <div className="pp-section-icon"><i className="bi bi-calendar3 me-1" /></div>
              <div>
                <div className="pp-section-num">Section 4</div>
                <div className="pp-section-title">Data Retention</div>
              </div>
            </div>
            <ul className="pp-list">
              <li><span className="pp-list-dot" /><span><strong>Account data</strong> (name, mobile, and your Google email and account ID if you linked Google): Retained for as long as your account is active, plus 30 days after account deletion to allow for any disputes.</span></li>
              <li><span className="pp-list-dot" /><span><strong>Booking history:</strong> Retained for 24 months from the date of each appointment to support refund claims, dispute resolution, and legal compliance.</span></li>
              <li><span className="pp-list-dot" /><span><strong>Payment transaction IDs:</strong> Retained for 5 years as required by Indian financial regulations.</span></li>
              <li><span className="pp-list-dot" /><span><strong>OTP data:</strong> Automatically deleted within 5 minutes of generation, regardless of whether verification was completed.</span></li>
              <li><span className="pp-list-dot" /><span><strong>Session tokens (JWT):</strong> Access tokens expire after 1 day; refresh tokens expire after 14 days.</span></li>
            </ul>
            <div className="pp-highlight">
              After the retention period ends, your data is permanently and irreversibly deleted from our servers and any backup systems.
            </div>
          </div>

          {/* 5. Account & Data Deletion */}
          <div className="pp-section" id="section-5">
            <div className="pp-section-header">
              <div className="pp-section-icon"><i className="bi bi-trash me-1" /></div>
              <div>
                <div className="pp-section-num">Section 5</div>
                <div className="pp-section-title">Account &amp; Data Deletion</div>
              </div>
            </div>
            <div className="pp-warn">
              <span className="pp-warn-icon"><i className="bi bi-check-circle me-1" /></span>
              <span>You have the right to delete your account and all associated personal data at any time. This is a Google Play Store requirement and we fully honour it.</span>
            </div>
            <p>To delete your account and personal data, follow any of these steps:</p>
            <div className="pp-steps">
              <div className="pp-step">
                <div className="pp-step-num">1</div>
                <div className="pp-step-text">
                  <strong>By email:</strong> Send a deletion request to{' '}
                  <a href="mailto:support@tokenwalla.com" style={{ color: '#185FA5' }}>support@tokenwalla.com</a>{' '}
                  from your registered mobile's linked email, or include your registered mobile number in the request. Use the subject line: <em>"Account Deletion Request"</em>.
                </div>
              </div>
              <div className="pp-step">
                <div className="pp-step-num">2</div>
                <div className="pp-step-text">
                  <strong>Processing time:</strong> We will process your deletion request within <strong>7 business days</strong> and send a confirmation once complete.
                </div>
              </div>
              <div className="pp-step">
                <div className="pp-step-num">3</div>
                <div className="pp-step-text">
                  <strong>What gets deleted:</strong> Your name, mobile number, and all booking history. Payment transaction IDs are retained for 5 years as required by Indian financial law but are not linked to your identity after account deletion.
                </div>
              </div>
              <div className="pp-step">
                <div className="pp-step-num">4</div>
                <div className="pp-step-text">
                  <strong>Active bookings:</strong> If you have upcoming active appointments, please cancel them from the "My Bookings" page before requesting deletion to ensure any eligible refunds are processed correctly.
                </div>
              </div>
            </div>
          </div>

          {/* 6. Third-Party Services */}
          <div className="pp-section" id="section-6">
            <div className="pp-section-header">
              <div className="pp-section-icon"><i className="bi bi-link-45deg me-1" /></div>
              <div>
                <div className="pp-section-num">Section 6</div>
                <div className="pp-section-title">Third-Party Services</div>
              </div>
            </div>
            <p>TokenWalla integrates the following third-party services. Each has its own privacy policy:</p>
            <div className="pp-table-wrap">
              <table className="pp-table">
                <thead>
                  <tr>
                    <th>Service</th>
                    <th>Purpose</th>
                    <th>Data Shared</th>
                    <th>Privacy Policy</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td><strong>Razorpay</strong></td>
                    <td>Payment processing</td>
                    <td>Order amount, transaction IDs, mobile number</td>
                    <td><a href="https://razorpay.com/privacy/" target="_blank" rel="noopener noreferrer">razorpay.com/privacy</a></td>
                  </tr>
                  <tr>
                    <td><strong>2Factor.in</strong></td>
                    <td>OTP / SMS delivery</td>
                    <td>Mobile number only</td>
                    <td><a href="https://2factor.in/privacy-policy/" target="_blank" rel="noopener noreferrer">2factor.in/privacy-policy</a></td>
                  </tr>
                  <tr>
                    <td><strong>Google</strong></td>
                    <td>"Continue with Google" sign-in (optional)</td>
                    <td>Receives your Google sign-in request; shares your name, email and Google account ID with us</td>
                    <td><a href="https://policies.google.com/privacy" target="_blank" rel="noopener noreferrer">policies.google.com/privacy</a></td>
                  </tr>
                  <tr>
                    <td><strong>Cloudinary</strong></td>
                    <td>Image storage (doctor/hospital photos)</td>
                    <td>Image files uploaded by hospitals only</td>
                    <td><a href="https://cloudinary.com/privacy" target="_blank" rel="noopener noreferrer">cloudinary.com/privacy</a></td>
                  </tr>
                  <tr>
                    <td><strong>Vercel</strong></td>
                    <td>Frontend hosting</td>
                    <td>IP address, browser metadata (standard server logs)</td>
                    <td><a href="https://vercel.com/legal/privacy-policy" target="_blank" rel="noopener noreferrer">vercel.com/legal/privacy-policy</a></td>
                  </tr>
                  <tr>
                    <td><strong>Railway</strong></td>
                    <td>Backend hosting</td>
                    <td>Server logs, IP address</td>
                    <td><a href="https://railway.com/legal/privacy" target="_blank" rel="noopener noreferrer">railway.com/legal/privacy</a></td>
                  </tr>
                  <tr>
                    <td><strong>Meta (WhatsApp)</strong></td>
                    <td>Booking messages</td>
                    <td>Mobile number, booking details</td>
                    <td><a href="https://www.whatsapp.com/legal/privacy-policy" target="_blank" rel="noopener noreferrer">whatsapp.com/legal/privacy-policy</a></td>
                  </tr>
                  <tr>
                    <td><strong>Expo</strong></td>
                    <td>App push notifications</td>
                    <td>Device notification token</td>
                    <td><a href="https://expo.dev/privacy" target="_blank" rel="noopener noreferrer">expo.dev/privacy</a></td>
                  </tr>
                  <tr>
                    <td><strong>Sentry</strong></td>
                    <td>Crash and error reports</td>
                    <td>Technical error details; no personal data by default</td>
                    <td><a href="https://sentry.io/privacy/" target="_blank" rel="noopener noreferrer">sentry.io/privacy</a></td>
                  </tr>
                </tbody>
              </table>
            </div>
            <p>We do not integrate any advertising SDKs, usage-analytics SDKs (Google Analytics, Firebase, etc.), or social media tracking pixels. The only monitoring tool is Sentry, for crash reports.</p>
          </div>

          {/* 7. Children's Privacy */}
          <div className="pp-section" id="section-7">
            <div className="pp-section-header">
              <div className="pp-section-icon"><i className="bi bi-person me-1" /></div>
              <div>
                <div className="pp-section-num">Section 7</div>
                <div className="pp-section-title">Children's Privacy</div>
              </div>
            </div>
            <div className="pp-warn">
              <span className="pp-warn-icon"><i className="bi bi-exclamation-triangle me-1" /></span>
              <span><strong>TokenWalla is not intended for users under the age of 18.</strong> Our service involves medical appointments and financial transactions, which require adult legal capacity under Indian law.</span>
            </div>
            <p>We do not knowingly collect personal information from anyone under 18 years of age. If you are a parent or guardian and believe your child has provided us with personal information, please contact us immediately at <a href="mailto:support@tokenwalla.com" style={{ color: '#185FA5' }}>support@tokenwalla.com</a>. We will promptly delete any such data upon verification.</p>
            <p>If we discover that a user is under 18, we will immediately suspend their account and delete all associated data.</p>
          </div>

          {/* 8. Data Security */}
          <div className="pp-section" id="section-8">
            <div className="pp-section-header">
              <div className="pp-section-icon"><i className="bi bi-shield-lock me-1" /></div>
              <div>
                <div className="pp-section-num">Section 8</div>
                <div className="pp-section-title">Data Security</div>
              </div>
            </div>
            <ul className="pp-list">
              <li><span className="pp-list-dot" /><span><strong>Encryption in transit:</strong> All data is transmitted over HTTPS using TLS 1.2 or higher. Plain HTTP connections are rejected.</span></li>
              <li><span className="pp-list-dot" /><span><strong>Encryption at rest:</strong> Your data is stored in a PostgreSQL database with encryption at rest on the hosting provider's infrastructure.</span></li>
              <li><span className="pp-list-dot" /><span><strong>Password security:</strong> Passwords are hashed using Django's PBKDF2-SHA256 algorithm and are never stored in plain text.</span></li>
              <li><span className="pp-list-dot" /><span><strong>JWT authentication:</strong> Short-lived access tokens (1 day) and rotating refresh tokens (14 days) with server-side blacklisting on logout.</span></li>
              <li><span className="pp-list-dot" /><span><strong>Payment security:</strong> We are PCI DSS compliant via Razorpay. Sensitive card data never touches our servers.</span></li>
              <li><span className="pp-list-dot" /><span><strong>Rate limiting:</strong> All API endpoints and OTP requests are rate-limited to prevent abuse.</span></li>
            </ul>
            <p>Despite these measures, no system is 100% secure. If you suspect any unauthorised access to your account, please contact us immediately.</p>
          </div>

          {/* 9. Cookies */}
          <div className="pp-section" id="section-9">
            <div className="pp-section-header">
              <div className="pp-section-icon"><i className="bi bi-cookie me-1" /></div>
              <div>
                <div className="pp-section-num">Section 9</div>
                <div className="pp-section-title">Cookies &amp; Local Storage</div>
              </div>
            </div>
            <p>TokenWalla uses browser <strong>localStorage</strong> (not traditional cookies) to maintain your login session by storing your access and refresh tokens on your device. No data from this is sent to advertising networks.</p>
            <ul className="pp-list">
              <li><span className="pp-list-dot" /><span><strong>Session tokens:</strong> Stored in localStorage to keep you logged in. Cleared automatically on logout.</span></li>
              <li><span className="pp-list-dot" /><span><strong>No tracking cookies:</strong> We do not use Google Analytics, Facebook Pixel, or any third-party tracking or advertising cookies.</span></li>
              <li><span className="pp-list-dot" /><span><strong>No cross-site tracking:</strong> We do not track your activity across other websites or apps.</span></li>
            </ul>
          </div>

          {/* 10. Your Rights */}
          <div className="pp-section" id="section-10">
            <div className="pp-section-header">
              <div className="pp-section-icon"><i className="bi bi-bank me-1" /></div>
              <div>
                <div className="pp-section-num">Section 10</div>
                <div className="pp-section-title">Your Rights</div>
              </div>
            </div>
            <p>As a TokenWalla user, you have the following rights regarding your personal data:</p>
            <ul className="pp-list">
              <li><span className="pp-list-dot" /><span><strong>Right to access:</strong> Request a copy of the personal data we hold about you.</span></li>
              <li><span className="pp-list-dot" /><span><strong>Right to correction:</strong> Request correction of inaccurate or incomplete data.</span></li>
              <li><span className="pp-list-dot" /><span><strong>Right to deletion:</strong> Request permanent deletion of your account and personal data (see Section 5).</span></li>
              <li><span className="pp-list-dot" /><span><strong>Right to portability:</strong> Request your booking history in a machine-readable format (CSV or JSON).</span></li>
              <li><span className="pp-list-dot" /><span><strong>Right to withdraw consent:</strong> You may stop using TokenWalla and request deletion at any time. Withdrawal does not affect the lawfulness of prior processing.</span></li>
            </ul>
            <p>To exercise any of these rights, email <a href="mailto:support@tokenwalla.com" style={{ color: '#185FA5', fontWeight: 600 }}>support@tokenwalla.com</a>. We will respond within <strong>30 calendar days</strong>.</p>
          </div>

          {/* 11. Policy Updates */}
          <div className="pp-section" id="section-11">
            <div className="pp-section-header">
              <div className="pp-section-icon"><i className="bi bi-arrow-repeat me-1" /></div>
              <div>
                <div className="pp-section-num">Section 11</div>
                <div className="pp-section-title">Changes to This Policy</div>
              </div>
            </div>
            <p>We may update this Privacy Policy from time to time to reflect changes in our services, technology, or legal requirements. When we make material changes, we will:</p>
            <ul className="pp-list">
              <li><span className="pp-list-dot" /><span>Update the "Last updated" date at the top of this page.</span></li>
              <li><span className="pp-list-dot" /><span>Display an in-app notification informing you of the update.</span></li>
              <li><span className="pp-list-dot" /><span>For significant changes affecting your rights, send an OTP-verified notice to your registered mobile number if technically feasible.</span></li>
            </ul>
            <p>Continued use of TokenWalla after the effective date of an updated policy constitutes your acceptance of the changes. We recommend reviewing this page periodically.</p>
            <p>Previous versions of this policy are available upon request by emailing <a href="mailto:support@tokenwalla.com" style={{ color: '#185FA5' }}>support@tokenwalla.com</a>.</p>
          </div>

          <div className="pp-hr" />

          {/* 12. Contact */}
          <div className="pp-section" id="section-12">
            <div className="pp-contact">
              <div className="pp-contact-title"><i className="bi bi-inbox me-1" />Contact &amp; Data Grievance Officer</div>
              <p>
                For any privacy concerns, data requests, or account deletion, contact us at:
              </p>
              <div className="pp-contact-grid">
                <div className="pp-contact-item">
                  <span className="pp-contact-item-icon"><i className="bi bi-envelope me-1" /></span>
                  <div>
                    <div className="pp-contact-item-label">Email</div>
                    <div className="pp-contact-item-val">
                      <a href="mailto:support@tokenwalla.com">support@tokenwalla.com</a>
                    </div>
                  </div>
                </div>
                <div className="pp-contact-item">
                  <span className="pp-contact-item-icon"><i className="bi bi-building me-1" /></span>
                  <div>
                    <div className="pp-contact-item-label">Address</div>
                    <div className="pp-contact-item-val">Hindupur–Nimpalli Road, AP – 515201</div>
                  </div>
                </div>
                <div className="pp-contact-item">
                  <span className="pp-contact-item-icon"><i className="bi bi-stopwatch me-1" /></span>
                  <div>
                    <div className="pp-contact-item-label">Response Time</div>
                    <div className="pp-contact-item-val">Within 30 calendar days</div>
                  </div>
                </div>
                <div className="pp-contact-item">
                  <span className="pp-contact-item-icon"><i className="bi bi-bank me-1" /></span>
                  <div>
                    <div className="pp-contact-item-label">Governing Law</div>
                    <div className="pp-contact-item-val">Andhra Pradesh, India</div>
                  </div>
                </div>
              </div>
            </div>
          </div>

        </div>
      </div>
    </>
  );
};

export default Privacy;