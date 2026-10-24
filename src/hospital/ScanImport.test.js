import { act, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import API from '../services/api';
import ScanImport, { importSummary } from './ScanImport';
import Hdashboard from './Hdashboard';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: { get: jest.fn(), post: jest.fn(), patch: jest.fn(), delete: jest.fn() },
  logoutUser: jest.fn(),
}));

const unit = { one: 'test', many: 'Tests' };

const row = (n, over = {}) => ({
  row: n, name: `Test ${n}`, modality: 'Blood Test', price: 100 * n, duration_minutes: 15,
  prep_instructions: '', status: 'new', errors: [], ...over,
});
const PREVIEW = {
  data: {
    rows: [
      row(2, { name: 'CBC', price: 350, prep_instructions: 'No fasting' }),
      row(3, { name: 'Lipid Profile', price: 400 }),
      row(4, { name: 'Thyroid Profile', status: 'exists' }),
      row(5, { name: 'Bad one', price: null, status: 'invalid', errors: ['Price is missing'] }),
    ],
    counts: { new: 2, exists: 1, invalid: 1 },
  },
};
const REJECT_400 = (data) => ({ response: { status: 400, data } });

const rowOf = (label) => screen.getAllByRole('row').find((r) => within(r).queryByLabelText(label));
const importCalls = () => API.post.mock.calls.filter(([url]) => url === '/scans/import/');

const csv = () => new File(['Name,Price\nCBC,350\n'], 'prices.csv', { type: 'text/csv' });
const chooseFile = (file = csv()) => userEvent.upload(screen.getByLabelText('CSV file'), file);

const setup = (u = unit) => {
  const onDone = jest.fn();
  const onClose = jest.fn();
  render(<ScanImport centerId={7} unit={u} onDone={onDone} onClose={onClose} />);
  return { onDone, onClose };
};

// The preview, loaded.
const withPreview = async () => {
  API.post.mockResolvedValueOnce(PREVIEW);
  const mocks = setup();
  await chooseFile();
  await screen.findByText('Already listed - skipped');
  return mocks;
};

beforeEach(() => API.post.mockReset());

describe('template', () => {
  const readBytes = (blob) => new Promise((resolve) => {
    const fr = new FileReader();
    fr.onload = () => resolve(Array.from(new Uint8Array(fr.result)));
    fr.readAsArrayBuffer(blob);
  });

  const download = async (u) => {
    let blob;
    window.URL.createObjectURL = jest.fn((b) => { blob = b; return 'blob:template'; });
    window.URL.revokeObjectURL = jest.fn();
    const clicked = [];
    const click = jest.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function () {
      clicked.push({ href: this.href, download: this.download });
    });
    setup(u);

    await userEvent.click(screen.getByRole('button', { name: 'Download template' }));

    expect(clicked).toEqual([{ href: 'blob:template', download: 'tokenwalla-tests-template.csv' }]);
    expect(window.URL.revokeObjectURL).toHaveBeenCalledWith('blob:template');
    const bytes = await readBytes(blob);
    expect(bytes.slice(0, 3)).toEqual([0xEF, 0xBB, 0xBF]);                  // BOM so Excel reads UTF-8
    const body = bytes.slice(3);
    expect(body.every((b) => b < 128)).toBe(true);                          // nothing to mangle
    click.mockRestore();
    return String.fromCharCode(...body).trim().split('\r\n');
  };

  it('a blood centre gets a UTF-8 CSV with the header and two blood example rows', async () => {
    expect(await download(unit)).toEqual([
      'Name,Type,Price,Duration (min),Before you come',
      'Complete Blood Count (CBC),Blood Test,350,15,No fasting needed',
      'Lipid Profile,Blood Test,650,15,12 hours fasting. Water is fine.',
    ]);
  });

  it('a scanning centre gets scan examples, never a blood test it could import by mistake', async () => {
    expect(await download({ one: 'scan', many: 'Scans' })).toEqual([
      'Name,Type,Price,Duration (min),Before you come',
      'MRI Brain,MRI,4500,45,Remove all metal objects',
      'X-Ray Chest,X-Ray,400,10,Remove jewellery and metal',
    ]);
  });
});

