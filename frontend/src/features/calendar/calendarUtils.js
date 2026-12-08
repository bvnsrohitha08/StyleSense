/* Date-only helpers. All values are local calendar dates in YYYY-MM-DD form;
 * they are never converted through UTC (avoids timezone day shifts). */

export const WEEKDAY_LABELS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];

const pad2 = (n) => String(n).padStart(2, '0');

export function toIsoDate(year, month, day) {
  // month is 1-12
  return `${year}-${pad2(month)}-${pad2(day)}`;
}

export function todayIso() {
  const now = new Date();
  return toIsoDate(now.getFullYear(), now.getMonth() + 1, now.getDate());
}

export function parseIsoDate(iso) {
  if (typeof iso !== 'string' || !/^\d{4}-\d{2}-\d{2}/.test(iso)) return null;
  const [y, m, d] = iso.slice(0, 10).split('-').map(Number);
  return { year: y, month: m, day: d };
}

export function addDaysIso(iso, days) {
  const p = parseIsoDate(iso);
  if (!p) return iso;
  const date = new Date(p.year, p.month - 1, p.day + days);
  return toIsoDate(date.getFullYear(), date.getMonth() + 1, date.getDate());
}

export function formatMonthTitle(year, month) {
  return new Date(year, month - 1, 1).toLocaleDateString(undefined, {
    month: 'long',
    year: 'numeric',
  });
}

export function formatLongDate(iso) {
  const p = parseIsoDate(iso);
  if (!p) return iso || '';
  return new Date(p.year, p.month - 1, p.day).toLocaleDateString(undefined, {
    weekday: 'long',
    month: 'long',
    day: 'numeric',
  });
}

export function formatShortDate(iso) {
  const p = parseIsoDate(iso);
  if (!p) return iso || '';
  return new Date(p.year, p.month - 1, p.day).toLocaleDateString(undefined, {
    weekday: 'short',
    month: 'short',
    day: 'numeric',
  });
}

export function shiftMonth(year, month, delta) {
  const date = new Date(year, month - 1 + delta, 1);
  return { year: date.getFullYear(), month: date.getMonth() + 1 };
}

/** Builds Sunday-first weeks for a month, including adjacent-month filler days. */
export function buildMonthGrid(year, month) {
  const firstWeekday = new Date(year, month - 1, 1).getDay();
  const daysInMonth = new Date(year, month, 0).getDate();
  const rows = Math.ceil((firstWeekday + daysInMonth) / 7);
  const weeks = [];
  for (let r = 0; r < rows; r += 1) {
    const week = [];
    for (let c = 0; c < 7; c += 1) {
      const date = new Date(year, month - 1, 1 - firstWeekday + r * 7 + c);
      week.push({
        iso: toIsoDate(date.getFullYear(), date.getMonth() + 1, date.getDate()),
        day: date.getDate(),
        inMonth: date.getMonth() === month - 1,
      });
    }
    weeks.push(week);
  }
  return {
    weeks,
    startIso: weeks[0][0].iso,
    endIso: weeks[weeks.length - 1][6].iso,
  };
}

export function groupEventsByDate(events = []) {
  const map = {};
  for (const ev of events) {
    const key = typeof ev?.event_date === 'string' ? ev.event_date.slice(0, 10) : '';
    if (!key) continue;
    if (!map[key]) map[key] = [];
    map[key].push(ev);
  }
  return map;
}
