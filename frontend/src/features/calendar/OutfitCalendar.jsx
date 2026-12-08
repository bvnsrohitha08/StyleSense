import { useEffect, useState } from 'react';
import { CalendarDays, Pencil, Plus, Trash2 } from 'lucide-react';
import Badge from '../../components/common/Badge.jsx';
import Button from '../../components/common/Button.jsx';
import Card from '../../components/common/Card.jsx';
import EmptyState from '../../components/common/EmptyState.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import Input from '../../components/common/Input.jsx';
import Loader from '../../components/common/Loader.jsx';
import Modal from '../../components/common/Modal.jsx';
import { isMockApiMode } from '../../services/api.js';
import { listClosetItems } from '../closet/closetApi.js';
import { listRecommendations } from '../recommendations/recommendationApi.js';
import {
  createCalendarEvent,
  deleteCalendarEvent,
  listCalendarEvents,
  updateCalendarEvent,
} from './calendarApi.js';

function currentMonthValue() {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, '0');
  return `${y}-${m}`;
}

function monthBounds(monthStr) {
  if (!monthStr || !/^\d{4}-\d{2}$/.test(monthStr)) return {};
  const [yStr, mStr] = monthStr.split('-');
  const year = Number(yStr);
  const month = Number(mStr);
  const lastDay = new Date(year, month, 0).getDate();
  return {
    start_date: `${monthStr}-01`,
    end_date: `${monthStr}-${String(lastDay).padStart(2, '0')}`,
  };
}

