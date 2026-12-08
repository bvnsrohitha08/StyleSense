import { useMemo, useRef, useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { CalendarDays, CalendarPlus, ChevronRight, Plus, RefreshCw } from 'lucide-react';
import Badge from '../../components/common/Badge.jsx';
import Button from '../../components/common/Button.jsx';
import Card from '../../components/common/Card.jsx';
import EmptyState from '../../components/common/EmptyState.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import Modal from '../../components/common/Modal.jsx';
import Skeleton from '../../components/common/Skeleton.jsx';
import { useAuth } from '../../hooks/useAuth.js';
import { ROUTES } from '../../utils/constants.js';
import { listClosetItemsRequest } from '../closet/closetApi.js';
import { listRecommendations, formatLabel } from '../recommendations/recommendationApi.js';
import CalendarView from './CalendarView.jsx';
import EventCard, { GarmentThumb } from './EventCard.jsx';
import ScheduleOutfit from './ScheduleOutfit.jsx';
import {
  createCalendarEvent,
  deleteCalendarEvent,
  listCalendarEvents,
  updateCalendarEvent,
} from './calendarApi.js';
import {
  addDaysIso,
  buildMonthGrid,
  formatLongDate,
  formatMonthTitle,
  formatShortDate,
  groupEventsByDate,
  parseIsoDate,
  shiftMonth,
  todayIso,
} from './calendarUtils.js';

function OutfitCalendarContent() {
  const navigate = useNavigate();
  const initialToday = todayIso();
  const initialParts = parseIsoDate(initialToday);

  const [view, setView] = useState({ year: initialParts.year, month: initialParts.month });
  const [selectedDate, setSelectedDate] = useState(initialToday);

  const [monthEvents, setMonthEvents] = useState([]);
  const [upcoming, setUpcoming] = useState([]);
  const [outfits, setOutfits] = useState([]);
  const [closetItems, setClosetItems] = useState([]);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const [modalOpen, setModalOpen] = useState(false);
  const [editingEvent, setEditingEvent] = useState(null);
  const [modalDate, setModalDate] = useState(initialToday);
  const [saving, setSaving] = useState(false);
  const [modalError, setModalError] = useState('');
  const [busyEventIds, setBusyEventIds] = useState({});
  const [previewEvent, setPreviewEvent] = useState(null);

  const seqRef = useRef(0);
  const savingLockRef = useRef(false);

  const today = todayIso();

  const fetchMonth = async (year, month) => {
    const { startIso, endIso } = buildMonthGrid(year, month);
    const res = await listCalendarEvents({
      start_date: startIso,
      end_date: endIso,
      limit: 100,
    });
    return res.items;
  };

  const fetchUpcoming = async () => {
    const start = todayIso();
    const res = await listCalendarEvents({
      start_date: start,
      end_date: addDaysIso(start, 30),
      limit: 20,
    });
    return res.items;
  };

  const applyAll = (results, seq) => {
    if (seq !== seqRef.current) return;
    const [monthRes, upcomingRes, outfitsRes, closetRes] = results;
    if (monthRes.status === 'fulfilled') {
      setMonthEvents(monthRes.value);
    } else {
      setError(monthRes.reason?.message || 'Unable to load your outfit planner.');
    }
    if (upcomingRes.status === 'fulfilled') setUpcoming(upcomingRes.value);
    if (outfitsRes.status === 'fulfilled') setOutfits(outfitsRes.value.items);
    if (closetRes.status === 'fulfilled') {
      setClosetItems(Array.isArray(closetRes.value?.items) ? closetRes.value.items : []);
    }
    setLoading(false);
  };

  useEffect(() => {
    let active = true;
    const seq = ++seqRef.current;
    Promise.allSettled([
      fetchMonth(initialParts.year, initialParts.month),
      fetchUpcoming(),
      listRecommendations({ limit: 100 }),
      listClosetItemsRequest({ limit: 100 }),
    ]).then((results) => {
      if (active) applyAll(results, seq);
    });
    return () => {
      active = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const refreshAll = async (year = view.year, month = view.month) => {
    const seq = ++seqRef.current;
    const results = await Promise.allSettled([
      fetchMonth(year, month),
      fetchUpcoming(),
      listRecommendations({ limit: 100 }),
      listClosetItemsRequest({ limit: 100 }),
    ]);
    applyAll(results, seq);
  };

  const goToMonth = async (year, month, nextSelected) => {
    const seq = ++seqRef.current;
    setView({ year, month });
    setSelectedDate(nextSelected);
    setLoading(true);
    setError('');
    try {
      const items = await fetchMonth(year, month);
      if (seq === seqRef.current) setMonthEvents(items);
    } catch (err) {
      if (seq === seqRef.current) setError(err.message || 'Unable to load this month.');
    } finally {
      if (seq === seqRef.current) setLoading(false);
    }
  };

  const handleStep = (delta) => {
    const next = shiftMonth(view.year, view.month, delta);
    const parts = parseIsoDate(today);
    const selected =
      parts.year === next.year && parts.month === next.month
        ? today
        : `${next.year}-${String(next.month).padStart(2, '0')}-01`;
    goToMonth(next.year, next.month, selected);
  };

  const handleToday = () => {
    const parts = parseIsoDate(today);
    if (parts.year === view.year && parts.month === view.month) {
      setSelectedDate(today);
      return;
    }
    goToMonth(parts.year, parts.month, today);
  };

  const handleSelectDate = (iso) => {
    setSelectedDate(iso);
    const parts = parseIsoDate(iso);
    if (parts && (parts.year !== view.year || parts.month !== view.month)) {
      goToMonth(parts.year, parts.month, iso);
    }
  };

  const openPlanModal = (dateIso = selectedDate) => {
    setEditingEvent(null);
    setModalDate(dateIso);
    setModalError('');
    setModalOpen(true);
  };

  const openEditModal = (event) => {
    setEditingEvent(event);
    setModalDate(event.event_date);
    setModalError('');
    setModalOpen(true);
  };

  const handleSubmit = async (payload, eventId) => {
    if (savingLockRef.current) return;
    savingLockRef.current = true;
    setSaving(true);
    setModalError('');
    setSuccess('');
    try {
      if (eventId) {
        await updateCalendarEvent(eventId, payload);
      } else {
        await createCalendarEvent(payload);
      }
      setModalOpen(false);
      const parts = parseIsoDate(payload.event_date);
      const target = parts ? { year: parts.year, month: parts.month } : view;
      setView(target);
      setSelectedDate(payload.event_date);
      setSuccess(
        eventId
          ? `Updated "${payload.title}" for ${formatShortDate(payload.event_date)}.`
          : `Planned "${payload.title}" for ${formatShortDate(payload.event_date)}.`
      );
      await refreshAll(target.year, target.month);
    } catch (err) {
      setModalError(err.message || 'Could not save this planned look.');
    } finally {
      savingLockRef.current = false;
      setSaving(false);
    }
  };

  const handleDelete = async (event) => {
    if (busyEventIds[event.id]) return;
    setBusyEventIds((prev) => ({ ...prev, [event.id]: true }));
    setError('');
    setSuccess('');
    try {
      await deleteCalendarEvent(event.id);
      setMonthEvents((prev) => prev.filter((e) => e.id !== event.id));
      setUpcoming((prev) => prev.filter((e) => e.id !== event.id));
      setSuccess(`Removed "${event.title}" from your planner.`);
    } catch (err) {
      setError(err.message || 'Could not remove this planned look.');
    } finally {
      setBusyEventIds((prev) => {
        const next = { ...prev };
        delete next[event.id];
        return next;
      });
    }
  };

  const outfitsById = useMemo(() => {
    const map = {};
    for (const o of outfits) map[o.id] = o;
    return map;
  }, [outfits]);

  const eventsByDate = useMemo(() => groupEventsByDate(monthEvents), [monthEvents]);
  const dayEvents = eventsByDate[selectedDate] || [];
  const hasAnyPlanned = monthEvents.length > 0 || upcoming.length > 0;
  const previewOutfit = previewEvent ? outfitsById[previewEvent.outfit_id] : null;

  return (
    <div className="mx-auto w-full max-w-[1200px] min-w-0 space-y-4 sm:space-y-5">
      {/* Header */}
      <header className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div className="min-w-0 space-y-1">
          <p className="text-[11px] sm:text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.08em] text-[var(--color-primary)]">
            {formatMonthTitle(view.year, view.month)}
          </p>
          <h1 className="font-heading text-[1.75rem] sm:text-[length:var(--text-h1)] leading-[1.12] text-[var(--color-text-primary)]">
            Outfit Planner
          </h1>
          <p className="max-w-[60ch] text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
            Plan your looks ahead and make every day a stylish one.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 shrink-0">
          <Button type="button" size="sm" variant="outline" onClick={handleToday}>
            Today
          </Button>
          <Button
            type="button"
            variant="primary"
            leftIcon={<Plus size={16} />}
            onClick={() => openPlanModal()}
          >
            Plan an Outfit
          </Button>
        </div>
      </header>

      {error && (
        <div className="space-y-2">
          <ErrorMessage
            variant="error"
            title="Planner request failed"
            message={error}
            onDismiss={() => setError('')}
          />
          <div className="flex justify-end">
            <Button
              type="button"
              size="sm"
              variant="outline"
              leftIcon={<RefreshCw size={14} />}
              onClick={() => {
                setError('');
                setLoading(true);
                refreshAll();
              }}
            >
              Retry
            </Button>
          </div>
        </div>
      )}
      {success && (
        <ErrorMessage
          variant="success"
          title="Planner updated"
          message={success}
          onDismiss={() => setSuccess('')}
        />
      )}

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-[minmax(0,1fr)_340px] lg:items-start">
        {/* Month grid */}
        <div className="min-w-0">
          {loading && monthEvents.length === 0 ? (
            <div aria-busy="true" aria-label="Loading calendar">
              <Skeleton height="380px" />
            </div>
          ) : (
            <CalendarView
              year={view.year}
              month={view.month}
              eventsByDate={eventsByDate}
              outfitsById={outfitsById}
              selectedDate={selectedDate}
              today={today}
              loading={loading}
              onSelectDate={handleSelectDate}
              onPrevMonth={() => handleStep(-1)}
              onNextMonth={() => handleStep(1)}
            />
          )}
        </div>

        {/* Agenda + upcoming */}
        <div className="min-w-0 space-y-4">
          <section aria-label="Selected day agenda" className="space-y-2.5">
            <div className="flex items-center justify-between gap-2">
              <div className="min-w-0">
                <h2 className="font-heading text-[length:var(--text-h4)] text-[var(--color-text-primary)] truncate">
                  {formatLongDate(selectedDate)}
                </h2>
                <p className="text-[12px] text-[var(--color-text-secondary)]">
                  {dayEvents.length} planned {dayEvents.length === 1 ? 'outfit' : 'outfits'}
                </p>
              </div>
              <Button
                type="button"
                size="sm"
                variant="outline"
                leftIcon={<CalendarPlus size={14} />}
                onClick={() => openPlanModal(selectedDate)}
              >
                Add
              </Button>
            </div>

            {dayEvents.length > 0 ? (
              <div className="space-y-2.5">
                {dayEvents.map((ev) => (
                  <EventCard
                    key={ev.id}
                    event={ev}
                    outfit={outfitsById[ev.outfit_id] || null}
                    isBusy={Boolean(busyEventIds[ev.id])}
                    onView={setPreviewEvent}
                    onEdit={openEditModal}
                    onDelete={handleDelete}
                  />
                ))}
              </div>
            ) : !hasAnyPlanned && !loading ? (
              <EmptyState
                icon={<CalendarDays size={22} />}
                title="Your style calendar is waiting."
                description="Save an outfit you love and plan when to wear it."
                primaryAction={{
                  label: 'Browse Outfit Recommendations',
                  onClick: () => navigate(ROUTES.RECOMMENDATIONS),
                }}
                secondaryAction={{
                  label: 'Plan an Outfit',
                  onClick: () => openPlanModal(selectedDate),
                }}
                className="!px-4 !py-6"
              />
            ) : (
              <div className="rounded-[var(--radius-card)] border border-dashed border-[var(--color-border-strong)] bg-[var(--color-surface)] px-4 py-5 text-center">
                <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
                  Nothing planned for this day yet.
                </p>
                {outfits.length === 0 && !loading && (
                  <p className="mt-1 text-[12px] text-[var(--color-text-muted)]">
                    No saved outfits yet —{' '}
                    <Link to={ROUTES.RECOMMENDATIONS} className="font-semibold text-[var(--color-primary)]">
                      generate some
                    </Link>
                    .
                  </p>
                )}
              </div>
            )}
          </section>

          <section aria-label="Upcoming looks" className="space-y-2">
            <h2 className="font-heading text-[length:var(--text-h4)] text-[var(--color-text-primary)]">
              Upcoming looks
            </h2>
            {upcoming.length === 0 ? (
              <p className="text-[12px] text-[var(--color-text-secondary)]">
                No outfits planned in the next 30 days.
              </p>
            ) : (
              <ul className="space-y-1.5">
                {upcoming.slice(0, 5).map((ev) => {
                  const pieces = outfitsById[ev.outfit_id]?.items || [];
                  return (
                    <li key={ev.id}>
                      <button
                        type="button"
                        onClick={() => handleSelectDate(ev.event_date)}
                        className="flex w-full min-w-0 items-center gap-2.5 rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-surface-elevated)] p-2 text-left hover:bg-[var(--color-accent-subtle)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
                      >
                        {pieces[0] ? (
                          <GarmentThumb piece={pieces[0]} className="h-10 w-10" />
                        ) : (
                          <span className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-[var(--radius-sm)] bg-[#DCE4D3] text-[#55694C]">
                            <CalendarDays size={16} aria-hidden="true" />
                          </span>
                        )}
                        <span className="min-w-0 flex-1">
                          <span className="block truncate text-[length:var(--text-small)] font-semibold text-[var(--color-text-primary)]">
                            {ev.title}
                          </span>
                          <span className="block truncate text-[11px] text-[var(--color-text-secondary)]">
                            {formatShortDate(ev.event_date)}
                            {ev.occasion ? ` · ${formatLabel(ev.occasion)}` : ''}
                          </span>
                        </span>
                        <ChevronRight size={15} className="shrink-0 text-[var(--color-text-muted)]" aria-hidden="true" />
                      </button>
                    </li>
                  );
                })}
              </ul>
            )}
          </section>
        </div>
      </div>

      <ScheduleOutfit
        isOpen={modalOpen}
        event={editingEvent}
        defaultDate={modalDate}
        outfits={outfits}
        closetItems={closetItems}
        onClose={() => setModalOpen(false)}
        onSubmit={handleSubmit}
        submitting={saving}
        errorMessage={modalError}
      />

      <Modal
        isOpen={Boolean(previewEvent)}
        onClose={() => setPreviewEvent(null)}
        title={previewEvent?.outfit?.name || previewEvent?.title || 'Planned outfit'}
        description={previewEvent ? formatLongDate(previewEvent.event_date) : ''}
        size="md"
      >
        {previewEvent && (
          <div className="space-y-3.5">
            <div className="flex flex-wrap items-center gap-1.5">
              {previewEvent.occasion && (
                <Badge variant="neutral" size="sm">
                  {formatLabel(previewEvent.occasion)}
                </Badge>
              )}
              {previewEvent.outfit?.is_saved && (
                <Badge variant="primary" size="sm">
                  Saved outfit
                </Badge>
              )}
            </div>

            {previewOutfit?.items?.length > 0 ? (
              <div className="grid grid-cols-3 gap-2 sm:grid-cols-4">
                {previewOutfit.items.map((piece) => (
                  <div key={piece.id} className="min-w-0 space-y-1">
                    <GarmentThumb piece={piece} className="aspect-square h-auto w-full" />
                    <p className="truncate text-[11px] font-medium text-[var(--color-text-primary)]">
                      {piece.name}
                    </p>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
                Garment details are not available for this outfit.
              </p>
            )}

            {previewOutfit?.explanation && (
              <p className="rounded-[var(--radius-sm)] border border-[#C9CFC0] bg-[#DCE4D3]/50 p-3 text-[length:var(--text-small)] text-[var(--color-text-primary)]">
                {previewOutfit.explanation}
              </p>
            )}

            {previewEvent.notes && (
              <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
                Notes: {previewEvent.notes}
              </p>
            )}

            <div className="flex justify-end border-t border-[var(--color-border)] pt-3">
              <Link
                to={ROUTES.RECOMMENDATIONS}
                className="inline-flex min-h-[40px] items-center gap-1 text-[length:var(--text-small)] font-semibold text-[var(--color-primary)] no-underline hover:underline"
              >
                Open Outfit Recommendations
              </Link>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}

function OutfitCalendar() {
  const { user } = useAuth();
  const userKey = user?.id ?? user?.email ?? 'anonymous';
  return <OutfitCalendarContent key={userKey} />;
}

export default OutfitCalendar;
