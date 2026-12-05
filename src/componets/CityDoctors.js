import { useEffect, useMemo, useState } from 'react';
import { Link, useParams } from 'react-router';
import { useTranslation } from 'react-i18next';
import { rankDoctor } from '../services/doctorRank';
import API from '../services/api';
import { filterTestDoctors } from '../services/testHospitals';
import { citySlug } from '../services/citySlug';
import { providerLabel } from '../services/providerLabel';
import { doctorPath } from '../services/doctorPath';
import SEO from './SEO';
import InsuranceLine from './InsuranceLine';
import {
  MIN_DOCTORS, listPageText, matchesSpecialty, specialtiesIn, specialtyBySlug,
} from '../services/seoPages';

/**
 * /doctors/:city, /doctors/:city/:specialty and /hospital/:id: doctors as plain
 * linked text, grouped by hospital.
 *
 * The landing pages for "doctor appointment Hindupur", "pediatricians in
 * Hindupur" and a hospital's name. /alldoctor keeps the chosen city in component
 * state, so it has no URL per city to rank. The city is matched against the
 * free-text `city` the doctor list already carries, so a city with a live
 * hospital gets a page with no code change (the sitemap and the pre-built HTML
 * pick it up on the next build, scripts/sitemap.js). Titles, descriptions and
 * which specialties get a page come from services/seoPages.js, which the build
 * script reads too.
 *
 * An empty page, and a failed load, are noindex rather than a redirect to the
 * home page: the URL stays an honest "nothing here" instead of a soft 404. A
 * specialty with fewer than MIN_DOCTORS doctors is empty on purpose (thin page).
 */
const titleCase = (slug) =>
  slug.split('-').filter(Boolean).map((w) => w[0].toUpperCase() + w.slice(1)).join(' ');

