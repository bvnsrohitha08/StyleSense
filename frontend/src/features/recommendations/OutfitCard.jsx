import {
  AlertTriangle,
  Bookmark,
  CalendarPlus,
  Eye,
  Shirt,
  Star,
} from 'lucide-react';
import Badge from '../../components/common/Badge.jsx';
import Button from '../../components/common/Button.jsx';
import Card from '../../components/common/Card.jsx';
import Skeleton from '../../components/common/Skeleton.jsx';
import useAuthorizedClosetImage from '../closet/useAuthorizedClosetImage.js';
import {
  deriveOutfitPalette,
  formatLabel,
  resolveGenerationModeMeta,
} from './recommendationApi.js';

export function OutfitPieceThumb({ piece, size = 'collage' }) {
  const imageUrl = piece?.image_url || piece?.imageUrl || '';
  const cacheKey = piece?.updated_at || piece?.updatedAt || '';
  const { resolvedUrl, isLoading, hasError } = useAuthorizedClosetImage(
    piece?.id,
    imageUrl,
    cacheKey
  );

  const isDetailSize = size === 'detail';

  return (
    <div
      className={[
        'relative flex h-full w-full flex-col items-center justify-center overflow-hidden rounded-[var(--radius-sm)] border border-[var(--color-border)] bg-[#F5F3EA]',
        isDetailSize ? 'aspect-[4/5] min-h-[116px]' : 'h-full min-h-[118px]',
      ].join(' ')}
    >
      {isLoading ? (
        <Skeleton width="100%" height="100%" className="border-0 rounded-none" />
      ) : resolvedUrl && !hasError ? (
        <img
          src={resolvedUrl}
          alt={piece?.name || 'Wardrobe garment'}
          loading="lazy"
          className="h-full w-full object-contain p-1.5"
        />
      ) : (
        <div className="flex flex-col items-center justify-center gap-1 px-2 py-2 text-center">
          <span
            aria-hidden="true"
            className="inline-flex h-8 w-8 items-center justify-center rounded-full bg-[#DCE4D3]/80 text-[#55694C]"
          >
            <Shirt size={15} />
          </span>
          <span className="max-w-full truncate text-[11px] font-medium text-[var(--color-text-secondary)]">
            {formatLabel(piece?.category) || 'Garment'}
          </span>
        </div>
      )}
    </div>
  );
}

