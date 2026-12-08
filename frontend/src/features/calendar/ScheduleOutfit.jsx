import { useState } from 'react';
import { Link } from 'react-router-dom';
import Button from '../../components/common/Button.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import Modal from '../../components/common/Modal.jsx';
import { ROUTES } from '../../utils/constants.js';

const INPUT_CLASS =
  'min-h-[44px] w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)] disabled:opacity-60';

function PlannerForm({
  event,
  defaultDate,
  outfits,
  closetItems,
  onSubmit,
  onCancel,
  submitting,
  errorMessage,
}) {
  const isEditing = Boolean(event);
  const hasOutfits = outfits.length > 0;

  const [title, setTitle] = useState(event?.title || '');
  const [eventDate, setEventDate] = useState(event?.event_date || defaultDate);
  const [occasion, setOccasion] = useState(event?.occasion || '');
  const [notes, setNotes] = useState(event?.notes || '');
  const [sourceMode, setSourceMode] = useState(
    hasOutfits || closetItems.length === 0 ? 'outfit' : 'closet'
  );
  const [outfitId, setOutfitId] = useState(
    event?.outfit_id ? String(event.outfit_id) : hasOutfits ? String(outfits[0].id) : ''
  );
  const [pieceIds, setPieceIds] = useState([]);
  const [localError, setLocalError] = useState('');

  const togglePiece = (id) =>
    setPieceIds((prev) => (prev.includes(id) ? prev.filter((p) => p !== id) : [...prev, id]));

  const handleOutfitChange = (value) => {
    setOutfitId(value);
    if (!title.trim() && !isEditing) {
      const match = outfits.find((o) => String(o.id) === value);
      if (match) setTitle(match.name);
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (submitting) return;
    if (!title.trim()) {
      setLocalError('Give this planned look a title.');
      return;
    }
    if (!eventDate) {
      setLocalError('Choose a date.');
      return;
    }
    const payload = {
      title: title.trim().slice(0, 150),
      event_date: eventDate,
      occasion: occasion.trim() ? occasion.trim().slice(0, 100) : null,
      notes: notes.trim() ? notes.trim().slice(0, 2000) : null,
    };
    if (sourceMode === 'outfit') {
      if (!outfitId) {
        setLocalError('Select an outfit to plan.');
        return;
      }
      payload.outfit_id = Number(outfitId);
    } else {
      if (pieceIds.length === 0) {
        setLocalError('Select at least one closet piece.');
        return;
      }
      payload.clothing_item_ids = pieceIds;
    }
    setLocalError('');
    onSubmit(payload, event?.id || null);
  };

  const shownError = localError || errorMessage;

  return (
    <form onSubmit={handleSubmit} className="space-y-3.5">
      {shownError && (
        <ErrorMessage variant="error" title="Could not save planned look" message={shownError} />
      )}

      {!hasOutfits && (
        <div className="rounded-[var(--radius-sm)] border border-[var(--color-border)] bg-[#F5F3EA] px-3 py-2 text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
          No saved or generated outfits yet.{' '}
          <Link to={ROUTES.RECOMMENDATIONS} className="font-semibold text-[var(--color-primary)]">
            Generate outfits
          </Link>{' '}
          or plan from individual closet pieces below.
        </div>
      )}

      <label className="block space-y-1">
        <span className="text-[length:var(--text-small)] font-medium">Title</span>
        <input
          type="text"
          required
          maxLength={150}
          value={title}
          disabled={submitting}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="e.g. Client presentation"
          className={INPUT_CLASS}
        />
      </label>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <label className="block space-y-1">
          <span className="text-[length:var(--text-small)] font-medium">Date</span>
          <input
            type="date"
            required
            value={eventDate}
            disabled={submitting}
            onChange={(e) => setEventDate(e.target.value)}
            className={INPUT_CLASS}
          />
        </label>
        <label className="block space-y-1">
          <span className="text-[length:var(--text-small)] font-medium">Occasion (optional)</span>
          <input
            type="text"
            maxLength={100}
            value={occasion}
            disabled={submitting}
            onChange={(e) => setOccasion(e.target.value)}
            placeholder="e.g. Work, Dinner"
            className={INPUT_CLASS}
          />
        </label>
      </div>

      {closetItems.length > 0 && (
        <div className="flex gap-2" role="group" aria-label="Outfit source">
          <Button
            type="button"
            size="sm"
            variant={sourceMode === 'outfit' ? 'primary' : 'outline'}
            disabled={!hasOutfits}
            onClick={() => setSourceMode('outfit')}
          >
            Existing outfit
          </Button>
          <Button
            type="button"
            size="sm"
            variant={sourceMode === 'closet' ? 'primary' : 'outline'}
            onClick={() => setSourceMode('closet')}
          >
            Closet pieces
          </Button>
        </div>
      )}

      {sourceMode === 'outfit' ? (
        <label className="block space-y-1">
          <span className="text-[length:var(--text-small)] font-medium">Outfit</span>
          <select
            value={outfitId}
            disabled={submitting}
            onChange={(e) => handleOutfitChange(e.target.value)}
            className={INPUT_CLASS}
          >
            <option value="">Select an outfit...</option>
            {outfits.map((o) => (
              <option key={o.id} value={String(o.id)}>
                {o.is_saved ? '★ ' : ''}
                {o.name}
                {o.occasion ? ` (${o.occasion})` : ''}
              </option>
            ))}
            {isEditing &&
              event?.outfit_id &&
              !outfits.some((o) => o.id === event.outfit_id) && (
                <option value={String(event.outfit_id)}>
                  {event.outfit?.name || `Outfit #${event.outfit_id}`} (current)
                </option>
              )}
          </select>
        </label>
      ) : (
        <div className="space-y-1.5">
          <p className="text-[length:var(--text-small)] font-medium">
            Closet pieces ({pieceIds.length} chosen)
          </p>
          <div className="grid max-h-40 gap-1.5 overflow-y-auto rounded-[var(--radius-input)] border border-[var(--color-border)] p-2.5 sm:grid-cols-2">
            {closetItems.map((item) => (
              <label
                key={item.id}
                className="flex cursor-pointer items-center gap-2 text-[length:var(--text-small)]"
              >
                <input
                  type="checkbox"
                  checked={pieceIds.includes(item.id)}
                  onChange={() => togglePiece(item.id)}
                  className="h-4 w-4 accent-[var(--color-primary)]"
                />
                <span className="truncate">{item.name}</span>
              </label>
            ))}
          </div>
        </div>
      )}

      <label className="block space-y-1">
        <span className="text-[length:var(--text-small)] font-medium">Notes (optional)</span>
        <textarea
          rows={2}
          maxLength={2000}
          value={notes}
          disabled={submitting}
          onChange={(e) => setNotes(e.target.value)}
          placeholder="Weather, shoes, accessories..."
          className="w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3 py-2 text-[length:var(--text-small)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
        />
      </label>

      <div className="flex flex-wrap justify-end gap-2 pt-1">
        <Button type="button" variant="ghost" onClick={onCancel} disabled={submitting}>
          Cancel
        </Button>
        <Button type="submit" variant="primary" loading={submitting}>
          {isEditing ? 'Save Changes' : 'Plan Outfit'}
        </Button>
      </div>
    </form>
  );
}

function ScheduleOutfit({
  isOpen,
  event = null,
  defaultDate,
  outfits = [],
  closetItems = [],
  onClose,
  onSubmit,
  submitting = false,
  errorMessage = '',
}) {
  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={event ? 'Reschedule or edit look' : 'Plan an outfit'}
      description="Choose an outfit, a date and optional notes for your planner."
      size="md"
    >
      {isOpen && (
        <PlannerForm
          key={event?.id ? `edit-${event.id}` : `new-${defaultDate}`}
          event={event}
          defaultDate={defaultDate}
          outfits={outfits}
          closetItems={closetItems}
          onSubmit={onSubmit}
          onCancel={onClose}
          submitting={submitting}
          errorMessage={errorMessage}
        />
      )}
    </Modal>
  );
}

export default ScheduleOutfit;