export default function CityDoctors() {
  const { city: cityParam, specialty: specParam, id: hospitalParam } = useParams();
  const { t } = useTranslation();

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

  const all = useMemo(() => doctors || [], [doctors]);
  const specialty = specParam ? specialtyBySlug(specParam) : null;
  // A hospital page finds its city from its own doctors.
  const slug = hospitalParam
    ? citySlug(all.find((d) => String(d.hospital) === hospitalParam)?.city)
    : citySlug(cityParam);
  const inCity = useMemo(() => all.filter((d) => citySlug(d.city) === slug), [all, slug]);

  const shown = useMemo(() => {
    let list;
    if (hospitalParam) list = all.filter((d) => String(d.hospital) === hospitalParam);
    else if (specParam) list = specialty ? inCity.filter((d) => matchesSpecialty(specialty, d)) : [];
    else list = inCity;
    if (specParam && list.length < MIN_DOCTORS) list = [];
    return [...list].sort((a, b) => rankDoctor(b) - rankDoctor(a)); // each hospital's doctors list best-first
  }, [all, inCity, hospitalParam, specParam, specialty]);

  const hospitals = useMemo(() => {
    const byId = new Map();
    shown.forEach((d) => {
      const h = byId.get(d.hospital) || { id: d.hospital, name: d.hospital_name, address: d.hospital_address,
        insurance: d.hospital_insurance_schemes, insuranceOther: d.hospital_insurance_other, doctors: [] };
      h.doctors.push(d);
      byId.set(d.hospital, h);
    });
    return [...byId.values()].sort((a, b) => String(a.name).localeCompare(String(b.name)));
  }, [shown]);

  const city = (shown[0] || inCity[0])?.city?.trim() || titleCase(slug || '');
  const found = shown.length > 0;
  const hospital = hospitalParam && found ? hospitals[0] : null;
  const seo = listPageText({ city, docs: shown, specialty, hospital: hospital?.name });
  const url = hospitalParam ? `/hospital/${hospitalParam}` : `/doctors/${slug}${specialty ? `/${specialty.slug}` : ''}`;
  const heading = hospital ? hospital.name
    : specialty ? t('cityDoctors.specialtyTitle', { specialty: specialty.name, city })
    : t('cityDoctors.title', { city });
  const browse = hospitalParam || specParam ? [] : specialtiesIn(inCity);
  const doctorRow = (d) => (
    <li key={d.id}>
      <div>
        <Link className="cd-doc" to={doctorPath(d)}>{providerLabel(d.name)}</Link>
        {d.specialization && <span className="cd-spec">{d.specialization}</span>}
      </div>
      <Link className="cd-book" to={doctorPath(d)}>{t('doctors.bookNow')}</Link>
    </li>
  );

  return (
    <>
      <SEO
        title={found || !hospitalParam ? seo.title : t('cityDoctors.pageNotFound')}
        description={found ? seo.description : undefined}
        url={url}
        noIndex={!found}
      />
      <style>{css}</style>

      <div className="cd-page">
        <div className="tw-container">
          {found && (
            <nav className="cd-crumbs" aria-label="Breadcrumb">
              <Link to="/">{t('nav.home')}</Link>
              {(specialty || hospital) && (
                <> › <Link to={`/doctors/${slug}`}>{t('cityDoctors.title', { city })}</Link></>
              )}
            </nav>
          )}
          {/* A hospital's name is only known once its doctors arrive. */}
          <h1 className="cd-title">
            {found || !hospitalParam ? heading : (doctors !== null && !failed ? t('cityDoctors.pageNotFound') : '\u00a0')}
          </h1>

          {failed && (
            <div className="cd-state">
              <strong>{t('doctors.loadErrorTitle')}</strong>
              <div>{t('doctors.loadErrorSub')}</div>
            </div>
          )}
          {!failed && doctors === null && <div className="cd-state">{t('doctors.loading')}</div>}
          {!failed && doctors !== null && !found && !hospitalParam && (
            <div className="cd-state">
              {specParam ? t('cityDoctors.pageNotFound') : t('cityDoctors.notFound', { city })}
            </div>
          )}

          {found && (
            <>
              <p className="cd-intro">
                {hospital ? t('cityDoctors.hospitalIntro', { hospital: hospital.name })
                  : specialty ? t('cityDoctors.specialtyIntro', { specialty: specialty.name, city })
                  : t('cityDoctors.intro', { city })}
              </p>
              {hospital?.address && <p className="cd-address">{hospital.address}</p>}
              {hospital && <InsuranceLine schemes={hospital.insurance} other={hospital.insuranceOther} />}
              {!hospital && (
                <div className="cd-stats">
                  <span><b>{shown.length}</b> {t('centres.modeDoctors')}</span>
                  <span><b>{hospitals.length}</b> {t('hero.stats.hospitals')}</span>
                </div>
              )}

              {browse.length > 0 && (
                <div className="cd-browse">
                  <span>{t('hero.specialtiesLabel')}</span>
                  {browse.map((s) => <Link key={s.slug} to={`/doctors/${slug}/${s.slug}`}>{s.name}</Link>)}
                </div>
              )}

              {hospital ? (
                <section className="cd-hospital">
                  <h2>{t('cityDoctors.doctorsHeading')}</h2>
                  <ul>{hospital.doctors.map(doctorRow)}</ul>
                </section>
              ) : hospitals.map((h) => (
                <section className="cd-hospital" key={h.id}>
                  <h2><Link to={`/hospital/${h.id}`}>{h.name}</Link></h2>
                  <ul>{h.doctors.map(doctorRow)}</ul>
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
.cd-hospital h2 a { color: inherit; text-decoration: none; }
.cd-crumbs { font-size: 13px; color: var(--gray-500, #64748B); margin-bottom: 8px; }
.cd-crumbs a { color: var(--blue-600, #1565C0); text-decoration: none; }
.cd-address { color: var(--gray-600, #475569); font-size: 14px; margin: -8px 0 16px; }
.cd-browse { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin: 0 0 20px; font-size: 14px; }
.cd-browse span { color: var(--gray-600, #475569); margin-right: 4px; }
.cd-browse a { padding: 6px 12px; border-radius: 999px; background: #fff; border: 1px solid var(--blue-100, #DBEAFE); color: var(--blue-700, #0D47A1); text-decoration: none; font-weight: 600; }
.cd-hospital ul { list-style: none; margin: 0; padding: 0; }
.cd-hospital li { display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 10px 0; border-top: 1px solid var(--gray-100, #F1F5F9); }
.cd-hospital li:first-child { border-top: 0; }
.cd-doc { font-weight: 600; color: inherit; text-decoration: none; }
.cd-spec { display: block; font-size: 13px; color: var(--gray-500, #64748B); }
.cd-book { flex: none; font-size: 14px; font-weight: 600; color: var(--blue-600, #1565C0); text-decoration: none; }
.cd-all { display: inline-block; margin-top: 12px; color: var(--blue-600, #1565C0); }
`;
