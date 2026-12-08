import { RotateCcw } from 'lucide-react';
import Card from '../../components/common/Card.jsx';
import { BUDGET_PRESETS, formatBudgetRangeLabel } from './preferencesConfig.js';
import { validateBudgetInputs } from './preferencesApi.js';

function BudgetSelector({
  budgetMinInput = '',
  budgetMaxInput = '',
  disabled = false,
  onChangeBudget,
  onClearBudget,
}) {
  const validation = validateBudgetInputs(budgetMinInput, budgetMaxInput);
  const formattedPreview = validation.isValid
    ? formatBudgetRangeLabel(validation.minRupees, validation.maxRupees)
    : '';

  return (
    <Card surface="surface" padding="none" bordered className="p-4 sm:p-5 space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="space-y-1">
          <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.06em] text-[var(--color-primary)]">
            Shopping Budget (INR · Per Item)
          </p>
          <h2 className="font-heading text-[length:var(--text-h3)] text-[var(--color-text-primary)]">
            Typical spend per garment
          </h2>
          <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
            Set an optional INR budget range per item to guide product suggestions. Leave blank for no limit.
          </p>
        </div>

        {formattedPreview && (
          <span className="inline-flex shrink-0 items-center rounded-full border border-[var(--color-border-strong)] bg-[var(--color-accent)] px-3 py-1 text-[length:var(--text-caption)] font-semibold text-[var(--color-text-on-accent)]">
            {formattedPreview}
          </span>
        )}
      </div>

      {/* Quick Presets */}
      <div className="flex flex-wrap items-center gap-2">
        {BUDGET_PRESETS.map((preset) => {
          const isActive =
            Number(budgetMinInput) === preset.minRupees &&
            Number(budgetMaxInput) === preset.maxRupees &&
            budgetMinInput !== '' &&
            budgetMaxInput !== '';

          return (
            <button
              key={preset.label}
              type="button"
              disabled={disabled}
              onClick={() =>
                onChangeBudget?.(String(preset.minRupees), String(preset.maxRupees))
              }
              className={[
                'inline-flex min-h-[38px] items-center rounded-full border px-3 py-1 text-[length:var(--text-caption)] font-semibold',
                'transition-colors duration-[var(--duration-fast)] cursor-pointer',
                'focus:outline-none focus-visible:ring-4 focus-visible:ring-[rgba(88,107,77,0.3)]',
                'disabled:cursor-not-allowed disabled:opacity-60',
                isActive
                  ? 'border-[var(--color-primary)] bg-[var(--color-primary)] text-[var(--color-text-on-primary)]'
                  : 'border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] text-[var(--color-text-primary)] hover:bg-[var(--color-bg)]',
              ].join(' ')}
            >
              {preset.label}
            </button>
          );
        })}

        {(budgetMinInput !== '' || budgetMaxInput !== '') && (
          <button
            type="button"
            disabled={disabled}
            onClick={() => onClearBudget?.()}
            className="inline-flex min-h-[38px] items-center gap-1 rounded-full px-2.5 py-1 text-[length:var(--text-caption)] font-medium text-[var(--color-text-secondary)] hover:bg-[var(--color-bg)] hover:text-[var(--color-text-primary)] cursor-pointer disabled:cursor-not-allowed disabled:opacity-60"
          >
            <RotateCcw size={12} aria-hidden="true" />
            <span>Clear budget</span>
          </button>
        )}
      </div>

      {/* Custom Numeric Inputs (Whole INR) */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 sm:gap-4">
        <div className="space-y-1.5">
          <label
            htmlFor="budget-min-input"
            className="block text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]"
          >
            Minimum per item (₹ INR)
          </label>
          <input
            id="budget-min-input"
            type="number"
            inputMode="numeric"
            min={0}
            step={100}
            disabled={disabled}
            value={budgetMinInput}
            onChange={(event) =>
              onChangeBudget?.(event.target.value, budgetMaxInput)
            }
            placeholder="e.g. 1500"
            aria-invalid={Boolean(validation.errors.budgetMin)}
            aria-describedby={validation.errors.budgetMin ? 'budget-min-err' : undefined}
            className={[
              'w-full min-h-[44px] rounded-[var(--radius-input)] border bg-[var(--color-surface-elevated)] px-3.5 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)] placeholder:text-[var(--color-text-secondary)]',
              'focus:outline-none focus:ring-3 focus:ring-[rgba(88,107,77,0.22)] disabled:cursor-not-allowed disabled:opacity-60',
              validation.errors.budgetMin
                ? 'border-[var(--color-error)]'
                : 'border-[var(--color-border-strong)] focus:border-[var(--color-primary)]',
            ].join(' ')}
          />
          {validation.errors.budgetMin && (
            <p id="budget-min-err" role="alert" className="text-[length:var(--text-caption)] font-medium text-[var(--color-error)]">
              {validation.errors.budgetMin}
            </p>
          )}
        </div>

        <div className="space-y-1.5">
          <label
            htmlFor="budget-max-input"
            className="block text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]"
          >
            Maximum per item (₹ INR)
          </label>
          <input
            id="budget-max-input"
            type="number"
            inputMode="numeric"
            min={0}
            step={100}
            disabled={disabled}
            value={budgetMaxInput}
            onChange={(event) =>
              onChangeBudget?.(budgetMinInput, event.target.value)
            }
            placeholder="e.g. 5000"
            aria-invalid={Boolean(validation.errors.budgetMax)}
            aria-describedby={validation.errors.budgetMax ? 'budget-max-err' : undefined}
            className={[
              'w-full min-h-[44px] rounded-[var(--radius-input)] border bg-[var(--color-surface-elevated)] px-3.5 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)] placeholder:text-[var(--color-text-secondary)]',
              'focus:outline-none focus:ring-3 focus:ring-[rgba(88,107,77,0.22)] disabled:cursor-not-allowed disabled:opacity-60',
              validation.errors.budgetMax
                ? 'border-[var(--color-error)]'
                : 'border-[var(--color-border-strong)] focus:border-[var(--color-primary)]',
            ].join(' ')}
          />
          {validation.errors.budgetMax && (
            <p id="budget-max-err" role="alert" className="text-[length:var(--text-caption)] font-medium text-[var(--color-error)]">
              {validation.errors.budgetMax}
            </p>
          )}
        </div>
      </div>
    </Card>
  );
}

export default BudgetSelector;
