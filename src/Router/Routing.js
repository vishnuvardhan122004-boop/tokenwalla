import React, { lazy, Suspense } from 'react';
import { Routes, Route, Navigate, useLocation, useNavigationType } from 'react-router';

// Hero is the landing page — the first thing a patient sees, and the only
// route worth loading eagerly. Splitting it would put a network round-trip in
// front of the first paint, which is the opposite of the point.
import Hero from '../componets/Hero';

// Everything else loads on demand. Before this, a patient opening the home page
// downloaded the admin dashboard, the hospital dashboard and the QR scanner
// along with it — one 1.25 MB main.js for a site where most visitors only ever
// see three of these screens. The admin and hospital bundles in particular are
// large and are never reachable by a patient at all.
const AllDoctor        = lazy(() => import('../componets/AllDoctor'));
const Login            = lazy(() => import('../componets/Login'));
const Profilecreate    = lazy(() => import('../componets/profilecreate'));
const DoctorDetails    = lazy(() => import('../componets/DoctorsDetails'));
const CityDoctors      = lazy(() => import('../componets/CityDoctors'));
const ScanCenterDetails = lazy(() => import('../componets/ScanCenterDetails'));
const Poster           = lazy(() => import('../componets/Poster'));
const SelfCheckin      = lazy(() => import('../componets/SelfCheckin'));
const QueueLive        = lazy(() => import('../componets/QueueLive'));
const TvScreen         = lazy(() => import('../componets/TvScreen'));
const Payment          = lazy(() => import('../componets/Payment'));
const BookingToken     = lazy(() => import('../componets/BookingToken'));
const Terms            = lazy(() => import('../componets/Terms'));
const Privacy          = lazy(() => import('../componets/Privacy'));
const Refund           = lazy(() => import('../componets/Refund'));
const About            = lazy(() => import('../componets/About'));
const Contact          = lazy(() => import('../componets/Contact'));
const ForgotPassword   = lazy(() => import('../componets/ForgotPassword'));
const MyBookings       = lazy(() => import('../componets/MyBookings'));
const MyDocuments      = lazy(() => import('../componets/MyDocuments'));

const HLogin      = lazy(() => import('../hospital/Hlogin'));
const Husercreate = lazy(() => import('../hospital/Usercreate'));
const Hdashboard  = lazy(() => import('../hospital/Hdashboard'));
const Hprofile    = lazy(() => import('../hospital/Hprofile'));

const Partner       = lazy(() => import('../influencer/Partner'));
const ShopRegister  = lazy(() => import('../shop/ShopRegister'));
const ShopDashboard = lazy(() => import('../shop/ShopDashboard'));
const ShopBook      = lazy(() => import('../shop/ShopBook'));
const ShopSlip      = lazy(() => import('../shop/ShopSlip'));

const Adashboard     = lazy(() => import('../ADMIN/Adashboard'));
const Admin          = lazy(() => import('../ADMIN/Admin'));
const UserManagement = lazy(() => import('../ADMIN/UserManagement'));
const Reports        = lazy(() => import('../ADMIN/Reports'));
const Payouts        = lazy(() => import('../ADMIN/Payouts'));
const HospitalStaff  = lazy(() => import('../ADMIN/HospitalStaff'));
const Hospitals      = lazy(() => import('../ADMIN/Hospitals'));
const Shops          = lazy(() => import('../ADMIN/Shops'));
const Influencers    = lazy(() => import('../ADMIN/Influencers'));
const Support        = lazy(() => import('../ADMIN/Support'));
const Settings       = lazy(() => import('../ADMIN/Settings'));

/**
 * Shown while a route chunk downloads. Deliberately plain: a spinner that
 * appears for 80ms on a fast connection reads as jank, so this is a quiet
 * branded pause rather than a loading animation. Uses the shared tokens so it
 * matches whatever theme the page is about to render.
 */
