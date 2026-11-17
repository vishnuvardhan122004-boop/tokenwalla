/**
 * Page titles, descriptions and specialty pages, in one place for two readers:
 * the React pages (through SEO.js) and scripts/sitemap.js, which writes the
 * same tags into the pre-built HTML that crawlers without JavaScript read.
 *
 * CommonJS on purpose: the build script runs in plain Node and requires it.
 * Nothing here may import from src/.
 */

// A specialty gets its own page under /doctors/<city>/<slug> once a city has
// MIN_DOCTORS doctors whose free-text specialization matches. Fewer than that
// would be a thin page, so it is noindex instead.
const MIN_DOCTORS = 2;
const SPECIALTIES = [
  { slug: 'pediatricians',      name: 'Pediatricians',      pattern: /pa?ediatric/i },
  { slug: 'gynecologists',      name: 'Gynecologists',      pattern: /gyn|obstetric/i },
  { slug: 'dentists',           name: 'Dentists',           pattern: /dent|periodont|orthodont|maxillofacial/i },
  { slug: 'ent-specialists',    name: 'ENT specialists',    pattern: /\bENT\b/ }, // capitals: "dENTist" must not match
  { slug: 'general-physicians', name: 'General physicians', pattern: /general (physician|medicine)/i },
  { slug: 'cardiologists',      name: 'Cardiologists',      pattern: /cardio/i },
  { slug: 'diabetologists',     name: 'Diabetologists',     pattern: /diabet/i },
  { slug: 'orthopedic-doctors', name: 'Orthopedic doctors', pattern: /orthopa?edic/i },
];

const specialtyBySlug = (slug) => SPECIALTIES.find((s) => s.slug === slug);
const matchesSpecialty = (s, doctor) => s.pattern.test(String(doctor.specialization || ''));
/** The specialties with a page in this list of one city's doctors. */
const specialtiesIn = (docs) =>
  SPECIALTIES.filter((s) => docs.filter((d) => matchesSpecialty(s, d)).length >= MIN_DOCTORS);

const trimSpec = (s) => String(s || '').replace(/[\s,]+$/, '').trim();

// The three most common specialties, so a hospital's one-off typo ("Nuro") is
// not what a search result says the city offers.
function topSpecs(docs) {
  const n = new Map();
  docs.forEach((d) => { const s = trimSpec(d.specialization); if (s) n.set(s, (n.get(s) || 0) + 1); });
  return [...n].sort((a, b) => b[1] - a[1]).slice(0, 3).map(([s]) => s);
}

const countHospitals = (docs) => new Set(docs.map((d) => d.hospital)).size;
const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;

/**
 * Title (without the " | TokenWalla" suffix SEO.js adds) and description for a
 * list page. `docs` are the doctors the page shows.
 */
function listPageText({ city, docs, specialty, hospital }) {
  const specs = topSpecs(docs);
  const tail = 'Pick a slot online and track your live queue position.';
  if (hospital) {
    return {
      title: `${hospital}, ${city}: Doctors and Appointment Tokens`,
      description: `Book an appointment token with ${plural(docs.length, 'doctor', 'doctors')} at ${hospital}, ${city}${specs.length ? `: ${specs.join(', ')}` : ''}. ${tail}`,
    };
  }
  if (specialty) {
    return {
      title: `${specialty.name} in ${city}: Book an Appointment Token`,
      description: `Book an appointment token with ${docs.length} ${specialty.name.toLowerCase()} at ${plural(countHospitals(docs), 'hospital', 'hospitals')} in ${city}. ${tail}`,
    };
  }
  return {
    title: `Doctor Appointment Token in ${city}`,
    description: docs.length
      ? `Book a doctor appointment token with ${docs.length} doctors at ${countHospitals(docs)} hospitals in ${city}${specs.length ? `: ${specs.join(', ')}` : ''}. ${tail}`
      : undefined,
  };
}

// Pages whose text never changes. The components spread these into <SEO>.
const STATIC_PAGES = {
  '/alldoctor': {
    title: 'Find Doctors Near You — Book Appointment Token Online',
    description: 'Browse doctors by specialization, city, and hospital in Andhra Pradesh. Book your OPD slot online and get a confirmed digital token instantly.',
  },
  '/about': {
    title: 'About TokenWalla — Smart Hospital Queue Management',
    description: 'Learn about TokenWalla — the platform that digitises hospital OPD queues in Andhra Pradesh, helping patients skip waiting rooms and hospitals run on schedule.',
  },
  '/contact': {
    title: 'Contact TokenWalla — Support & Help',
    description: 'Get in touch with TokenWalla support. Email us at support@tokenwalla.com or call +91-7286995933 for help with bookings, hospitals, or technical issues.',
  },
  '/terms': {
    title: 'Terms & Conditions',
    description: "Terms and conditions for using TokenWalla's hospital token booking services.",
  },
  '/privacy': {
    title: 'Privacy Policy',
    description: 'How TokenWalla collects, uses and protects your data, and how to delete your account.',
  },
  '/refund': {
    title: 'Refund Policy',
    description: "TokenWalla's cancellation and refund policy: when you can cancel a booking and how refunds are processed.",
  },
  '/login': {
    title: 'Patient Login — TokenWalla',
    description: 'Log in to your TokenWalla account to view bookings, track your queue position, and book new doctor appointments online.',
  },
  '/Husercreate': {
    title: 'Register Your Hospital or Clinic Free',
    description: 'Hospitals, clinics and scan or blood test centres register free on TokenWalla: patients book appointment tokens online and you run the live queue from any phone.',
  },
  '/profilecreate': {
    title: 'Register Free — TokenWalla Patient Account',
    description: 'Create your free TokenWalla account to start booking doctor appointments online in Andhra Pradesh. OTP verification required.',
  },
};
/** Props for <SEO> on a static page. */
const staticSeo = (path) => ({ ...STATIC_PAGES[path], url: path });

module.exports = {
  MIN_DOCTORS, SPECIALTIES, specialtyBySlug, matchesSpecialty, specialtiesIn, listPageText, STATIC_PAGES, staticSeo,
};