describe('preview', () => {
  it('posts the file as multipart to the preview endpoint, with the centre', async () => {
    API.post.mockResolvedValueOnce(PREVIEW);
    setup();
    await chooseFile();
    await screen.findByText('Already listed - skipped');

    expect(API.post).toHaveBeenCalledTimes(1);
    const [url, body, config] = API.post.mock.calls[0];
    expect(url).toBe('/scans/import-preview/');
    expect(body).toBeInstanceOf(FormData);
    expect(body.get('center')).toBe('7');
    expect(body.get('file').name).toBe('prices.csv');
    expect(config).toEqual({ headers: { 'Content-Type': 'multipart/form-data' } });
  });

  it('shows new rows as editable and ticked, listed rows greyed, bad rows with their errors', async () => {
    await withPreview();

    expect(screen.getByText((_, el) => el.textContent === '2 new, 1 already listed, 1 with problems')).toBeTruthy();

    // New: a ticked checkbox and an input per field.
    expect(screen.getByLabelText('Add row 2')).toBeChecked();
    expect(screen.getByLabelText('Name for row 2')).toHaveValue('CBC');
    expect(screen.getByLabelText('Type for row 2')).toHaveValue('Blood Test');
    expect(screen.getByLabelText('Price for row 2')).toHaveValue(350);
    expect(screen.getByLabelText('Minutes for row 2')).toHaveValue(15);
    expect(screen.getByLabelText('Before you come for row 2')).toHaveValue('No fasting');

    // Listed: skipped, nothing to tick or edit.
    expect(screen.queryByLabelText('Add row 4')).toBeNull();
    expect(screen.queryByLabelText('Name for row 4')).toBeNull();
    expect(screen.getByText('Thyroid Profile')).toBeTruthy();

    // Invalid: the reason, and the instruction to fix the file.
    expect(screen.queryByLabelText('Add row 5')).toBeNull();
    expect(screen.getByText('Price is missing')).toBeTruthy();
    expect(screen.getByText(/Fix them in your file and upload it again/)).toBeTruthy();

    expect(screen.getByRole('button', { name: 'Add 2 tests' })).toBeEnabled();
  });

  it('shows the server message at step one when the file is refused, and no table', async () => {
    API.post.mockRejectedValueOnce(REJECT_400({ message: 'Save the file as CSV (in Excel: File > Save As > CSV) and upload that.' }));
    setup();
    await chooseFile(new File(['x'], 'prices.xlsx'));

    expect(await screen.findByRole('alert')).toHaveTextContent('Save the file as CSV');
    expect(screen.queryByRole('table')).toBeNull();
    expect(screen.queryByRole('button', { name: /^Add / })).toBeNull();
  });

  it('Cancel closes the card', async () => {
    const { onClose } = setup();
    await userEvent.click(screen.getByRole('button', { name: 'Cancel' }));
    expect(onClose).toHaveBeenCalledTimes(1);
  });
});

describe('adding', () => {
  it('posts only the ticked rows with their edits, and nothing about slots, days or collection mode', async () => {
    await withPreview();

    await userEvent.click(screen.getByLabelText('Add row 2'));                  // leave CBC out
    const price = screen.getByLabelText('Price for row 3');
    await userEvent.clear(price);
    await userEvent.type(price, '450');
    await userEvent.type(screen.getByLabelText('Before you come for row 3'), '12 hours fasting');
    expect(screen.getByRole('button', { name: 'Add 1 test' })).toBeEnabled();

    API.post.mockResolvedValueOnce({ data: { created: 1, skipped: [], scans: [] } });
    await userEvent.click(screen.getByRole('button', { name: 'Add 1 test' }));

    await waitFor(() => expect(importCalls()).toHaveLength(1));
    expect(importCalls()[0]).toEqual(['/scans/import/', {
      center: 7,
      rows: [{
        name: 'Lipid Profile', modality: 'Blood Test', price: 450,
        duration_minutes: 15, prep_instructions: '12 hours fasting',
      }],
    }]);
    const sent = importCalls()[0][1];
    expect(Object.keys(sent)).toEqual(['center', 'rows']);
    expect(Object.keys(sent.rows[0]).sort()).toEqual(
      ['duration_minutes', 'modality', 'name', 'prep_instructions', 'price']);
  });

  it('a cleared price goes up as null, never as 0', async () => {
    await withPreview();
    await userEvent.click(screen.getByLabelText('Add row 3'));
    await userEvent.clear(screen.getByLabelText('Price for row 2'));
    API.post.mockResolvedValueOnce({ data: { created: 0, skipped: [], scans: [] } });
    await userEvent.click(screen.getByRole('button', { name: 'Add 1 test' }));

    await waitFor(() => expect(importCalls()).toHaveLength(1));
    expect(importCalls()[0][1].rows[0].price).toBeNull();
  });

  it('cannot add with nothing ticked', async () => {
    await withPreview();
    await userEvent.click(screen.getByLabelText('Add row 2'));
    await userEvent.click(screen.getByLabelText('Add row 3'));

    const btn = screen.getByRole('button', { name: 'Add 0 tests' });
    expect(btn).toBeDisabled();
    await userEvent.click(btn);
    expect(importCalls()).toHaveLength(0);
    expect(screen.getAllByText('Left out')).toHaveLength(2);
  });

  it('a double-click posts once', async () => {
    await withPreview();
    let finish;
    API.post.mockReturnValueOnce(new Promise((resolve) => { finish = resolve; }));

    await userEvent.dblClick(screen.getByRole('button', { name: 'Add 2 tests' }));

    expect(importCalls()).toHaveLength(1);
    expect(screen.getByRole('button', { name: 'Adding…' })).toBeDisabled();
    finish({ data: { created: 2, skipped: [], scans: [] } });
    await waitFor(() => expect(screen.getByRole('button', { name: 'Add 2 tests' })).toBeEnabled());
  });

  it('on success hands the created and skipped counts to onDone', async () => {
    const { onDone } = await withPreview();
    API.post.mockResolvedValueOnce({
      data: { created: 1, skipped: [{ name: 'Lipid Profile', reason: 'Already listed' }], scans: [{ id: 1 }] },
    });
    await userEvent.click(screen.getByRole('button', { name: 'Add 2 tests' }));

    await waitFor(() => expect(onDone).toHaveBeenCalledWith({ created: 1, skipped: 1 }));
  });

  it('on a 400 keeps the preview and edits, shows the message, and puts each error on its own row', async () => {
    const { onDone } = await withPreview();
    await userEvent.click(screen.getByLabelText('Add row 2'));                  // only Lipid is sent: index 0
    const price = screen.getByLabelText('Price for row 3');
    await userEvent.clear(price);
    await userEvent.type(price, '999');
    API.post.mockRejectedValueOnce(REJECT_400({
      message: 'Some rows could not be added. Nothing was saved.',
      errors: [{ index: 0, name: 'Lipid Profile', errors: { price: ['Price is too high.'] } }],
    }));
    await userEvent.click(screen.getByRole('button', { name: 'Add 1 test' }));

    expect(await screen.findByRole('alert')).toHaveTextContent('Nothing was saved');
    expect(within(rowOf('Name for row 3')).getByText('Price: Price is too high.')).toBeTruthy();
    expect(within(rowOf('Name for row 2')).queryByRole('list')).toBeNull();
    expect(screen.getByLabelText('Price for row 3')).toHaveValue(999);          // edit survived
    expect(screen.getByLabelText('Add row 2')).not.toBeChecked();               // so did the untick
    expect(onDone).not.toHaveBeenCalled();
    expect(screen.getByRole('button', { name: 'Add 1 test' })).toBeEnabled();   // can fix and retry
  });
});

