import { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertTriangle,
  Bookmark,
  BookOpen,
  CalendarPlus,
  CheckCircle2,
  Star,
  Trash2,
} from 'lucide-react';
import Badge from '../../components/common/Badge.jsx';
import Button from '../../components/common/Button.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import Modal from '../../components/common/Modal.jsx';
import { ROUTES } from '../../utils/constants.js';
import { OutfitPieceThumb } from './OutfitCard.jsx';
import {
  OCCASION_OPTIONS,
  deriveOutfitPalette,
  formatLabel,
  resolveGenerationModeMeta,
} from './recommendationApi.js';

export function SavedOutfitsToolbar({
  savedOnly,
  occasionFilter,
  totalCount,
  onToggleSavedOnly,
  onOccasionFilterChange,
}) {
  return (
    <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
      <div className="flex flex-wrap items-center gap-2" role="tablist" aria-label="Outfit collection filter">
        <button
          type="button"
          role="tab"
          aria-selected={!savedOnly}
          onClick={() => onToggleSavedOnly(false)}
          className={[
            'inline-flex min-h-[40px] items-center gap-1.5 rounded-full border px-4 py-1.5 text-[length:var(--text-small)] font-semibold transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]',
            !savedOnly
              ? 'border-[var(--color-primary)] bg-[var(--color-primary)] text-[var(--color-text-on-primary)]'
              : 'border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] text-[var(--color-text-primary)] hover:bg-[var(--color-accent-subtle)]',
          ].join(' ')}
        >
          <span>All Looks</span>
          {!savedOnly && typeof totalCount === 'number' && (
            <span className="rounded-full bg-white/20 px-1.5 py-0.2 text-[11px]">
              {totalCount}
            </span>
          )}
        </button>

        <button
          type="button"
          role="tab"
          aria-selected={savedOnly}
          onClick={() => onToggleSavedOnly(true)}
          className={[
            'inline-flex min-h-[40px] items-center gap-1.5 rounded-full border px-4 py-1.5 text-[length:var(--text-small)] font-semibold transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]',
            savedOnly
              ? 'border-[var(--color-primary)] bg-[var(--color-primary)] text-[var(--color-text-on-primary)]'
              : 'border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] text-[var(--color-text-primary)] hover:bg-[var(--color-accent-subtle)]',
          ].join(' ')}
        >
          <Bookmark size={14} className={savedOnly ? 'fill-current' : ''} aria-hidden="true" />
          <span>Saved Outfits</span>
          {savedOnly && typeof totalCount === 'number' && (
            <span className="rounded-full bg-white/20 px-1.5 py-0.2 text-[11px]">
              {totalCount}
            </span>
          )}
        </button>
      </div>

      <div className="flex items-center gap-2">
        <label
          htmlFor="outfit-occasion-filter"
          className="text-[length:var(--text-caption)] font-medium text-[var(--color-text-secondary)] shrink-0"
        >
          Filter occasion:
        </label>
        <select
          id="outfit-occasion-filter"
          value={occasionFilter}
          onChange={(e) => onOccasionFilterChange(e.target.value)}
          className="min-h-[40px] rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3 py-1.5 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
        >
          {OCCASION_OPTIONS.map((opt) => (
            <option key={opt.value || 'all'} value={opt.value}>
              {opt.value ? opt.label : 'All occasions'}
            </option>
          ))}
        </select>
      </div>
    </div>
  );
}

