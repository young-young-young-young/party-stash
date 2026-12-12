const stashColumns = ['Category', 'Item', 'Qty', 'Estimated total (GP)', 'Origin', 'Effects / notes'];
const logColumns = ['Time (Taipei)', 'Action', 'Item', 'Category', 'Quantity changed', 'Quantity after'];
const firstItemRow = 5;

function doGet() {
  return reply(() => {
    const sheet = inventorySheet();
    const rows = readRows(sheet);
    if (rows.some(isEmptyStock)) {
      return locked(() => inventoryPayload(removeEmptyStock(sheet, readRows(sheet))));
    }
    return inventoryPayload(rows);
  });
}

function doPost(event) {
  return reply(() => {
    const body = event && event.postData && event.postData.contents;
    if (!body || body.length > 5000) throw new StashError('Invalid inventory request.');
    let request;
    try { request = JSON.parse(body); }
    catch (_) { throw new StashError('Invalid inventory request.'); }
    if (!request || !['use', 'add'].includes(request.action)) throw new StashError('Unknown inventory action.');
    return locked(() => {
      const sheet = inventorySheet();
      const rows = removeEmptyStock(sheet, readRows(sheet));
      const change = request.action === 'use' ? useItem(sheet, rows, request) : addItem(sheet, rows, request);
      commitChange(sheet, change);
      const previous = rows.findIndex(item => item.row === change.item.row);
      if (previous === -1) rows.push(change.item);
      else rows[previous] = change.item;
      return inventoryPayload(rows);
    });
  });
}

function inventorySheet() {
  const id = PropertiesService.getScriptProperties().getProperty('STASH_SPREADSHEET_ID');
  if (!id) throw new StashError('The inventory connection has not been configured.');
  const sheet = SpreadsheetApp.openById(id).getSheetByName('Party Stash');
  if (!sheet) throw new StashError('The Party Stash tab is missing.');
  checkHeaders(sheet);
  return sheet;
}

function checkHeaders(sheet) {
  const headers = sheet.getRange(firstItemRow - 1, 1, 1, stashColumns.length).getValues()[0];
  if (!stashColumns.every((heading, index) => heading === String(headers[index]).trim())) {
    throw new StashError('The Party Stash column headers have changed.');
  }
}

function readRows(sheet) {
  const height = sheet.getLastRow() - firstItemRow + 1;
  if (height <= 0) return [];
  return sheet.getRange(firstItemRow, 1, height, stashColumns.length).getValues().map((cells, index) => ({
    row: firstItemRow + index,
    category: String(cells[0]).trim(),
    name: String(cells[1]).trim(),
    quantity: cells[2],
    value: cells[3],
    description: String(cells[5]).trim(),
    blank: cells.every(cell => cell === '')
  }));
}

function isEmptyStock(item) {
  return item.name && item.quantity !== '' && Number(item.quantity) === 0;
}

function removeEmptyStock(sheet, rows) {
  const zeroes = rows.filter(isEmptyStock).map(item => `A${item.row}:F${item.row}`);
  if (!zeroes.length) return rows;
  sheet.getRangeList(zeroes).clearContent();
  SpreadsheetApp.flush();
  return readRows(sheet);
}

function inventoryPayload(rows) {
  return {
    ok: true,
    items: rows.filter(item => item.name && Number.isSafeInteger(Number(item.quantity)) && Number(item.quantity) > 0)
      .map(item => ({ row: item.row, name: item.name, category: item.category, quantity: Number(item.quantity), description: item.description }))
  };
}

function useItem(sheet, rows, request) {
  const name = field(request.name, 120, 'Item name');
  const category = field(request.category, 60, 'Category', true);
  const matches = rows.filter(item => normalize(item.name) === normalize(name) && normalize(item.category) === normalize(category));
  const target = matches.length === 1 ? matches[0] : matches.find(item => item.row === request.row);
  const quantity = Number(target && target.quantity);
  if (!Number.isSafeInteger(quantity) || quantity < 1) throw new StashError('This item is no longer available.');
  const item = { ...target, quantity: quantity - 1 };
  if (quantity === 1) {
    return { item, column: 1, values: Array(stashColumns.length).fill(null), action: 'Used', amount: 1 };
  }
  return { item, ...quantityChange(sheet, target, item.quantity), action: 'Used', amount: 1 };
}

