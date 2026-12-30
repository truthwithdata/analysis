/**
 * Free Google review tracker for Google Sheets (Apps Script)
 * Truth with Data, December 2026. MIT licence. Guide:
 * https://truthwithdata.com/blog/how-to-track-google-reviews-for-free.html
 *
 * What it does
 *   - "Businesses" tab: you list your business and up to 3+ competitors with their Google Maps links.
 *   - "Tracker" tab: one row per week, a rating and a review count for each business.
 *   - Every Monday morning it adds this week's row, works out what changed,
 *     writes a "Summary" tab and emails you the summary with the links to check.
 *   - You type in the numbers you see on Google Maps (about 5 minutes a week).
 *
 * What it does NOT do: fetch ratings from Google automatically. Google's Maps Platform
 * terms don't allow storing Places data (such as ratings) outside Google's services, so
 * this tracker only stores numbers you record yourself. See the guide for details.
 *
 * Set up: Extensions > Apps Script, paste this file, save, reload the sheet, then use the
 * "Review tracker" menu: 1. Set up the sheet, 2. (fill in Businesses), 3. Start weekly emails.
 */

var BUSINESSES = 'Businesses';
var TRACKER = 'Tracker';
var SUMMARY = 'Summary';

function onOpen() {
  SpreadsheetApp.getUi()
    .createMenu('Review tracker')
    .addItem('1. Set up the sheet', 'setUp')
    .addItem('2. Update Tracker columns from Businesses', 'buildTracker')
    .addItem('3. Start weekly emails (Mondays, 8am)', 'startWeeklyEmails')
    .addSeparator()
    .addItem('Run the weekly update now', 'weeklyRun')
    .addItem('Stop weekly emails', 'stopWeeklyEmails')
    .addToUi();
}

/** Creates the Businesses tab with example rows, then the Tracker. Safe to run again. */
function setUp() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var b = ss.getSheetByName(BUSINESSES);
  if (!b) {
    b = ss.insertSheet(BUSINESSES);
    b.getRange(1, 1, 5, 3).setValues([
      ['Business name', 'Google Maps link', 'Is this you? (yes/no)'],
      ['Your business', 'https://maps.google.com/?q=Your+business', 'yes'],
      ['Competitor 1', 'https://maps.google.com/?q=Competitor+1', 'no'],
      ['Competitor 2', 'https://maps.google.com/?q=Competitor+2', 'no'],
      ['Competitor 3', 'https://maps.google.com/?q=Competitor+3', 'no']
    ]);
    b.getRange(1, 1, 1, 3).setFontWeight('bold');
    b.setFrozenRows(1);
  }
  buildTracker();
}

/** Reads the Businesses tab: [{name, link, you}] */
function readBusinesses_() {
  var b = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(BUSINESSES);
  if (!b) throw new Error('No "' + BUSINESSES + '" tab. Run "1. Set up the sheet" first.');
  var rows = b.getDataRange().getValues().slice(1);
  var out = [];
  rows.forEach(function (r) {
    var name = String(r[0] || '').trim();
    if (name) out.push({ name: name, link: String(r[1] || '').trim(), you: /^y/i.test(String(r[2] || '')) });
  });
  if (!out.length) throw new Error('Add at least one business to the "' + BUSINESSES + '" tab.');
  return out;
}

/** Makes sure the Tracker has a "rating" and a "reviews" column for every business. Never deletes data. */
function buildTracker() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var t = ss.getSheetByName(TRACKER) || ss.insertSheet(TRACKER);
  var lastCol = Math.max(t.getLastColumn(), 1);
  var header = t.getRange(1, 1, 1, lastCol).getValues()[0];
  if (header[0] !== 'Week of') {
    t.getRange(1, 1).setValue('Week of');
    header[0] = 'Week of';
  }
  readBusinesses_().forEach(function (biz) {
    [' rating', ' reviews'].forEach(function (suffix) {
      if (header.indexOf(biz.name + suffix) === -1) {
        var col = header.length + 1;
        t.getRange(1, col).setValue(biz.name + suffix);
        header[col - 1] = biz.name + suffix;
      }
    });
  });
  t.getRange(1, 1, 1, header.length).setFontWeight('bold');
  t.setFrozenRows(1);
  t.setFrozenColumns(1);
}

