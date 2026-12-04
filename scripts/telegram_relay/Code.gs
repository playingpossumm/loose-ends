/**
 * Telegram relay: the bot's webhook, so nothing waits for a scheduled drain.
 *
 * Telegram pushes each update here the moment it is sent. A tap on the to-do checklist is
 * answered and ticked in the message at once; every update is then passed to the vault's
 * GitHub workflow (.github/workflows/telegram.yml), which saves the message or closes the
 * loop with scripts/telegram_capture.py --update, a minute or so later.
 *
 * The message is redrawn here with the same rules as render() in
 * scripts/telegram_checklist.py, so the workflow, which only redraws when the vault
 * disagrees, normally has nothing to change. Keep the two in step. That covers the "next
 * week" and "drop" buttons on a loop more than two weeks late, and the undo of a drop. The
 * update passed on carries relay_rendered: true once the message is drawn, so the workflow
 * draws it instead when this relay could not.
 *
 * It also keeps the clock for the vault's scheduled workflows: see CLOCK below.
 *
 * Script properties, under Project Settings > Script properties:
 *   TELEGRAM_TOKEN   the bot token: BRAIN_TELEGRAM_TOKEN in .env
 *   CHAT_ID          your chat: BRAIN_TELEGRAM_CHAT_ID in .env
 *   GITHUB_TOKEN     a fine-grained token, Contents: read and write, on the vault repository only
 *   GITHUB_REPO      the vault repository, as owner/name
 *   WEB_APP_URL      this script's web app URL, from Deploy > Manage deployments
 * setUpWebhook() adds WEBHOOK_KEY itself, and the clock keeps one clock_<job> property per job.
 *
 * Setup: deploy as a web app (execute as you, access: anyone), add the properties, then run
 * setUpWebhook and setUpClock once each from the editor. removeWebhook() goes back to
 * draining; stopClock() hands the schedule back to GitHub.
 */

var props = PropertiesService.getScriptProperties();

var FOOTER = "Tap a number once it's done, and again to undo.";
var LATE_NOTE = 'More than two weeks late: move it to next week, or drop it.';
var PER_ROW = 6;
var LINE = /^([☐☑✕]) (\d+)  (.+) · (.+)$/;
var MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

/** Telegram calls this. Returning nothing answers 200, which is what Telegram needs. */
function doPost(e) {
  // The key in the URL is the only thing that tells Telegram apart from anyone who finds it.
  if (!e || !e.parameter || e.parameter.key !== props.getProperty('WEBHOOK_KEY')) return;
  var update = JSON.parse(e.postData.contents);

  // Telegram resends an update it thinks went undelivered. Each is applied once.
  var cache = CacheService.getScriptCache();
  var seen = 'u' + update.update_id;
  if (cache.get(seen)) return;
  cache.put(seen, '1', 21600);

  var chat = String(props.getProperty('CHAT_ID'));
  var cq = update.callback_query;
  if (cq) {
    if (String(cq.from.id) !== chat || !cq.message || String(cq.message.chat.id) !== chat) return;
    // The tick on screen is a courtesy. Nothing here may stop the update reaching the vault.
    try {
      telegram('answerCallbackQuery', {callback_query_id: cq.id});
      update.relay_rendered = tickNow(cq) === true;
    } catch (err) {
      console.error('Could not tick the message: ' + err);
    }
  } else {
    var msg = update.message || update.channel_post;
    if (!msg || String(msg.chat.id) !== chat) return;
  }
  flushBacklog();
  var sent = false;
  try {
    sent = dispatch(update);
  } catch (err) {
    console.error('Could not reach GitHub: ' + err);
  }
  if (!sent) props.setProperty('pending_' + update.update_id, JSON.stringify(update));
}

/**
 * Draw the tap now, from the message as Telegram sent it with the tap: a tick or its undo, or
 * on a late line, a move to next week, a drop, or the undo of a drop. True once drawn.
 */
