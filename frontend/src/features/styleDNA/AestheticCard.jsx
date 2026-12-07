import { memo, useState } from 'react';
import { Check, Compass } from 'lucide-react';

/**
 * Editorial aesthetic selection card with consistent bounds, accessible toggle
 * semantics, and an intentional visual fallback if an image fails to load.
 */
function AestheticCard({
  aesthetic,
  isSelected = false,
  disabled = false,
  onToggle,
}) {
  const [imgFailed, setImgFailed] = useState(false);
  const showImage = Boolean(aesthetic?.hasImage && aesthetic?.imageUrl && !imgFailed);

  return (
    <button
      type="button"
      aria-pressed={isSelected}
      disabled={disabled}
      onClick={() => onToggle?.(aesthetic.id)}
      className={[
        'group flex min-h-[44px] min-w-0 flex-col overflow-hidden rounded-[var(--radius-card)] border-2 text-left',
        'transition-[border-color,background-color,box-shadow] duration-[var(--duration-fast)] ease-[var(--ease-default)] cursor-pointer',
        'focus:outline-none focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-[rgba(88,107,77,0.34)]',
        'disabled:cursor-not-allowed disabled:opacity-60',
        isSelected
          ? 'border-[var(--color-primary)] bg-[var(--color-accent-subtle)]/45 shadow-[var(--shadow-sm)]'
          : 'border-[var(--color-border)] bg-[var(--color-surface)] shadow-[var(--shadow-xs)] hover:border-[var(--color-border-strong)] hover:bg-[var(--color-surface-elevated)] focus-visible:border-[var(--color-primary)]',
      ].join(' ')}
    >
      <div className="relative h-[196px] min-[375px]:h-[172px] md:h-[210px] lg:h-[212px] xl:h-[224px] min-[1440px]:h-[236px] w-full shrink-0 overflow-hidden bg-[var(--color-accent-subtle)]">
        {showImage ? (
          <img
            src={aesthetic.imageUrl}
            alt={aesthetic.altText}
            loading="lazy"
            decoding="async"
            onError={() => setImgFailed(true)}
            className="h-full w-full object-cover object-top transition-transform duration-300 ease-[var(--ease-default)] group-hover:scale-[1.02]"
          />
        ) : (
          <div className="flex h-full w-full flex-col items-center justify-center gap-2 bg-[var(--color-bg)] px-4 text-center">
            <span
              aria-hidden="true"
              className="inline-flex h-11 w-11 items-center justify-center rounded-full border border-[var(--color-border-strong)] bg-[var(--color-surface)] text-[var(--color-primary)]"
            >
              <Compass size={20} />
            </span>
            <span className="font-heading text-[length:var(--text-h4)] text-[var(--color-text-primary)]">
              {aesthetic.name}
            </span>
            <span className="text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
              Editorial look preview
            </span>
          </div>
        )}

        <span
          aria-hidden="true"
          className={[
            'absolute right-2.5 top-2.5 inline-flex min-h-[28px] items-center gap-1.5 rounded-full border px-2.5 py-1',
            'text-[length:var(--text-caption)] font-semibold shadow-[var(--shadow-xs)]',
            'transition-colors duration-[var(--duration-fast)]',
            isSelected
              ? 'border-[var(--color-primary)] bg-[var(--color-primary)] text-[var(--color-text-on-primary)]'
              : 'border-[var(--color-border-strong)] bg-[var(--color-surface)]/95 text-[var(--color-text-primary)]',
          ].join(' ')}
        >
          {isSelected ? (
            <>
              <Check size={13} strokeWidth={2.75} />
              <span>Selected</span>
            </>
          ) : (
            <span>Select</span>
          )}
        </span>
      </div>

      <div className="flex min-w-0 flex-1 flex-col justify-start p-3 sm:p-4">
        <div className="min-w-0 space-y-1">
          <h2 className="font-heading text-[1.0625rem] sm:text-[1.2rem] leading-[var(--leading-heading)] text-[var(--color-text-primary)] break-words">
            {aesthetic.name}
          </h2>
          {aesthetic.description && (
            <p className="text-[length:var(--text-small)] leading-[1.4] text-[var(--color-text-secondary)] break-words">
              {aesthetic.description}
            </p>
          )}
        </div>
      </div>
    </button>
  );
}

export default memo(AestheticCard);