/** Monday of the week containing `d`, as yyyy-MM-dd in the sheet's time zone. */
function weekKey_(d, tz) {
  var day = Number(Utilities.formatDate(d, tz, 'u')); // 1 = Monday ... 7 = Sunday
  var monday = new Date(d.getTime() - (day - 1) * 24 * 3600 * 1000);
  return Utilities.formatDate(monday, tz, 'yyyy-MM-dd');
}

function isNum_(v) { return v !== '' && v !== null && !isNaN(Number(v)); }

/** The weekly job: summary of the weeks filled in so far, this week's new row, and the email. */
function weeklyRun() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var tz = ss.getSpreadsheetTimeZone();
  buildTracker();
  var t = ss.getSheetByName(TRACKER);
  var data = t.getDataRange().getValues();
  var header = data[0];
  var businesses = readBusinesses_();

  // 1. Summarise each business from the rows that have both numbers filled in.
  var lines = [], alerts = [], table = [];
  var you = null;
  businesses.forEach(function (biz) {
    var rc = header.indexOf(biz.name + ' rating'), nc = header.indexOf(biz.name + ' reviews');
    var pts = [];
    for (var i = 1; i < data.length; i++) {
      var row = data[i];
      if (row[0] instanceof Date && isNum_(row[rc]) && isNum_(row[nc])) {
        pts.push({ date: row[0], r: Number(row[rc]), n: Number(row[nc]) });
      }
    }
    var s = summarise_(pts);
    s.name = biz.name; s.link = biz.link; s.you = biz.you;
    if (biz.you && !you) you = s;
    table.push(s);
  });

  table.forEach(function (s) {
    if (!s.latest) { lines.push(s.name + ': no numbers yet.'); return; }
    var txt = s.name + ': ' + s.latest.r.toFixed(1) + ' stars from ' + s.latest.n + ' reviews';
    if (s.prev) txt += ' (' + signed_(s.latest.n - s.prev.n) + ' reviews, rating ' + signedRating_(s.latest.r - s.prev.r) + ' since the week before)';
    lines.push(txt);
    if (s.prev && s.latest.n < s.prev.n) alerts.push(s.name + ': review count went DOWN by ' + (s.prev.n - s.latest.n) + ' (reviews removed or a typo?).');
    if (s.you && s.prev && s.latest.r < s.prev.r) alerts.push('Your shown rating fell from ' + s.prev.r.toFixed(1) + ' to ' + s.latest.r.toFixed(1) + '. Check your newest reviews and reply.');
    if (s.you && s.base && s.weeks >= 4 && s.latest.n === s.base.n) alerts.push('You have had no new reviews for ' + Math.round(s.weeks) + ' weeks.');
  });
  if (you && you.base) {
    table.forEach(function (s) {
      if (!s.you && s.base && s.gained > you.gained && s.gained >= 2) {
        alerts.push(s.name + ' gained ' + s.gained + ' reviews over the last ' + Math.round(s.weeks) + ' weeks, you gained ' + you.gained + '.');
      }
    });
  }

  // 2. Summary tab.
  var sum = ss.getSheetByName(SUMMARY) || ss.insertSheet(SUMMARY);
  sum.clear();
  var out = [['Business', 'Latest week', 'Rating', 'Reviews', 'New since previous week',
              'New over ~4 weeks', 'Reviews per week (~4 weeks)', 'Average stars of those new reviews', 'Google Maps link']];
  table.forEach(function (s) {
    if (!s.latest) { out.push([s.name, '', '', '', '', '', '', '', s.link]); return; }
    out.push([
      s.name,
      Utilities.formatDate(s.latest.date, tz, 'd MMM yyyy'),
      s.latest.r, s.latest.n,
      s.prev ? s.latest.n - s.prev.n : '',
      s.base ? s.gained : '',
      s.base ? Math.round(s.perWeek * 10) / 10 : '',
      s.implied,
      s.link
    ]);
  });
  sum.getRange(1, 1, out.length, out[0].length).setValues(out);
  sum.getRange(1, 1, 1, out[0].length).setFontWeight('bold');
  sum.setFrozenRows(1);
  sum.getRange(out.length + 2, 1).setValue('Updated ' + Utilities.formatDate(new Date(), tz, 'd MMM yyyy HH:mm') +
    '. "Average stars of those new reviews" is worked out from two rounded ratings, so it is only shown when enough new reviews arrived to make it accurate to half a star.');

  // 3. Add this week's row (once).
  var thisWeek = weekKey_(new Date(), tz);
  var last = data[data.length - 1][0];
  if (!(last instanceof Date) || weekKey_(last, tz) !== thisWeek) {
    var parts = thisWeek.split('-');
    t.appendRow([new Date(Number(parts[0]), Number(parts[1]) - 1, Number(parts[2]))]);
    t.getRange(t.getLastRow(), 1).setNumberFormat('d mmm yyyy');
  }

  // 4. Email.
  var body = 'This week\'s review tracker.\n\n' +
    (alerts.length ? 'Worth a look:\n- ' + alerts.join('\n- ') + '\n\n' : 'Nothing unusual since last time.\n\n') +
    'Latest numbers:\n- ' + lines.join('\n- ') + '\n\n' +
    'Please add this week\'s rating and review count for each business (row "' + thisWeek + '"):\n' +
    table.map(function (s) { return '- ' + s.name + ': ' + (s.link || '(no link)'); }).join('\n') +
    '\n\nYour sheet: ' + ss.getUrl() + '\n';
  MailApp.sendEmail(Session.getEffectiveUser().getEmail(), 'Review tracker: week of ' + thisWeek, body);
}