function RouteFallback() {
  return (
    <div
      role="status"
      aria-live="polite"
      style={{
        minHeight: '60vh',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        color: 'var(--tw-muted, #64748B)',
        fontFamily: 'var(--font-body, sans-serif)',
        fontSize: '.9rem',
      }}
    >
      <span className="visually-hidden">Loading</span>
      <span aria-hidden="true">Loading…</span>
    </div>
  );
}

function getUser() {
  try {
    const raw = localStorage.getItem('user');
    return raw ? JSON.parse(raw) : null;
  } catch { return null; }
}

function RequireAuth({ children, redirectTo = '/login' }) {
  const user = getUser();
  const location = useLocation();
  if (!user || !localStorage.getItem('access')) {
    return <Navigate to={redirectTo} state={{ from: location }} replace />;
  }
  return children;
}

function RequireHospital({ children }) {
  const user = getUser();
  const location = useLocation();
  if (!user || user.role !== 'hospital' || !localStorage.getItem('access')) {
    return <Navigate to="/Hlogin" state={{ from: location }} replace />;
  }
  return children;
}

function RequireShop({ children }) {
  const user = getUser();
  const location = useLocation();
  if (!user || user.role !== 'shop' || !localStorage.getItem('access')) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }
  return children;
}

function RequireAdmin({ children }) {
  const user = getUser();
  const location = useLocation();
  if (!user || user.role !== 'admin' || !localStorage.getItem('access')) {
    return <Navigate to="/2004" state={{ from: location }} replace />;
  }
  return children;
}

// A browser resets the scroll on a real page load; a client-side route change
// doesn't, so tapping a doctor halfway down /alldoctor opened that doctor's
// page already scrolled halfway down it. Skipped on POP so the back button
// still returns a patient to the card they came from.
//
// `behavior: 'instant'` is load-bearing, not a style choice: Bootstrap's
// reboot sets `:root { scroll-behavior: smooth }` under
// prefers-reduced-motion: no-preference, and under it a bare scrollTo(0, 0)
// — and `documentElement.scrollTop = 0` — are silently ignored. That is what
// made the first version of this component do nothing at all.
// Going BACK restores where the patient was. The browser's own restoration
// can't do it: /alldoctor remounts and refetches, so at the moment of the POP
// the document is only a screen tall and there is nothing to scroll back to.
// Hence the retry — wait for the list to be tall enough again, then jump.
// Capped at ~1s so a slow or failed fetch doesn't leave a scroll pending.
const scrollPositions = new Map();

function restoreScroll(target, isCancelled) {
  let frames = 0;
  const tick = () => {
    if (isCancelled()) return;
    const max = document.documentElement.scrollHeight - window.innerHeight;
    if (max >= target || frames++ >= 60) {
      window.scrollTo({ top: Math.min(target, Math.max(max, 0)), left: 0, behavior: 'instant' });
      return;
    }
    requestAnimationFrame(tick);
  };
  tick();
}

function ScrollManager() {
  const { key } = useLocation();
  const navigationType = useNavigationType();
  const keyRef = React.useRef(key);

  // Must come first: a scroll event firing right after the route change would
  // otherwise record the new page's offset against the page we just left.
  React.useEffect(() => { keyRef.current = key; }, [key]);

  React.useEffect(() => {
    const onScroll = () => scrollPositions.set(keyRef.current, window.scrollY);
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  }, []);

  React.useEffect(() => {
    let cancelled = false;
    if (navigationType === 'POP') {
      const saved = scrollPositions.get(key);
      // Nothing saved means we never rendered this entry (a reload, or an
      // entry from before this tab). Leave the browser's own guess alone.
      if (saved) restoreScroll(saved, () => cancelled);
    } else {
      window.scrollTo({ top: 0, left: 0, behavior: 'instant' });
    }
    return () => { cancelled = true; };
  }, [key, navigationType]);

  return null;
}

