// The bridge to Apple Reminders, run by scripts/reminders_sync.py with osascript.
//
// Takes one JSON argument, {op, lists, ...}, touches only the lists it names, and prints JSON.
// A date goes in and out as YYYY-MM-DD in local time, with HH:MM beside it. A priority is
// high, medium, low or empty.
//
//   read      every reminder on the lists. Those named in create are made when missing, and one
//             named in also is read only if it is there.
//   add       items: [{list, title, body, due, time, priority, repeat}]. Returns their ids, in
//             order. repeat is a list of weekdays, 1 Sunday to 7 Saturday, and until its last day.
//   repeat    id, due, time, repeat, until. Sets how one already there repeats.
//   move      moves: [{id, list}]
//   complete  id
//   remove    id
//   redate    id, due, time. An empty due takes the date off.
//   rank      id, priority
//
// Repeats and taking a date off go through EventKit, since Reminders' own scripting has neither.

ObjC.import('EventKit');

const RANK = {high: 1, medium: 5, low: 9};

function run(argv) {
  const a = JSON.parse(argv[0]);
  const app = Application('Reminders');
  const wasRunning = app.running();
  const have = app.lists.name(), made = [];
  for (const name of a.lists) {
    if (have.indexOf(name) !== -1) continue;
    if ((a.create || []).indexOf(name) === -1) return JSON.stringify({error: 'no-list', list: name});
    app.make({new: 'list', withProperties: {name: name}});
    made.push(name);
  }
  const one = id => app.reminders.byId(id);
  let out = {};
  if (a.op === 'read') {
    const names = a.lists.concat((a.also || []).filter(n => have.indexOf(n) !== -1));
    out = {items: [].concat(...names.map(n => read(app.lists.byName(n), n))), made: made};
  }
  else if (a.op === 'add') out = {ids: a.items.map(i => add(app, i))};
  else if (a.op === 'move') a.moves.forEach(m => app.move(one(m.id), {to: app.lists.byName(m.list)}));
  else if (a.op === 'complete') one(a.id).completed = true;
  else if (a.op === 'remove') app.delete(one(a.id));
  else if (a.op === 'rank') one(a.id).priority = RANK[a.priority] || 0;
  else if (a.op === 'repeat') withEvent(a.id, e => repeats(e, a));
  else if (a.op === 'redate') {
    if (a.due) one(a.id).dueDate = one(a.id).remindMeDate = when(a.due, a.time);
    else withEvent(a.id, r => {
      clearAlarms(r);
      r.dueDateComponents = $();
    });
  } else out = {error: 'unknown op ' + a.op};
  // Left as it was found: an app this opened is closed again.
  if (!wasRunning) app.quit();
  return JSON.stringify(out);
}

// One property at a time for the whole list, since asking item by item takes seconds each.
// The ids are read again at the end: a reminder added or removed midway would shift a column.
function read(list, name) {
  for (let attempt = 0; attempt < 3; attempt++) {
    const r = list.reminders;
    const ids = r.id();
    if (!ids.length) return [];
    const title = r.name(), body = r.body(), done = r.completed(), due = r.dueDate(),
          doneAt = r.completionDate(), made = r.creationDate(), rank = r.priority();
    if (JSON.stringify(ids) !== JSON.stringify(r.id())) continue;
    const store = $.EKEventStore.alloc.init;
    return ids.map((id, i) => ({
      id: id, list: name, title: title[i], body: body[i] || '', done: done[i], due: day(due[i]),
      time: clock(due[i]), done_on: day(doneAt[i]), created: day(made[i]), priority: word(rank[i]),
      repeat: done[i] || !due[i] ? [] : weekdays(store.calendarItemWithIdentifier(uuid(id)), due[i]),
      link: done[i] ? '' : link(store.calendarItemWithIdentifier(uuid(id)))
    }));
  }
  throw new Error('The list kept changing while it was read.');
}

function add(app, i) {
  const p = {name: i.title, body: i.body || '', priority: RANK[i.priority] || 0};
  if (i.due) p.dueDate = p.remindMeDate = when(i.due, i.time);
  const r = app.Reminder(p);
  app.lists.byName(i.list).reminders.push(r);
  const id = r.id();
  if (i.repeat && i.repeat.length) withEvent(id, e => repeats(e, i));
  return id;
}