function OutfitCalendar() {
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const [monthFilter, setMonthFilter] = useState(currentMonthValue());
  const [events, setEvents] = useState([]);
  const [outfits, setOutfits] = useState([]);
  const [closetItems, setClosetItems] = useState([]);

  const [modalOpen, setModalOpen] = useState(false);
  const [editingEvent, setEditingEvent] = useState(null);
  const [title, setTitle] = useState('');
  const [eventDate, setEventDate] = useState(new Date().toISOString().slice(0, 10));
  const [occasion, setOccasion] = useState('');
  const [notes, setNotes] = useState('');
  const [sourceMode, setSourceMode] = useState('outfit');
  const [selectedOutfitId, setSelectedOutfitId] = useState('');
  const [selectedClothingIds, setSelectedClothingIds] = useState([]);

  const mockMode = isMockApiMode();

  const loadCalendar = async (targetMonth = monthFilter) => {
    setLoading(true);
    setError('');
    try {
      const bounds = monthBounds(targetMonth);
      const [eventsRes, outfitsRes, closetRes] = await Promise.all([
        listCalendarEvents({ ...bounds, limit: 100 }),
        listRecommendations({ limit: 50 }),
        listClosetItems({ limit: 50 }),
      ]);
      setEvents(eventsRes.items);
      setOutfits(outfitsRes.items);
      setClosetItems(closetRes.items);
    } catch (err) {
      setError(err.message || 'Unable to load outfit calendar.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    let active = true;

    async function initCalendar() {
      try {
        const bounds = monthBounds(currentMonthValue());
        const [eventsRes, outfitsRes, closetRes] = await Promise.all([
          listCalendarEvents({ ...bounds, limit: 100 }),
          listRecommendations({ limit: 50 }),
          listClosetItems({ limit: 50 }),
        ]);
        if (!active) return;
        setEvents(eventsRes.items);
        setOutfits(outfitsRes.items);
        setClosetItems(closetRes.items);
      } catch (err) {
        if (active) {
          setError(err.message || 'Unable to load outfit calendar.');
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    initCalendar();
    return () => {
      active = false;
    };
  }, []);

  const openScheduleModal = () => {
    setEditingEvent(null);
    setTitle('');
    setEventDate(new Date().toISOString().slice(0, 10));
    setOccasion('');
    setNotes('');
    setSourceMode(outfits.length > 0 || mockMode ? 'outfit' : 'closet');
    setSelectedOutfitId(outfits[0]?.id ? String(outfits[0].id) : '');
    setSelectedClothingIds([]);
    setModalOpen(true);
  };

  const openEditModal = (ev) => {
    setEditingEvent(ev);
    setTitle(ev.title || '');
    setEventDate(ev.event_date || '');
    setOccasion(ev.occasion || '');
    setNotes(ev.notes || '');
    setSourceMode('outfit');
    setSelectedOutfitId(ev.outfit_id ? String(ev.outfit_id) : '');
    setSelectedClothingIds([]);
    setModalOpen(true);
  };

  const toggleClothingItem = (itemId) => {
    setSelectedClothingIds((prev) =>
      prev.includes(itemId)
        ? prev.filter((id) => id !== itemId)
        : [...prev, itemId]
    );
  };

  const handleSaveEvent = async (e) => {
    e.preventDefault();
    if (!title.trim()) {
      setError('Event title is required.');
      return;
    }
    if (!eventDate) {
      setError('Event date is required.');
      return;
    }

    const payload = {
      title: title.trim(),
      event_date: eventDate,
      occasion: occasion.trim() || null,
      notes: notes.trim() || null,
    };

    if (sourceMode === 'outfit' || mockMode) {
      if (!selectedOutfitId) {
        setError('Please select an outfit to schedule.');
        return;
      }
      payload.outfit_id = Number(selectedOutfitId);
    } else {
      if (selectedClothingIds.length === 0) {
        setError('Select at least one garment from your closet.');
        return;
      }
      payload.clothing_item_ids = selectedClothingIds;
    }

    setSaving(true);
    setError('');
    setSuccess('');
    try {
      if (editingEvent) {
        await updateCalendarEvent(editingEvent.id, payload);
        setSuccess('Calendar event updated.');
      } else {
        await createCalendarEvent(payload);
        setSuccess('Outfit scheduled on calendar.');
      }
      setModalOpen(false);
      await loadCalendar(monthFilter);
    } catch (err) {
      setError(err.message || 'Could not save calendar event.');
    } finally {
      setSaving(false);
    }
  };

  const handleDeleteEvent = async (ev) => {
    setError('');
    try {
      await deleteCalendarEvent(ev.id);
      setEvents((prev) => prev.filter((entry) => entry.id !== ev.id));
      setSuccess(`Removed "${ev.title}" from calendar.`);
    } catch (err) {
      setError(err.message || 'Could not delete calendar event.');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.08em] text-[var(--color-primary)]">
            Event Planning
          </p>
          <h1 className="font-heading text-[length:var(--text-h2)] font-semibold">
            Outfit Calendar
          </h1>
          <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
            Plan looks ahead for meetings, dinners, travel, and special occasions.
          </p>
        </div>

        <Button onClick={openScheduleModal} leftIcon={<Plus size={16} />}>
          Schedule Outfit
        </Button>
      </div>

      {error && (
        <ErrorMessage
          variant="error"
          title="Calendar action failed"
          message={error}
          onDismiss={() => setError('')}
        />
      )}
      {success && (
        <ErrorMessage
          variant="success"
          title="Calendar updated"
          message={success}
          onDismiss={() => setSuccess('')}
        />
      )}

      <Card padding="sm">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div className="w-56">
            <Input
              id="calendar-month-filter"
              type="month"
              label="Filter by Month"
              value={monthFilter}
              onChange={(e) => {
                const next = e.target.value;
                setMonthFilter(next);
                loadCalendar(next);
              }}
            />
          </div>
          <Button
            type="button"
            variant="ghost"
            onClick={() => {
              setMonthFilter('');
              loadCalendar('');
            }}
          >
            Show All Dates
          </Button>
        </div>
      </Card>

      {loading ? (
        <Loader mode="section" message="Loading scheduled outfits..." />
      ) : events.length === 0 ? (
        <Card>
          <EmptyState
            icon={<CalendarDays size={24} />}
            title="No outfits scheduled for this period"
            description="Schedule a recommended outfit or combine garments from your Digital Closet."
            primaryAction={{
              label: 'Schedule First Event',
              onClick: openScheduleModal,
              icon: <Plus size={15} />,
            }}
          />
        </Card>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {events.map((ev) => (
            <Card key={ev.id} className="flex flex-col justify-between gap-3">
              <div className="space-y-2">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.04em] text-[var(--color-primary)]">
                      {ev.event_date}
                    </p>
                    <h2 className="font-heading text-[length:var(--text-h3)] font-semibold">
                      {ev.title}
                    </h2>
                  </div>
                  {ev.occasion && <Badge variant="neutral">{ev.occasion}</Badge>}
                </div>

                {ev.outfit?.name && (
                  <p className="text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
                    Planned Outfit: {ev.outfit.name}
                  </p>
                )}

                {ev.notes && (
                  <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
                    {ev.notes}
                  </p>
                )}
              </div>

              <div className="flex items-center justify-end gap-2 border-t border-[var(--color-border)] pt-3">
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  onClick={() => openEditModal(ev)}
                  leftIcon={<Pencil size={13} />}
                >
                  Edit
                </Button>
                <Button
                  type="button"
                  size="sm"
                  variant="ghost"
                  onClick={() => handleDeleteEvent(ev)}
                  leftIcon={<Trash2 size={13} />}
                >
                  Delete
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}

      <Modal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editingEvent ? 'Edit Scheduled Outfit' : 'Schedule Outfit Event'}
        description="Assign an owned outfit or compose one from closet items."
        size="md"
      >
        <form onSubmit={handleSaveEvent} className="space-y-4">
          <Input
            id="event-title"
            label="Event Title"
            required
            placeholder="e.g., Product Design Presentation"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
          />
          <div className="grid gap-3 sm:grid-cols-2">
            <Input
              id="event-date"
              type="date"
              label="Event Date"
              required
              value={eventDate}
              onChange={(e) => setEventDate(e.target.value)}
            />
            <Input
              id="event-occasion"
              label="Occasion"
              placeholder="e.g., work, dinner"
              value={occasion}
              onChange={(e) => setOccasion(e.target.value)}
            />
          </div>

          {!mockMode && closetItems.length > 0 && (
            <div className="flex gap-2">
              <Button
                type="button"
                size="sm"
                variant={sourceMode === 'outfit' ? 'primary' : 'outline'}
                onClick={() => setSourceMode('outfit')}
              >
                Use Existing Outfit
              </Button>
              <Button
                type="button"
                size="sm"
                variant={sourceMode === 'closet' ? 'primary' : 'outline'}
                onClick={() => setSourceMode('closet')}
              >
                Pick Closet Pieces
              </Button>
            </div>
          )}

          {sourceMode === 'outfit' || mockMode ? (
            <div>
              <label
                htmlFor="event-outfit-select"
                className="mb-1.5 block text-[length:var(--text-small)] font-medium"
              >
                Outfit
              </label>
              <select
                id="event-outfit-select"
                value={selectedOutfitId}
                onChange={(e) => setSelectedOutfitId(e.target.value)}
                className="h-10 w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface)] px-3 text-[length:var(--text-small)]"
              >
                <option value="">Select an owned outfit...</option>
                {outfits.map((outfit) => (
                  <option key={outfit.id} value={String(outfit.id)}>
                    {outfit.name}
                    {outfit.occasion ? ` (${outfit.occasion})` : ''}
                  </option>
                ))}
              </select>
            </div>
          ) : (
            <div className="space-y-1.5">
              <p className="text-[length:var(--text-small)] font-medium">
                Select Closet Pieces ({selectedClothingIds.length} chosen)
              </p>
              <div className="grid max-h-40 gap-2 overflow-y-auto rounded-[var(--radius-input)] border border-[var(--color-border)] p-2.5 sm:grid-cols-2">
                {closetItems.map((item) => (
                  <label
                    key={item.id}
                    className="flex cursor-pointer items-center gap-2 text-[length:var(--text-small)]"
                  >
                    <input
                      type="checkbox"
                      checked={selectedClothingIds.includes(item.id)}
                      onChange={() => toggleClothingItem(item.id)}
                      className="h-4 w-4 accent-[var(--color-primary)]"
                    />
                    <span className="truncate">{item.name}</span>
                  </label>
                ))}
              </div>
            </div>
          )}

          <div>
            <label
              htmlFor="event-notes"
              className="mb-1.5 block text-[length:var(--text-small)] font-medium"
            >
              Notes
            </label>
            <textarea
              id="event-notes"
              rows={2}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Weather reminders, shoes, accessories..."
              className="w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface)] px-3 py-2 text-[length:var(--text-small)]"
            />
          </div>

          <div className="flex justify-end gap-2">
            <Button type="button" variant="ghost" onClick={() => setModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" loading={saving}>
              {editingEvent ? 'Save Changes' : 'Schedule Event'}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}

export default OutfitCalendar;
