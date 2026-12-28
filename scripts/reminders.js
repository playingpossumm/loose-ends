// The bridge to Apple Reminders, run by scripts/reminders_sync.py with osascript.
//
// Takes one JSON argument, {op, lists, ...}, touches only the lists it names, and prints JSON.
// A date goes in and out as YYYY-MM-DD in local time, with HH:MM beside it. A priority is
// high, medium, low or empty.
//
//   read      every reminder on the lists. Those named in create are made when missing.
//   add       items: [{list, title, body, due, time, priority}]. Returns their ids, in order.
//   move      moves: [{id, list}]
//   complete  id
//   remove    id
//   redate    id, due, time. Reminders lets no script take a date off.
//   rank      id, priority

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
  if (a.op === 'read') out = {items: [].concat(...a.lists.map(n => read(app.lists.byName(n), n))), made: made};
  else if (a.op === 'add') out = {ids: a.items.map(i => add(app, i))};
  else if (a.op === 'move') a.moves.forEach(m => app.move(one(m.id), {to: app.lists.byName(m.list)}));
  else if (a.op === 'complete') one(a.id).completed = true;
  else if (a.op === 'remove') app.delete(one(a.id));
  else if (a.op === 'rank') one(a.id).priority = RANK[a.priority] || 0;
  else if (a.op === 'redate') {
    const d = when(a.due, a.time);
    one(a.id).dueDate = d;
    one(a.id).remindMeDate = d;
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
    return ids.map((id, i) => ({
      id: id, list: name, title: title[i], body: body[i] || '', done: done[i], due: day(due[i]),
      time: clock(due[i]), done_on: day(doneAt[i]), created: day(made[i]), priority: word(rank[i])
    }));
  }
  throw new Error('The list kept changing while it was read.');
}

function add(app, i) {
  const p = {name: i.title, body: i.body || '', priority: RANK[i.priority] || 0};
  if (i.due) p.dueDate = p.remindMeDate = when(i.due, i.time);
  const r = app.Reminder(p);
  app.lists.byName(i.list).reminders.push(r);
  return r.id();
}

function when(due, time) {
  const d = due.split('-').map(Number), t = (time || '07:00').split(':').map(Number);
  return new Date(d[0], d[1] - 1, d[2], t[0], t[1], 0);
}

function word(n) { return !n ? '' : n < 5 ? 'high' : n === 5 ? 'medium' : 'low'; }
function two(n) { return String(n).padStart(2, '0'); }
function day(d) {
  return d ? d.getFullYear() + '-' + two(d.getMonth() + 1) + '-' + two(d.getDate()) : null;
}
function clock(d) { return d ? two(d.getHours()) + ':' + two(d.getMinutes()) : null; }