// Make one reminder repeat weekly on i.repeat, from i.due, in place of any repeat it has.
function repeats(e, i) {
  const c = $.NSDateComponents.alloc.init, d = i.due.split('-').map(Number);
  c.year = d[0]; c.month = d[1]; c.day = d[2];
  clearAlarms(e);
  if (i.time) {
    const t = i.time.split(':').map(Number);
    c.hour = t[0]; c.minute = t[1];
    e.addAlarm($.EKAlarm.alarmWithAbsoluteDate(nsdate(when(i.due, i.time))));
  }
  e.dueDateComponents = c;
  while (size(e.recurrenceRules)) e.removeRecurrenceRule(e.recurrenceRules.objectAtIndex(0));
  const days = $.NSMutableArray.alloc.init;
  i.repeat.forEach(n => days.addObject($.EKRecurrenceDayOfWeek.dayOfWeek(n)));
  const end = i.until ? $.EKRecurrenceEnd.recurrenceEndWithEndDate(nsdate(when(i.until, '23:59'))) : $();
  e.addRecurrenceRule(i.repeat.length === 7
    ? $.EKRecurrenceRule.alloc.initRecurrenceWithFrequencyIntervalEnd(0, 1, end)
    : $.EKRecurrenceRule.alloc.initRecurrenceWithFrequencyIntervalDaysOfTheWeekDaysOfTheMonthMonthsOfTheYearWeeksOfTheYearDaysOfTheYearSetPositionsEnd(
      1, 1, days, $(), $(), $(), $(), $(), end));
}

// A count comes back as text, and "0" is true in JavaScript.
function size(array) { return array.isNil() ? 0 : Number(array.count); }
function clearAlarms(item) { while (size(item.alarms)) item.removeAlarm(item.alarms.objectAtIndex(0)); }
function uuid(id) { return id.split('//')[1]; }

// Change one reminder through EventKit. It can take a moment to see one just added.
function withEvent(id, change) {
  for (let attempt = 0; attempt < 10; attempt++) {
    const store = $.EKEventStore.alloc.init, item = store.calendarItemWithIdentifier(uuid(id));
    if (!item.isNil()) {
      change(item);
      if (!store.saveReminderCommitError(item, true, Ref())) throw new Error('EventKit would not save.');
      return;
    }
    delay(0.5);
  }
  throw new Error('EventKit could not find the reminder.');
}

// The link attached to a reminder, as the Share button leaves one.
function link(item) {
  return item.isNil() || item.URL.isNil() ? '' : ObjC.unwrap(item.URL.absoluteString);
}

// The weekdays a reminder repeats on. Empty when it does not repeat, or not by the day or week.
function weekdays(item, due) {
  if (item.isNil() || !size(item.recurrenceRules)) return [];
  const rule = item.recurrenceRules.objectAtIndex(0), days = rule.daysOfTheWeek, often = Number(rule.frequency);
  if (Number(rule.interval) !== 1) return [];
  if (often === 0) return [1, 2, 3, 4, 5, 6, 7];
  if (often !== 1) return [];
  const out = [];
  for (let i = 0; i < size(days); i++) out.push(Number(days.objectAtIndex(i).dayOfTheWeek));
  return out.length ? out : [due.getDay() + 1];
}

function when(due, time) {
  const d = due.split('-').map(Number), t = (time || '07:00').split(':').map(Number);
  return new Date(d[0], d[1] - 1, d[2], t[0], t[1], 0);
}

function nsdate(d) { return $.NSDate.dateWithTimeIntervalSince1970(d.getTime() / 1000); }
function word(n) { return !n ? '' : n < 5 ? 'high' : n === 5 ? 'medium' : 'low'; }
function two(n) { return String(n).padStart(2, '0'); }
function day(d) {
  return d ? d.getFullYear() + '-' + two(d.getMonth() + 1) + '-' + two(d.getDate()) : null;
}
// Midnight is how Reminders gives back a date with no time.
function clock(d) {
  const t = d ? two(d.getHours()) + ':' + two(d.getMinutes()) : null;
  return t === '00:00' ? null : t;
}
