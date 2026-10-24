"""
Bulk test import from a CSV price list — the pure half.

Nothing here touches the database or a request object: bytes in, plain dicts
out, so it is unit-testable and the views stay thin. The views own auth, the
centre lookup and the transaction; this module owns "what does this file mean".

Two entry points share one set of field rules (`clean_fields`):

  * build_preview(raw, existing_names)  — parse an uploaded CSV for the preview
  * clean_fields(...)                   — re-check a row the client sends back

so a row that previews as valid is valid on import, and the import never trusts
what the browser says the preview was.

A missing price must NEVER become Rs 0: Scan.price defaults to 0 and the
serializer would happily accept an omitted one, so "blank" is an error here.
"""
import csv
import io
import os
import re
import unicodedata

MAX_BYTES       = 1024 * 1024        # 1 MB — a 300-row price list is ~30 KB
MAX_ROWS         = 300
MAX_PRICE        = 1_000_000
MAX_DURATION     = 600
DEFAULT_DURATION = 15                 # Scan.duration_minutes default
MAX_NAME, MAX_TYPE, MAX_PREP = 200, 100, 2000

EXCEL_MESSAGE = 'Save the file as CSV (in Excel: File > Save As > CSV) and upload that.'
COLUMNS_MESSAGE = (
    'We could not find the right columns. The first row must be a heading row; '
    'expected columns: Name, Price (Type, Duration (min), Before you come optional).'
)


class ImportFileError(ValueError):
    """The file as a whole is unusable. str(exc) is shown to the centre as is."""


# ── Columns ───────────────────────────────────────────────────────────────────

_ALIASES = {
    'name': ['name', 'test', 'test name', 'scan', 'scan name', 'service',
             'service name', 'investigation'],
    'modality': ['type', 'category', 'modality'],
    'price': ['price', 'rate', 'cost', 'amount', 'price (rs)', 'price (inr)'],
    'duration_minutes': ['duration', 'minutes', 'duration (min)',
                         'duration (minutes)', 'time'],
    'prep_instructions': ['before you come', 'prep', 'preparation',
                          'instructions', 'prep instructions', 'fasting', 'notes'],
}


def _key(text):
    """Case, spacing and punctuation never decide whether a heading matches:
    'Price (₹)', 'PRICE' and ' price ' are the same column."""
    return re.sub(r'[\W_]+', '', str(text).casefold())


_FIELD_BY_HEADING = {_key(a): f for f, aliases in _ALIASES.items() for a in aliases}


def norm_name(name):
    """Duplicate key: case-insensitive, whitespace collapsed, Unicode-normalised
    (a name typed with a combining accent is the same test as the precomposed one)."""
    return unicodedata.normalize('NFC', ' '.join(str(name or '').split())).casefold()


# ── Field rules ───────────────────────────────────────────────────────────────

def _text(value):
    if value is None or isinstance(value, (list, dict)):
        return ''
    # NUL passes the preview but ScanSerializer refuses it on import.
    return (value if isinstance(value, str) else str(value)).replace('\x00', '').strip()


# "450", "1,200", "Rs. 450", "₹450", "INR 450", "450/-", "450.00" — all 450.
_CURRENCY = r'(?:₹|rs\.?|inr)'
_PRICE = re.compile(rf'^{_CURRENCY}?(-?)(\d+)(?:\.(\d*))?(?:/-|{_CURRENCY})?$', re.I)
# Western (1,200) or Indian (1,00,000) grouping.
_GROUPED = re.compile(r'\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})*,\d{3}')


def clean_price(value):
    """-> (int | None, error | None)"""
    if isinstance(value, bool):
        return None, 'Price must be a whole number of rupees.'
    s = re.sub(r'\s', '', _text(value))
    # A comma is only ever digit grouping. Excel in a comma-decimal locale writes
    # 350 as "350,00", and stripping that comma would list it at Rs 35,000.
    digits = re.search(r'\d[\d,]*', s)
    if digits and ',' in digits.group() and not _GROUPED.fullmatch(digits.group()):
        return None, f'Price "{_text(value)[:30]}" is not a number.'
    s = s.replace(',', '')
    if not s or re.fullmatch(_CURRENCY, s, re.I):      # a lone "Rs." is still blank
        return None, 'Price is missing.'
    m = _PRICE.match(s)
    if not m:
        return None, f'Price "{_text(value)[:30]}" is not a number.'
    neg, whole, frac = m.groups()
    if neg:
        return None, 'Price cannot be negative.'
    if frac and frac.strip('0'):
        return None, 'Price must be a whole number of rupees (no paise).'
    # int() on a 5,000-digit cell raises (Python's 4,300-digit limit) and would
    # be a 500, so only ever convert a number already known to be short.
    whole = whole.lstrip('0')
    if len(whole) > 7 or int(whole or '0') > MAX_PRICE:
        return None, f'Price is too high (maximum {MAX_PRICE:,}).'
    return int(whole or '0'), None


_DURATION = re.compile(r'^(\d+)(?:\.0+)?(?:min(?:ute)?s?)?$', re.I)


