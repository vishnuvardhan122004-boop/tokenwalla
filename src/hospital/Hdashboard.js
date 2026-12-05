import { useEffect, useRef, useState } from "react";
import { useNavigate, useSearchParams } from "react-router";
import API from "../services/api";
import { logoutUser } from "../services/api";
import QRScanner from './QRScanner';
import HPayments from './HPayments';
import StaffIncentiveCard from './StaffIncentiveCard';
import DeskStaffBar from './DeskStaffBar';
import DeskPicker, { useDeskStaff, staffTodayMessage, changeHandledBy } from './DeskPicker';
import RewardCard from './RewardCard';
import UnnamedRewards from './UnnamedRewards';
import SPECIALIZATION_OPTIONS from '../services/specializations';
import { appendKeyword, suggestKeywordsForList } from '../services/searchKeywords';
import { BLOOD_NAMES, SCAN_NAMES, BLOOD_TYPES, SCAN_TYPES } from '../services/testSuggestions';
import { matchesTest, SEARCH_ABOVE } from '../services/matchTest';
import { useVisiblePolling } from '../services/useVisiblePolling';
import BookingNoticePicker from './BookingNoticePicker';
import BookingWindowPicker from './BookingWindowPicker';
import WalkInForm from './WalkInForm';
import BookingHistory from './BookingHistory';
import TvLinkCard from './TvLinkCard';
import SendBookingLink from './SendBookingLink';
import ScanImport, { importSummary } from './ScanImport';
import ScanBulkEdit, { bulkEditSummary, bulkDeleteSummary, postInBatches } from './ScanBulkEdit';
import { providerLabel } from '../services/providerLabel';
import { formatDelay } from '../services/formatDelay';
import { tenDigitMobile } from '../services/phone';
import StaffRescheduleModal from '../componets/StaffRescheduleModal';

// Icon stylesheet, pulled in dynamically so its ~14 kB gzip stays out of the
// bundle every patient downloads. See the longer note in Hprofile.js.
import("bootstrap-icons/font/bootstrap-icons.css");

const DEFAULT_SLOTS = [
  "12:00 AM","12:30 AM","01:00 AM","01:30 AM","02:00 AM","02:30 AM",
  "03:00 AM","03:30 AM","04:00 AM","04:30 AM","05:00 AM","05:30 AM",
  "06:00 AM","06:30 AM","07:00 AM","07:30 AM","08:00 AM","08:30 AM",
  "09:00 AM","09:30 AM","10:00 AM","10:30 AM","11:00 AM","11:30 AM",
  "12:00 PM","12:30 PM","01:00 PM","01:30 PM","02:00 PM","02:30 PM",
  "03:00 PM","03:30 PM","04:00 PM","04:30 PM","05:00 PM","05:30 PM",
  "06:00 PM","06:30 PM","07:00 PM","07:30 PM","08:00 PM","08:30 PM",
  "09:00 PM","09:30 PM","10:00 PM","10:30 PM","11:00 PM","11:30 PM",
];

// `label` is plain text and `icon` a Bootstrap Icons class, kept apart so the
// label can still be a React key.
const SLOT_SECTIONS = [
  { label: "Late Night / Early Morning", icon: "bi-moon",       slots: DEFAULT_SLOTS.slice(0, 12) },
  { label: "Morning",                    icon: "bi-sunrise",    slots: DEFAULT_SLOTS.slice(12, 24) },
  { label: "Afternoon",                  icon: "bi-sun",        slots: DEFAULT_SLOTS.slice(24, 32) },
  { label: "Evening",                    icon: "bi-sunset",     slots: DEFAULT_SLOTS.slice(32, 40) },
  { label: "Night",                      icon: "bi-moon-stars", slots: DEFAULT_SLOTS.slice(40, 48) },
];

const DAYS_OF_WEEK = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

// One-tap hours for the slot picker. `to` is the LAST start time, so
// "9 AM – 9 PM" ends at 08:30 PM: 9 PM is closing time, not a slot.
const SLOT_PRESETS = [
  { label: "9 AM – 9 PM", from: "09:00 AM", to: "08:30 PM" },
  { label: "9 AM – 1 PM", from: "09:00 AM", to: "12:30 PM" },
  { label: "9 AM – 6 PM", from: "09:00 AM", to: "05:30 PM" },
  { label: "6 PM – 9 PM", from: "06:00 PM", to: "08:30 PM" },
];
const presetSlots = ({ from, to }) =>
  DEFAULT_SLOTS.slice(DEFAULT_SLOTS.indexOf(from), DEFAULT_SLOTS.indexOf(to) + 1);

// Mirrors backend/tokenwalla/utils.py — a mobile is the only thing WhatsApp can
// reach; a landline is a call-us number for clinics that have nothing else.
const MOBILE_RE   = /^[6-9][0-9]{9}$/;
const LANDLINE_RE = /^0[1-9][0-9]{1,3}[- ]?[0-9]{6,8}$/;

const EMPTY_DOCTOR = {
  name: "", specialization: "", keywords: "", experience: "",
  mobile: "", landline: "", whatsapp_number: "",
  available: true, fee: "", slots: [], days: [], max_per_slot: 10,
  booking_cutoff_hours: "",   // "" = use the platform default (2h)
  max_days_ahead: "",         // "" = no limit (the full 7-day strip)
  priority_fee: "", priority_per_slot: 2,   // "" / 0 = no priority booking
  instructions: "",
};

const EMPTY_ERRORS = {
  name: "", specialization: "", mobile: "", landline: "", whatsapp_number: "",
  experience: "", fee: "", max_per_slot: "", slots: "", days: "",
};

const validate = (formData) => {
  const errors = { ...EMPTY_ERRORS };
  let valid = true;
  if (!formData.name.trim()) { errors.name = "Doctor name is required"; valid = false; }
  else if (formData.name.trim().length < 2) { errors.name = "Name must be at least 2 characters"; valid = false; }
  if (!formData.specialization.trim()) { errors.specialization = "Specialization is required"; valid = false; }
  const mobile   = formData.mobile.trim();
  const landline = formData.landline.trim();
  if (mobile && !MOBILE_RE.test(mobile)) { errors.mobile = "Enter a valid 10-digit Indian mobile number"; valid = false; }
  if (landline && !LANDLINE_RE.test(landline)) { errors.landline = "Enter a valid landline with the STD code, e.g. 08812-234567"; valid = false; }
  if (!mobile && !landline) { errors.mobile = "Enter a mobile number or a landline"; valid = false; }
  // Optional — blank means the doctor isn't WhatsApped about bookings. A typo is
  // silent in production (nothing ever arrives), so catch it here.
  const whatsapp = formData.whatsapp_number.trim();
  if (whatsapp && !MOBILE_RE.test(whatsapp)) { errors.whatsapp_number = "Enter a valid 10-digit Indian mobile number"; valid = false; }
  if (formData.experience !== "" && (isNaN(formData.experience) || Number(formData.experience) < 0))
    { errors.experience = "Experience must be a positive number"; valid = false; }
  if (formData.fee !== "" && (isNaN(formData.fee) || Number(formData.fee) < 0))
    { errors.fee = "Fee must be a positive number"; valid = false; }
  if (formData.max_per_slot !== "" && (isNaN(formData.max_per_slot) || Number(formData.max_per_slot) < 1))
    { errors.max_per_slot = "Must be at least 1 patient per slot"; valid = false; }
  // No slot requirement on purpose: a single-doctor clinic that runs on walk-ins
  // cannot promise a time. Zero slots lists the doctor without online booking —
  // patients see the hospital's hours and call. Days still matter (which days
  // the doctor sits at all), so they stay required.
  if (formData.days.length === 0) { errors.days = "Select at least one available day"; valid = false; }
  return { errors, valid };
};

// The dashboard's tabs, as ?tab= values. Anything else (or none) is the queue.
const DASH_TABS = ["queue", "doctors", "payments", "history", "scanner"];

// Who the appointment is FOR — the beneficiary when it was booked for someone
// else — with the booking account underneath. The queue showed the account
// holder's name, so reception called out "Ravi" for Ravi's mother (audit
// HD-3), while the QR scanner for the same token said her name.
function PatientName({ b }) {
  return (
    <>
      <div className="fw-semibold">{b.patient_name || b.user_name || "Patient"}{b.patient_age != null && <span className="text-muted fw-normal small">, {b.patient_age} yrs</span>}</div>
      {b.is_for_other && b.user_name && (
        <div className="small text-muted"><i className="bi bi-person me-1" />Booked by {b.user_name}</div>
      )}
    </>
  );
}