function tickNow(cq) {
  var data = String(cq.data || '');
  var action = data.split(':')[0];
  var key = data.slice(action.length + 1);
  if (['d', 'u', 's', 'k', 'r'].indexOf(action) === -1 || !key) return false;

  var msg = cq.message;
  var lines = String(msg.text || '').split('\n');
  var listed = {};
  lines.forEach(function (l) {
    var m = LINE.exec(l);
    if (m) listed[m[2]] = {title: m[3], when: m[4]};
  });
  // A checklist from before the list moved into the message: the workflow relabels it.
  if (!Object.keys(listed).length) return false;

  // One row per number. A late line has two more buttons carrying the same number.
  var buttons = [].concat.apply([], (msg.reply_markup || {}).inline_keyboard || []);
  var byNumber = {};
  buttons.forEach(function (b) {
    var n = String(b.text).replace(/\D/g, '');
    var bdata = String(b.callback_data || '');
    var act = bdata.split(':')[0];
    var k = bdata.slice(act.length + 1);
    if (!listed[n]) return;
    var r = byNumber[n] || (byNumber[n] = {n: n, key: k, title: listed[n].title,
                                           when: listed[n].when, state: 'open', late: false});
    if (act === 's' || act === 'k') {
      r.late = true;
    } else {
      r.key = k;
      r.state = act === 'u' ? 'done' : act === 'x' ? 'gone' : act === 'r' ? 'dropped' : 'open';
    }
  });
  var rows = Object.keys(byNumber).sort(function (a, b) { return a - b; })
      .map(function (n) { return byNumber[n]; });

  rows.forEach(function (r) {
    if (r.key !== key) return;
    if (action === 'd') r.state = 'done';
    else if (action === 'k') r.state = 'dropped';
    else if (action === 's') { r.state = 'open'; r.late = false; r.when = weekOn(); }
    else { r.state = 'open'; if (action === 'r') r.late = true; }
  });

  var out = render(lines[0], rows);
  telegram('editMessageText', {chat_id: msg.chat.id, message_id: msg.message_id, text: out.text,
                               parse_mode: 'HTML', reply_markup: {inline_keyboard: out.keyboard}});
  return true;
}

/** Seven days from today, drawn as the checklist draws a date: "10 Nov". */
function weekOn() {
  var d = new Date(Date.now() + 7 * 24 * 3600 * 1000);
  var parts = Utilities.formatDate(d, Session.getScriptTimeZone(), 'd M').split(' ');
  return parts[0] + ' ' + MONTHS[Number(parts[1]) - 1];
}

/** The same message render() in telegram_checklist.py draws. */
function render(head, rows) {
  var lines = [esc(head), ''];
  var buttons = [];
  var lateRows = [];
  rows.forEach(function (r) {
    if (r.state === 'done') {
      lines.push('☑ ' + r.n + '  <s>' + esc(r.title) + ' · ' + esc(r.when) + '</s>');
      buttons.push({text: '✓' + r.n, callback_data: 'u:' + r.key});
    } else if (r.state === 'dropped') {
      lines.push('✕ ' + r.n + '  <s>' + esc(r.title) + ' · ' + esc(r.when) + '</s>');
      buttons.push({text: '↺' + r.n, callback_data: 'r:' + r.key});
    } else if (r.state === 'gone') {
      lines.push('✕ ' + r.n + '  ' + esc(r.title) + ' · not in the vault');
      buttons.push({text: '✕' + r.n, callback_data: 'x'});
    } else {
      lines.push('☐ ' + r.n + '  ' + esc(r.title) + ' · ' + esc(r.when));
      buttons.push({text: String(r.n), callback_data: 'd:' + r.key});
      if (r.late) {
        lateRows.push([{text: r.n + ' · next week', callback_data: 's:' + r.key},
                       {text: r.n + ' · drop', callback_data: 'k:' + r.key}]);
      }
    }
  });
  lines.push('', esc(FOOTER));
  if (lateRows.length) lines.push(esc(LATE_NOTE));
  var keyboard = [];
  for (var i = 0; i < buttons.length; i += PER_ROW) keyboard.push(buttons.slice(i, i + PER_ROW));
  return {text: lines.join('\n'), keyboard: keyboard.concat(lateRows)};
}

