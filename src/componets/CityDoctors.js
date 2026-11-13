import { useEffect, useMemo, useState } from 'react';
import { Link, useParams } from 'react-router';
import { useTranslation } from 'react-i18next';
import { rankDoctor } from '../services/doctorRank';
import API from '../services/api';
import { filterTestDoctors } from '../services/testHospitals';
import { citySlug } from '../services/citySlug';
import { providerLabel } from '../services/providerLabel';
import SEO from './SEO';

/**
 * /doctors/:city — every doctor and hospital in one city, as plain linked text.
 *
 * The landing page for "doctor appointment Hindupur" and the like. /alldoctor
 * keeps the chosen city in component state, so it has no URL per city to rank.
 * The city is matched against the free-text `city` the doctor list already
 * carries, so a city with a live hospital gets a page with no code change (the
 * sitemap picks it up on the next build, scripts/sitemap.js).
 *
 * A city with no doctors, and a failed load, are noindex rather than a redirect
 * to the home page: the URL stays an honest "nothing here" instead of a soft 404.
 */
const titleCase = (slug) =>
  slug.split('-').filter(Boolean).map((w) => w[0].toUpperCase() + w.slice(1)).join(' ');

export default function CityDoctors() {
  const { city: param } = useParams();
  const { t } = useTranslation();
  const slug = citySlug(param);

  const [doctors, setDoctors] = useState(null); // null until the list arrives
  const [failed,  setFailed]  = useState(false);

  useEffect(() => {
    let live = true;
    API.get('/doctors/')
      .then(({ data }) => {
        if (live) setDoctors(filterTestDoctors(Array.isArray(data) ? data : (data.results || [])));
      })
      .catch(() => { if (live) setFailed(true); });
    return () => { live = false; };
  }, []);

  const inCity = useMemo(
    () => (doctors || []).filter((d) => citySlug(d.city) === slug)
      .sort((a, b) => rankDoctor(b) - rankDoctor(a)), // each hospital's doctors list best-first
    [doctors, slug],
  );

  const hospitals = useMemo(() => {
    const byId = new Map();
    inCity.forEach((d) => {
      const h = byId.get(d.hospital) || { id: d.hospital, name: d.hospital_name, doctors: [] };
      h.doctors.push(d);
      byId.set(d.hospital, h);
    });
    return [...byId.values()].sort((a, b) => String(a.name).localeCompare(String(b.name)));
  }, [inCity]);

  const city = inCity[0]?.city?.trim() || titleCase(slug);
  const found = inCity.length > 0;
  // The three most common specialties go in the description, so a hospital's
  // one-off typo ("Nuro") is not what a search result says the city offers.
  const specCount = new Map();
  inCity.forEach((d) => {
    const s = (d.specialization || '').replace(/[\s,]+$/, '');
    if (s) specCount.set(s, (specCount.get(s) || 0) + 1);
  });
  const specs = [...specCount].sort((a, b) => b[1] - a[1]).slice(0, 3).map(([s]) => s);

  return (
    <>
      <SEO
        title={`Doctor Appointment Token in ${city}`}
        description={found
          ? `Book a doctor appointment token with ${inCity.length} doctors at ${hospitals.length} hospitals in ${city}${specs.length ? `: ${specs.join(', ')}` : ''}. Pick a slot online and track your live queue position.`
          : undefined}
        url={`/doctors/${slug}`}
        noIndex={!found}
      />
      <style>{css}</style>

      <div className="cd-page">
        <div className="tw-container">
          <h1 className="cd-title">{t('cityDoctors.title', { city })}</h1>

          {failed && (
            <div className="cd-state">
              <strong>{t('doctors.loadErrorTitle')}</strong>
              <div>{t('doctors.loadErrorSub')}</div>
            </div>
          )}
          {!failed && doctors === null && <div className="cd-state">{t('doctors.loading')}</div>}
          {!failed && doctors !== null && !found && (
            <div className="cd-state">{t('cityDoctors.notFound', { city })}</div>
          )}

          {found && (
            <>
              <p className="cd-intro">{t('cityDoctors.intro', { city })}</p>
              <div className="cd-stats">
                <span><b>{inCity.length}</b> {t('centres.modeDoctors')}</span>
                <span><b>{hospitals.length}</b> {t('hero.stats.hospitals')}</span>
              </div>

              {hospitals.map((h) => (
                <section className="cd-hospital" key={h.id}>
                  <h2>{h.name}</h2>
                  <ul>
                    {h.doctors.map((d) => (
                      <li key={d.id}>
                        <div>
                          <Link className="cd-doc" to={`/doctor/${d.id}`}>{providerLabel(d.name)}</Link>
                          {d.specialization && <span className="cd-spec">{d.specialization}</span>}
                        </div>
                        <Link className="cd-book" to={`/doctor/${d.id}`}>{t('doctors.bookNow')}</Link>
                      </li>
                    ))}
                  </ul>
                </section>
              ))}
            </>
          )}

          <Link className="cd-all" to="/alldoctor">{t('footer.findDoctors')}</Link>
        </div>
      </div>
    </>
  );
}

const css = `
.cd-page { padding: 24px 0 64px; background: var(--gray-50, #F8FAFC); min-height: 70vh; }
.cd-title { font-family: var(--font-display, inherit); font-size: clamp(1.5rem, 4vw, 2.1rem); margin: 0 0 8px; }
.cd-intro { color: var(--gray-600, #475569); max-width: 640px; margin: 0 0 16px; }
.cd-stats { display: flex; gap: 20px; margin-bottom: 24px; color: var(--gray-600, #475569); }
.cd-stats b { color: var(--blue-700, #0D47A1); font-size: 1.25rem; }
.cd-state { padding: 48px 0; color: var(--gray-500, #64748B); }
.cd-hospital { background: #fff; border: 1px solid var(--blue-100, #DBEAFE); border-radius: 14px; padding: 16px 18px; margin-bottom: 14px; }
.cd-hospital h2 { font-size: 1.05rem; margin: 0 0 8px; }
.cd-hospital ul { list-style: none; margin: 0; padding: 0; }
.cd-hospital li { display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 10px 0; border-top: 1px solid var(--gray-100, #F1F5F9); }
.cd-hospital li:first-child { border-top: 0; }
.cd-doc { font-weight: 600; color: inherit; text-decoration: none; }
.cd-spec { display: block; font-size: 13px; color: var(--gray-500, #64748B); }
.cd-book { flex: none; font-size: 14px; font-weight: 600; color: var(--blue-600, #1565C0); text-decoration: none; }
.cd-all { display: inline-block; margin-top: 12px; color: var(--blue-600, #1565C0); }
`;