export function OutfitDetailModal({
  outfit,
  runtimeMeta = null,
  sources = [],
  isOpen,
  onClose,
  onToggleSave,
  onOpenFeedback,
  onOpenSchedule,
  onDelete,
  isSaving = false,
  isDeleting = false,
}) {
  const [confirmDelete, setConfirmDelete] = useState(false);

  if (!outfit) {
    return (
      <Modal isOpen={false} onClose={onClose} title="Outfit Details" size="lg">
        {null}
      </Modal>
    );
  }

  const items = Array.isArray(outfit.items) ? outfit.items : [];
  const effectiveMode = runtimeMeta?.generation_mode || outfit.generation_mode || null;
  const modeMeta = resolveGenerationModeMeta(effectiveMode);
  const rawScore =
    typeof runtimeMeta?.compatibility_score === 'number'
      ? runtimeMeta.compatibility_score
      : typeof outfit.compatibility_score === 'number'
        ? outfit.compatibility_score
        : null;
  const caveats =
    Array.isArray(runtimeMeta?.caveats) && runtimeMeta.caveats.length > 0
      ? runtimeMeta.caveats
      : Array.isArray(outfit.caveats)
        ? outfit.caveats
        : [];

  const palette = deriveOutfitPalette(items);
  const fabrics = Array.from(
    new Set(
      items
        .map((piece) => (typeof piece.fabric === 'string' ? piece.fabric.trim() : ''))
        .filter(Boolean)
    )
  );

  return (
    <Modal
      isOpen={isOpen}
      onClose={() => {
        setConfirmDelete(false);
        onClose?.();
      }}
      title={outfit.name}
      description={modeMeta.summary}
      size="lg"
    >
      <div className="space-y-5">
        {/* Badges & Harmony Strip */}
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-[var(--radius-sm)] border border-[var(--color-border)] bg-[#F5F3EA] px-3.5 py-2.5">
          <div className="flex flex-wrap items-center gap-1.5">
            <Badge variant={modeMeta.variant} size="sm">
              {modeMeta.label}
            </Badge>
            {typeof rawScore === 'number' && (
              <Badge variant="success" size="sm">
                {Math.round(rawScore * 100)}% Compatibility
              </Badge>
            )}
            {outfit.occasion && (
              <Badge variant="neutral" size="sm">
                {formatLabel(outfit.occasion)}
              </Badge>
            )}
            {outfit.season && (
              <Badge variant="neutral" size="sm">
                {formatLabel(outfit.season)}
              </Badge>
            )}
            {outfit.is_saved && (
              <Badge variant="primary" size="sm">
                Saved
              </Badge>
            )}
          </div>

          {palette.length > 0 && (
            <div className="flex flex-wrap items-center gap-1.5">
              {palette.map((swatch) => (
                <span
                  key={swatch.name}
                  className="inline-flex items-center gap-1 rounded-full border border-[var(--color-border)] bg-[var(--color-surface-elevated)] px-2 py-0.5 text-[11px] font-medium text-[var(--color-text-primary)]"
                >
                  <span
                    style={{ backgroundColor: swatch.hex || '#C9CFC0' }}
                    className="inline-block h-2.5 w-2.5 rounded-full border border-black/15"
                  />
                  <span>{formatLabel(swatch.name)}</span>
                </span>
              ))}
            </div>
          )}
        </div>

        {/* Garment Breakdown Grid */}
        <div className="space-y-2.5">
          <h4 className="font-heading text-[length:var(--text-h4)] text-[var(--color-text-primary)]">
            Wardrobe Pieces ({items.length})
          </h4>
          {items.length > 0 ? (
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
              {items.map((piece) => (
                <div
                  key={piece.id}
                  className="flex min-w-0 flex-col overflow-hidden rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-surface)]"
                >
                  <div className="p-2 bg-[#F5F3EA]">
                    <OutfitPieceThumb piece={piece} size="detail" />
                  </div>
                  <div className="space-y-0.5 p-2.5">
                    <p className="truncate text-[length:var(--text-small)] font-semibold text-[var(--color-text-primary)]">
                      {piece.name}
                    </p>
                    <p className="truncate text-[11px] text-[var(--color-text-secondary)]">
                      {[
                        formatLabel(piece.subcategory || piece.category),
                        formatLabel(piece.color),
                        formatLabel(piece.fabric),
                      ]
                        .filter(Boolean)
                        .join(' · ')}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
              No active closet garments remain attached to this outfit.
            </p>
          )}
        </div>

        {/* Why This Outfit Works */}
        {outfit.explanation && (
          <div className="space-y-1.5 rounded-[var(--radius-card)] border border-[#C9CFC0] bg-[#DCE4D3]/50 p-4">
            <h4 className="text-[length:var(--text-small)] font-semibold uppercase tracking-[0.06em] text-[#55694C]">
              Why this outfit works
            </h4>
            <p className="text-[length:var(--text-small)] leading-relaxed text-[var(--color-text-primary)]">
              {outfit.explanation}
            </p>
            {fabrics.length > 0 && (
              <p className="pt-1 text-[11px] font-medium text-[var(--color-text-secondary)]">
                Fabric story: {fabrics.map(formatLabel).join(', ')}
              </p>
            )}
          </div>
        )}

        {/* Styling Caveats */}
        {caveats.length > 0 && (
          <div className="space-y-1.5 rounded-[var(--radius-card)] border border-[var(--color-warning-border)] bg-[var(--color-warning-bg)] p-3.5">
            <div className="flex items-center gap-1.5 text-[length:var(--text-small)] font-semibold text-[var(--color-text-primary)]">
              <AlertTriangle
                size={15}
                className="text-[var(--color-warning)]"
                aria-hidden="true"
              />
              <span>Styling notes &amp; caveats</span>
            </div>
            <ul className="list-disc space-y-1 pl-5 text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
              {caveats.map((note, idx) => (
                <li key={idx}>{note}</li>
              ))}
            </ul>
          </div>
        )}

        {/* RAG Knowledge Sources (only when genuinely returned by AI mode) */}
        {Array.isArray(sources) && sources.length > 0 && effectiveMode === 'ai' && (
          <div className="space-y-1.5 rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-surface)] p-3.5">
            <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-[0.06em] text-[var(--color-text-secondary)]">
              <BookOpen size={13} aria-hidden="true" />
              <span>Fashion Knowledge References</span>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {sources.slice(0, 4).map((src, idx) => (
                <span
                  key={src?.chunk_id || idx}
                  className="rounded-full border border-[var(--color-border)] bg-[var(--color-bg)] px-2.5 py-0.5 text-[11px] text-[var(--color-text-secondary)]"
                >
                  {src?.title || src?.category || `Reference #${idx + 1}`}
                </span>
              ))}
            </div>
          </div>
        )}

        {/* Action Bar */}
        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[var(--color-border)] pt-4">
          <div className="flex flex-wrap items-center gap-2">
            <Button
              type="button"
              size="sm"
              variant={outfit.is_saved ? 'secondary' : 'primary'}
              loading={isSaving}
              leftIcon={
                <Bookmark
                  size={15}
                  className={outfit.is_saved ? 'fill-current' : ''}
                />
              }
              onClick={() => onToggleSave?.(outfit)}
            >
              {outfit.is_saved ? 'Saved in Lookbook' : 'Save Outfit'}
            </Button>

            <Button
              type="button"
              size="sm"
              variant="outline"
              leftIcon={<CalendarPlus size={15} />}
              onClick={() => onOpenSchedule?.(outfit)}
            >
              Schedule to Calendar
            </Button>

            <Button
              type="button"
              size="sm"
              variant="ghost"
              leftIcon={<Star size={15} />}
              onClick={() => onOpenFeedback?.(outfit)}
            >
              Rate Look
            </Button>
          </div>

          {!confirmDelete ? (
            <Button
              type="button"
              size="sm"
              variant="ghost"
              leftIcon={<Trash2 size={15} />}
              onClick={() => setConfirmDelete(true)}
              className="text-[var(--color-error)]"
            >
              Remove
            </Button>
          ) : (
            <div className="flex items-center gap-1.5">
              <Button
                type="button"
                size="sm"
                variant="ghost"
                disabled={isDeleting}
                onClick={() => setConfirmDelete(false)}
              >
                Keep
              </Button>
              <Button
                type="button"
                size="sm"
                variant="danger"
                loading={isDeleting}
                onClick={() => onDelete?.(outfit)}
              >
                Confirm Delete
              </Button>
            </div>
          )}
        </div>
      </div>
    </Modal>
  );
}

function ScheduleOutfitForm({
  outfit,
  onSubmit,
  onCancel,
  submitting,
  errorMessage,
  scheduledSuccess,
}) {
  const todayIso = new Date().toISOString().slice(0, 10);
  const [title, setTitle] = useState(outfit?.name || 'Planned Outfit');
  const [eventDate, setEventDate] = useState(todayIso);
  const [occasion, setOccasion] = useState(outfit?.occasion || '');
  const [notes, setNotes] = useState('');

  if (scheduledSuccess) {
    return (
      <div className="space-y-4">
        <div className="flex items-start gap-3 rounded-[var(--radius-card)] border border-[var(--color-success-border)] bg-[var(--color-success-bg)] p-4">
          <CheckCircle2
            size={18}
            className="mt-0.5 shrink-0 text-[var(--color-success)]"
            aria-hidden="true"
          />
          <div className="space-y-1">
            <p className="text-[length:var(--text-small)] font-semibold text-[var(--color-text-primary)]">
              Outfit scheduled on your calendar
            </p>
            <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
              &ldquo;{scheduledSuccess.title}&rdquo; is planned for{' '}
              <span className="font-medium text-[var(--color-text-primary)]">
                {scheduledSuccess.event_date}
              </span>
              .
            </p>
          </div>
        </div>

        <div className="flex flex-wrap justify-end gap-2">
          <Button type="button" variant="ghost" onClick={onCancel}>
            Done
          </Button>
          <Link
            to={ROUTES.CALENDAR}
            className="inline-flex min-h-[44px] items-center justify-center rounded-[var(--radius-btn)] bg-[var(--color-primary)] px-4 py-2 text-[length:var(--text-small)] font-medium text-[var(--color-text-on-primary)] no-underline hover:bg-[var(--color-primary-hover)]"
          >
            Open Outfit Calendar
          </Link>
        </div>
      </div>
    );
  }

  const handleSubmit = (event) => {
    event.preventDefault();
    if (submitting || !title.trim() || !eventDate) return;
    onSubmit({
      outfit_id: outfit.id,
      title: title.trim().slice(0, 150),
      event_date: eventDate,
      occasion: occasion.trim() ? occasion.trim().slice(0, 100) : null,
      notes: notes.trim() ? notes.trim().slice(0, 2000) : null,
    });
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      {errorMessage && (
        <ErrorMessage
          variant="error"
          title="Could not schedule outfit"
          message={errorMessage}
        />
      )}

      <label className="block space-y-1">
        <span className="text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
          Event title
        </span>
        <input
          type="text"
          required
          maxLength={150}
          value={title}
          disabled={submitting}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="e.g. Client Presentation or Weekend Brunch"
          className="min-h-[44px] w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
        />
      </label>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <label className="block space-y-1">
          <span className="text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
            Date
          </span>
          <input
            type="date"
            required
            value={eventDate}
            disabled={submitting}
            onChange={(e) => setEventDate(e.target.value)}
            className="min-h-[44px] w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
          />
        </label>

        <label className="block space-y-1">
          <span className="text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
            Occasion (optional)
          </span>
          <input
            type="text"
            maxLength={100}
            value={occasion}
            disabled={submitting}
            onChange={(e) => setOccasion(e.target.value)}
            placeholder="e.g. Work, Dinner, Festive"
            className="min-h-[44px] w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
          />
        </label>
      </div>

      <label className="block space-y-1">
        <span className="text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
          Styling reminder / notes (optional)
        </span>
        <textarea
          rows={2}
          maxLength={2000}
          value={notes}
          disabled={submitting}
          onChange={(e) => setNotes(e.target.value)}
          placeholder="Add accessories, weather check, or travel reminder..."
          className="w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
        />
      </label>

      <div className="flex flex-wrap justify-end gap-2 pt-2">
        <Button type="button" variant="ghost" onClick={onCancel} disabled={submitting}>
          Cancel
        </Button>
        <Button type="submit" variant="primary" loading={submitting}>
          Schedule Look
        </Button>
      </div>
    </form>
  );
}

export function ScheduleOutfitModal({
  outfit,
  isOpen,
  onClose,
  onSubmit,
  submitting = false,
  errorMessage = '',
  scheduledSuccess = null,
}) {
  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={outfit ? `Plan "${outfit.name}"` : 'Schedule Outfit'}
      description="Add this curated outfit directly to your StyleSense Outfit Planner."
      size="md"
    >
      {outfit && (
        <ScheduleOutfitForm
          key={`${outfit.id}-${scheduledSuccess?.id || 'draft'}`}
          outfit={outfit}
          onSubmit={onSubmit}
          onCancel={onClose}
          submitting={submitting}
          errorMessage={errorMessage}
          scheduledSuccess={scheduledSuccess}
        />
      )}
    </Modal>
  );
}

export default SavedOutfitsToolbar;