const Routing = () => (
  // One boundary around the whole table. Per-route boundaries would let a
  // shared layout stay mounted while its child loads, which nothing here needs.
  <Suspense fallback={<RouteFallback />}>
    <ScrollManager />
    <Routes>
      <Route path="/"              element={<Hero />} />
      <Route path="/alldoctor"     element={<AllDoctor />} />
      <Route path="/AllDoctor"     element={<Navigate to="/alldoctor" replace />} />
      <Route path="/doctor/:id"    element={<DoctorDetails />} />
      <Route path="/doctors/:city" element={<CityDoctors />} />
      <Route path="/doctors/:city/:specialty" element={<CityDoctors />} />
      <Route path="/hospital/:id" element={<CityDoctors />} />
      <Route path="/scan-center/:id" element={<ScanCenterDetails />} />
      <Route path="/poster/doctor/:id" element={<Poster kind="doctor" />} />
      <Route path="/poster/scan/:id"   element={<Poster kind="scan" />} />
      <Route path="/poster/checkin/:id" element={<Poster kind="checkin" />} />
      <Route path="/checkin/:id"        element={<SelfCheckin />} />
      <Route path="/q/:key"             element={<QueueLive />} />
      <Route path="/tv/:key"            element={<TvScreen />} />
      <Route path="/login"         element={<Login />} />
      <Route path="/profilecreate" element={<Profilecreate />} />
      <Route path="/terms"         element={<Terms />} />
      <Route path="/privacy"       element={<Privacy />} />
      <Route path="/refund"        element={<Refund />} />
      <Route path="/about"         element={<About />} />
      <Route path="/contact"       element={<Contact />} />
      <Route path="/forgot-password"  element={<ForgotPassword type="patient"  />} />
      <Route path="/Hforgot-password" element={<ForgotPassword type="hospital" />} />
      <Route path="/payment"       element={<RequireAuth><Payment /></RequireAuth>} />
      <Route path="/booking-token" element={<RequireAuth><BookingToken /></RequireAuth>} />
      <Route path="/my-bookings"   element={<RequireAuth><MyBookings /></RequireAuth>} />
      <Route path="/my-documents"  element={<RequireAuth><MyDocuments /></RequireAuth>} />

      {/* Private: shared by link with influencers, in no menu or sitemap (ROADMAP 81). */}
      <Route path="/partner"       element={<Partner />} />

      <Route path="/shop/register" element={<ShopRegister />} />
      <Route path="/shop"          element={<RequireShop><ShopDashboard /></RequireShop>} />
      <Route path="/shop/book"     element={<RequireShop><ShopBook /></RequireShop>} />
      <Route path="/shop/slip/:id" element={<RequireShop><ShopSlip /></RequireShop>} />

      <Route path="/Hlogin"      element={<HLogin />} />
      <Route path="/Husercreate" element={<Husercreate />} />
      <Route path="/Hdashboard"  element={<RequireHospital><Hdashboard /></RequireHospital>} />
      <Route path="/Hprofile"    element={<RequireHospital><Hprofile /></RequireHospital>} />

      {/* Admin gateway — login page */}
      <Route path="/2004" element={<Admin />} />

      {/* Admin shell — overview is rendered by Adashboard itself at index */}
      <Route path="/Adashboard" element={<RequireAdmin><Adashboard /></RequireAdmin>}>
        <Route path="user-management" element={<UserManagement />} />
        <Route path="reports"         element={<Reports />} />
        <Route path="payouts"         element={<Payouts />} />
        <Route path="hospital-staff"  element={<HospitalStaff />} />
        <Route path="hospitals"       element={<Hospitals />} />
        <Route path="shops"           element={<Shops />} />
        <Route path="influencers"     element={<Influencers />} />
        <Route path="support"         element={<Support />} />
        <Route path="settings"        element={<Settings />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  </Suspense>
);

export default Routing;