function addItem(sheet, rows, request) {
  const name = field(request.name, 120, 'Item name');
  const category = field(request.category, 60, 'Category');
  const description = field(request.description, 700, 'Description', true);
  const existingName = field(request.existingName || '', 120, 'Existing item name', true);
  const quantity = request.quantity;
  if (!Number.isSafeInteger(quantity) || quantity < 1 || quantity > 9999) throw new StashError('Enter a quantity from 1 to 9,999.');
  const target = rows.find(item => item.name && (normalize(item.name) === normalize(name) ||
    normalize(item.name) === normalize(existingName)) && (!item.category || normalize(item.category) === normalize(category)));
  if (target) {
    const before = Number(target.quantity);
    if (!Number.isSafeInteger(before) || before < 1 || !Number.isSafeInteger(before + quantity)) {
      throw new StashError('Check this item’s quantity in the sheet before adding to it.');
    }
    const item = { ...target, quantity: before + quantity };
    return { item, ...quantityChange(sheet, target, item.quantity), action: 'Added', amount: quantity };
  }
  const openRow = rows.find(item => item.blank);
  const row = openRow ? openRow.row : Math.max(firstItemRow, sheet.getLastRow() + 1);
  return {
    item: { row, name, category, quantity, description },
    column: 1,
    values: [category, name, quantity, null, null, description],
    action: 'Added',
    amount: quantity
  };
}

function quantityChange(sheet, item, quantity) {
  if (typeof item.value === 'number' && !sheet.getRange(item.row, 4).getFormula()) {
    const estimate = Math.round(item.value * quantity / Number(item.quantity) * 100) / 100;
    return { column: 3, values: [quantity, estimate] };
  }
  return { column: 3, values: [quantity] };
}

function commitChange(sheet, change) {
  const book = sheet.getParent();
  const log = book.getSheetByName('Inventory Log');
  const headers = log?.getRange(1, 1, 1, logColumns.length).getValues()[0];
  if (!headers || !logColumns.every((label, index) => label === String(headers[index]).trim())) {
    throw new StashError('The Inventory Log tab or its headers are missing.');
  }

  const { item, column, values, action, amount } = change;
  const sheetId = sheet.getSheetId();
  const requests = [];
  if (item.row > sheet.getMaxRows()) {
    requests.push({ appendDimension: { sheetId, dimension: 'ROWS', length: item.row - sheet.getMaxRows() } });
  }
  requests.push({
    updateCells: {
      start: { sheetId, rowIndex: item.row - 1, columnIndex: column - 1 },
      rows: [{ values: values.map(valueCell) }],
      fields: 'userEnteredValue'
    }
  });
  const time = Utilities.formatDate(new Date(), 'Asia/Taipei', "yyyy-MM-dd'T'HH:mm:ss'Z'");
  const serial = (Date.parse(time) - Date.UTC(1899, 11, 30)) / 86400000;
  const timestamp = {
    ...valueCell(serial),
    userEnteredFormat: { numberFormat: { type: 'DATE_TIME', pattern: 'yyyy-mm-dd hh:mm:ss' } }
  };
  requests.push({
    appendCells: {
      sheetId: log.getSheetId(),
      rows: [{ values: [timestamp, ...[action, item.name, item.category, amount, item.quantity].map(valueCell)] }],
      fields: 'userEnteredValue,userEnteredFormat.numberFormat'
    }
  });
  // The Sheets API commits the stock update and its log row together.
  Sheets.Spreadsheets.batchUpdate({ requests }, book.getId());
}

function valueCell(value) {
  if (value === null) return {};
  const userEnteredValue = typeof value === 'number' ? { numberValue: value } : { stringValue: value };
  return { userEnteredValue };
}

function field(value, max, label, optional) {
  if (typeof value !== 'string') throw new StashError(`${label} is invalid.`);
  const trimmed = value.trim();
  if ((!optional && !trimmed) || trimmed.length > max || /[\u0000-\u0008\u000b\u000c\u000e-\u001f]/.test(trimmed)) {
    throw new StashError(`${label} is invalid.`);
  }
  return trimmed;
}

function normalize(value) {
  return value.normalize('NFKC').toLowerCase().replace(/[‘’]/g, "'").replace(/\s+/g, ' ').trim();
}

function locked(action) {
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(10000)) throw new StashError('The inventory is busy. Try again in a moment.');
  try { return action(); }
  finally { lock.releaseLock(); }
}

function reply(action) {
  let result;
  try { result = action(); }
  catch (error) {
    if (!(error instanceof StashError)) console.error(error);
    result = { ok: false, message: error instanceof StashError ? error.message : 'Google Sheets could not complete this request.' };
  }
  return ContentService.createTextOutput(JSON.stringify(result)).setMimeType(ContentService.MimeType.JSON);
}

class StashError extends Error {}
