import { memo } from 'react';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import useAuthorizedClosetImage from '../closet/useAuthorizedClosetImage.js';
import { WEEKDAY_LABELS, buildMonthGrid, formatMonthTitle } from './calendarUtils.js';

function CellThumb({ piece }) {
  const { resolvedUrl, hasError } = useAuthorizedClosetImage(
    piece?.id,
    piece?.image_url || '',
    piece?.updated_at || ''
  );
  if (!resolvedUrl || hasError) return null;
  return (
    <img
      src={resolvedUrl}
      alt=""
      aria-hidden="true"
      className="hidden h-6 w-6 shrink-0 rounded border border-[var(--color-border)] bg-[#F5F3EA] object-contain sm:block"
    />
  );
}

const DayCell = memo(function DayCell({
  day,
  events,
  firstPiece,
  isToday,
  isSelected,
  onSelect,
}) {
  const count = events.length;
  return (
    <button
      type="button"
      onClick={() => onSelect(day.iso)}
      aria-pressed={isSelected}
      aria-label={`${day.iso}${count ? `, ${count} planned ${count === 1 ? 'outfit' : 'outfits'}` : ''}${isToday ? ', today' : ''}`}
      className={[
        'relative flex min-h-[48px] min-w-0 flex-col items-stretch gap-0.5 border-b border-r border-[var(--color-border)] p-1 text-left transition-colors focus:outline-none focus-visible:z-10 focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-[var(--color-primary)] sm:min-h-[84px] sm:p-1.5',
        isSelected
          ? 'bg-[#DCE4D3]/80'
          : day.inMonth
            ? 'bg-[var(--color-surface-elevated)] hover:bg-[var(--color-accent-subtle)]'
            : 'bg-[var(--color-bg)]/70 hover:bg-[var(--color-accent-subtle)]',
      ].join(' ')}
    >
      <span className="flex items-center justify-between gap-1">
        <span
          className={[
            'inline-flex h-6 min-w-[24px] items-center justify-center rounded-full px-1 text-[12px] font-semibold',
            isToday
              ? 'bg-[var(--color-primary)] text-[var(--color-text-on-primary)]'
              : day.inMonth
                ? 'text-[var(--color-text-primary)]'
                : 'text-[var(--color-text-muted)]',
          ].join(' ')}
        >
          {day.day}
        </span>
        {count > 1 && (
          <span className="hidden rounded-full bg-[var(--color-primary)]/10 px-1.5 text-[10px] font-semibold text-[var(--color-primary)] sm:inline">
            {count}
          </span>
        )}
      </span>

      {count > 0 && (
        <>
          {/* Mobile: compact dot indicators */}
          <span className="flex items-center justify-center gap-0.5 sm:hidden" aria-hidden="true">
            {events.slice(0, 3).map((ev) => (
              <span key={ev.id} className="h-1.5 w-1.5 rounded-full bg-[var(--color-primary)]" />
            ))}
          </span>

          {/* Tablet/desktop: thumbnail + title chips */}
          <span className="hidden min-w-0 items-center gap-1 sm:flex">
            {firstPiece && <CellThumb piece={firstPiece} />}
            <span className="min-w-0 truncate rounded bg-[#DCE4D3] px-1.5 py-0.5 text-[10px] font-semibold text-[#30392B]">
              {events[0].title}
            </span>
          </span>
          {count > 1 && (
            <span className="hidden truncate px-0.5 text-[10px] font-medium text-[var(--color-text-secondary)] sm:block">
              +{count - 1} more
            </span>
          )}
        </>
      )}
    </button>
  );
});

function CalendarView({
  year,
  month,
  eventsByDate = {},
  outfitsById = {},
  selectedDate,
  today,
  loading = false,
  onSelectDate,
  onPrevMonth,
  onNextMonth,
}) {
  const { weeks } = buildMonthGrid(year, month);

  return (
    <section
      aria-label={`Calendar for ${formatMonthTitle(year, month)}`}
      aria-busy={loading || undefined}
      className="overflow-hidden rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-surface-elevated)] shadow-[var(--shadow-xs)]"
    >
      <div className="flex items-center justify-between gap-2 border-b border-[var(--color-border)] bg-[#DCE4D3]/45 px-3 py-2">
        <button
          type="button"
          onClick={onPrevMonth}
          aria-label="Previous month"
          className="inline-flex h-10 w-10 items-center justify-center rounded-[var(--radius-btn)] border border-[#B9C5AE] bg-[var(--color-surface-elevated)] text-[var(--color-text-primary)] hover:bg-[var(--color-bg)]"
        >
          <ChevronLeft size={18} aria-hidden="true" />
        </button>
        <h2
          aria-live="polite"
          className="font-heading text-[length:var(--text-h4)] text-[var(--color-text-primary)]"
        >
          {formatMonthTitle(year, month)}
        </h2>
        <button
          type="button"
          onClick={onNextMonth}
          aria-label="Next month"
          className="inline-flex h-10 w-10 items-center justify-center rounded-[var(--radius-btn)] border border-[#B9C5AE] bg-[var(--color-surface-elevated)] text-[var(--color-text-primary)] hover:bg-[var(--color-bg)]"
        >
          <ChevronRight size={18} aria-hidden="true" />
        </button>
      </div>

      <div className="grid grid-cols-7 border-b border-[var(--color-border)] bg-[var(--color-surface)]">
        {WEEKDAY_LABELS.map((label) => (
          <div
            key={label}
            className="py-1.5 text-center text-[11px] font-semibold uppercase tracking-[0.06em] text-[var(--color-text-secondary)]"
          >
            {label}
          </div>
        ))}
      </div>

      <div className="grid grid-cols-7 border-l-0 [&>button:nth-child(7n)]:border-r-0">
        {weeks.flat().map((day) => {
          const events = eventsByDate[day.iso] || [];
          const firstOutfit = events[0] ? outfitsById[events[0].outfit_id] : null;
          return (
            <DayCell
              key={day.iso}
              day={day}
              events={events}
              firstPiece={firstOutfit?.items?.[0] || null}
              isToday={day.iso === today}
              isSelected={day.iso === selectedDate}
              onSelect={onSelectDate}
            />
          );
        })}
      </div>
    </section>
  );
}

export default CalendarView;