function esc(s) {
  return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

/** Hand one update to the vault's workflow. True when GitHub accepted it. */
function dispatch(update) {
  return sendEvent('telegram-update', {update: update}, 'update ' + update.update_id);
}

/** Send one repository_dispatch event to the vault. True when GitHub accepted it. */
function sendEvent(type, payload, what) {
  var res = UrlFetchApp.fetch(
    'https://api.github.com/repos/' + props.getProperty('GITHUB_REPO') + '/dispatches', {
      method: 'post',
      contentType: 'application/json',
      muteHttpExceptions: true,
      headers: {
        Authorization: 'Bearer ' + props.getProperty('GITHUB_TOKEN'),
        Accept: 'application/vnd.github+json',
        'X-GitHub-Api-Version': '2022-11-28'
      },
      payload: JSON.stringify({event_type: type, client_payload: payload})
    });
  if (res.getResponseCode() === 204) return true;
  console.error('GitHub refused ' + what + ': ' + res.getResponseCode() + ' ' +
                res.getContentText().slice(0, 300));
  return false;
}

/**
 * The clock: starts the vault's scheduled workflows on time, in the script's time zone,
 * Asia/Jakarta (appsscript.json). GitHub's own schedule started them 12 to 22 hours late from
 * 30 November 2026 and skipped some outright, so a morning reminder came in the evening or
 * not at all.
 *
 * tick() runs every five minutes and starts each job at the first tick after its time, once
 * that day. A missed tick is made up by the next one, and a start GitHub refuses is tried
 * again at the next tick. A job more than LATE_LIMIT_HOURS past its time is left until its
 * next day, since a morning reminder at noon is noise.
 *
 * The workflows keep GitHub's schedule as the fallback. A scheduled run stands down while this
 * clock has started a Nudges run in the last 36 hours: the gate job in each workflow. Keep the
 * times here in step with the cron lines there. Days are ISO, 1 Monday to 7 Sunday.
 */
var CLOCK = [
  {name: 'brief-catchup',  at: '05:33', days: [6, 1], event: 'clock-brief', payload: {catchup: true}},
  {name: 'nudges-morning', at: '06:52', event: 'clock-nudges', payload: {window: 'morning'}},
  {name: 'compile',        at: '18:07', event: 'clock-compile', payload: {}},
  {name: 'brief',          at: '19:03', days: [5, 7], event: 'clock-brief', payload: {}},
  {name: 'nudges-evening', at: '19:27', event: 'clock-nudges', payload: {window: 'evening'}}
];
var LATE_LIMIT_HOURS = 3;

/** The time trigger calls this. setUpClock() makes the trigger. */
function tick() {
  var lock = LockService.getScriptLock();
  if (!lock.tryLock(1000)) return;
  try {
    var now = clockNow();
    CLOCK.forEach(function (job) {
      if (!isDue(job, now) || props.getProperty('clock_' + job.name) === now.date) return;
      try {
        if (sendEvent(job.event, job.payload, job.name)) props.setProperty('clock_' + job.name, now.date);
      } catch (err) {
        console.error('Could not start ' + job.name + ': ' + err);
      }
    });
  } finally {
    lock.releaseLock();
  }
}

/** True when today is one of the job's days and its time has come, but not long since. */
function isDue(job, now) {
  if (job.days && job.days.indexOf(now.weekday) === -1) return false;
  var late = now.minute - minutesOf(job.at);
  return late >= 0 && late <= LATE_LIMIT_HOURS * 60;
}

function clockNow() {
  var d = new Date();
  var tz = Session.getScriptTimeZone();
  return {date: Utilities.formatDate(d, tz, 'yyyy-MM-dd'),
          weekday: Number(Utilities.formatDate(d, tz, 'u')),
          minute: minutesOf(Utilities.formatDate(d, tz, 'HH:mm'))};
}

function minutesOf(hhmm) {
  var p = hhmm.split(':');
  return Number(p[0]) * 60 + Number(p[1]);
}

/**
 * Run once from the editor to start the clock. A job whose time has already come today is
 * marked as started, since GitHub may have run it, so the clock begins with the next one.
 * Running it again replaces the trigger.
 */
function setUpClock() {
  stopClock();
  var now = clockNow();
  CLOCK.forEach(function (job) {
    var today = !job.days || job.days.indexOf(now.weekday) !== -1;
    if (today && now.minute >= minutesOf(job.at)) props.setProperty('clock_' + job.name, now.date);
  });
  ScriptApp.newTrigger('tick').timeBased().everyMinutes(5).create();
  Logger.log('Clock started. It checks every 5 minutes, beginning with the next job due.');
}

/** Stops the clock. GitHub's own schedule takes over again 36 hours after its last Nudges run. */
function stopClock() {
  ScriptApp.getProjectTriggers().forEach(function (t) {
    if (t.getHandlerFunction() === 'tick') ScriptApp.deleteTrigger(t);
  });
}

/**
 * Retry updates GitHub refused. Telegram has already let go of them, so they are kept here,
 * one property each, until GitHub takes them. Runs before each new update and hourly.
 */
function flushBacklog() {
  var all = props.getProperties();
  Object.keys(all).sort().forEach(function (k) {
    if (k.indexOf('pending_') !== 0) return;
    try {
      if (dispatch(JSON.parse(all[k]))) props.deleteProperty(k);
    } catch (err) {
      console.error('Backlog retry failed: ' + err);
    }
  });
}

function telegram(method, payload) {
  var res = UrlFetchApp.fetch(
    'https://api.telegram.org/bot' + props.getProperty('TELEGRAM_TOKEN') + '/' + method, {
      method: 'post', contentType: 'application/json', muteHttpExceptions: true,
      payload: JSON.stringify(payload)
    });
  return JSON.parse(res.getContentText());
}

/** Run once from the editor, after deploying and adding the properties. */
function setUpWebhook() {
  var url = props.getProperty('WEB_APP_URL');
  if (!url) throw new Error('Add WEB_APP_URL first: Deploy > Manage deployments > copy the URL.');
  var key = props.getProperty('WEBHOOK_KEY') || Utilities.getUuid().replace(/-/g, '');
  props.setProperty('WEBHOOK_KEY', key);
  var res = telegram('setWebhook', {
    url: url + '?key=' + key,
    allowed_updates: ['message', 'channel_post', 'callback_query']
  });
  ScriptApp.getProjectTriggers().forEach(function (t) {
    if (t.getHandlerFunction() === 'flushBacklog') ScriptApp.deleteTrigger(t);
  });
  ScriptApp.newTrigger('flushBacklog').timeBased().everyHours(1).create();
  Logger.log(res.ok ? 'Webhook set. Telegram now pushes updates here.' : 'Telegram refused: ' + res.description);
}

/** Back to draining: Telegram holds updates again until telegram_capture.py --once fetches them. */
function removeWebhook() {
  var res = telegram('deleteWebhook', {});
  Logger.log(res.ok ? 'Webhook removed. Updates are drained again.' : 'Telegram refused: ' + res.description);
}

/** What Telegram reports about the webhook: pending updates and the last delivery error. */
function checkWebhook() {
  var info = telegram('getWebhookInfo', {}).result || {};
  Logger.log('Set: ' + Boolean(info.url) + '. Waiting: ' + (info.pending_update_count || 0) +
             '. Last error: ' + (info.last_error_message || 'none'));
}
