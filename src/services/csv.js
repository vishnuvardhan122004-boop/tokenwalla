// A name someone typed lands in a file a person opens in Excel, so neutralise the
// formula-trigger characters before quoting. One copy for every CSV download.
export const csvCell = (v) => {
  const s = String(v ?? '');
  return `"${(/^[=+\-@]/.test(s) ? `'${s}` : s).replace(/"/g, '""')}"`;
};

export const csvText = (rows) => rows.map((cols) => cols.map(csvCell).join(',')).join('\r\n');