describe('robustness', () => {
  it('a double-click inside one tick still posts once (the ref guard, not the disabled button)', async () => {
    await withPreview();
    let finish;
    API.post.mockReturnValueOnce(new Promise((resolve) => { finish = resolve; }));
    const btn = screen.getByRole('button', { name: 'Add 2 tests' });

    act(() => { btn.click(); btn.click(); });

    expect(importCalls()).toHaveLength(1);
    finish({ data: { created: 2, skipped: [], scans: [] } });
    await waitFor(() => expect(screen.getByRole('button', { name: 'Add 2 tests' })).toBeEnabled());
  });

  it('choosing a file clears the input so the same fixed file can be chosen again', async () => {
    API.post.mockResolvedValue(PREVIEW);
    setup();
    const input = screen.getByLabelText('CSV file');
    // user-event fakes input.files, so watch the reset itself: a browser only
    // fires change for the same file again if value was cleared.
    const resets = [];
    Object.defineProperty(input, 'value', { configurable: true, get: () => '', set: (v) => resets.push(v) });

    await userEvent.upload(input, csv());
    await screen.findByText('Already listed - skipped');
    expect(resets).toEqual(['']);

    await userEvent.upload(input, csv());
    await waitFor(() => expect(API.post).toHaveBeenCalledTimes(2));
  });

  it('while a second file is being read the old preview is hidden and cannot be added', async () => {
    await withPreview();
    let finish;
    API.post.mockReturnValueOnce(new Promise((resolve) => { finish = resolve; }));

    await chooseFile(new File(['x'], 'next.csv'));

    expect(screen.getByLabelText('CSV file')).toBeDisabled();
    expect(screen.queryByRole('table')).toBeNull();
    expect(screen.queryByRole('button', { name: /^Add / })).toBeNull();
    finish({ data: { rows: [row(2, { name: 'Only one' })], counts: { new: 1, exists: 0, invalid: 0 } } });
    expect(await screen.findByLabelText('Name for row 2')).toHaveValue('Only one');
    expect(screen.getByRole('button', { name: 'Add 1 test' })).toBeEnabled();
  });

  it('a failed second file keeps the first preview', async () => {
    await withPreview();
    API.post.mockRejectedValueOnce(REJECT_400({ message: 'Only .csv files can be imported.' }));
    await chooseFile(new File(['x'], 'next.txt'));

    expect(await screen.findByRole('alert')).toHaveTextContent('Only .csv files');
    expect(screen.getByLabelText('Name for row 2')).toHaveValue('CBC');
  });

  it('choosing a new file clears the previous add errors', async () => {
    await withPreview();
    API.post.mockRejectedValueOnce(REJECT_400({
      message: 'Some rows could not be added.',
      errors: [{ index: 0, name: 'CBC', errors: { price: ['Price is too high.'] } }],
    }));
    await userEvent.click(screen.getByRole('button', { name: 'Add 2 tests' }));
    await screen.findByText('Price: Price is too high.');

    API.post.mockResolvedValueOnce(PREVIEW);
    await chooseFile();

    await waitFor(() => expect(screen.queryByText('Price: Price is too high.')).toBeNull());
    expect(screen.queryByText('Some rows could not be added.')).toBeNull();
  });

  it.each([
    ['a network failure', new Error('Network Error')],
    ['a 500 with an HTML body', { response: { status: 500, data: '<html>Server Error</html>' } }],
  ])('%s shows a plain message and leaves Add usable', async (_, failure) => {
    const { onDone } = await withPreview();
    API.post.mockRejectedValueOnce(failure);
    await userEvent.click(screen.getByRole('button', { name: 'Add 2 tests' }));

    expect(await screen.findByRole('alert')).toHaveTextContent('Could not add them. Please try again.');
    expect(onDone).not.toHaveBeenCalled();
    expect(screen.getByRole('button', { name: 'Add 2 tests' })).toBeEnabled();
  });

  it('a network failure while reading the file shows a plain message', async () => {
    API.post.mockRejectedValueOnce(new Error('Network Error'));
    setup();
    await chooseFile();
    expect(await screen.findByRole('alert')).toHaveTextContent('Could not read that file. Please try again.');
    expect(screen.getByLabelText('CSV file')).toBeEnabled();
  });
});