function OutfitCard({
  outfit,
  runtimeMeta = null,
  isSaving = false,
  onOpenDetail,
  onToggleSave,
  onOpenFeedback,
  onOpenSchedule,
}) {
  const items = Array.isArray(outfit?.items) ? outfit.items : [];
  const previewPieces = items.slice(0, 4);
  const extraCount = Math.max(0, items.length - previewPieces.length);

  const effectiveMode = runtimeMeta?.generation_mode || outfit?.generation_mode || null;
  const modeMeta = resolveGenerationModeMeta(effectiveMode);

  const rawScore =
    typeof runtimeMeta?.compatibility_score === 'number'
      ? runtimeMeta.compatibility_score
      : typeof outfit?.compatibility_score === 'number'
        ? outfit.compatibility_score
        : null;

  const caveats =
    Array.isArray(runtimeMeta?.caveats) && runtimeMeta.caveats.length > 0
      ? runtimeMeta.caveats
      : Array.isArray(outfit?.caveats)
        ? outfit.caveats
        : [];

  const palette = deriveOutfitPalette(items);

  const gridColsClass =
    previewPieces.length <= 1
      ? 'grid-cols-1'
      : previewPieces.length === 2
        ? 'grid-cols-2'
        : previewPieces.length === 3
          ? 'grid-cols-3'
          : 'grid-cols-2 sm:grid-cols-4';

  return (
    <Card
      as="article"
      surface="elevated"
      padding="none"
      bordered
      className="flex min-w-0 flex-col justify-between overflow-hidden transition-[border-color,box-shadow] duration-[var(--duration-fast)] hover:border-[var(--color-border-strong)] hover:shadow-[var(--shadow-sm)]"
    >
      <div>
        {/* Garment Collage Surface */}
        <div className="relative border-b border-[var(--color-border)] bg-[#EDEBE1]/75 p-3">
          <div className="mb-2.5 flex flex-wrap items-center justify-between gap-1.5">
            <div className="flex flex-wrap items-center gap-1.5">
              <Badge variant={modeMeta.variant} size="sm">
                {modeMeta.label}
              </Badge>
              {typeof rawScore === 'number' && (
                <Badge variant="success" size="sm">
                  {Math.round(rawScore * 100)}% Match
                </Badge>
              )}
            </div>

            <button
              type="button"
              onClick={() => onToggleSave?.(outfit)}
              disabled={isSaving}
              aria-pressed={Boolean(outfit.is_saved)}
              aria-label={
                outfit.is_saved
                  ? `Remove ${outfit.name} from saved outfits`
                  : `Save ${outfit.name}`
              }
              className={[
                'inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-full border transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)] disabled:opacity-50',
                outfit.is_saved
                  ? 'border-[var(--color-primary)] bg-[var(--color-primary)] text-[var(--color-text-on-primary)]'
                  : 'border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] text-[var(--color-text-primary)] hover:bg-[var(--color-accent-subtle)]',
              ].join(' ')}
            >
              <Bookmark
                size={15}
                className={outfit.is_saved ? 'fill-current' : ''}
                aria-hidden="true"
              />
            </button>
          </div>

          <button
            type="button"
            onClick={() => onOpenDetail?.(outfit)}
            className="group block w-full text-left focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)] rounded-[var(--radius-sm)]"
            aria-label={`Inspect ${outfit.name} details`}
          >
            {previewPieces.length > 0 ? (
              <div className={`grid ${gridColsClass} h-[138px] sm:h-[148px] gap-2`}>
                {previewPieces.map((piece) => (
                  <OutfitPieceThumb key={piece.id} piece={piece} size="collage" />
                ))}
              </div>
            ) : (
              <div className="flex h-[138px] items-center justify-center rounded-[var(--radius-sm)] border border-[var(--color-border)] bg-[#F5F3EA] text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
                No closet items attached
              </div>
            )}
          </button>

          {extraCount > 0 && (
            <span className="absolute bottom-4 right-4 rounded-full border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)]/95 px-2.5 py-0.5 text-[11px] font-semibold text-[var(--color-text-primary)] shadow-[var(--shadow-xs)]">
              +{extraCount} more
            </span>
          )}
        </div>

        {/* Outfit Narrative & Garment Summary */}
        <div className="space-y-3 p-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-1.5">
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
              <span className="text-[length:var(--text-caption)] font-medium text-[var(--color-text-secondary)]">
                {items.length} {items.length === 1 ? 'piece' : 'pieces'}
              </span>
            </div>

            {palette.length > 0 && (
              <div
                className="flex items-center gap-1"
                aria-label={`Outfit colors: ${palette.map((c) => c.name).join(', ')}`}
              >
                {palette.slice(0, 4).map((swatch) => (
                  <span
                    key={swatch.name}
                    title={formatLabel(swatch.name)}
                    style={{ backgroundColor: swatch.hex || '#C9CFC0' }}
                    className="inline-block h-3.5 w-3.5 rounded-full border border-black/15"
                  />
                ))}
              </div>
            )}
          </div>

          <div className="min-w-0 space-y-1">
            <h3 className="font-heading text-[length:var(--text-h4)] leading-snug text-[var(--color-text-primary)] line-clamp-1">
              {outfit.name}
            </h3>
            {outfit.explanation && (
              <p className="text-[length:var(--text-small)] leading-relaxed text-[var(--color-text-secondary)] line-clamp-2">
                {outfit.explanation}
              </p>
            )}
          </div>

          {/* Piece tags */}
          {items.length > 0 && (
            <div className="flex flex-wrap gap-1.5">
              {items.slice(0, 4).map((piece) => (
                <span
                  key={piece.id}
                  className="inline-flex max-w-full items-center gap-1 rounded-[var(--radius-sm)] border border-[var(--color-border)] bg-[var(--color-surface)] px-2 py-0.5 text-[11px] font-medium text-[var(--color-text-primary)]"
                >
                  <span className="truncate max-w-[140px]">{piece.name}</span>
                  {piece.category && (
                    <span className="shrink-0 text-[var(--color-text-muted)]">
                      · {formatLabel(piece.category)}
                    </span>
                  )}
                </span>
              ))}
              {items.length > 4 && (
                <span className="inline-flex items-center rounded-[var(--radius-sm)] border border-[var(--color-border)] bg-[var(--color-surface)] px-2 py-0.5 text-[11px] font-medium text-[var(--color-text-secondary)]">
                  +{items.length - 4} more
                </span>
              )}
            </div>
          )}

          {caveats.length > 0 && (
            <div className="flex items-start gap-1.5 rounded-[var(--radius-sm)] border border-[var(--color-warning-border)] bg-[var(--color-warning-bg)] px-2.5 py-1.5 text-[11px] text-[var(--color-text-primary)]">
              <AlertTriangle
                size={13}
                className="mt-0.5 shrink-0 text-[var(--color-warning)]"
                aria-hidden="true"
              />
              <span className="line-clamp-2">{caveats[0]}</span>
            </div>
          )}

          {outfit.feedback && (
            <div className="flex flex-wrap items-center gap-1.5 text-[11px] font-medium text-[var(--color-text-secondary)]">
              <Star
                size={12}
                className="fill-[var(--color-primary)] text-[var(--color-primary)]"
                aria-hidden="true"
              />
              <span>
                {outfit.feedback.rating
                  ? `Rated ${outfit.feedback.rating}/5`
                  : 'Feedback saved'}
                {outfit.feedback.feedback_type
                  ? ` · ${formatLabel(outfit.feedback.feedback_type)}`
                  : ''}
              </span>
            </div>
          )}
        </div>
      </div>

      {/* Action Footer */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[var(--color-border)] bg-[var(--color-surface)] px-3.5 py-2.5">
        <Button
          type="button"
          size="sm"
          variant="outline"
          leftIcon={<Eye size={14} />}
          onClick={() => onOpenDetail?.(outfit)}
        >
          Details
        </Button>

        <div className="flex items-center gap-1.5">
          <Button
            type="button"
            size="sm"
            variant="ghost"
            leftIcon={<Star size={14} />}
            onClick={() => onOpenFeedback?.(outfit)}
          >
            Rate
          </Button>
          <Button
            type="button"
            size="sm"
            variant="ghost"
            leftIcon={<CalendarPlus size={14} />}
            onClick={() => onOpenSchedule?.(outfit)}
          >
            Plan
          </Button>
        </div>
      </div>
    </Card>
  );
}

export default OutfitCard;
