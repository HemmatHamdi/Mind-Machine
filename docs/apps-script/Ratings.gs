/**
 * Masari ratings → Google Sheet (separate from the existing "رأيك يهمنا" script).
 *
 * Saves every 👍/👎 on a chat reply and every "does this suggestion fit?" answer,
 * with the optional reason, into a tab called "Ratings". No name, email or question
 * text is ever sent by the site.
 *
 * Setup (once):
 *  1. Open https://script.google.com → New project. Paste this whole file.
 *  2. Put your Sheet's ID in SHEET_ID (the long part of the Sheet URL between /d/ and /edit).
 *  3. Deploy → New deployment → type "Web app" → Execute as: Me → Who has access: Anyone → Deploy.
 *  4. Copy the Web app URL into frontend/config.js as RATINGS_URL.
 */
const SHEET_ID = 'PUT_YOUR_SHEET_ID_HERE';
const TAB = 'Ratings';
const HEADERS = ['time', 'kind', 'rating', 'reason', 'reply_excerpt', 'top_pathway', 'lang', 'id'];

function doPost(e) {
  try {
    const d = JSON.parse(e.postData.contents);
    if (d.v !== 2 || ['reply', 'result'].indexOf(d.kind) < 0) return reply_('bad');
    const sheet = getSheet_();
    const id = clip_(d.rid, 40);
    // The site retries when offline; the same id is only written once.
    if (id && sheet.getLastRow() > 1) {
      const ids = sheet.getRange(2, 8, sheet.getLastRow() - 1, 1).getValues().map((r) => r[0]);
      if (ids.indexOf(id) >= 0) return reply_('ok');
    }
    sheet.appendRow([new Date(), d.kind, clip_(d.rating, 40), clip_(d.reason, 500),
                     clip_(d.reply, 600), clip_(d.top, 80), d.lang === 'en' ? 'en' : 'ar', id]);
    return reply_('ok');
  } catch (err) {
    return reply_('bad');
  }
}

function getSheet_() {
  const book = SpreadsheetApp.openById(SHEET_ID);
  const sheet = book.getSheetByName(TAB) || book.insertSheet(TAB);
  if (sheet.getLastRow() === 0) sheet.appendRow(HEADERS);
  return sheet;
}

// Text only, length-limited, and never treated as a formula (=, +, -, @ at the start).
function clip_(value, max) {
  const text = String(value == null ? '' : value).slice(0, max);
  return /^[=+\-@]/.test(text) ? "'" + text : text;
}

function reply_(text) {
  return ContentService.createTextOutput(text);
}
