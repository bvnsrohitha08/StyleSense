import { useState } from 'react';
import { Eye, Pencil, Shirt, Trash2 } from 'lucide-react';
import Badge from '../../components/common/Badge.jsx';
import Button from '../../components/common/Button.jsx';
import Card from '../../components/common/Card.jsx';
import useAuthorizedClosetImage from '../closet/useAuthorizedClosetImage.js';
import { formatLabel } from '../recommendations/recommendationApi.js';

export function GarmentThumb({ piece, className = 'h-14 w-14' }) {
  const { resolvedUrl, hasError } = useAuthorizedClosetImage(
    piece?.id,
    piece?.image_url || '',
    piece?.updated_at || ''
  );
  return (
    <div
      title={piece?.name}
      className={[
        'flex shrink-0 items-center justify-center overflow-hidden rounded-[var(--radius-sm)] border border-[var(--color-border)] bg-[#F5F3EA]',
        className,
      ].join(' ')}
    >
      {resolvedUrl && !hasError ? (
        <img
          src={resolvedUrl}
          alt={piece?.name || 'Garment'}
          className="h-full w-full object-contain p-0.5"
        />
      ) : (
        <span className="flex flex-col items-center text-[#55694C]">
          <Shirt size={15} aria-hidden="true" />
          <span className="max-w-full truncate px-0.5 text-[9px] font-medium">
            {formatLabel(piece?.category) || 'Piece'}
          </span>
        </span>
      )}
    </div>
  );
}

function EventCard({
  event,
  outfit = null,
  isBusy = false,
  onView,
  onEdit,
  onDelete,
}) {
  const [confirming, setConfirming] = useState(false);
  const pieces = Array.isArray(outfit?.items) ? outfit.items : [];
  const outfitName = event.outfit?.name || outfit?.name || '';
  const outfitMissing = !event.outfit && !outfit;

  return (
    <Card
      as="article"
      surface="elevated"
      padding="none"
      bordered
      className="min-w-0 space-y-3 p-3.5"
    >
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0 space-y-0.5">
          <h3 className="font-heading text-[length:var(--text-h4)] leading-snug text-[var(--color-text-primary)] break-words">
            {event.title}
          </h3>
          <p className="truncate text-[12px] text-[var(--color-text-secondary)]">
            {outfitMissing
              ? 'Linked outfit is no longer available'
              : `Outfit: ${outfitName}`}
          </p>
        </div>
        <div className="flex shrink-0 flex-wrap items-center justify-end gap-1">
          {event.occasion && (
            <Badge variant="neutral" size="sm">
              {formatLabel(event.occasion)}
            </Badge>
          )}
          {event.outfit?.is_saved && (
            <Badge variant="primary" size="sm">
              Saved
            </Badge>
          )}
        </div>
      </div>

      {pieces.length > 0 ? (
        <div className="flex flex-wrap gap-1.5">
          {pieces.slice(0, 5).map((piece) => (
            <GarmentThumb key={piece.id} piece={piece} />
          ))}
          {pieces.length > 5 && (
            <span className="inline-flex h-14 w-14 items-center justify-center rounded-[var(--radius-sm)] border border-dashed border-[var(--color-border-strong)] text-[12px] font-semibold text-[var(--color-text-secondary)]">
              +{pieces.length - 5}
            </span>
          )}
        </div>
      ) : (
        !outfitMissing && (
          <p className="text-[12px] text-[var(--color-text-muted)]">
            Garment previews unavailable for this outfit.
          </p>
        )
      )}

      {event.notes && (
        <p className="rounded-[var(--radius-sm)] bg-[var(--color-bg)] px-2.5 py-1.5 text-[length:var(--text-small)] text-[var(--color-text-secondary)] break-words">
          {event.notes}
        </p>
      )}

      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[var(--color-border)] pt-2.5">
        <div className="flex flex-wrap items-center gap-1.5">
          <Button
            type="button"
            size="sm"
            variant="outline"
            disabled={outfitMissing}
            leftIcon={<Eye size={13} />}
            onClick={() => onView?.(event)}
          >
            View
          </Button>
          <Button
            type="button"
            size="sm"
            variant="ghost"
            disabled={isBusy}
            leftIcon={<Pencil size={13} />}
            onClick={() => onEdit?.(event)}
          >
            Reschedule
          </Button>
        </div>

        {!confirming ? (
          <Button
            type="button"
            size="sm"
            variant="ghost"
            disabled={isBusy}
            leftIcon={<Trash2 size={13} />}
            onClick={() => setConfirming(true)}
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
              disabled={isBusy}
              onClick={() => setConfirming(false)}
            >
              Keep
            </Button>
            <Button
              type="button"
              size="sm"
              variant="danger"
              loading={isBusy}
              onClick={() => {
                setConfirming(false);
                onDelete?.(event);
              }}
            >
              Confirm
            </Button>
          </div>
        )}
      </div>
    </Card>
  );
}

export default EventCard;