const Hdashboard = () => {
  const navigate = useNavigate();

  const [hospital,             setHospital]             = useState(null);
  // The tab lives in the URL (?tab=scanner) so the navbar's Scanner button can
  // open it — including while already on this page, where only the query
  // string changes. Tab clicks here replace the entry, as before: no history.
  const [searchParams, setSearchParams] = useSearchParams();
  const activeTab = DASH_TABS.includes(searchParams.get("tab")) ? searchParams.get("tab") : "queue";
  const setActiveTab = (key) => setSearchParams(key === "queue" ? {} : { tab: key }, { replace: true });
  const deskStaff = useDeskStaff(hospital?.id, activeTab);
  // Which day's bookings the queue shows. The queue endpoint returns bookings
  // from ALL dates mixed together, so staff need to split them by day.
  const [dayFilter,            setDayFilter]            = useState("today");
  const [tokenDetail,          setTokenDetail]          = useState(null);
  // Documents already shared on the booking open in the token modal. Fetched
  // there and nowhere else: one request when a receptionist actually asks,
  // instead of one per row on a queue that polls every 15s.
  const [tokenDocs,            setTokenDocs]            = useState([]);
  const [rescheduling,         setRescheduling]         = useState(null);
  const [queue,                setQueue]                = useState({ waiting: [], onHold: [], inProgress: [], completed: [] });
  const [doctors,              setDoctors]              = useState([]);
  const [scans,                setScans]                = useState([]);
  const [scanForm,             setScanForm]             = useState(null);   // null = closed
  const [scanSaving,           setScanSaving]           = useState(false);
  const [scanQuery,            setScanQuery]            = useState('');
  const [scanImportOpen,       setScanImportOpen]       = useState(false);
  // Select mode on the tests list: ticked ids, and which bulk step is open.
  const [selecting,            setSelecting]            = useState(false);
  const [picked,               setPicked]               = useState([]);
  const [bulkEditOpen,         setBulkEditOpen]         = useState(false);
  const [confirmIds,           setConfirmIds]           = useState(null);    // ids the delete prompt was opened for
  const [bulkBusy,             setBulkBusy]             = useState(false);
  const [deskToken,            setDeskToken]            = useState(undefined);   // PIN token: opens "My earnings" only
  const [pickFor,              setPickFor]              = useState(null);        // the booking whose Complete waits on "who handled it"
  const [pickBusy,             setPickBusy]             = useState(false);
  const [mainDeskName,         setMainDeskName]         = useState("");   // the payee's name, from the queue response
  const [namedOnly,            setNamedOnly]            = useState(false);  // STAFF_NAMED_ONLY: no "main desk" (ROADMAP 85b)
  const [walkInEnabled,        setWalkInEnabled]        = useState(false); // WALK_IN_ENABLED, from the queue response
  const [pickBar,              setPickBar]              = useState(null);  // {id, msg, staffId, canChange}: the 10 s "Change" bar
  const [changing,             setChanging]             = useState(false);
  const [showDone,             setShowDone]             = useState(false);   // Completed starts closed
  const [uploadingFor,         setUploadingFor]         = useState(null);
  const [loading,              setLoading]              = useState(false);
  const [showForm,             setShowForm]             = useState(false);
  const [editDoctor,           setEditDoctor]           = useState(null);
  const [formData,             setFormData]             = useState(EMPTY_DOCTOR);
  const [errors,               setErrors]               = useState(EMPTY_ERRORS);
  const [doctorImage,          setDoctorImage]          = useState(null);
  const [hospitalImage,        setHospitalImage]        = useState(null);
  const [doctorImagePreview,   setDoctorImagePreview]   = useState(null);
  const [hospitalImagePreview, setHospitalImagePreview] = useState(null);
  const [submitting,           setSubmitting]           = useState(false);
  const [toggling,             setToggling]             = useState(new Set());
  const [delaySaving,          setDelaySaving]          = useState(new Set());
  const [delayDraft,           setDelayDraft]           = useState({});
  const [leaveFor,             setLeaveFor]             = useState(null);   // doctor the "On leave" modal is open for
  const [leaveDate,            setLeaveDate]            = useState("");
  const [leaveReason,          setLeaveReason]          = useState("");
  const [leaveSaving,          setLeaveSaving]          = useState(false);
  const [toast,                setToast]                = useState(null);

  const showToast = (msg, type = "success", ms = 3000) => {
    setToast({ msg, type });
    setTimeout(() => setToast(null), ms);
  };

  // ── Auth check ──────────────────────────────────────────────────────────────
  useEffect(() => {
    const token   = localStorage.getItem("access");
    const userRaw = localStorage.getItem("user");
    if (!token || !userRaw) { navigate("/Hlogin"); return; }
    try {
      const user = JSON.parse(userRaw);
      if (user.role !== "hospital") { navigate("/Hlogin"); return; }
      if (!user.hospital) { navigate("/Hlogin"); return; }
      setHospital(user.hospital);
    } catch { navigate("/Hlogin"); }
  }, [navigate]);

  // ── Load Queue ──────────────────────────────────────────────────────────────
  const loadQueue = async () => {
    if (!hospital) return;
    try {
      const { data } = await API.get(`/bookings/queue/${hospital.id}/`);
      setMainDeskName(data.main_desk_name || "");
      setNamedOnly(data.staff_named_only === true);
      setWalkInEnabled(data.walk_in_enabled === true);
      setQueue({
        waiting:    data.waiting    || [],
        onHold:     data.onHold     || [],
        inProgress: data.inProgress || [],
        completed:  data.completed  || [],
      });
    } catch (err) {
      console.warn("Queue load failed:", err?.response?.status, err?.response?.data);
    }
  };

  // ── Load Doctors ────────────────────────────────────────────────────────────
  const loadDoctors = async () => {
    if (!hospital) return;
    setLoading(true);
    try {
      const { data } = await API.get(`/doctors/?hospital=${hospital.id}`);
      setDoctors(Array.isArray(data) ? data : data?.results || []);
    } catch {
      console.warn("Doctors load failed");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (!hospital) return;
    loadQueue();
    loadDoctors();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [hospital]);

  // What this account SELLS, from the login payload. Falls back to the segment
  // its `kind` implies, so a session opened against an older backend — which
  // sends no `segments` — behaves exactly as it did before capabilities.
  const KIND_TO_SEGMENT = { HOSPITAL: 'CONSULT', SCAN_CENTER: 'SCAN', BLOOD_CENTER: 'BLOOD' };
  const segments = Array.isArray(hospital?.segments) && hospital.segments.length
    ? hospital.segments
    : [KIND_TO_SEGMENT[hospital?.kind] || 'CONSULT'];

  const sellsConsults = segments.includes('CONSULT');
  const sellsScans    = segments.includes('SCAN');
  const sellsBlood    = segments.includes('BLOOD');

  // SCAN and BLOOD collapse into ONE switcher entry: a Scan row carries no
  // segment of its own, so splitting them here would show the same rows twice.
  // The patient-facing lists still tell them apart — that is answered on the
  // server from the capabilities — and this is only about editing the price list.
  const scanLabel = sellsScans && sellsBlood ? 'Scans & Tests'
                  : sellsBlood               ? 'Tests'
                  : 'Scans';
  const providerTabs = [
    ...(sellsConsults ? [{ key: 'CONSULT', label: 'Doctors', icon: 'bi-person-badge' }] : []),
    ...(sellsScans || sellsBlood
      ? [{ key: 'SERVICES', label: scanLabel,
           icon: sellsBlood && !sellsScans ? 'bi-droplet' : 'bi-clipboard2-pulse' }]
      : []),
  ];
  const [segTab, setSegTab] = useState(providerTabs[0]?.key || 'CONSULT');
  // Never leave the switcher pointing at something no longer sold.
  const seg = providerTabs.some(t => t.key === segTab)
    ? segTab : (providerTabs[0]?.key || 'CONSULT');

  const isCentre = seg !== 'CONSULT';     // this tab manages Scans, not Doctors
  const isHybrid = providerTabs.length > 1;
  // Blood-only accounts say "test"; anyone selling scans at all says "scan".
  const unit = sellsBlood && !sellsScans
    ? { one: 'test', many: 'Tests', icon: 'bi-droplet',
        eg: 'e.g. Complete Blood Count', egType: 'Blood Test',
        egPrep: 'e.g. 12 hours fasting. Water is fine.',
        egWords: 'e.g. sugar, diabetes, glucose' }
    : { one: 'scan', many: 'Scans', icon: 'bi-clipboard2-pulse',
        eg: 'e.g. MRI Brain', egType: 'MRI',
        egPrep: 'e.g. Do not eat for 8 hours. Remove all metal objects.',
        egWords: 'e.g. brain scan, head, headache' };
  const Unit = unit.one[0].toUpperCase() + unit.one.slice(1);
  const shownScans = scans.filter(sc => matchesTest(sc, scanQuery));

  // Quick picks follow what the account sells; a hybrid centre gets both lists.
  const nameOptions = [...(sellsBlood ? BLOOD_NAMES : []), ...(sellsScans ? SCAN_NAMES : [])];
  const typeOptions = [...(sellsBlood ? BLOOD_TYPES : []), ...(sellsScans ? SCAN_TYPES : [])];

  // Slots/days toggle exactly like the doctor form's. Kept in grid order so the
  // patient page lists them by time, not by the order they were tapped; a slot
  // saved off the 30-minute grid (09:15 AM) sorts last and stays untouched.
  const slotRank = (s) => { const i = DEFAULT_SLOTS.indexOf(s); return i < 0 ? DEFAULT_SLOTS.length : i; };
  const toggleScanSlot = (slot) => setScanForm(f => ({
    ...f,
    slots: (f.slots.includes(slot) ? f.slots.filter(s => s !== slot) : [...f.slots, slot])
      .sort((a, b) => slotRank(a) - slotRank(b)),
  }));
  const toggleScanDay = (day) => setScanForm(f => ({
    ...f,
    days: f.days.includes(day) ? f.days.filter(d => d !== day) : [...f.days, day],
  }));
  const offGridSlots = (scanForm?.slots || []).filter(s => !DEFAULT_SLOTS.includes(s));

  const fetchScans = async () => {
    if (!hospital?.id) return;
    try {
      const { data } = await API.get('/scans/', { params: { center: hospital.id } });
      setScans(Array.isArray(data) ? data : (data.results || []));
    } catch {
      setScans([]);
    }
  };

  useEffect(() => {
    if ((sellsScans || sellsBlood) && activeTab === 'doctors') fetchScans();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isCentre, activeTab, hospital?.id]);

  const endSelecting = () => {
    setSelecting(false); setPicked([]); setBulkEditOpen(false); setConfirmIds(null);
  };

  // Leaving the tab unmounts the card and would bring it back open but empty.
  useEffect(() => {
    setScanImportOpen(false);
    endSelecting();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeTab, seg]);

  // Esc backs out one step at a time: delete prompt, then edit panel, then the mode.
  useEffect(() => {
    if (!selecting) return undefined;
    const onKey = (e) => {
      if (e.key !== 'Escape') return;
      if (confirmIds) setConfirmIds(null);
      else if (bulkEditOpen) setBulkEditOpen(false);
      else endSelecting();
    };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selecting, confirmIds, bulkEditOpen]);

  // Only what is on screen is acted on: a test ticked and then filtered out by
  // the search box is not edited or deleted behind the user's back.
  const pickedScans = shownScans.filter(sc => picked.includes(sc.id));
  const allShownPicked = shownScans.length > 0 && pickedScans.length === shownScans.length;
  const togglePick = (id) => setPicked(p => (p.includes(id) ? p.filter(x => x !== id) : [...p, id]));
  const toggleAllPicked = () => setPicked(p => (allShownPicked
    ? p.filter(id => !shownScans.some(sc => sc.id === id))
    : [...new Set([...p, ...shownScans.map(sc => sc.id)])]));

  const startSelecting = () => { setScanForm(null); setScanImportOpen(false); setSelecting(true); };

  const onBulkEdited = async (result, failure) => {
    await fetchScans();
    endSelecting();
    if (failure) showToast(failure, 'error', 10000);
    else showToast(bulkEditSummary(result, unit), 'success');
  };

  const bulkDelete = async () => {
    setBulkBusy(true);
    try {
      // The ids the prompt named, not whatever is ticked by now.
      const data = await postInBatches('/scans/bulk-delete/', 'ids', confirmIds);
      await fetchScans();
      endSelecting();
      showToast(bulkDeleteSummary(data, unit), 'success', 8000);
    } catch (err) {
      const msg = err?.response?.data?.message || `Could not delete the ${unit.many.toLowerCase()}.`;
      if (err.doneCount) {
        // Some are already gone: reload the list and leave select mode rather
        // than offer the same ids again.
        await fetchScans();
        endSelecting();
        showToast(`${msg} Only the first ${err.doneCount} of ${confirmIds.length} were deleted or hidden.`, 'error', 10000);
      } else {
        setConfirmIds(null);
        showToast(msg, 'error');
      }
    } finally {
      setBulkBusy(false);
    }
  };

  const onScanImported = async (result) => {
    setScanImportOpen(false);
    await fetchScans();
    // Long enough to read: its last sentence is the only hint that the new
    // tests cannot be booked online until slots are added.
    showToast(importSummary(result, unit), "success", 10000);
  };

  // The picked File, if the centre chose one this session. Null means "leave
  // whatever is already on the server" — clearing it is not offered, because a
  // scan with no photo is the normal state and the row simply omits it.
  const [scanPhoto, setScanPhoto] = useState(null);

  const saveScan = async (e) => {
    e.preventDefault();
    if (!scanForm) return;
    setScanSaving(true);
    const payload = {
      center: hospital.id,
      name: (scanForm.name || '').trim(),
      modality: (scanForm.modality || '').trim(),
      keywords: (scanForm.keywords || '').trim(),
      price: Number(scanForm.price) || 0,
      duration_minutes: Number(scanForm.duration_minutes) || 15,
      max_per_slot: Number(scanForm.max_per_slot) || 1,
      // null, not omitted: clearing the box must reset the override.
      booking_cutoff_hours: String(scanForm.booking_cutoff_hours ?? "").trim() === ""
        ? null
        : Number(scanForm.booking_cutoff_hours),
      max_days_ahead: String(scanForm.max_days_ahead ?? "").trim() === ""
        ? null
        : Number(scanForm.max_days_ahead),
      prep_instructions: scanForm.prep_instructions || '',
      available: scanForm.available !== false,
      payment_collection_mode:
        scanForm.payment_collection_mode === 'FULL' ? 'FULL' : 'SERVICE_ONLY',
      slots: scanForm.slots || [],
      days:  scanForm.days  || [],
    };
    try {
      // JSON unless a new photo was picked. Only then multipart: a JSON body
      // cannot carry a file, and sending every save as multipart would turn the
      // slots/days arrays into strings the serializer has to guess at.
      let body = payload;
      let config;
      if (scanPhoto) {
        const fd = new FormData();
        Object.entries(payload).forEach(([k, v]) => {
          if (v === null || v === undefined) { fd.append(k, ''); return; }
          // One entry per key, so DRF's ListField reads a real list back.
          if (Array.isArray(v)) { v.forEach(item => fd.append(k, String(item))); return; }
          fd.append(k, String(v));
        });
        fd.append('image', scanPhoto);
        body = fd;
        config = { headers: { 'Content-Type': 'multipart/form-data' } };
      }
      if (scanForm.id) await API.patch(`/scans/${scanForm.id}/`, body, config);
      else             await API.post('/scans/', body, config);
      setScanPhoto(null);
      setScanForm(null);
      await fetchScans();
      setToast({ type: 'success', msg: scanForm.id ? 'Scan updated' : 'Scan added' });
    } catch (err) {
      // Create wraps serializer errors in {errors}; an update returns them bare.
      const data = err?.response?.data;
      const errs = data?.errors || (data && typeof data === 'object' && !data.message ? data : null);
      setToast({
        type: 'error',
        msg: errs ? Object.values(errs).flat().join(' ') : 'Could not save the scan.',
      });
    } finally {
      setScanSaving(false);
    }
  };

  // Share a file against a booking. The patient is notified
  // by the server (push now, WhatsApp once the template is approved); this
  // screen never sees the file again — reports are served only through the
  // ownership-checked download endpoint.
  const uploadReport = async (booking, file) => {
    if (!file) return;
    setUploadingFor(booking.id);
    const fd = new FormData();
    fd.append('file', file);
    fd.append('title', `${booking.doctor_name || booking.provider_name || 'Report'} — ${file.name}`);
    try {
      await API.post(`/bookings/${booking.id}/reports/`, fd, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setToast({ type: 'success', msg: 'Document shared — the patient has been notified.' });
      if (tokenDetail?.id === booking.id) loadDocs(booking.id);
    } catch (err) {
      setToast({
        type: 'error',
        msg: err?.response?.data?.message || 'Could not share the document.',
      });
    } finally {
      setUploadingFor(null);
    }
  };

  const loadDocs = (bookingId) =>
    API.get(`/bookings/${bookingId}/reports/`)
      .then(({ data }) => setTokenDocs(Array.isArray(data) ? data : []))
      .catch(() => setTokenDocs([]));

  const removeDoc = async (bookingId, doc) => {
    if (!window.confirm(`Remove "${doc.title || 'this document'}" from the patient's records?`)) return;
    try {
      await API.delete(`/bookings/${bookingId}/reports/${doc.id}/`);
      await loadDocs(bookingId);
      setToast({ type: 'success', msg: 'Document removed.' });
    } catch {
      setToast({ type: 'error', msg: 'Could not remove the document.' });
    }
  };

  const deleteScan = async (scan) => {
    if (!window.confirm(`Remove "${scan.name}" from your list?`)) return;
    try {
      await API.delete(`/scans/${scan.id}/`);
      await fetchScans();
      setToast({ type: 'success', msg: 'Scan removed' });
    } catch {
      setToast({ type: 'error', msg: 'Could not remove the scan.' });
    }
  };

  // Poll the queue only while the tab is actually being looked at. A reception
  // desk leaves this dashboard open all day behind other windows; a plain
  // setInterval kept hitting /bookings/queue/:id/ every 10s regardless, and
  // polling — not bookings — is the dominant load (CAPACITY.md §2).
  // The hook keeps its own ref to the callback, so passing a fresh function
  // each render doesn't restart the timer.
  useVisiblePolling(loadQueue, 10000, !!hospital);

  // ── Queue Actions ───────────────────────────────────────────────────────────
  const handleCall     = async (id) => {
    try { await API.patch(`/bookings/call/${id}/`);     loadQueue(); }
    catch (err) { showToast(err?.response?.data?.message || "Failed to call patient", "error"); }
  };
  // With desk staff, Complete first asks who handled the patient (ROADMAP 71)
  // and the ₹7 goes to them; with none, it completes straight away and the
  // main desk is credited, as before.
  const sendComplete = async (id, body) => {
    try {
      const { data } = await (body ? API.patch(`/bookings/complete/${id}/`, body) : API.patch(`/bookings/complete/${id}/`));
      loadQueue();
      if (body) setPickBar({ id, msg: staffTodayMessage(data?.staff_today), today: data?.staff_today || null, staffId: body.staff_id, canChange: true });
      return true;
    } catch (err) {
      showToast(err?.response?.data?.message || "Failed to complete booking", "error");
      return false;
    }
  };
  const handleComplete = (id) => {
    const b = queue.inProgress.find((x) => x.id === id) || queue.waiting.find((x) => x.id === id);
    // Ask only when it can earn and nobody was picked at the scan (71b);
    // otherwise the server keeps the scan's pick.
    if (deskStaff.length > 0 && b?.earns_incentive && !b.staff_picked) setPickFor(b);
    else sendComplete(id);
  };
  const completePicked = async (staffId) => {
    setPickBusy(true);
    const ok = await sendComplete(pickFor.id, { staff_id: staffId });
    setPickBusy(false);
    if (ok) setPickFor(null);
  };
  // The bar after a pick lives 10 s (not while the picker is open); unmount clears it.
  useEffect(() => {
    if (!pickBar || changing) return undefined;
    const t = setTimeout(() => setPickBar(null), 10000);
    return () => clearTimeout(t);
  }, [pickBar, changing]);
  const changePicked = async (staffId) => {
    setPickBusy(true);
    const r = await changeHandledBy(pickBar.id, staffId);
    setPickBusy(false);
    setChanging(false);
    if (r.ok) loadQueue();
    setPickBar(r.ok ? { ...pickBar, msg: r.msg, today: r.today, staffId } : { ...pickBar, msg: r.msg, canChange: !r.tooLate, isError: true });
  };
  // Skip a patient who isn't ready without cancelling them. The same endpoint
  // toggles: waiting → held (hold), held → waiting (resume).
  // Say which way, and one request per patient at a time. The endpoint is a
  // toggle, so a second tap reversed the first (audit HD-4): the patient was
  // told they were on hold and stayed in the queue, or was re-held. With
  // `action` the server 409s a repeat instead; the ref stops a same-render
  // double tap from sending it at all.
  const holdingRef = useRef(new Set());
  const [holding, setHolding] = useState(() => new Set());
  const handleHold    = async (id, action) => {
    if (holdingRef.current.has(id)) return;
    holdingRef.current.add(id);
    setHolding(new Set(holdingRef.current));
    try { await API.patch(`/bookings/hold/${id}/`, { action }); }
    catch (err) { showToast(err?.response?.data?.message || "Failed to update hold status", "error"); }
    finally {
      holdingRef.current.delete(id);
      setHolding(new Set(holdingRef.current));
      loadQueue();   // a 409 means it already moved; show where it is now
    }
  };
  // Patient never turned up — drops them from the queue (can't be undone here).
  const handleNoShow  = async (id) => {
    if (!window.confirm("Mark this patient as no-show?\nThey will be removed from the queue.")) return;
    try {
      await API.patch(`/bookings/no-show/${id}/`);
      setTokenDetail(null);
      loadQueue();
      showToast("Marked as no-show.");
    } catch (err) { showToast(err?.response?.data?.message || "Failed to mark no-show", "error"); }
  };
  // A token the desk added by mistake: quietly cancelled, nobody is messaged and
  // no no-show is recorded. The server decides who may (`can_remove`) and says why not.
  const handleRemove  = async (id) => {
    if (!window.confirm("Remove this token?\nUse this only if it was added by mistake. The patient gets no message.")) return;
    try {
      await API.patch(`/bookings/remove/${id}/`);
      setTokenDetail(null);
      loadQueue();
      showToast("Token removed.");
    } catch (err) { showToast(err?.response?.data?.message || "Could not remove the token.", "error"); }
  };

  // ── Toggle Availability ─────────────────────────────────────────────────────
  const toggleAvailability = async (doctor) => {
    const newVal = !doctor.available;
    const docId  = doctor.id;

    setDoctors(prev => prev.map(d => d.id === docId ? { ...d, available: newVal } : d));
    setToggling(prev => new Set(prev).add(docId));

    try {
      const { data } = await API.patch(
        `/doctors/${docId}/`,
        { available: newVal },
        { headers: { "Content-Type": "application/json" } }
      );
      setDoctors(prev => prev.map(d => d.id === docId ? { ...d, ...data } : d));
      showToast(`${doctor.name} is now ${newVal ? "available" : "unavailable"}`);
    } catch (err) {
      setDoctors(prev => prev.map(d => d.id === docId ? { ...d, available: !newVal } : d));
      showToast(err?.response?.data?.message || "Failed to update availability.", "error");
    } finally {
      setToggling(prev => { const s = new Set(prev); s.delete(docId); return s; });
    }
  };

  // ── Doctor Running Late ──────────────────────────────────────────────────────
  // A timer, not presets: any 5-minute step up to 3 hours (doctors/views.py
  // DELAY_MAX_MINUTES / DELAY_STEP_MINUTES). The draft is what the staff member
  // has dialled in but not yet sent; nothing reaches a patient until Notify.
  const DELAY_MAX = 180, DELAY_STEP = 5, DELAY_DEFAULT = 15;
  const DELAY_REASONS = [
    ["surgery", "In surgery"],
    ["emergency", "Attending an emergency"],
    ["on_the_way", "On the way to the hospital"],
  ];
  const draftFor = (doc, drafts = delayDraft) =>
    ({ minutes: doc.running_delay_minutes || DELAY_DEFAULT, reason: "", ...drafts[doc.id] });
  const patchDraft = (doc, patch) =>
    setDelayDraft(p => ({ ...p, [doc.id]: { ...draftFor(doc, p), ...patch } }));
  const stepDraft = (doc, by) => patchDraft(doc, {
    minutes: Math.min(DELAY_MAX, Math.max(DELAY_STEP, draftFor(doc).minutes + by)),
  });

  // Shared tail of set-delay / arrived: reflect the server's flag, drop the
  // draft when the delay is gone so the next one starts from the default.
  const applyDelayResult = (docId, minutes) => {
    setDoctors(prev => prev.map(d => d.id === docId ? { ...d, running_delay_minutes: minutes } : d));
    if (!minutes) setDelayDraft(({ [docId]: _drop, ...rest }) => rest);
  };

  const withDelaySaving = async (docId, fn) => {
    setDelaySaving(prev => new Set(prev).add(docId));
    try {
      await fn();
    } catch (err) {
      showToast(err?.response?.data?.message || "Failed to update delay.", "error");
    } finally {
      setDelaySaving(prev => { const s = new Set(prev); s.delete(docId); return s; });
    }
  };

  const setDoctorDelay = (doctor, minutes, reason = "") => withDelaySaving(doctor.id, async () => {
    const { data } = await API.post(`/doctors/${doctor.id}/set-delay/`,
      { delay_minutes: minutes, ...(reason && { reason }) });
    applyDelayResult(doctor.id, data.running_delay_minutes);
    const label = providerLabel(doctor.name, 'DOCTOR');
    showToast(
      minutes > 0
        ? `${label} marked ${formatDelay(minutes)} late. ${data.notified_count} patients notified.`
        : `${label}'s delay cleared.`
    );
  });

  // One closed day (ROADMAP 61). The server notifies the patients booked that
  // day; the reason is optional and shown to them.
  const openLeave = (doctor) => { setLeaveFor(doctor); setLeaveDate(""); setLeaveReason(""); };
  const saveLeave = async () => {
    setLeaveSaving(true);
    try {
      const { data } = await API.post(`/doctors/${leaveFor.id}/leave/`,
        { date: leaveDate, reason: leaveReason.trim() });
      setDoctors(prev => prev.map(d => d.id === leaveFor.id ? {
        ...d,
        leave_dates: [...(d.leave_dates || []).filter(l => l.date !== data.date), { date: data.date, reason: data.reason }]
          .sort((a, b) => a.date.localeCompare(b.date)),
      } : d));
      setLeaveFor(null);
      showToast(data.affected > 0
        ? `${data.affected} patient${data.affected === 1 ? "" : "s"} notified`
        : "Leave saved. No patients were booked that day.");
    } catch (err) {
      showToast(err?.response?.data?.message || "Failed to save leave.", "error");
    } finally {
      setLeaveSaving(false);
    }
  };
  const removeLeave = async (doctor, date) => {
    try {
      await API.delete(`/doctors/${doctor.id}/leave/`, { params: { date } });
      setDoctors(prev => prev.map(d => d.id === doctor.id
        ? { ...d, leave_dates: (d.leave_dates || []).filter(l => l.date !== date) } : d));
      showToast("Day reopened.");
    } catch (err) {
      showToast(err?.response?.data?.message || "Failed to reopen the day.", "error");
    }
  };

  // Unlike Clear (silent, for a mistaken tap), this tells today's patients the
  // doctor is in. The server no-ops when no delay is active.
  const markDoctorArrived = (doctor) => withDelaySaving(doctor.id, async () => {
    const { data } = await API.post(`/doctors/${doctor.id}/arrived/`);
    applyDelayResult(doctor.id, 0);
    const label = providerLabel(doctor.name, 'DOCTOR');
    // Arrived is push-only (no approved WhatsApp template yet) and notified_count
    // is every confirmed booking today, walk-ins and website-only patients
    // included, so "N patients notified" would claim delivery that didn't happen.
    const n = data.notified_count;
    showToast(n > 0
      ? `${label} marked arrived. Patients with the app were notified; WhatsApp-only patients were not (${n} booked today).`
      : `${label} marked arrived.`);
  });

  // ── Image Change ────────────────────────────────────────────────────────────
  const handleImageChange = (e, type) => {
    const file = e.target.files[0];
    if (!file) return;
    if (file.size > 5 * 1024 * 1024) { showToast("Image size must be less than 5MB", "error"); return; }
    if (!file.type.startsWith("image/")) { showToast("Please select a valid image file", "error"); return; }
    const preview = URL.createObjectURL(file);
    if (type === "doctor") { setDoctorImage(file);   setDoctorImagePreview(preview); }
    else                   { setHospitalImage(file); setHospitalImagePreview(preview); }
  };

  // ── Open Forms ──────────────────────────────────────────────────────────────
  const openAddForm = () => {
    setEditDoctor(null);
    setFormData(EMPTY_DOCTOR);
    setErrors(EMPTY_ERRORS);
    setDoctorImage(null);       setDoctorImagePreview(null);
    setHospitalImage(null);     setHospitalImagePreview(null);
    setShowForm(true);
  };

  const openEditForm = (doctor) => {
    setEditDoctor(doctor);
    setFormData({
      name:           doctor.name           || "",
      specialization: doctor.specialization || "",
      keywords:       doctor.keywords       || "",
      experience:     doctor.experience     || "",
      mobile:         doctor.mobile         || "",
      landline:       doctor.landline       || "",
      // Only the owning hospital is served this field — see
      // DoctorSerializer.to_representation. Absent for anyone else.
      whatsapp_number: doctor.whatsapp_number || "",
      available:      doctor.available      ?? true,
      fee:            doctor.fee            ?? "",
      slots:          doctor.slots          || [],
      days:           doctor.days           || [],
      max_per_slot:   doctor.max_per_slot   || 10,
      booking_cutoff_hours: doctor.booking_cutoff_hours == null ? "" : String(doctor.booking_cutoff_hours),
      max_days_ahead: doctor.max_days_ahead == null ? "" : String(doctor.max_days_ahead),
      priority_fee:      doctor.priority_fee || "",
      priority_per_slot: doctor.priority_per_slot ?? 2,
      instructions:   doctor.instructions   || "",
    });
    setErrors(EMPTY_ERRORS);
    setDoctorImagePreview(doctor.image          || null);
    setHospitalImagePreview(doctor.hospital_image || null);
    setDoctorImage(null);
    setHospitalImage(null);
    setShowForm(true);
  };

  const toggleSlot = (slot) => {
    setFormData(prev => ({
      ...prev,
      slots: prev.slots.includes(slot)
        ? prev.slots.filter(s => s !== slot)
        : [...prev.slots, slot],
    }));
    if (errors.slots) setErrors(prev => ({ ...prev, slots: "" }));
  };

  const toggleDay = (day) => {
    setFormData(prev => ({
      ...prev,
      days: prev.days.includes(day)
        ? prev.days.filter(d => d !== day)
        : [...prev.days, day],
    }));
    if (errors.days) setErrors(prev => ({ ...prev, days: "" }));
  };

  const handleChange = (field, value) => {
    setFormData(prev => ({ ...prev, [field]: value }));
    if (errors[field]) setErrors(prev => ({ ...prev, [field]: "" }));
  };

  // ── Submit Doctor Form ──────────────────────────────────────────────────────
  const handleSubmit = async (e) => {
    e.preventDefault();
    const { errors: newErrors, valid } = validate(formData);
    if (!valid) { setErrors(newErrors); return; }

    setSubmitting(true);
    try {
      const fd = new FormData();
      fd.append("name",           formData.name.trim());
      fd.append("specialization", formData.specialization.trim());
      fd.append("keywords",       formData.keywords.trim());
      fd.append("experience",     Number(formData.experience)  || 0);
      fd.append("mobile",         formData.mobile.trim());
      fd.append("landline",       formData.landline.trim());
      fd.append("whatsapp_number", formData.whatsapp_number.trim());
      // Always sent, blank included, so clearing the box clears it.
      fd.append("instructions",   formData.instructions.trim());
      // Only when staff changed it here: the switch is snapshotted when the
      // form opens, so resending it let a stale form silently undo a newer
      // card toggle (audit HD-2) — making the doctor bookable again after
      // patients were told they were unavailable.
      if (!editDoctor || formData.available !== editDoctor.available) {
        fd.append("available",      formData.available);
      }
      fd.append("fee",            Number(formData.fee) || 0);
      fd.append("max_per_slot",   Number(formData.max_per_slot) || 10);
      // Send it empty when blank so DRF writes NULL. Omitting the key would
      // leave a previously-set override in place, so clearing the box would
      // appear to do nothing.
      fd.append("booking_cutoff_hours", String(formData.booking_cutoff_hours ?? "").trim());
      fd.append("max_days_ahead", String(formData.max_days_ahead ?? "").trim());   // blank clears it, as above
      fd.append("slots",          JSON.stringify(formData.slots));
      fd.append("days",           JSON.stringify(formData.days));
      // Edit only: switching priority on needs payout details, which a doctor
      // being created cannot have yet — the server refuses it either way.
      if (editDoctor) {
        fd.append("priority_fee",      Number(formData.priority_fee) || 0);
        fd.append("priority_per_slot", Number(formData.priority_per_slot) || 1);
      }

      if (!editDoctor) {
        fd.append("hospital", hospital.id);
        fd.append("city",     hospital.city || "");
      }

      if (doctorImage)   fd.append("image",          doctorImage);
      if (hospitalImage) fd.append("hospital_image", hospitalImage);

      if (editDoctor) {
        const res = await API.patch(`/doctors/${editDoctor.id}/`, fd, {
          headers: { "Content-Type": "multipart/form-data" },
        });
        // The server tells patients booked on a slot or day this save removed,
        // and says how many (`patients_told`; absent from an older server).
        const told = Number(res?.data?.patients_told) || 0;
        if (told > 0) {
          showToast(
            `Saved. ${told} patient${told === 1 ? "" : "s"} booked on the removed times ${told === 1 ? "was" : "were"} told and can move their token free.`,
            "success", 7000);   // a long sentence about patients: leave time to read it
        } else {
          showToast("Doctor updated successfully!");
        }
      } else {
        await API.post("/doctors/", fd, {
          headers: { "Content-Type": "multipart/form-data" },
        });
        showToast("Doctor added successfully!");
      }

      setShowForm(false);
      setFormData(EMPTY_DOCTOR);
      setErrors(EMPTY_ERRORS);
      setEditDoctor(null);
      setDoctorImage(null);     setDoctorImagePreview(null);
      setHospitalImage(null);   setHospitalImagePreview(null);
      loadDoctors();

    } catch (err) {
      const apiErrors = err?.response?.data?.errors;
      if (apiErrors) {
        const msg = Object.entries(apiErrors)
          .map(([field, msgs]) => `${field}: ${Array.isArray(msgs) ? msgs.join(", ") : msgs}`)
          .join("\n");
        showToast("Validation errors:\n" + msg, "error");
      } else {
        showToast(err?.response?.data?.message || "Failed to save doctor", "error");
      }
    } finally {
      setSubmitting(false);
    }
  };

  // ── Delete ──────────────────────────────────────────────────────────────────
  const handleDelete = async (id) => {
    if (!window.confirm("Delete this doctor?")) return;
    try {
      await API.delete(`/doctors/${id}/`);
      loadDoctors();
      showToast("Doctor deleted.");
    } catch (err) {
      const data = err?.response?.data;
      showToast(data?.message || data?.error || "Failed to delete doctor", "error");
    }
  };

  const logout      = () => logoutUser();

  // ── Day filtering (Today / Tomorrow / All) ──────────────────────────────────
  // Local calendar dates as "YYYY-MM-DD" to match the backend's date strings.
  const toYMD       = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  const todayYMD    = toYMD(new Date());
  const tomorrowYMD = toYMD(new Date(Date.now() + 86400000));

  const dayLabelFor = (date) => {
    if (!date) return "No date";
    if (date === todayYMD)    return "Today";
    if (date === tomorrowYMD) return "Tomorrow";
    return date;
  };
  const matchesDay  = (p) => dayFilter === "all"
    ? true
    : (p.date || "") === (dayFilter === "today" ? todayYMD : tomorrowYMD);

  const countForDay = (day) => {
    const all = [...queue.waiting, ...queue.onHold, ...queue.inProgress, ...queue.completed];
    if (day === "all") return all.length;
    const target = day === "today" ? todayYMD : tomorrowYMD;
    return all.filter(p => (p.date || "") === target).length;
  };

  const fWaiting    = queue.waiting.filter(matchesDay);
  const fOnHold     = queue.onHold.filter(matchesDay);
  const fInProgress = queue.inProgress.filter(matchesDay);
  const fCompleted  = queue.completed.filter(matchesDay);

  const FieldError  = ({ msg }) => msg
    ? <small style={{ color: '#dc3545', display: 'block', marginTop: 3 }}><i className="bi bi-exclamation-triangle me-1" />{msg}</small>
    : null;

  // Preset hours above the slot grid. `apply` gets the preset's slots and
  // decides what they replace; the two forms differ on off-grid times.
  const quickHours = (apply) => (
    <div className="mb-3">
      <small className="text-muted fw-semibold d-block mb-1">
        <i className="bi bi-lightning-charge me-1" />Quick hours
        <span className="fw-normal ms-1">(replaces the slots below)</span>
      </small>
      <div className="d-flex flex-wrap gap-2">
        {SLOT_PRESETS.map(p => (
          <button key={p.label} type="button" className="btn btn-sm btn-outline-secondary"
            onClick={() => apply(presetSlots(p))}>
            {p.label}
          </button>
        ))}
      </div>
    </div>
  );

  // Name and token share the top row of every queue card. The token sat on a
  // line of its own, and at a phone's 44px tap height it cost a whole row per
  // patient. It opens the detail popup (read it aloud, mark no-show).
  const queueHead = (p) => (
    <div className="tw-qhead">
      <div className="tw-qhead__who"><PatientName b={p} /></div>
      <button
        className="btn btn-sm btn-outline-primary py-0 px-2 tw-tokenchip"
        onClick={() => { setTokenDetail(p); setTokenDocs([]); loadDocs(p.id); }}
        title="Tap for details"
      >
        <i className="bi bi-ticket-perforated me-1" />Token: {p.day_number ?? p.token}
      </button>
    </div>
  );

  return (
    <div className="min-vh-100 bg-light tw-dash">

      {/* Toast */}
      {rescheduling && (
        <StaffRescheduleModal booking={rescheduling} onClose={() => setRescheduling(null)}
          onDone={msg => { setRescheduling(null); showToast(msg); loadQueue(); }} />
      )}
      {toast && (
        <div style={{
          position: "fixed", bottom: 28, left: "50%", transform: "translateX(-50%)",
          padding: "12px 24px", borderRadius: 12,
          background: toast.type === "error" ? "#A32D2D" : "#3B6D11",
          color: "#fff", fontSize: 14, fontWeight: 500,
          zIndex: 9999,
          // Was whiteSpace: "nowrap". The validation messages fed to this are
          // full sentences, so on a laptop they ran off both edges of the
          // viewport with the middle unreadable. Wrap and cap the width.
          maxWidth: "min(92vw, 460px)", whiteSpace: "pre-line", textAlign: "center",
          boxShadow: "0 4px 20px rgba(0,0,0,0.2)",
          animation: "fadeInToast 0.3s ease",
        }}>
          {toast.msg}
        </div>
      )}
      {pickBar && pickBar.today && !pickBar.isError && (
        <RewardCard today={pickBar.today} onChange={pickBar.canChange ? () => setChanging(true) : undefined}
                    style={{ position: "fixed", bottom: toast ? 84 : 28, left: "50%", transform: "translateX(-50%)",
                             zIndex: 9999, width: "min(92vw, 420px)" }} />
      )}
      {pickBar && !(pickBar.today && !pickBar.isError) && (
        <div role="status" style={{
          position: "fixed", bottom: toast ? 84 : 28, left: "50%", transform: "translateX(-50%)",
          padding: "10px 16px", borderRadius: 12, zIndex: 9999, display: "flex", alignItems: "center", gap: 12,
          background: pickBar.isError ? "#A32D2D" : "#3B6D11", color: "#fff", fontSize: 14, fontWeight: 500,
          maxWidth: "min(92vw, 460px)", boxShadow: "0 4px 20px rgba(0,0,0,0.2)",
        }}>
          <span>{pickBar.msg}</span>
          {pickBar.canChange && (
            <button type="button" className="btn btn-light btn-sm" onClick={() => setChanging(true)}>Change</button>
          )}
        </div>
      )}
      {changing && pickBar && (
        <DeskPicker hospitalId={hospital?.id} staff={deskStaff} mainName={mainDeskName || hospital?.incentive_name}
                    namedOnly={namedOnly} initial={pickBar.staffId ?? null} busy={pickBusy}
                    onPick={changePicked} onCancel={() => setChanging(false)} />
      )}
      {leaveFor && (
        <div role="dialog" aria-label="Doctor on leave" style={{
          position: "fixed", inset: 0, zIndex: 9998, background: "rgba(0,0,0,0.45)",
          display: "flex", alignItems: "center", justifyContent: "center", padding: 16,
        }}>
          <div className="card shadow border-0 p-4" style={{ width: "100%", maxWidth: 420 }}>
            <h6 className="fw-bold mb-3"><i className="bi bi-calendar-x me-1" />{providerLabel(leaveFor.name, 'DOCTOR')} on leave</h6>
            <label className="form-label small fw-semibold" htmlFor="hd-leave-date">Date</label>
            <input id="hd-leave-date" type="date" className="form-control mb-3"
              min={toYMD(new Date())}
              max={leaveFor.max_days_ahead != null
                ? toYMD(new Date(Date.now() + leaveFor.max_days_ahead * 86400000)) : undefined}
              value={leaveDate} onChange={e => setLeaveDate(e.target.value)} />
            <label className="form-label small fw-semibold" htmlFor="hd-leave-reason">
              Reason <span className="text-muted fw-normal">(optional)</span>
            </label>
            <input id="hd-leave-reason" type="text" className="form-control" placeholder="e.g. Out of station"
              value={leaveReason} onChange={e => setLeaveReason(e.target.value)} />
            <small className={leaveReason.length > 120 ? "text-danger" : "text-muted"}>{leaveReason.length}/120</small>
            <p className="small text-muted mt-2 mb-3">
              Patients booked that day get a WhatsApp + app alert and a free reschedule.
            </p>
            <div className="d-flex gap-2 justify-content-end">
              <button type="button" className="btn btn-sm btn-outline-secondary" onClick={() => setLeaveFor(null)} disabled={leaveSaving}>Cancel</button>
              <button type="button" className="btn btn-sm btn-warning" onClick={saveLeave}
                disabled={leaveSaving || !leaveDate || leaveReason.length > 120}>
                {leaveSaving ? "Saving…" : "Save leave"}
              </button>
            </div>
          </div>
        </div>
      )}
      <style>{`
        /* Segment switcher — a hybrid manages more than one thing from one tab.
           flex-basis + wrap rather than fixed columns, so a long label like
           "Scans & Tests" takes its own line instead of being squeezed. */
        .seg-switch { display: flex; flex-wrap: wrap; gap: 8px; }
        .seg-btn {
          display: inline-flex; align-items: center; justify-content: center;
          flex: 1 1 140px; border: 1px solid var(--gray-200,#E2E8F0); background: #fff;
          border-radius: 999px; padding: 8px 14px; font-size: 12.5px; font-weight: 700;
          color: var(--gray-500,#64748B); cursor: pointer;
        }
        .seg-btn.is-active { border-color: var(--blue-600,#1565C0); background: var(--blue-50,#EFF6FF); color: var(--blue-700,#12497F); }
        @keyframes fadeInToast{from{opacity:0;transform:translateX(-50%) translateY(8px)}to{opacity:1;transform:translateX(-50%) translateY(0)}}

        /* ── Cleaner navbar ── */
        .tw-navbar{position:sticky;top:0;z-index:1020;background:rgba(255,255,255,.85);backdrop-filter:saturate(180%) blur(8px);-webkit-backdrop-filter:saturate(180%) blur(8px);border-bottom:1px solid #eceef1}
        .tw-brand{font-weight:700;letter-spacing:-.02em;color:#185FA5;font-size:16px}
        .tw-hosp{display:inline-flex;align-items:center;gap:6px;background:#f4f6f8;color:#5b6672;font-size:13px;font-weight:500;padding:6px 13px;border-radius:999px}
        .tw-nav-btn{display:inline-flex;align-items:center;gap:5px;border:1px solid #e4e8ec;background:#fff;color:#5b6672;font-size:13px;font-weight:600;padding:7px 15px;border-radius:10px;transition:all .15s ease;cursor:pointer}
        .tw-nav-btn:hover{background:#f4f6f8;color:#212529}
        .tw-nav-btn--danger{color:#A32D2D}
        .tw-nav-btn--active{background:#eef4fb;color:#185FA5;border-color:#c9dcf0}
        .tw-nav-btn--danger:hover{background:#fdecec;border-color:#f3c9c9}

        /* ── Cleaner stat cards ── */
        .tw-stat{position:relative;background:#fff;border:1px solid #edf0f2;border-radius:16px;padding:18px 18px 16px 22px;overflow:hidden;transition:transform .15s ease,box-shadow .15s ease}
        .tw-stat:hover{transform:translateY(-2px);box-shadow:0 8px 24px rgba(16,24,40,.06)}
        .tw-stat__accent{position:absolute;left:0;top:0;bottom:0;width:4px}
        .tw-stat__label{font-size:12px;font-weight:600;letter-spacing:.04em;text-transform:uppercase;color:#8a94a1;margin:0 0 6px}
        .tw-stat__val{font-size:32px;font-weight:700;line-height:1;letter-spacing:-.02em;margin:0}

        /* ── Segmented tabs ── */
        .tw-tabs{display:inline-flex;gap:4px;background:#f1f3f5;border-radius:12px;padding:4px;flex-wrap:wrap}
        .tw-tab{border:0;background:transparent;color:#5b6672;font-size:14px;font-weight:600;padding:8px 16px;border-radius:9px;transition:all .15s ease;white-space:nowrap;cursor:pointer}
        .tw-tab:hover{color:#212529}
        .tw-tab--active{background:#fff;color:#185FA5;box-shadow:0 1px 3px rgba(16,24,40,.12)}

        /* Slot picker. Its own class rather than Bootstrap's .d-flex, so the
           mobile grid below can override it without an !important fight.
           Same for the day filter, delay presets and day picker: .d-flex is
           display:flex !important, which is why their phone grids never
           applied and the pills came out ragged. */
        .tw-slotgrid{display:flex;flex-wrap:wrap;gap:.5rem}
        .tw-dayfilter{display:flex;flex-wrap:wrap;gap:.5rem}
        .tw-daypick{display:flex;flex-wrap:wrap;gap:.5rem}
        /* Select mode on the tests list: the action bar stays on screen while
           the list scrolls under it. */
        .tw-selectbar{position:sticky;bottom:0;z-index:5;display:flex;flex-wrap:wrap;align-items:center;gap:.5rem;margin-top:1rem;padding:.75rem;background:#fff;border:1px solid #dee2e6;border-radius:12px;box-shadow:0 -4px 16px rgba(16,24,40,.12)}
        .tw-pickable{cursor:pointer}
        .tw-picked{background:#f0f6ff}
        .tw-pickbox{width:1.25rem;height:1.25rem;margin-top:.15rem}
        .tw-delaygrid{display:grid;grid-template-columns:1.6fr 1fr 1fr;gap:.25rem}
        .tw-nav-icon-sm{display:none}

        /* Queue: Waiting is the wide column and its cards flow into as many
           columns as fit; In Progress / On Hold / Completed stack beside it.
           A section with nobody in it is its header alone, so the header is
           the card's last child and must round and close itself. */
        .tw-qlist{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));column-gap:.5rem}
        .tw-q-side{display:flex;flex-direction:column;gap:1rem}
        .tw-q-side .card-header:last-child{border-radius:inherit;border-bottom:0}
        .tw-qfold{cursor:pointer}
        .tw-qfold:disabled{cursor:default}

        /* Queue card: name + token on one row; Call over Hold | Reschedule. */
        .tw-qhead{display:flex;flex-wrap:wrap;align-items:flex-start;justify-content:space-between;gap:4px 8px}
        .tw-qhead__who{min-width:0}
        .tw-qactions{display:grid;grid-template-columns:1fr 1fr;gap:.25rem;margin-top:.5rem}
        .tw-qactions__main{grid-column:1/-1}

        /* ══ MOBILE ══════════════════════════════════════════════════════════
           This screen is run one-handed at a reception desk, so the phone
           layout is the real one, not a fallback. Measured before changing
           anything: 90 tap targets under the 44px minimum (71 of them 31px),
           and the doctor form was 2262px tall with Save at the very bottom. */
        @media (max-width: 767.98px) {
          /* 1. Tap targets. Bootstrap's own sizing is desktop-mouse sized;
                44px is the documented finger minimum on iOS and Android. */
          .tw-dash .btn,
          .tw-dash .form-control,
          .tw-dash .form-select,
          .tw-dash .tw-nav-btn,
          .tw-dash .tw-tab { min-height: 44px; }
          /* The Available switch is the one control staff flip most often. */
          .tw-dash .form-switch .form-check-input { width: 52px; height: 28px; margin-top: 0; }
          .tw-dash .form-switch { display: flex; align-items: center; gap: 10px; min-height: 44px; }
          .tw-dash .btn-sm { min-height: 44px; padding-inline: 14px; }
          .tw-dash .input-group > .form-control { min-height: 44px; }

          /* 2. Tabs: one row of five, icon over label. The 2x2 grid cost
                ~130px above the queue; this is ~56px. */
          .tw-tabs { display: grid; grid-template-columns: repeat(5, 1fr); width: 100%; gap: 4px; margin-bottom: 1rem !important; }
          .tw-tab { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 2px;
                    padding: 6px 2px; font-size: 11.5px; line-height: 1.15; white-space: normal; text-align: center; }
          .tw-tab i { margin: 0 !important; font-size: 16px; }

          /* 3. Header: ONE row. It wrapped to two (~110px of a sticky bar):
                Dashboard | Scanner duplicated the tabs right below, so they
                go; Profile and Logout become icon buttons (aria-label keeps
                their names). The hospital name — which ACCOUNT this shared
                phone is logged into — gets the room, truncated. */
          .tw-navbar { padding: .5rem 1rem !important; flex-wrap: nowrap; gap: .5rem; background: rgba(255,255,255,.97); }
          .tw-nav-switch, .tw-brand, .tw-nav-label { display: none; }
          .tw-nav-icon-sm { display: inline-block; }
          .tw-nav-right { flex: 1 1 auto; min-width: 0; justify-content: flex-end; }
          .tw-hosp { display: inline-flex !important; flex: 0 1 auto; min-width: 0; max-width: none; padding: 6px 11px; font-size: 12.5px; }
          .tw-hosp span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
          .tw-nav-btn { flex: none; justify-content: center; min-width: 44px; padding: 0 10px; font-size: 17px; }
          .tw-nav-btn i { margin: 0 !important; }

          /* 4. Stat cards (the Payments tab's; the queue's own tiles are gone). */
          .tw-stat { padding: 9px 6px 8px 11px; border-radius: 12px; }
          .tw-stat__accent { width: 3px; }
          .tw-stat__label { font-size: 10px; letter-spacing: 0; text-transform: none; line-height: 1.2; min-height: 2.4em; margin-bottom: 3px; }
          .tw-stat__val { font-size: 22px; }

          /* 5. Slot picker: 48 chips at 79x31 was the worst offender on the
                page. A fixed grid gives even, thumb-sized targets. */
          .tw-slotgrid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; }
          .tw-slotgrid .btn { min-height: 44px; padding: 6px 4px; font-size: 13px; }
          .tw-selectbar .btn { min-height: 44px; }

          /* 5b. Day filter: three equal columns so it stays one row once the
                 pills are finger-sized. */
          .tw-dayfilter { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 6px; }
          .tw-dayfilter .btn { display: inline-flex; align-items: center; justify-content: center; gap: 6px; padding-inline: 4px; font-size: 13px; white-space: nowrap; }
          /* At 320px "Tomorrow" + icon + count overflowed its third and
             pushed "All" off-screen; the words alone are enough. */
          .tw-dayfilter .bi { display: none; }
          .tw-dayfilter .badge { margin: 0 !important; }

          /* 5c. Queue cards: Call | Hold on one row, Reschedule under, the token chip
                 beside the name. The sections already stack Waiting, In
                 Progress, On Hold, Completed — held patients still need
                 calling; finished ones don't. */
          .tw-qactions { grid-template-columns: 1.6fr 1fr; gap: 6px; }
          .tw-qactions__main { grid-column: auto; }
          .tw-qactions__wide { grid-column: 1 / -1; }
          .tw-qactions .btn { padding-inline: 6px; }
          .tw-dash .tw-tokenchip { min-height: 40px; display: inline-flex; align-items: center; padding: 4px 10px !important; font-size: 12.5px; }
          .tw-dash .tw-sharebtn { display: flex; align-items: center; justify-content: center; width: 100%; }
          .tw-qfold { min-height: 44px; }

          /* 5d. Running-late buttons and the form's day picker: even grids
                 instead of a ragged wrap. */
          .tw-delaygrid { display: grid; grid-template-columns: 1.6fr 1fr 1fr; gap: 6px; }
          .tw-delaygrid .btn { padding-inline: 4px; }
          .tw-daypick { display: grid; grid-template-columns: repeat(4, 1fr); gap: 6px; }

          /* 6. Save without scrolling 2,000px back down. */
          /* Bleed edge to edge of the card. The bar is a .col-12 inside a
             gutter row, so it must undo the card padding AND the row's
             negative margin, and widen itself past .row>*'s width/max-width
             of 100% — a negative margin alone left it 32px short. */
          .tw-formcard { padding: 1rem !important; }
          .tw-formactions {
            position: sticky; bottom: 0; z-index: 5;
            --tw-bleed: calc(1rem - var(--bs-gutter-x) * .5);
            width: calc(100% + 2 * var(--tw-bleed)); max-width: none;
            margin: 0 calc(-1 * var(--tw-bleed)) -1rem; padding: 12px 1rem;
            background: rgba(255,255,255,.96);
            backdrop-filter: saturate(180%) blur(8px);
            -webkit-backdrop-filter: saturate(180%) blur(8px);
            border-top: 1px solid #eceef1;
          }
          .tw-formactions .btn { width: 100%; }

          /* 7. Doctor cards: the banner ate a third of the screen each, so
                barely one card fit. Half height shows two. */
          .tw-doccard-banner { height: 64px !important; }
          .tw-doccard-banner .tw-doccard-avatar { width: 48px !important; height: 48px !important; bottom: -24px !important; }
        }
      `}</style>

      {/* Token detail popup — handy for reading the token aloud or confirming
          the patient at the counter. */}
      {tokenDetail && (
        <div
          onClick={(e) => { if (e.target === e.currentTarget) setTokenDetail(null); }}
          style={{
            position: "fixed", inset: 0, zIndex: 9998,
            background: "rgba(0,0,0,0.45)", display: "flex",
            alignItems: "center", justifyContent: "center", padding: 16,
          }}
        >
          <div className="card border-0 shadow-lg p-4" style={{ width: "100%", maxWidth: 360, borderRadius: 16 }}>
            <div className="d-flex justify-content-between align-items-start mb-3">
              <h5 className="fw-bold mb-0 text-primary"><i className="bi bi-ticket-perforated me-2" />Token {tokenDetail.day_number ?? tokenDetail.token ?? "—"}</h5>
              <button className="btn-close" onClick={() => setTokenDetail(null)} />
            </div>
            <div className="small mb-1"><span className="text-muted">Patient:</span> <strong>{tokenDetail.patient_name || tokenDetail.user_name || "Patient"}</strong></div>
            {(tokenDetail.patient_mobile || tokenDetail.user_mobile) && <div className="small mb-1"><span className="text-muted">Mobile:</span> {tokenDetail.patient_mobile || tokenDetail.user_mobile}</div>}
            {tokenDetail.is_for_other && (
              <div className="small mb-1"><span className="text-muted">Booked by:</span> {tokenDetail.user_name || "—"}{tokenDetail.user_mobile ? ` · ${tokenDetail.user_mobile}` : ""}</div>
            )}
            {tokenDetail.doctor_name && <div className="small mb-1"><span className="text-muted">Doctor:</span> {tokenDetail.doctor_name}</div>}
            {tokenDetail.slot && <div className="small mb-1"><span className="text-muted">Slot:</span> {tokenDetail.slot}</div>}
            <div className="small mb-3"><span className="text-muted">Day:</span> {dayLabelFor(tokenDetail.date)}</div>
            {tokenDocs.length > 0 && (
              <div className="mb-3">
                <div className="small text-muted mb-1">Documents shared with this patient</div>
                {tokenDocs.map(d => (
                  <div key={d.id} className="d-flex align-items-center gap-2 small border rounded px-2 py-1 mb-1">
                    <i className="bi bi-file-earmark-medical text-primary" />
                    <span className="text-truncate flex-grow-1">{d.title || 'Document'}</span>
                    <button
                      className="btn btn-sm btn-link text-danger p-0"
                      title="Remove"
                      onClick={() => removeDoc(tokenDetail.id, d)}
                    >
                      <i className="bi bi-trash" />
                    </button>
                  </div>
                ))}
              </div>
            )}
            {tokenDetail.status !== "COMPLETED" && (
              <div className="d-grid gap-2">
                <button className="btn btn-outline-danger btn-sm" onClick={() => handleNoShow(tokenDetail.id)}>
                  <i className="bi bi-slash-circle me-1" />Mark as No-show
                </button>
                {tokenDetail.can_remove && (
                  <button className="btn btn-outline-secondary btn-sm" onClick={() => handleRemove(tokenDetail.id)}>
                    <i className="bi bi-trash me-1" />Remove
                  </button>
                )}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Navbar */}
      <nav className="tw-navbar navbar px-4 py-2">
        {/* Dashboard | Scanner, where a "← Back to home" button used to send a
            hospital to the patient home page. Profile and Logout stay right. */}
        <div className="d-flex align-items-center gap-2">
          <img src="/logo.png" alt="TW" style={{ width: 32, height: 32, objectFit: "cover", borderRadius: 8 }} />
          <span className="tw-brand">TokenWalla</span>
          {[
            { key: "queue",   label: "Dashboard", icon: "bi-grid",         on: activeTab !== "scanner" },
            { key: "scanner", label: "Scanner",   icon: "bi-qr-code-scan", on: activeTab === "scanner" },
          ].map(({ key, label, icon, on }) => (
            <button
              key={key}
              type="button"
              className={`tw-nav-btn tw-nav-switch ${on ? "tw-nav-btn--active" : ""}`}
              aria-current={on ? "page" : undefined}
              onClick={() => setActiveTab(key)}
            >
              <i className={`bi ${icon}`} />{label}
            </button>
          ))}
        </div>
        <div className="tw-nav-right d-flex align-items-center gap-2 gap-md-3">
          <span className="tw-hosp" title={hospital?.name}><i className="bi bi-hospital" /> <span>{hospital?.name}</span></span>
          <button className="tw-nav-btn" onClick={() => navigate("/Hprofile")} aria-label="Profile"><i className="bi bi-person-circle me-1" /><span className="tw-nav-label">Profile</span></button>
          <button className="tw-nav-btn tw-nav-btn--danger" onClick={logout} aria-label="Logout"><i className="bi bi-box-arrow-right tw-nav-icon-sm" /><span className="tw-nav-label">Logout</span></button>
        </div>
      </nav>

      <div className="container py-4">

        {/* ── Tabs ── (The Total/Waiting/In Progress/Completed tiles that sat
            above these repeated the day pills and the queue headers below, and
            pushed the first patient down a screen.) */}
        <div className="tw-tabs mb-4">
          {[
            { key: "queue",    label: <><i className="bi bi-people me-1" />Queue</> },
            isHybrid
              ? { key: "doctors", label: <><i className="bi bi-grid me-1" />Services</> }
              : isCentre
                ? { key: "doctors", label: <><i className={`bi ${unit.icon} me-1`} />{unit.many}</> }
                : { key: "doctors", label: <><i className="bi bi-person-badge me-1" />Doctors</> },
            { key: "payments", label: <><i className="bi bi-credit-card me-1" />Payments</> },
            { key: "history",  label: <><i className="bi bi-journal-text me-1" />History</> },
            { key: "scanner",  label: <><i className="bi bi-qr-code-scan me-1" />Scanner</> },
          ].map(({ key, label }) => (
            <button
              key={key}
              className={`tw-tab ${activeTab === key ? "tw-tab--active" : ""}`}
              onClick={() => setActiveTab(key)}
            >
              {label}
            </button>
          ))}
        </div>

        {/* ── Queue Tab ── */}
        {activeTab === "queue" && (
          <>
            <DeskStaffBar hospitalId={hospital?.id} token={deskToken} onToken={setDeskToken}
                          onManage={() => { setActiveTab("payments"); setTimeout(() => document.getElementById("staff-manager")?.scrollIntoView({ behavior: "smooth" }), 400); }} />
            <UnnamedRewards hospitalId={hospital?.id} staff={deskStaff} namedOnly={namedOnly} refresh={queue.completed?.length}
                            onManage={() => { setActiveTab("payments"); setTimeout(() => document.getElementById("staff-manager")?.scrollIntoView({ behavior: "smooth" }), 400); }} />
            <StaffIncentiveCard hospitalId={hospital?.id} onOpen={() => setActiveTab("payments")} />
            {/* The waiting-room TV link, and a WhatsApp booking link for a caller (ROADMAP 104). */}
            <div className="d-flex flex-wrap">
              <TvLinkCard hospitalId={hospital?.id} showToast={showToast} />
              {sellsConsults && <SendBookingLink doctors={doctors} hospitalName={hospital?.name} />}
            </div>
            {/* Add walk-in: shown only while WALK_IN_ENABLED is on (Railway). */}
            {sellsConsults && walkInEnabled && <WalkInForm doctors={doctors} onAdded={loadQueue} />}

            {/* Day filter: Today / Tomorrow / All — the queue mixes dates, so
                split them for clarity. Each pill shows its count. */}
            <div className="mb-3 tw-dayfilter">
              {[
                { key: "today",    label: <><i className="bi bi-calendar-day me-1" />Today</> },
                { key: "tomorrow", label: <><i className="bi bi-calendar-plus me-1" />Tomorrow</> },
                { key: "all",      label: <><i className="bi bi-calendar3 me-1" />All</> },
              ].map(({ key, label }) => {
                const active = dayFilter === key;
                return (
                  <button
                    key={key}
                    className={`btn btn-sm ${active ? "btn-primary" : "btn-outline-primary"}`}
                    onClick={() => setDayFilter(key)}
                  >
                    {label}
                    <span className={`badge ms-2 ${active ? "bg-white text-primary" : "text-bg-primary"}`}>
                      {countForDay(key)}
                    </span>
                  </button>
                );
              })}
            </div>

            <div className="row g-3">
              {/* ── Waiting: the working column, so it gets the width. Cards
                  flow into as many columns as fit (.tw-qlist). ── */}
              <div className="col-lg-8 tw-q-wait">
                <div className="card border-0 shadow-sm">
                  <div className="card-header bg-warning-subtle text-warning-emphasis fw-bold">
                    <i className="bi bi-hourglass-split me-2" />Waiting ({fWaiting.length})
                  </div>
                  <div className="card-body p-2">
                    {fWaiting.length === 0 && (
                      <p className="text-muted text-center small my-3">No patients</p>
                    )}
                    <div className="tw-qlist">
                      {fWaiting.map(p => (
                        <div key={p.id} className="border rounded p-2 mb-2 bg-light">
                          {p.is_priority && (
                            <span className="badge bg-warning text-dark mb-1">
                              <i className="bi bi-star-fill me-1" />Priority — call first in slot
                            </span>
                          )}
                          {p.is_priority && p.priority_paid != null && (
                            <div className="small fw-semibold" data-testid="priority-money">
                              Priority ₹{Number(p.priority_paid)} paid online
                              {Number(p.collect_at_desk) > 0 ? ` · Collect ₹${Number(p.collect_at_desk)} at the desk` : " · Nothing to collect"}
                            </div>
                          )}
                          {p.booked_via === "self" && (
                            <span className="badge bg-info text-dark mb-1">
                              <i className="bi bi-qr-code-scan me-1" />Self check-in
                            </span>
                          )}
                          {queueHead(p)}
                          <div className="small text-muted"><i className="bi bi-telephone me-1" />{p.patient_mobile || p.user_mobile || "N/A"}</div>
                          <div className="small text-muted"><i className="bi bi-person-badge me-1" />{p.doctor_name}</div>
                          <div className="small text-muted"><i className="bi bi-clock me-1" />{p.slot}  ·  <i className="bi bi-calendar-event me-1" />{dayLabelFor(p.date)}</div>
                          {/* One grid, two layouts: Call full-width over Hold | Reschedule
                              in a desktop column; Call | Hold over Reschedule on a phone.
                              No Scan button here: the Scanner tab is right above. */}
                          <div className="tw-qactions">
                            <button className="btn btn-primary btn-sm tw-qactions__main" onClick={() => handleCall(p.id)}>
                              Call Patient
                            </button>
                            <button className="btn btn-outline-secondary btn-sm" onClick={() => handleHold(p.id, 'hold')} disabled={holding.has(p.id)} title="Skip to next patient">
                              <i className="bi bi-pause me-1" />Hold
                            </button>
                            {(p.doctor || p.scan) && (
                              <button className="btn btn-outline-secondary btn-sm tw-qactions__wide" onClick={() => setRescheduling(p)} title="Move to another day or slot">
                                <i className="bi bi-calendar-event me-1" />Reschedule
                              </button>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              </div>

              {/* The rest stack beside it, and an empty section is its header
                  and nothing else. Under 992px (a phone included) this is just
                  the next rows down, in the same order. */}
              <div className="col-lg-4 tw-q-side">
                {/* ── In Progress ── */}
                <div className="card border-0 shadow-sm">
                  <div className="card-header bg-info-subtle text-info-emphasis fw-bold">
                    <i className="bi bi-arrow-repeat me-2" />In Progress ({fInProgress.length})
                  </div>
                  {fInProgress.length > 0 && (
                    <div className="card-body p-2">
                      {fInProgress.map(p => (
                        <div key={p.id} className="border rounded p-2 mb-2 bg-light">
                          {queueHead(p)}
                          <div className="small text-muted"><i className="bi bi-person-badge me-1" />{p.doctor_name}</div>
                          <div className="small text-muted"><i className="bi bi-clock me-1" />{p.slot}  ·  <i className="bi bi-calendar-event me-1" />{dayLabelFor(p.date)}</div>
                          {p.completed_by_name && <div className="small text-success" data-testid="handled-by"><i className="bi bi-person-check me-1" />Handled by {p.completed_by_name}</div>}
                          <button className="btn btn-success btn-sm w-100 mt-2" onClick={() => handleComplete(p.id)}>
                            Mark Complete
                          </button>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {/* ── On Hold (only when someone is held) ── */}
                {fOnHold.length > 0 && (
                  <div className="card border-0 shadow-sm">
                    <div className="card-header bg-secondary-subtle text-secondary-emphasis fw-bold">
                      <i className="bi bi-pause-circle me-2" />On Hold ({fOnHold.length})
                    </div>
                    <div className="card-body p-2">
                      {fOnHold.map(p => (
                        <div key={p.id} className="border rounded p-2 mb-2 bg-light">
                          {queueHead(p)}
                          <div className="small text-muted"><i className="bi bi-person-badge me-1" />{p.doctor_name}</div>
                          <div className="small text-muted"><i className="bi bi-clock me-1" />{p.slot}  ·  <i className="bi bi-calendar-event me-1" />{dayLabelFor(p.date)}</div>
                          <button className="btn btn-outline-success btn-sm w-100 mt-2" onClick={() => handleHold(p.id, 'resume')} disabled={holding.has(p.id)}>
                            ▶ Resume
                          </button>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* ── Completed: read-only history, so it stays closed until
                    asked for. The count is on the header either way. ── */}
                <div className="card border-0 shadow-sm">
                  <button
                    type="button"
                    className="card-header bg-success-subtle text-success-emphasis fw-bold border-0 w-100 text-start d-flex justify-content-between align-items-center tw-qfold"
                    onClick={() => setShowDone(v => !v)}
                    disabled={fCompleted.length === 0}
                    aria-expanded={showDone && fCompleted.length > 0}
                  >
                    <span><i className="bi bi-check-circle me-2" />Completed ({fCompleted.length})</span>
                    {fCompleted.length > 0 && <i className={`bi ${showDone ? "bi-chevron-up" : "bi-chevron-down"}`} />}
                  </button>
                  {showDone && fCompleted.length > 0 && (
                    <div className="card-body p-2">
                      {fCompleted.map(p => (
                        <div key={p.id} className="border rounded p-2 mb-2 bg-light">
                          {queueHead(p)}
                          <div className="small text-muted"><i className="bi bi-person-badge me-1" />{p.doctor_name}</div>
                          <div className="small text-muted"><i className="bi bi-clock me-1" />{p.slot}  ·  <i className="bi bi-calendar-event me-1" />{dayLabelFor(p.date)}</div>
                          {deskStaff.length > 0 && <div className="small text-success" data-testid="completed-by"><i className="bi bi-person-check me-1" />Completed by {p.completed_by_name || (namedOnly ? "nobody named yet" : mainDeskName || "Main desk")}</div>}
                          {/* A visit doesn't end when the patient walks out: the
                              scan report, the lab result, the discharge summary
                              all come back later. Offered on every booking — a
                              hospital's discharge summary is the same object as a
                              centre's scan PDF. */}
                          <div className="mt-2">
                            <label className="btn btn-sm btn-outline-success py-0 px-2 mb-0 tw-sharebtn">
                              {uploadingFor === p.id
                                ? 'Uploading…'
                                : <><i className="bi bi-upload me-1" />Share document</>}
                              <input
                                type="file"
                                accept=".pdf,.jpg,.jpeg,.png,.webp,.heic,.heif"
                                hidden
                                disabled={uploadingFor === p.id}
                                onChange={e => {
                                  uploadReport(p, e.target.files?.[0]);
                                  e.target.value = '';   // allow re-picking the same file
                                }}
                              />
                            </label>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </div>
          </>
        )}

        {/* ── Doctors Tab ── */}
        {/* ── Scans Tab (a scanning centre's version of the Doctors tab) ── */}
        {activeTab === "doctors" && isHybrid && (
          <div className="seg-switch mb-3">
            {providerTabs.map(t => (
              <button
                key={t.key}
                type="button"
                className={`seg-btn ${t.key === seg ? 'is-active' : ''}`}
                aria-pressed={t.key === seg}
                onClick={() => setSegTab(t.key)}
              >
                <i className={`bi ${t.icon} me-1`} />
                {t.label} {t.key === 'CONSULT' ? doctors.length : scans.length}
              </button>
            ))}
          </div>
        )}

        {activeTab === "doctors" && isCentre && (
          <>
            <div className="d-flex justify-content-between align-items-center mb-3 flex-wrap gap-2">
              <div>
                <h5 className="mb-0 fw-bold">Your {unit.many.toLowerCase()}</h5>
                <small className="text-muted">
                  {selecting
                    ? `Tap a ${unit.one} to select it. Esc to cancel.`
                    : 'Patients see these, with prices, on your centre page.'}
                </small>
              </div>
              {!selecting && scans.length > 1 && (
                <button className="btn btn-outline-secondary btn-sm ms-auto" onClick={startSelecting}>
                  <i className="bi bi-check2-square me-1" />Select
                </button>
              )}
              {!selecting && (
                <>
                  <button className={`btn btn-outline-primary btn-sm ${scans.length > 1 ? '' : 'ms-auto'}`}
                    onClick={() => setScanImportOpen(true)}>
                    <i className="bi bi-upload me-1" />Import from file
                  </button>
                  <a className="btn btn-outline-secondary btn-sm" href={`/poster/scan/${hospital.id}`}
                    target="_blank" rel="noopener noreferrer" title="Print a poster for the wall" aria-label="Poster">
                    <i className="bi bi-qr-code me-1" />Poster
                  </a>
                  <button
                    className="btn btn-primary btn-sm"
                    onClick={() => setScanForm({
                      name: '', modality: '', price: '', duration_minutes: 15,
                      max_per_slot: 1, booking_cutoff_hours: '', max_days_ahead: '', prep_instructions: '', available: true,
                      slots: [], days: [],
                      // Never default to FULL: that would have us holding a centre's
                      // money before anyone chose it, with no payout account on file.
                      payment_collection_mode: 'SERVICE_ONLY',
                    })}
                  >
                    <i className="bi bi-plus-lg me-1" />Add a {unit.one}
                  </button>
                </>
              )}
            </div>

            {scanImportOpen && (
              <ScanImport centerId={hospital.id} unit={unit}
                onDone={onScanImported} onClose={() => setScanImportOpen(false)} />
            )}

            {selecting && bulkEditOpen && pickedScans.length > 0 && (
              <ScanBulkEdit scans={pickedScans} unit={unit} onDone={onBulkEdited}
                onClose={() => setBulkEditOpen(false)}
                schedule={{
                  days: DAYS_OF_WEEK, all: DEFAULT_SLOTS, sections: SLOT_SECTIONS,
                  presets: SLOT_PRESETS.map(pr => ({ label: pr.label, slots: presetSlots(pr) })),
                }} />
            )}

            {scanForm && (
              <form className="card p-3 mb-3 shadow-sm" onSubmit={saveScan}>
                <div className="row g-2">
                  <div className="col-md-6">
                    <label htmlFor="hd-f1053" className="form-label small fw-semibold">{Unit} name</label>
                    <input id="hd-f1053" className="form-control" required placeholder={unit.eg}
                      list="scan-name-options" autoComplete="off"
                      value={scanForm.name}
                      onChange={e => setScanForm(f => ({ ...f, name: e.target.value }))} />
                    <datalist id="scan-name-options">
                      {nameOptions.map(n => <option key={n} value={n} />)}
                    </datalist>
                  </div>
                  <div className="col-md-3">
                    <label htmlFor="hd-type" className="form-label small fw-semibold">Type</label>
                    <input id="hd-type" className="form-control" placeholder={unit.egType}
                      list="scan-type-options" autoComplete="off"
                      value={scanForm.modality}
                      onChange={e => setScanForm(f => ({ ...f, modality: e.target.value }))} />
                    <datalist id="scan-type-options">
                      {typeOptions.map(t => <option key={t} value={t} />)}
                    </datalist>
                  </div>
                  <div className="col-md-3">
                    <label htmlFor="hd-price" className="form-label small fw-semibold">Price (₹)</label>
                    <input id="hd-price" className="form-control" type="number" min="0" required
                      value={scanForm.price}
                      onChange={e => setScanForm(f => ({ ...f, price: e.target.value }))} />
                  </div>
                  <div className="col-md-3">
                    <label htmlFor="hd-minutes" className="form-label small fw-semibold">Minutes</label>
                    <input id="hd-minutes" className="form-control" type="number" min="1"
                      value={scanForm.duration_minutes}
                      onChange={e => setScanForm(f => ({ ...f, duration_minutes: e.target.value }))} />
                  </div>
                  <div className="col-md-3">
                    <label htmlFor="hd-patients-per-slot" className="form-label small fw-semibold">Patients per slot</label>
                    <input id="hd-patients-per-slot" className="form-control" type="number" min="1"
                      value={scanForm.max_per_slot}
                      onChange={e => setScanForm(f => ({ ...f, max_per_slot: e.target.value }))} />
                    <small className="text-muted">Usually 1 — one machine, one patient.</small>
                  </div>
                  <div className="col-md-6">
                    <label className="form-label small fw-semibold">Photo (optional)</label>
                    <div className="d-flex align-items-center gap-2">
                      {(scanPhoto || scanForm.image) && (
                        <img
                          src={scanPhoto ? URL.createObjectURL(scanPhoto) : scanForm.image}
                          alt=""
                          style={{ width: 46, height: 46, borderRadius: 9, objectFit: 'cover', border: '1px solid #cfe2f3' }}
                        />
                      )}
                      <input
                        className="form-control"
                        type="file"
                        accept=".jpg,.jpeg,.png,.webp"
                        onChange={e => setScanPhoto(e.target.files?.[0] || null)}
                      />
                    </div>
                    <small className="text-muted">Shown beside this {unit.one} on your public page.</small>
                  </div>
                  <div className="col-md-6">
                    <BookingNoticePicker
                      value={scanForm.booking_cutoff_hours ?? ''}
                      onChange={v => setScanForm(f => ({ ...f, booking_cutoff_hours: v }))}
                      label="Booking notice"
                    />
                  </div>
                  <div className="col-md-6">
                    <BookingWindowPicker
                      id="hd-scan-max-days-ahead"
                      labelClass="form-label small fw-semibold"
                      value={scanForm.max_days_ahead ?? ''}
                      onChange={v => setScanForm(f => ({ ...f, max_days_ahead: v }))}
                    />
                    <small className="text-muted">How far ahead patients can pick a date.</small>
                  </div>
                  <div className="col-12">
                    <label className="form-label small fw-semibold">
                      Days
                      <small className="text-muted ms-2">
                        ({scanForm.days.length} of {DAYS_OF_WEEK.length} selected)
                      </small>
                    </label>
                    <div className="tw-daypick">
                      {DAYS_OF_WEEK.map(day => (
                        <button
                          key={day} type="button"
                          className={`btn btn-sm ${scanForm.days.includes(day) ? "btn-primary" : "btn-outline-secondary"}`}
                          onClick={() => toggleScanDay(day)}
                        >
                          {day}
                        </button>
                      ))}
                    </div>
                    <button
                      type="button" className="btn btn-sm btn-outline-primary mt-2"
                      onClick={() => setScanForm(f => ({ ...f, days: [...DAYS_OF_WEEK] }))}
                    >
                      All days
                    </button>
                  </div>
                  <div className="col-12">
                    <label className="form-label small fw-semibold">
                      <i className="bi bi-clock me-1" />Select Time Slots
                      <small className="text-muted ms-2">
                        ({scanForm.slots.length} of {DEFAULT_SLOTS.length} selected)
                      </small>
                    </label>

                    {/* Times saved off the 30-minute grid (09:15 AM) are kept:
                        they have their own row below and their own remove tap. */}
                    {quickHours(slots => setScanForm(f => ({
                      ...f, slots: [...slots, ...f.slots.filter(s => !DEFAULT_SLOTS.includes(s))],
                    })))}

                    {scanForm.slots.length === 0 && (
                      <div className="alert alert-info py-2 px-3 small mb-3">
                        <strong>Walk-in mode.</strong> With no slots selected, patients see this {unit.one} but
                        there is no online token booking.
                      </div>
                    )}

                    {SLOT_SECTIONS.map(section => (
                      <div className="mb-3" key={section.label}>
                        <small className="text-muted fw-semibold d-block mb-1">
                          <i className={`bi ${section.icon} me-1`} />{section.label}
                        </small>
                        <div className="tw-slotgrid">
                          {section.slots.map(slot => (
                            <button
                              key={slot} type="button"
                              className={`btn btn-sm ${scanForm.slots.includes(slot) ? "btn-primary" : "btn-outline-secondary"}`}
                              onClick={() => toggleScanSlot(slot)}
                            >
                              {slot}
                            </button>
                          ))}
                        </div>
                      </div>
                    ))}

                    {offGridSlots.length > 0 && (
                      <div className="mb-3">
                        <small className="text-muted fw-semibold d-block mb-1">
                          <i className="bi bi-clock-history me-1" />Other times already saved
                        </small>
                        <div className="tw-slotgrid">
                          {offGridSlots.map(slot => (
                            <button
                              key={slot} type="button"
                              className="btn btn-sm btn-primary"
                              onClick={() => toggleScanSlot(slot)}
                            >
                              {slot}
                            </button>
                          ))}
                        </div>
                      </div>
                    )}

                    <div className="d-flex gap-2 mt-2">
                      <button
                        type="button" className="btn btn-sm btn-outline-primary"
                        onClick={() => setScanForm(f => ({ ...f, slots: [...new Set([...DEFAULT_SLOTS, ...f.slots])] }))}
                      >
                        Select All
                      </button>
                      <button
                        type="button" className="btn btn-sm btn-outline-danger"
                        onClick={() => setScanForm(f => ({ ...f, slots: [] }))}
                      >
                        Clear All
                      </button>
                    </div>
                  </div>
                  <div className="col-12">
                    <label htmlFor="hd-how-the-patient-pays" className="form-label small fw-semibold">How the patient pays</label>
                    <select id="hd-how-the-patient-pays"
                      className="form-select"
                      value={scanForm.payment_collection_mode === 'FULL' ? 'FULL' : 'SERVICE_ONLY'}
                      onChange={e => setScanForm(f => ({ ...f, payment_collection_mode: e.target.value }))}
                    >
                      <option value="SERVICE_ONLY">Service fee only — {unit.one} price paid at your centre</option>
                      <option value="FULL">{Unit} price + service fee — paid online</option>
                    </select>
                    <small className="text-muted">
                      {scanForm.payment_collection_mode === 'FULL'
                        ? `We collect the ${unit.one} price and settle it to your payout account — add one on your Profile if you have not.`
                        : `Nothing is owed to you by us; the patient settles the ${unit.one} price at your counter.`}
                    </small>
                  </div>
                  <div className="col-12">
                    <label htmlFor="hd-search-words" className="form-label small fw-semibold">Search words (optional)</label>
                    <input id="hd-search-words" className="form-control" autoComplete="off"
                      placeholder={unit.egWords}
                      value={scanForm.keywords || ''}
                      onChange={e => setScanForm(f => ({ ...f, keywords: e.target.value }))} />
                    <small className="text-muted">
                      Other words a patient might type to find this {unit.one}. Separate them with commas.
                    </small>
                  </div>
                  <div className="col-12">
                    <label htmlFor="hd-before-you-come" className="form-label small fw-semibold">Before you come</label>
                    <textarea id="hd-before-you-come" className="form-control" rows={2}
                      placeholder={unit.egPrep}
                      value={scanForm.prep_instructions}
                      onChange={e => setScanForm(f => ({ ...f, prep_instructions: e.target.value }))} />
                    <small className="text-muted">
                      Shown to the patient before they book and again on their token.
                    </small>
                  </div>
                </div>
                <div className="d-flex gap-2 mt-3">
                  <button className="btn btn-primary btn-sm" disabled={scanSaving}>
                    {scanSaving ? 'Saving…' : scanForm.id ? 'Save changes' : `Add ${unit.one}`}
                  </button>
                  <button type="button" className="btn btn-light btn-sm" onClick={() => setScanForm(null)}>
                    Cancel
                  </button>
                </div>
              </form>
            )}

            {scans.length === 0 && !scanForm && !scanImportOpen && (
              <div className="card p-4 text-center text-muted">
                No scans listed yet. Patients can find your centre but cannot see
                what you offer until you add one.
              </div>
            )}

            {scans.length > SEARCH_ABOVE && (
              <input type="search" className="form-control mb-3" aria-label={`Search your ${unit.many.toLowerCase()}`}
                placeholder={`Search your ${unit.many.toLowerCase()} by name, type or search words`}
                value={scanQuery} onChange={e => setScanQuery(e.target.value)} />
            )}
            {scans.length > 0 && shownScans.length === 0 && (
              <div className="card p-3 text-center text-muted">Nothing matches your search.</div>
            )}

            <div className="row g-2">
              {shownScans.map(sc => {
                const isPicked = selecting && picked.includes(sc.id);
                return (
                <div className="col-md-6" key={sc.id}>
                  <div
                    className={`card p-3 h-100 shadow-sm ${selecting ? 'tw-pickable' : ''} ${isPicked ? 'border-primary tw-picked' : ''}`}
                    onClick={selecting && !confirmIds ? () => togglePick(sc.id) : undefined}
                  >
                    <div className="d-flex justify-content-between align-items-start gap-2">
                      {selecting && (
                        <input type="checkbox" className="form-check-input tw-pickbox flex-shrink-0"
                          aria-label={`Select ${sc.name}`} checked={isPicked} disabled={!!confirmIds}
                          onClick={e => e.stopPropagation()} onChange={() => togglePick(sc.id)} />
                      )}
                      <div className="min-w-0 flex-grow-1">
                        <div className="fw-bold">{sc.name}</div>
                        <div className="small text-muted">
                          {sc.modality && <span className="me-2">{sc.modality}</span>}
                          {sc.duration_minutes} min · {sc.slots?.length || 0} slot{sc.slots?.length === 1 ? '' : 's'}
                        </div>
                        {sc.prep_instructions && (
                          <div className="small text-warning-emphasis mt-1">
                            <i className="bi bi-exclamation-triangle me-1" />{sc.prep_instructions}
                          </div>
                        )}
                      </div>
                      <div className="text-end flex-shrink-0">
                        <div className="fw-bold">₹{sc.price}</div>
                        <span className={`badge ${sc.available ? 'bg-success' : 'bg-secondary'}`}>
                          {sc.available ? 'Listed' : 'Hidden'}
                        </span>
                      </div>
                    </div>
                    {!selecting && (
                      <div className="d-flex gap-2 mt-2">
                        <button
                          className="btn btn-outline-primary btn-sm"
                          onClick={() => setScanForm({ ...sc, slots: sc.slots || [], days: sc.days || [] })}
                        >
                          Edit
                        </button>
                        <button className="btn btn-outline-danger btn-sm" onClick={() => deleteScan(sc)}>
                          Remove
                        </button>
                      </div>
                    )}
                  </div>
                </div>
                );
              })}
            </div>

            {selecting && (
              <div className="tw-selectbar" role="region" aria-label="Selection actions">
                {confirmIds ? (
                  <>
                    <div className="flex-grow-1">
                      <strong>Delete {confirmIds.length} {confirmIds.length === 1 ? unit.one : unit.many.toLowerCase()}?</strong>
                      <div className="small">
                        {scans.filter(sc => confirmIds.includes(sc.id)).slice(0, 3).map(sc => sc.name).join(', ')}
                        {confirmIds.length > 3 && ` and ${confirmIds.length - 3} more`}
                      </div>
                      <div className="small text-muted">
                        This cannot be undone. Any with booking history are set to Hidden instead
                        (patients can still see them but cannot book), so past bookings keep their record.
                      </div>
                    </div>
                    <button className="btn btn-danger btn-sm" disabled={bulkBusy} onClick={bulkDelete}>
                      {bulkBusy ? 'Deleting…' : `Delete ${confirmIds.length}`}
                    </button>
                    <button className="btn btn-outline-secondary btn-sm" disabled={bulkBusy}
                      onClick={() => setConfirmIds(null)}>
                      Keep
                    </button>
                  </>
                ) : (
                  <>
                    <button className="btn btn-outline-secondary btn-sm" onClick={toggleAllPicked}
                      disabled={shownScans.length === 0}>
                      {allShownPicked ? 'Clear selection' : `Select all (${shownScans.length})`}
                    </button>
                    <span className="fw-semibold" aria-live="polite">{pickedScans.length} selected</span>
                    <div className="ms-auto d-flex gap-2">
                      <button className="btn btn-primary btn-sm" disabled={pickedScans.length === 0}
                        onClick={() => setBulkEditOpen(true)}>
                        <i className="bi bi-pencil me-1" />Edit
                      </button>
                      <button className="btn btn-outline-danger btn-sm" disabled={pickedScans.length === 0}
                        onClick={() => { setBulkEditOpen(false); setConfirmIds(pickedScans.map(sc => sc.id)); }}>
                        <i className="bi bi-trash me-1" />Delete
                      </button>
                      <button className="btn btn-link btn-sm text-secondary" onClick={endSelecting}>Cancel</button>
                    </div>
                  </>
                )}
              </div>
            )}
          </>
        )}

        {activeTab === "doctors" && !isCentre && (
          <div>
            <div className="d-flex justify-content-between align-items-center mb-3">
              <h5 className="mb-0 fw-bold">Our Doctors ({doctors.length})</h5>
              <button className="btn btn-primary btn-sm" onClick={openAddForm}>
                + Add Doctor
              </button>
            </div>

            {/* Add/Edit Form */}
            {showForm && (
              <div className="card shadow-sm border-0 p-4 mb-4 tw-formcard">
                <div className="d-flex justify-content-between align-items-center mb-4">
                  <h6 className="fw-bold mb-0">
                    {editDoctor ? <><i className="bi bi-pencil-square me-1" />Edit Doctor</> : <><i className="bi bi-plus-lg me-1" />Add New Doctor</>}
                  </h6>
                  <button
                    className="btn btn-sm btn-outline-secondary"
                    onClick={() => { setShowForm(false); setEditDoctor(null); setErrors(EMPTY_ERRORS); }}
                  >
                    Cancel
                  </button>
                </div>

                <form onSubmit={handleSubmit} noValidate>
                  <div className="row g-3">

                    {/* Images */}
                    <div className="col-12">
                      <div className="row g-3">
                        <div className="col-md-6">
                          <label htmlFor="hd-doctor-profile-image" className="form-label fw-semibold"><i className="bi bi-person-square me-1" />Doctor Profile Image</label>
                          <input id="hd-doctor-profile-image"
                            type="file" accept="image/*" className="form-control mb-2"
                            onChange={(e) => handleImageChange(e, "doctor")}
                          />
                          <small className="text-muted">Max 5MB · JPG, PNG, WebP</small>
                          {doctorImagePreview && (
                            <div className="mt-2 text-center">
                              <img
                                src={doctorImagePreview} alt="Doctor Preview"
                                className="rounded-circle border border-3 border-primary"
                                style={{ width: 100, height: 100, objectFit: "cover" }}
                              />
                            </div>
                          )}
                        </div>
                        <div className="col-md-6">
                          <label htmlFor="hd-hospital-banner-image" className="form-label fw-semibold"><i className="bi bi-image me-1" />Hospital Banner Image</label>
                          <input id="hd-hospital-banner-image"
                            type="file" accept="image/*" className="form-control mb-2"
                            onChange={(e) => handleImageChange(e, "hospital")}
                          />
                          <small className="text-muted">Max 5MB · JPG, PNG, WebP</small>
                          {hospitalImagePreview && (
                            <div className="mt-2">
                              <img
                                src={hospitalImagePreview} alt="Hospital Banner Preview"
                                className="rounded w-100"
                                style={{ height: 100, objectFit: "cover" }}
                              />
                            </div>
                          )}
                        </div>
                      </div>
                    </div>

                    <div className="col-md-6">
                      <label htmlFor="hd-john-smith" className="form-label fw-semibold">Doctor Name *</label>
                      <input id="hd-john-smith"
                        className={`form-control ${errors.name ? "is-invalid" : ""}`}
                        placeholder="John Smith"
                        value={formData.name}
                        onChange={e => handleChange("name", e.target.value)}
                      />
                      <FieldError msg={errors.name} />
                    </div>

                    <div className="col-md-6">
                      <label htmlFor="hd-cardiologist" className="form-label fw-semibold">Specialization *</label>
                      <input id="hd-cardiologist"
                        className={`form-control ${errors.specialization ? "is-invalid" : ""}`}
                        placeholder="Cardiologist"
                        list="specialization-options"
                        value={formData.specialization}
                        onChange={e => handleChange("specialization", e.target.value)}
                      />
                      <datalist id="specialization-options">
                        {SPECIALIZATION_OPTIONS.map(s => <option key={s} value={s} />)}
                      </datalist>
                      <FieldError msg={errors.specialization} />
                    </div>

                    <div className="col-12">
                      <label htmlFor="hd-e-g-heart-chest-pain-bp-ec" className="form-label fw-semibold">Search Keywords</label>
                      <input id="hd-e-g-heart-chest-pain-bp-ec"
                        className="form-control"
                        placeholder="e.g. heart, chest pain, BP, ECG"
                        value={formData.keywords}
                        onChange={e => handleChange("keywords", e.target.value)}
                      />
                      {/* Tap to add: completes the word after the last comma, like the app. */}
                      <div className="d-flex flex-wrap gap-2 mt-2" aria-label="Suggested keywords">
                        {suggestKeywordsForList(formData.keywords || "", 8, formData.specialization).map(k => (
                          <button key={k} type="button" className="btn btn-sm btn-outline-primary rounded-pill"
                                  style={{ minHeight: 36 }}
                                  onClick={() => handleChange("keywords", appendKeyword(formData.keywords || "", k))}>
                            + {k}
                          </button>
                        ))}
                      </div>
                      <small className="text-muted d-block mt-1">
                        Comma-separated terms patients might search — helps this doctor show up in results.
                      </small>
                    </div>

                    <div className="col-md-4">
                      <label htmlFor="hd-experience-years" className="form-label fw-semibold">Experience (years)</label>
                      <input id="hd-experience-years"
                        className={`form-control ${errors.experience ? "is-invalid" : ""}`}
                        type="number" min="0" max="60" placeholder="5"
                        value={formData.experience}
                        onChange={e => handleChange("experience", e.target.value)}
                      />
                      <FieldError msg={errors.experience} />
                    </div>

                    <div className="col-md-4">
                      <label htmlFor="hd-500" className="form-label fw-semibold">Consultation Fee (₹)</label>
                      <div className="input-group">
                        <span className="input-group-text text-muted">₹</span>
                        <input id="hd-500"
                          className={`form-control ${errors.fee ? "is-invalid" : ""}`}
                          type="number" min="0" step="1" placeholder="500"
                          value={formData.fee}
                          onChange={e => handleChange("fee", e.target.value)}
                        />
                      </div>
                      <FieldError msg={errors.fee} />
                    </div>

                    <div className="col-md-4">
                      <label className="form-label fw-semibold">
                        Mobile <small className="text-muted">(10-digit)</small>
                      </label>
                      <div className="input-group">
                        <span className="input-group-text text-muted">+91</span>
                        <input
                          className={`form-control ${errors.mobile ? "is-invalid" : formData.mobile && MOBILE_RE.test(formData.mobile) ? "is-valid" : ""}`}
                          type="tel" placeholder="9000000000"
                          value={formData.mobile}
                          onChange={e => handleChange("mobile", tenDigitMobile(e.target.value))}
                        />
                      </div>
                      <FieldError msg={errors.mobile} />
                    </div>

                    <div className="col-md-4">
                      <label htmlFor="hd-08812-234567" className="form-label fw-semibold">
                        Landline <small className="text-muted">(with STD code)</small>
                      </label>
                      <input id="hd-08812-234567"
                        className={`form-control ${errors.landline ? "is-invalid" : formData.landline && LANDLINE_RE.test(formData.landline) ? "is-valid" : ""}`}
                        type="tel" placeholder="08812-234567"
                        value={formData.landline}
                        onChange={e => handleChange("landline", e.target.value.replace(/[^\d\-\s]/g, "").slice(0, 15))}
                      />
                      <FieldError msg={errors.landline} />
                      <div className="form-text">
                        Mobile or landline — at least one. Only a mobile receives WhatsApp updates.
                      </div>
                    </div>

                    <div className="col-md-4">
                      <label htmlFor="hd-whatsapp-number" className="form-label fw-semibold">
                        <i className="bi bi-whatsapp text-success me-1" />
                        Doctor's WhatsApp <small className="text-muted">(optional)</small>
                      </label>
                      <div className="input-group">
                        <span className="input-group-text text-muted">+91</span>
                        <input id="hd-whatsapp-number"
                          className={`form-control ${errors.whatsapp_number ? "is-invalid" : formData.whatsapp_number && MOBILE_RE.test(formData.whatsapp_number) ? "is-valid" : ""}`}
                          type="tel" placeholder="9000000000"
                          value={formData.whatsapp_number}
                          onChange={e => handleChange("whatsapp_number", tenDigitMobile(e.target.value))}
                        />
                      </div>
                      <FieldError msg={errors.whatsapp_number} />
                      <div className="form-text">
                        Add a number and the doctor gets a WhatsApp message each time a
                        patient books them. Leave it blank for no messages.
                      </div>
                    </div>

                    <div className="col-md-4">
                      <label htmlFor="hd-max-patients-per-slot" className="form-label fw-semibold">Max Patients Per Slot</label>
                      <input id="hd-max-patients-per-slot"
                        className={`form-control ${errors.max_per_slot ? "is-invalid" : ""}`}
                        type="number" min="1" max="100" placeholder="10"
                        value={formData.max_per_slot}
                        onChange={e => handleChange("max_per_slot", e.target.value)}
                      />
                      <FieldError msg={errors.max_per_slot} />
                    </div>

                    {editDoctor && (
                      <>
                        <div className="col-md-4">
                          <label htmlFor="hd-priority-fee" className="form-label fw-semibold">Priority Fee (₹)</label>
                          <input id="hd-priority-fee" className="form-control"
                            type="number" min="0" max="200" placeholder="0 = off"
                            value={formData.priority_fee}
                            onChange={e => handleChange("priority_fee", e.target.value)}
                          />
                          <div className="form-text">
                            ₹20–₹200 extra for a patient to be called first in their slot.
                            Paid out to you in full; needs payout details in Payments. 0 = off.
                            {' '}The patient pays this + TokenWalla's 5% + GST, rounded to the rupee.
                          </div>
                          {/* The saved fee's real price, from the server (no tax math here). */}
                          {editDoctor.priority_fee_breakdown && editDoctor.fee_breakdown
                            && Number(formData.priority_fee) === Number(editDoctor.priority_fee) && (
                            <div className="form-text fw-semibold" data-testid="priority-patient-price">
                              You get ₹{editDoctor.priority_fee}. The patient pays ₹{Math.round(
                                editDoctor.priority_fee_breakdown.final_amount
                                - editDoctor.fee_breakdown.final_amount)}.
                            </div>
                          )}
                        </div>
                        <div className="col-md-4">
                          <label htmlFor="hd-priority-per-slot" className="form-label fw-semibold">Priority Seats Per Slot</label>
                          <input id="hd-priority-per-slot" className="form-control"
                            type="number" min="1" max="100"
                            value={formData.priority_per_slot}
                            onChange={e => handleChange("priority_per_slot", e.target.value)}
                          />
                        </div>
                      </>
                    )}

                    <div className="col-md-4">
                      <BookingNoticePicker
                        value={formData.booking_cutoff_hours}
                        onChange={v => handleChange("booking_cutoff_hours", v)}
                        label="Booking Notice"
                      />
                    </div>

                    <div className="col-md-4">
                      <BookingWindowPicker
                        id="hd-doctor-max-days-ahead"
                        value={formData.max_days_ahead}
                        onChange={v => handleChange("max_days_ahead", v)}
                      />
                      <small className="text-muted">How far ahead patients can pick a date.</small>
                    </div>

                    <div className="col-12">
                      <label htmlFor="hd-doctor-instructions" className="form-label fw-semibold">
                        Instructions for patients <span className="text-muted fw-normal">(optional)</span>
                      </label>
                      <textarea id="hd-doctor-instructions" className="form-control" rows={2} maxLength={1000}
                        placeholder="e.g. Bring your previous reports and prescriptions"
                        value={formData.instructions}
                        onChange={e => handleChange("instructions", e.target.value)} />
                      <small className="text-muted">
                        Shown to the patient on their token after they book.
                      </small>
                    </div>

                    <div className="col-12">
                      <div className="form-check form-switch">
                        <input
                          className="form-check-input" type="checkbox"
                          checked={formData.available}
                          onChange={e => handleChange("available", e.target.checked)}
                        />
                        <label className="form-check-label fw-semibold">
                          {formData.available ? <><i className="bi bi-check-circle me-1" />Available</> : <><i className="bi bi-x-circle me-1" />Unavailable</>}
                        </label>
                      </div>
                      {editDoctor && (
                        <button type="button" className="btn btn-sm btn-outline-warning mt-2" onClick={() => openLeave(editDoctor)}>
                          <i className="bi bi-calendar-x me-1" />On leave…
                        </button>
                      )}
                    </div>

                    {/* Days Selector */}
                    <div className="col-12">
                      <label className="form-label fw-semibold">
                        <i className="bi bi-calendar-week me-1" />Available Days *
                        <small className="text-muted ms-2">
                          ({formData.days.length} of {DAYS_OF_WEEK.length} selected)
                        </small>
                      </label>
                      <div className="tw-daypick">
                        {DAYS_OF_WEEK.map(day => (
                          <button
                            key={day} type="button"
                            className={`btn btn-sm ${formData.days.includes(day) ? "btn-primary" : "btn-outline-secondary"}`}
                            onClick={() => toggleDay(day)}
                          >
                            {day}
                          </button>
                        ))}
                      </div>
                      <button
                        type="button" className="btn btn-sm btn-outline-primary mt-2"
                        onClick={() => { setFormData(p => ({ ...p, days: [...DAYS_OF_WEEK] })); setErrors(p => ({ ...p, days: "" })); }}
                      >
                        All days
                      </button>
                      <FieldError msg={errors.days} />
                    </div>

                    {/* Slot Selector — optional. No slots = walk-in listing. */}
                    <div className="col-12">
                      <label className="form-label fw-semibold">
                        <i className="bi bi-clock me-1" />Select Time Slots
                        <small className="text-muted ms-2">
                          ({formData.slots.length} of {DEFAULT_SLOTS.length} selected)
                        </small>
                      </label>

                      {quickHours(slots => { setFormData(p => ({ ...p, slots })); setErrors(p => ({ ...p, slots: "" })); })}

                      {formData.slots.length === 0 && (
                        <div className="alert alert-info py-2 px-3 small mb-3">
                          <strong>Walk-in mode.</strong> With no slots selected, patients see
                          this doctor as available along with your hospital timings and notice,
                          and call you to visit — there is no online token booking.
                        </div>
                      )}

                      {SLOT_SECTIONS.map(section => (
                        <div className="mb-3" key={section.label}>
                          <small className="text-muted fw-semibold d-block mb-1">
                            <i className={`bi ${section.icon} me-1`} />{section.label}
                          </small>
                          <div className="tw-slotgrid">
                            {section.slots.map(slot => (
                              <button
                                key={slot} type="button"
                                className={`btn btn-sm ${formData.slots.includes(slot) ? "btn-primary" : "btn-outline-secondary"}`}
                                onClick={() => toggleSlot(slot)}
                              >
                                {slot}
                              </button>
                            ))}
                          </div>
                        </div>
                      ))}

                      <div className="d-flex gap-2 mt-2">
                        <button
                          type="button" className="btn btn-sm btn-outline-primary"
                          onClick={() => { setFormData(p => ({ ...p, slots: [...DEFAULT_SLOTS] })); setErrors(p => ({ ...p, slots: "" })); }}
                        >
                          Select All
                        </button>
                        <button
                          type="button" className="btn btn-sm btn-outline-danger"
                          onClick={() => setFormData(p => ({ ...p, slots: [] }))}
                        >
                          Clear All
                        </button>
                      </div>
                      <FieldError msg={errors.slots} />
                    </div>

                    {/* Sticky on mobile — the form is ~2,200px tall and Save
                        used to sit at the very bottom of all of it. */}
                    <div className="col-12 tw-formactions">
                      <button type="submit" className="btn btn-primary px-4" disabled={submitting}>
                        {submitting
                          ? <><span className="spinner-border spinner-border-sm me-2" />Saving...</>
                          : editDoctor ? <><i className="bi bi-save me-1" />Update Doctor</> : <><i className="bi bi-plus-lg me-1" />Add Doctor</>
                        }
                      </button>
                    </div>
                  </div>
                </form>
              </div>
            )}

            {/* Doctors Grid */}
            {loading ? (
              <div className="text-center py-4">
                <div className="spinner-border text-primary" />
              </div>
            ) : (
              <div className="row g-3">
                {doctors.length === 0 && (
                  <div className="col-12">
                    <p className="text-muted text-center py-4">
                      No doctors added yet. Click + Add Doctor to get started.
                    </p>
                  </div>
                )}
                {doctors.map(doc => {
                  const isToggling = toggling.has(doc.id);
                  const isDelaySaving = delaySaving.has(doc.id);
                  const draft = draftFor(doc);
                  return (
                    <div key={doc.id} className="col-md-6 col-lg-4">
                      <div className="card border-0 shadow-sm h-100">
                        <div className="tw-doccard-banner" style={{ position: "relative", height: 100 }}>
                          {doc.hospital_image && !doc.hospital_image.includes("placehold") ? (
                            <img
                              src={doc.hospital_image} alt="Hospital"
                              className="w-100 h-100"
                              style={{ objectFit: "cover", borderRadius: "8px 8px 0 0" }}
                            />
                          ) : (
                            <div style={{ width: "100%", height: "100%", background: "#e9ecef", borderRadius: "8px 8px 0 0", display: "flex", alignItems: "center", justifyContent: "center" }}>
                              <i className="bi bi-hospital text-secondary" style={{ fontSize: 28 }} />
                            </div>
                          )}
                          {doc.image && !doc.image.includes("placehold") ? (
                            <img
                              src={doc.image} alt={doc.name}
                              className="rounded-circle border border-3 border-white position-absolute tw-doccard-avatar"
                              style={{ width: 60, height: 60, objectFit: "cover", bottom: -30, left: 16 }}
                            />
                          ) : (
                            <div
                              className="rounded-circle border border-3 border-white position-absolute d-flex align-items-center justify-content-center bg-light tw-doccard-avatar"
                              style={{ width: 60, height: 60, bottom: -30, left: 16 }}
                            >
                              <i className="bi bi-person-badge text-secondary" style={{ fontSize: 22 }} />
                            </div>
                          )}
                        </div>
                        <div className="p-3 pt-4 mt-2">
                          <div className="fw-semibold">{doc.name}</div>
                          <div className="small text-primary mb-1">{doc.specialization}</div>
                          <div className="small text-muted mb-1"><i className="bi bi-telephone me-1" />{doc.mobile || doc.landline || "—"}</div>
                          <div className="small text-muted mb-1"><i className="bi bi-hourglass me-1" />{doc.experience} yrs exp</div>
                          <div className="small text-muted mb-2">
                            <i className="bi bi-people me-1" />Max {doc.max_per_slot || 10} patients/slot
                          </div>
                          <div className="mb-2">
                            <small className="fw-semibold text-muted d-block mb-1">
                              <i className="bi bi-calendar-week me-1" />Days ({doc.days?.length || 0})
                            </small>
                            <div className="d-flex flex-wrap gap-1">
                              {(doc.days || []).map(d => (
                                <span key={d} className="badge bg-light text-dark border small">{d}</span>
                              ))}
                              {(doc.days || []).length === 0 && (
                                <span className="text-danger small">No days set</span>
                              )}
                            </div>
                          </div>
                          <div className="mb-3">
                            <small className="fw-semibold text-muted d-block mb-1">
                              <i className="bi bi-clock me-1" />Slots ({doc.slots?.length || 0})
                            </small>
                            <div className="d-flex flex-wrap gap-1">
                              {(doc.slots || []).slice(0, 3).map(s => (
                                <span key={s} className="badge bg-light text-dark border small">{s}</span>
                              ))}
                              {(doc.slots || []).length > 3 && (
                                <span className="badge bg-secondary small">+{doc.slots.length - 3} more</span>
                              )}
                              {(doc.slots || []).length === 0 && (
                                <span className="badge bg-info-subtle text-info-emphasis border small">
                                  Walk-in — no online booking
                                </span>
                              )}
                            </div>
                          </div>
                          <div className="mb-3">
                            <small className="fw-semibold text-muted d-block mb-1">
                              <i className="bi bi-alarm me-1" />Running Late
                              {doc.running_delay_minutes > 0 && (
                                <span className="text-warning-emphasis"> · {formatDelay(doc.running_delay_minutes)}</span>
                              )}
                            </small>
                            <div className="d-flex align-items-center gap-1 mb-2">
                              <button type="button" className="btn btn-sm btn-outline-secondary" aria-label="Less delay"
                                onClick={() => stepDraft(doc, -DELAY_STEP)} disabled={isDelaySaving}>−</button>
                              <input
                                type="range" className="form-range flex-grow-1" aria-label="Delay"
                                min={DELAY_STEP} max={DELAY_MAX} step={DELAY_STEP}
                                value={draft.minutes} disabled={isDelaySaving}
                                onChange={e => patchDraft(doc, { minutes: Number(e.target.value) })}
                              />
                              <button type="button" className="btn btn-sm btn-outline-secondary" aria-label="More delay"
                                onClick={() => stepDraft(doc, DELAY_STEP)} disabled={isDelaySaving}>+</button>
                              <span className="fw-semibold small text-nowrap text-end" style={{ minWidth: 52 }}>
                                {formatDelay(draft.minutes)}
                              </span>
                            </div>
                            <select
                              className="form-select form-select-sm mb-2" aria-label="Reason"
                              value={draft.reason} disabled={isDelaySaving}
                              onChange={e => patchDraft(doc, { reason: e.target.value })}
                            >
                              <option value="">No reason</option>
                              {DELAY_REASONS.map(([key, text]) => <option key={key} value={key}>{text}</option>)}
                            </select>
                            <div className="tw-delaygrid">
                              <button
                                type="button" className="btn btn-sm btn-warning"
                                onClick={() => setDoctorDelay(doc, draft.minutes, draft.reason)}
                                disabled={isDelaySaving}
                              >
                                {isDelaySaving
                                  ? <span className="spinner-border spinner-border-sm" style={{ width: 12, height: 12, borderWidth: 2 }} />
                                  : doc.running_delay_minutes > 0 ? "Update patients" : "Notify patients"}
                              </button>
                              <button
                                type="button" className="btn btn-sm btn-outline-success"
                                onClick={() => markDoctorArrived(doc)}
                                disabled={isDelaySaving || !doc.running_delay_minutes}
                              >
                                Arrived
                              </button>
                              <button
                                type="button" className="btn btn-sm btn-outline-danger"
                                onClick={() => setDoctorDelay(doc, 0)}
                                disabled={isDelaySaving || !doc.running_delay_minutes}
                              >
                                Clear
                              </button>
                            </div>
                          </div>
                          <div className="mb-3">
                            <button type="button" className="btn btn-sm btn-outline-warning w-100" onClick={() => openLeave(doc)}>
                              <i className="bi bi-calendar-x me-1" />On leave…
                            </button>
                            {(doc.leave_dates || []).map(l => (
                              <span key={l.date} className="badge bg-warning-subtle text-warning-emphasis border ms-1" title={l.reason}>
                                {l.date}{l.reason ? ` · ${l.reason}` : ""}
                                <button type="button" className="btn-close ms-1" style={{ fontSize: 8 }}
                                  aria-label={`Reopen ${l.date}`} onClick={() => removeLeave(doc, l.date)} />
                              </span>
                            ))}
                          </div>
                          <div className="d-flex gap-2">
                            <button
                              className={`btn btn-sm flex-grow-1 ${doc.available ? "btn-success" : "btn-secondary"}`}
                              onClick={() => toggleAvailability(doc)}
                              disabled={isToggling}
                              title={isToggling ? "Updating…" : doc.available ? "Click to mark unavailable" : "Click to mark available"}
                            >
                              {isToggling
                                ? <><span className="spinner-border spinner-border-sm me-1" style={{ width: 12, height: 12, borderWidth: 2 }} />Updating…</>
                                : doc.available ? <><i className="bi bi-check-circle me-1" />Available</> : <><i className="bi bi-x-circle me-1" />Unavailable</>
                              }
                            </button>
                            <a className="btn btn-sm btn-outline-secondary" href={`/poster/doctor/${doc.id}`} target="_blank" rel="noopener noreferrer" title="Print a poster for the wall" aria-label="Poster"><i className="bi bi-qr-code" /></a>
                            <button className="btn btn-sm btn-outline-primary" onClick={() => openEditForm(doc)} title="Edit doctor" aria-label="Edit doctor"><i className="bi bi-pencil" /></button>
                            <button className="btn btn-sm btn-outline-danger" onClick={() => handleDelete(doc.id)} title="Delete doctor" aria-label="Delete doctor"><i className="bi bi-trash" /></button>
                          </div>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        )}

        {/* ── Doctor Payments Tab ── */}
        {activeTab === "payments" && (
          <HPayments hospital={hospital} showToast={showToast} />
        )}

        {/* ── History Tab (ROADMAP 105) ── */}
        {activeTab === "history" && <BookingHistory hospitalId={hospital?.id} />}

        {/* ── QR Scanner Tab ── */}
        {activeTab === "scanner" && (
          <QRScanner hospitalId={hospital?.id} deskStaff={deskStaff} mainName={mainDeskName || hospital?.incentive_name} />
        )}

        {pickFor && (
          <DeskPicker hospitalId={hospital?.id} staff={deskStaff} mainName={mainDeskName || hospital?.incentive_name}
                      namedOnly={namedOnly} patient={pickFor.patient_name} initial={pickFor.completed_by_staff_id ?? undefined}
                      busy={pickBusy} onPick={completePicked} onCancel={() => setPickFor(null)} />
        )}

      </div>
    </div>
  );
};

export default Hdashboard;