describe('importSummary', () => {
  it('says what was added, what was skipped, and that slots are still to do', () => {
    expect(importSummary({ created: 12, skipped: 3 }, unit)).toBe(
      'Added 12 tests. 3 already listed were skipped. They have no time slots yet - open each to add slots so patients can book online.');
  });
  it('drops the skipped sentence when nothing was skipped, and uses the singular', () => {
    expect(importSummary({ created: 1, skipped: 0 }, unit)).toBe(
      'Added 1 test. They have no time slots yet - open each to add slots so patients can book online.');
  });
  it('does not mention slots when nothing was added, and follows the scan wording', () => {
    expect(importSummary({ created: 0, skipped: 1 }, { one: 'scan', many: 'Scans' })).toBe(
      'Added 0 scans. 1 already listed was skipped.');
  });
});

describe('Hdashboard', () => {
  const dashboard = (kind) => {
    localStorage.setItem('access', 'tok');
    localStorage.setItem('user', JSON.stringify({ role: 'hospital', hospital: { id: 7, name: 'Lotus Lab', kind } }));
    API.get.mockImplementation((url) => {
      if (url === '/scans/') return Promise.resolve({ data: [] });
      if (url.startsWith('/doctors/')) return Promise.resolve({ data: [] });
      if (url.startsWith('/bookings/queue/')) return Promise.resolve({ data: { waiting: [], onHold: [], inProgress: [], completed: [] } });
      return Promise.reject(new Error('not found'));
    });
    render(<MemoryRouter initialEntries={['/?tab=doctors']}><Hdashboard /></MemoryRouter>);
  };
  afterEach(() => localStorage.clear());

  it('a centre can import, and a successful import refreshes the list and toasts the result', async () => {
    dashboard('BLOOD_CENTER');
    await userEvent.click(await screen.findByRole('button', { name: /Import from file/ }));
    expect(screen.queryByText(/No scans listed yet/)).toBeNull();               // card replaces the empty state

    API.post.mockResolvedValueOnce(PREVIEW);
    await chooseFile();
    await screen.findByText('Already listed - skipped');
    const listed = API.get.mock.calls.filter(([u]) => u === '/scans/').length;

    API.post.mockResolvedValueOnce({ data: { created: 2, skipped: [], scans: [] } });
    await userEvent.click(screen.getByRole('button', { name: 'Add 2 tests' }));

    expect(await screen.findByText(/Added 2 tests\./)).toBeTruthy();
    expect(screen.queryByText('Download template')).toBeNull();                 // card closed
    expect(API.get.mock.calls.filter(([u]) => u === '/scans/').length).toBeGreaterThan(listed);
    expect(importCalls()[0][1].center).toBe(7);
  });

  it('a hospital that only sells consultations has no import button', async () => {
    dashboard('HOSPITAL');
    await screen.findByRole('button', { name: /Add Doctor/ });
    expect(screen.queryByRole('button', { name: /Import from file/ })).toBeNull();
  });
});
