import { memo, useState } from 'react';
import { Check, Compass, Plus } from 'lucide-react';

/**
 * Editorial aesthetic selection card with consistent bounds, accessible toggle
 * semantics, and an intentional visual fallback if an image fails to load.
 */
function AestheticCard({
  aesthetic,
  isSelected = false,
  disabled = false,
  prioritizeImage = false,
  onToggle,
}) {
  const [imgFailed, setImgFailed] = useState(false);
  const showImage = Boolean(aesthetic?.hasImage && aesthetic?.imageUrl && !imgFailed);

  return (
    <button
      type="button"
      aria-pressed={isSelected}
      aria-label={`${aesthetic.name} aesthetic${isSelected ? ', selected' : ', not selected'}`}
      disabled={disabled}
      onClick={() => onToggle?.(aesthetic.id)}
      className={[
        'group flex h-full min-h-[44px] min-w-0 flex-col overflow-hidden rounded-[var(--radius-card)] border-2 text-left',
        'transition-[border-color,background-color,box-shadow] duration-[var(--duration-fast)] ease-[var(--ease-default)] cursor-pointer',
        'focus:outline-none focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-[rgba(88,107,77,0.34)]',
        'disabled:cursor-not-allowed disabled:opacity-60',
        isSelected
          ? 'border-[var(--color-primary)] bg-[var(--color-accent-subtle)]/55 shadow-[var(--shadow-sm)]'
          : 'border-[var(--color-border)] bg-[var(--color-surface)] shadow-[var(--shadow-xs)] hover:border-[var(--color-border-strong)] hover:bg-[var(--color-surface-elevated)] hover:shadow-[var(--shadow-sm)] focus-visible:border-[var(--color-primary)]',
      ].join(' ')}
    >
      <div className="relative h-[168px] min-[360px]:h-[156px] sm:h-[180px] md:h-[214px] lg:h-[224px] xl:h-[244px] w-full shrink-0 overflow-hidden bg-[var(--color-accent-subtle)]">
        {showImage ? (
          <img
            src={aesthetic.imageUrl}
            alt={aesthetic.altText}
            loading={prioritizeImage ? 'eager' : 'lazy'}
            decoding="async"
            onError={() => setImgFailed(true)}
            style={{ objectPosition: aesthetic.objectPosition || '50% 10%' }}
            className="h-full w-full object-cover transition-transform duration-300 ease-[var(--ease-default)] group-hover:scale-[1.02]"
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

        {/* Compact circular selection indicator on narrow mobile viewports (<= 430px) */}
        <span
          aria-hidden="true"
          className="absolute right-0.5 top-0.5 flex h-11 w-11 items-center justify-center min-[431px]:hidden"
        >
          <span
            className={[
              'inline-flex h-7 w-7 items-center justify-center rounded-full border shadow-[var(--shadow-xs)]',
              'transition-colors duration-[var(--duration-fast)]',
              isSelected
                ? 'border-[var(--color-primary)] bg-[var(--color-primary)] text-[var(--color-text-on-primary)]'
                : 'border-[var(--color-border-strong)] bg-[var(--color-surface)]/95 text-[var(--color-text-primary)]',
            ].join(' ')}
          >
            {isSelected ? (
              <Check size={14} strokeWidth={2.75} />
            ) : (
              <Plus size={14} strokeWidth={2.5} />
            )}
          </span>
        </span>

        {/* Existing Select / Selected text badge for >= 431px viewports */}
        <span
          aria-hidden="true"
          className={[
            'hidden min-[431px]:inline-flex absolute right-2.5 top-2.5 min-h-[28px] items-center gap-1 rounded-full border px-2.5 py-1',
            'text-[length:var(--text-caption)] font-semibold shadow-[var(--shadow-xs)]',
            'transition-colors duration-[var(--duration-fast)]',
            isSelected
              ? 'border-[var(--color-primary)] bg-[var(--color-primary)] text-[var(--color-text-on-primary)]'
              : 'border-[var(--color-border-strong)] bg-[var(--color-surface)]/95 text-[var(--color-text-primary)]',
          ].join(' ')}
        >
          {isSelected ? (
            <>
              <Check size={12} strokeWidth={2.75} />
              <span>Selected</span>
            </>
          ) : (
            <span>Select</span>
          )}
        </span>
      </div>

      <div className="flex min-w-0 flex-1 flex-col justify-start p-2.5 min-[360px]:p-3 sm:p-4 lg:p-5">
        <div className="min-w-0 space-y-1">
          <h2 className="font-heading text-[1rem] sm:text-[1.25rem] lg:text-[1.3125rem] leading-[var(--leading-heading)] text-[var(--color-text-primary)] break-words">
            {aesthetic.name}
          </h2>
          {aesthetic.description && (
            <p className="text-[0.8125rem] sm:text-[0.875rem] lg:text-[0.9375rem] leading-[1.38] text-[var(--color-text-secondary)] break-words">
              {aesthetic.description}
            </p>
          )}
        </div>
      </div>
    </button>
  );
}

export default memo(AestheticCard);
