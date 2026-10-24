// Quick picks for the Name and Type boxes on a blood/scanning centre's price
// list. Rendered as <datalist>s, so the fields stay free-text — these only save
// typing and keep spelling consistent. The abbreviation sits inside the value
// ("Complete Blood Count (CBC)") because a datalist matches on what is typed
// anywhere in it, so "cbc" finds it.
//
// Types feed the patient-side modality filter (matched case-insensitively), and
// the seeded centres already use "MRI", "CT" and "Blood Test" — keep to those.
export const BLOOD_NAMES = [
  'Complete Blood Count (CBC)',
  'Hemoglobin (Hb)',
  'ESR',
  'CRP (C-Reactive Protein)',
  'Blood Sugar Fasting',
  'Blood Sugar Post Meal (PP)',
  'Random Blood Sugar (RBS)',
  'HbA1c',
  'Lipid Profile',
  'Thyroid Profile (T3, T4, TSH)',
  'TSH',
  'Liver Function Test (LFT)',
  'Kidney Function Test (KFT)',
  'Serum Creatinine',
  'Blood Urea',
  'Uric Acid',
  'Vitamin D',
  'Vitamin B12',
  'Calcium',
  'Iron Studies',
  'Widal Test (Typhoid)',
  'Dengue NS1 / IgM',
  'Malaria Parasite (MP)',
  'Blood Group & Rh Factor',
  'Urine Routine',
  'Full Body Checkup',
];

export const SCAN_NAMES = [
  'MRI Brain',
  'MRI Spine (Lumbar)',
  'MRI Spine (Cervical)',
  'MRI Knee',
  'CT Brain',
  'CT Chest',
  'CT Abdomen',
  'X-Ray Chest',
  'X-Ray Spine',
  'X-Ray Knee',
  'Ultrasound Abdomen',
  'Ultrasound Pelvis',
  'Ultrasound Pregnancy (Obstetric)',
  'Doppler',
  'ECG',
  '2D Echo',
  'TMT (Stress Test)',
  'Mammography',
  'Bone Density (DEXA)',
];

export const BLOOD_TYPES = ['Blood Test', 'Urine Test', 'Health Checkup'];
export const SCAN_TYPES  = ['MRI', 'CT', 'X-Ray', 'Ultrasound', 'ECG', 'Echo', 'Mammography', 'DEXA'];
