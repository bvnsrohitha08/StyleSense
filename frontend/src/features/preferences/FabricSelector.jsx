import { Check } from 'lucide-react';
import Card from '../../components/common/Card.jsx';
import { FABRIC_OPTIONS, formatFabricLabel } from './preferencesConfig.js';

function FabricSelector({
  preferredFabrics = [],
  disabled = false,
  onToggleFabric,
}) {
  const selectedSet = new Set(preferredFabrics);
  const knownValues = new Set(FABRIC_OPTIONS.map((opt) => opt.value));
  const extraFabrics = preferredFabrics
    .filter((f) => !knownValues.has(f))
    .map((f) => ({ value: f, label: formatFabricLabel(f) }));

  const allOptions = [...FABRIC_OPTIONS, ...extraFabrics];

  return (
    <Card surface="surface" padding="none" bordered className="p-4 sm:p-5 space-y-3.5">
      <div className="flex flex-wrap items-end justify-between gap-2">
        <div className="space-y-1">
          <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.06em] text-[var(--color-primary)]">
            Fabric Preferences
          </p>
          <h2 className="font-heading text-[length:var(--text-h3)] text-[var(--color-text-primary)]">
            Materials you love wearing
          </h2>
          <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
            Highlight fabrics that feel natural and wearable for your climate and routine.
          </p>
        </div>

        <span className="inline-flex shrink-0 items-center rounded-full border border-[var(--color-border)] bg-[var(--color-bg)] px-3 py-1 text-[length:var(--text-caption)] font-semibold text-[var(--color-text-primary)]">
          {preferredFabrics.length} selected
        </span>
      </div>

      <div
        role="group"
        aria-label="Fabric preferences"
        className="flex flex-wrap gap-2.5"
      >
        {allOptions.map((fabric) => {
          const isSelected = selectedSet.has(fabric.value);
          return (
            <button
              key={fabric.value}
              type="button"
              aria-pressed={isSelected}
              disabled={disabled}
              onClick={() => onToggleFabric?.(fabric.value)}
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
              <span>{fabric.label}</span>
            </button>
          );
        })}
      </div>
    </Card>
  );
}

export default FabricSelector;