/** Latest point, the one before, and the point about 4 weeks earlier. */
function summarise_(pts) {
  var s = { latest: null, prev: null, base: null, gained: 0, weeks: 0, perWeek: 0, implied: '' };
  if (!pts.length) return s;
  pts.sort(function (a, b) { return a.date - b.date; });
  s.latest = pts[pts.length - 1];
  if (pts.length > 1) s.prev = pts[pts.length - 2];
  var cutoff = s.latest.date.getTime() - 27 * 24 * 3600 * 1000; // at least ~4 weeks back
  for (var i = pts.length - 2; i >= 0; i--) {
    if (pts[i].date.getTime() <= cutoff) { s.base = pts[i]; break; }
  }
  if (!s.base && pts.length > 1) s.base = pts[0]; // fewer than 4 weeks of data: use the first week
  if (s.base) {
    s.gained = s.latest.n - s.base.n;
    s.weeks = (s.latest.date - s.base.date) / (7 * 24 * 3600 * 1000);
    s.perWeek = s.weeks > 0 ? s.gained / s.weeks : 0;
    if (s.gained > 0) {
      // Average of the new reviews = (R2*N2 - R1*N1) / (N2 - N1). Each shown rating can be
      // off by up to 0.05 because Google rounds it, so the result can be off by up to
      // 0.05 * (N1 + N2) / (N2 - N1) stars. Only show it when that is half a star or less.
      var avg = (s.latest.r * s.latest.n - s.base.r * s.base.n) / s.gained;
      var err = 0.05 * (s.latest.n + s.base.n) / s.gained;
      s.implied = err <= 0.5 ? Math.max(1, Math.min(5, avg)).toFixed(1) + ' (give or take ' + err.toFixed(1) + ')'
                             : 'too few new reviews to tell';
    } else {
      s.implied = 'no new reviews';
    }
  }
  return s;
}

function signed_(x) { return (x > 0 ? '+' : '') + x; }
function signedRating_(x) { return Math.abs(x) < 0.05 ? 'unchanged' : (x > 0 ? '+' : '') + x.toFixed(1); }

/** Runs weeklyRun every Monday at about 8am. Removes any older copy of the trigger first. */
function startWeeklyEmails() {
  stopWeeklyEmails();
  ScriptApp.newTrigger('weeklyRun').timeBased().onWeekDay(ScriptApp.WeekDay.MONDAY).atHour(8).create();
  SpreadsheetApp.getActiveSpreadsheet().toast('Weekly emails are on: every Monday at about 8am.');
}

function stopWeeklyEmails() {
  ScriptApp.getProjectTriggers().forEach(function (tr) {
    if (tr.getHandlerFunction() === 'weeklyRun') ScriptApp.deleteTrigger(tr);
  });
}
