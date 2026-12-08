import { Check } from 'lucide-react';
import Card from '../../components/common/Card.jsx';
import { COMFORT_OPTIONS, FIT_OPTIONS } from './preferencesConfig.js';

function ComfortSelector({
  preferredFit = null,
  comfortKeys = [],
  disabled = false,
  onSelectFit,
  onToggleComfort,
}) {
  const activeComfort = new Set(comfortKeys);

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 sm:gap-5">
      {/* Clothing Fit Preferences */}
      <Card surface="surface" padding="none" bordered className="p-4 sm:p-5 space-y-3.5">
        <div className="space-y-1">
          <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.06em] text-[var(--color-primary)]">
            Clothing Fit
          </p>
          <h2 className="font-heading text-[length:var(--text-h3)] text-[var(--color-text-primary)]">
            Preferred garment silhouette
          </h2>
          <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
            Choose the primary fit you feel most comfortable in. Tap again to clear.
          </p>
        </div>

        <div
          role="group"
          aria-label="Clothing fit preferences"
          className="grid grid-cols-1 sm:grid-cols-2 gap-2.5"
        >
          {FIT_OPTIONS.map((option) => {
            const isSelected = preferredFit === option.value;
            return (
              <button
                key={option.value}
                type="button"
                aria-pressed={isSelected}
                disabled={disabled}
                onClick={() =>
                  onSelectFit?.(isSelected ? null : option.value)
                }
                className={[
                  'flex min-h-[52px] min-w-0 items-start justify-between gap-2.5 rounded-[var(--radius-input)] border-2 px-3.5 py-2.5 text-left',
                  'transition-[border-color,background-color] duration-[var(--duration-fast)] cursor-pointer',
                  'focus:outline-none focus-visible:ring-4 focus-visible:ring-[rgba(88,107,77,0.3)]',
                  'disabled:cursor-not-allowed disabled:opacity-60',
                  isSelected
                    ? 'border-[var(--color-primary)] bg-[var(--color-accent-subtle)]/70'
                    : 'border-[var(--color-border)] bg-[var(--color-surface-elevated)] hover:border-[var(--color-border-strong)] hover:bg-[var(--color-bg)]/60',
                ].join(' ')}
              >
                <div className="min-w-0 space-y-0.5">
                  <span className="block text-[length:var(--text-small)] font-semibold text-[var(--color-text-primary)]">
                    {option.label}
                  </span>
                  <span className="block text-[length:var(--text-caption)] leading-snug text-[var(--color-text-secondary)]">
                    {option.description}
                  </span>
                </div>

                <span
                  aria-hidden="true"
                  className={[
                    'mt-0.5 inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full border',
                    isSelected
                      ? 'border-[var(--color-primary)] bg-[var(--color-primary)] text-[var(--color-text-on-primary)]'
                      : 'border-[var(--color-border-strong)] bg-[var(--color-surface)] text-transparent',
                  ].join(' ')}
                >
                  <Check size={12} strokeWidth={2.75} />
                </span>
              </button>
            );
          })}
        </div>
      </Card>

      {/* Comfort Priorities */}
      <Card surface="surface" padding="none" bordered className="p-4 sm:p-5 space-y-3.5">
        <div className="space-y-1">
          <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.06em] text-[var(--color-primary)]">
            Comfort Priorities
          </p>
          <h2 className="font-heading text-[length:var(--text-h3)] text-[var(--color-text-primary)]">
            How outfits should feel
          </h2>
          <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
            Select any comfort qualities that matter most across your daily wardrobe.
          </p>
        </div>

        <div
          role="group"
          aria-label="Comfort preference priorities"
          className="flex flex-wrap gap-2.5"
        >
          {COMFORT_OPTIONS.map((option) => {
            const isSelected = activeComfort.has(option.key);
            return (
              <button
                key={option.key}
                type="button"
                aria-pressed={isSelected}
                disabled={disabled}
                onClick={() => onToggleComfort?.(option.key)}
                className={[
                  'inline-flex min-h-[44px] items-center gap-2 rounded-full border-2 px-4 py-2 text-[length:var(--text-small)] font-medium',
                  'transition-[border-color,background-color] duration-[var(--duration-fast)] cursor-pointer',
                  'focus:outline-none focus-visible:ring-4 focus-visible:ring-[rgba(88,107,77,0.3)]',
                  'disabled:cursor-not-allowed disabled:opacity-60',
                  isSelected
                    ? 'border-[var(--color-primary)] bg-[var(--color-primary)] text-[var(--color-text-on-primary)]'
                    : 'border-[var(--color-border)] bg-[var(--color-surface-elevated)] text-[var(--color-text-primary)] hover:border-[var(--color-border-strong)] hover:bg-[var(--color-bg)]',
                ].join(' ')}
              >
                {isSelected && <Check size={14} strokeWidth={2.75} aria-hidden="true" />}
                <span>{option.label}</span>
              </button>
            );
          })}
        </div>
      </Card>
    </div>
  );
}

export default ComfortSelector;