def clean_duration(value):
    """-> (int | None, error | None). Blank is the model default, not an error."""
    if isinstance(value, bool):
        return None, f'Minutes must be a whole number from 1 to {MAX_DURATION}.'
    s = re.sub(r'\s', '', _text(value))
    if not s:
        return DEFAULT_DURATION, None
    m = _DURATION.match(s)
    digits = m.group(1).lstrip('0') if m else ''      # see clean_price: never int() a long run
    if not digits or len(digits) > 3 or int(digits) > MAX_DURATION:
        return None, f'Minutes must be a whole number from 1 to {MAX_DURATION}.'
    return int(digits), None


def clean_fields(name=None, modality=None, price=None, duration_minutes=None,
                 prep_instructions=None):
    """Validate and normalise one row.

    -> (clean, errors). `clean` always has all five keys (price/duration are None
    when they failed); `errors` is {field: [message, ...]} — the same shape a
    serializer reports, so the import endpoint can merge the two.
    """
    errors = {}

    def bad(field, msg):
        errors.setdefault(field, []).append(msg)

    name = ' '.join(_text(name).split())
    if not name:
        bad('name', 'Name is missing.')
    elif len(name) > MAX_NAME:
        bad('name', f'Name is too long (maximum {MAX_NAME} characters).')

    modality = ' '.join(_text(modality).split())
    if len(modality) > MAX_TYPE:
        bad('modality', f'Type is too long (maximum {MAX_TYPE} characters).')

    price, err = clean_price(price)
    if err:
        bad('price', err)

    duration_minutes, err = clean_duration(duration_minutes)
    if err:
        bad('duration_minutes', err)

    # Refused rather than clipped: a fasting instruction cut off mid-sentence is
    # worse than a row the centre has to shorten.
    prep = _text(prep_instructions)
    if len(prep) > MAX_PREP:
        bad('prep_instructions', f'Instructions are too long (maximum {MAX_PREP} characters).')

    return {
        'name': name, 'modality': modality, 'price': price,
        'duration_minutes': duration_minutes, 'prep_instructions': prep,
    }, errors


# ── File ──────────────────────────────────────────────────────────────────────

def check_file(filename, size):
    """Reject by name and size before reading a byte of it."""
    ext = os.path.splitext((filename or '').lower())[1]
    if ext in ('.xlsx', '.xls', '.xlsm'):
        raise ImportFileError(EXCEL_MESSAGE)
    if ext != '.csv':
        raise ImportFileError('Only .csv files can be imported. Download the template and fill it in.')
    if size > MAX_BYTES:
        raise ImportFileError('The file is too large. Maximum size is 1 MB.')


def _decode(raw):
    try:
        return raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        # Excel on Windows saves "CSV" as ANSI, not UTF-8.
        return raw.decode('cp1252', errors='replace')


def _read(text):
    """-> [(line_number, {field: cell})] for every non-blank data row."""
    first = next((ln for ln in text.splitlines() if ln.strip()), '')
    # Excel in some locales saves ';' (or tab) instead of ','. Ties go to ','.
    delimiter = max(',;\t', key=first.count)

    header, cols, records, start = None, {}, [], 0
    reader = csv.reader(io.StringIO(text, newline=''), delimiter=delimiter)
    try:
        for cells in reader:
            # The physical line this record began on, which is what a centre
            # sees in their editor even when a quoted cell spans lines.
            line, start = start + 1, reader.line_num
            if not any(c.strip() for c in cells):
                continue
            if header is None:
                header = cells
                for i, h in enumerate(cells):
                    field = _FIELD_BY_HEADING.get(_key(h))
                    if field:
                        cols.setdefault(field, i)
                if 'name' not in cols or 'price' not in cols:
                    raise ImportFileError(COLUMNS_MESSAGE)
                continue
            if len(records) >= MAX_ROWS:
                raise ImportFileError(
                    f'Too many rows. A file can have at most {MAX_ROWS} tests; split it and upload in parts.')
            records.append((line, {
                f: (cells[i] if i < len(cells) else '')
                for f, i in cols.items()
            }))
    except csv.Error:
        raise ImportFileError('This file could not be read as a CSV. Download the template and try again.')
    if header is None:
        raise ImportFileError(COLUMNS_MESSAGE)
    return records


def build_preview(raw, existing_names):
    """Parse an uploaded file into the preview payload. Saves nothing.

    `existing_names` are the names already on this centre's list. Each row gets a
    status: "new", "exists" (same name already listed — skipped, never updated)
    or "invalid" (errors say why). The first use of a name inside the file wins;
    later copies are invalid.
    """
    records = _read(_decode(raw))
    if not records:
        raise ImportFileError('No tests found in the file. Add one test per row under the heading row.')

    existing = {norm_name(n) for n in existing_names}
    seen, rows = set(), []
    counts = {'new': 0, 'exists': 0, 'invalid': 0}
    for line, cells in records:
        clean, errs = clean_fields(
            cells.get('name'), cells.get('modality'), cells.get('price'),
            cells.get('duration_minutes'), cells.get('prep_instructions'))
        errors = [m for msgs in errs.values() for m in msgs]
        key = norm_name(clean['name'])
        if key:
            if key in seen:
                errors.append('Repeated in this file')
            seen.add(key)
        state = 'invalid' if errors else ('exists' if key in existing else 'new')
        counts[state] += 1
        rows.append({'row': line, **clean, 'status': state, 'errors': errors})
    return {'rows': rows, 'counts': counts}
