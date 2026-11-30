import SEO from './SEO';
import LegalPage from './LegalPage';
import { staticSeo } from '../services/seoPages';

const SECTIONS = [
  { title: 'Eligibility', body: 'You must be at least 18 years old and capable of entering into a legally binding contract to use TokenWalla services.' },
  { title: 'Services', body: 'TokenWalla lets you book a token with a doctor or centre and follow the live queue. We are not a medical provider and are not responsible for medical outcomes. Each doctor and hospital is responsible for their own services, timings and fees.' },
  { title: 'Account responsibility', body: 'You are responsible for keeping your login details safe and for all activity under your account.' },
  { title: 'Accurate information', body: 'You agree to give accurate, current and complete information when registering and booking. False information or misuse may lead to account suspension.' },
  { title: 'Payments and fees', body: 'Payments are processed by Razorpay and a booking is confirmed only after the payment succeeds. TokenWalla charges the patient a service fee (platform fee, payment-gateway fee and GST), shown at checkout. The doctor\'s consultation fee, where it is collected online, is passed on to the doctor or hospital and is shown separately. TokenWalla never charges a hospital or doctor for your booking and does not store card details.' },
  { title: 'Cancellations and refunds', body: 'Refunds depend on how long before your slot you cancel: 70% at 24 hours or more, 60% at 12 to 24 hours, 50% at 2 to 12 hours, and none under 2 hours. The payment-gateway fee and GST are not refunded. See the Refund Policy for the full rules.' },
  { title: 'Optional features', body: 'Priority booking (where a doctor offers it) places you ahead of non-priority bookings in the same slot, up to the seats the doctor allows. The Appointment Pass, where available, covers the service fee for a limited number of visits for a limited time. The price and rules are shown before you pay.' },
  { title: 'Messages', body: 'We send booking confirmations, queue updates and reminders by app notification, SMS or WhatsApp, and OTPs for login. These are service messages, not advertising.' },
  { title: 'KYC & verification', body: 'By using TokenWalla, you consent to provide identity documents as required by TokenWalla, Razorpay, or regulatory authorities to comply with RBI guidelines and anti-money laundering regulations.' },
  { title: 'Acceptable use', body: 'Do not misuse the platform: no fake or duplicate bookings, no attempts to bypass the queue or payment, and no interference with the service or other users.' },
  { title: 'Limitation of liability', body: 'TokenWalla is not liable for any direct or indirect damages resulting from your use of the platform, including delays in medical care or hospital-side cancellations.' },
  { title: 'Changes to these terms', body: 'We may update these terms. The date below shows the latest version; continuing to use TokenWalla after a change means you accept it.' },
  { title: 'Governing law', body: 'These terms are governed by the laws of India. Disputes are subject to the exclusive jurisdiction of courts in Andhra Pradesh.' },
];

const Terms = () => (
  <>
    <SEO {...staticSeo('/terms')} />
    <LegalPage title="Terms & Conditions" sections={SECTIONS}>
      <div className="pp-contact">
        <strong>Questions?</strong> Email us at{' '}
        <a href="mailto:support@tokenwalla.com">support@tokenwalla.com</a>
        {' '}· <a href="https://www.youtube.com/@tokenwalla-2026" target="_blank" rel="noopener noreferrer">Know more on YouTube</a>
      </div>
    </LegalPage>
  </>
);
export default Terms;
