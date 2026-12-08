import { Check, Info, RefreshCw, RotateCcw, Save, X } from 'lucide-react';
import Badge from '../../components/common/Badge.jsx';
import Button from '../../components/common/Button.jsx';
import Card from '../../components/common/Card.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import {
  formatBudgetRangeLabel,
  formatComfortLabels,
  formatFabricLabel,
  formatFitLabel,
} from './preferencesConfig.js';
import { validateBudgetInputs } from './preferencesApi.js';

function PreferencesSummary({
  selectedBrands = [],
  preferredFit = null,
  preferredFabrics = [],
  comfortKeys = [],
  budgetMinInput = '',
  budgetMaxInput = '',
  isDirty = false,
  isSaving = false,
  hasPersistedData = false,
  saveSuccess = '',
  saveError = null,
  onDismissSuccess,
  onDismissError,
  onRemoveBrand,
  onClearFit,
  onRemoveFabric,
  onRemoveComfort,
  onClearBudget,
  onClearAll,
  onCancel,
  onSave,
}) {
  const budgetValidation = validateBudgetInputs(budgetMinInput, budgetMaxInput);
  const budgetLabel = budgetValidation.isValid
    ? formatBudgetRangeLabel(budgetValidation.minRupees, budgetValidation.maxRupees)
    : '';

  const comfortLabels = comfortKeys.map((key, index) => ({
    key,
    label: formatComfortLabels([key])[0] || comfortKeys[index],
  }));

  const hasAnySelection = Boolean(
    selectedBrands.length > 0 ||
      preferredFit ||
      preferredFabrics.length > 0 ||
      comfortKeys.length > 0 ||
      budgetMinInput !== '' ||
      budgetMaxInput !== ''
  );

  const canSave = isDirty && !isSaving && budgetValidation.isValid;

  return (
    <Card surface="surface" padding="none" bordered className="p-4 sm:p-6 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2.5 border-b border-[var(--color-border)] pb-3.5">
        <div className="min-w-0 space-y-0.5">
          <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.06em] text-[var(--color-primary)]">
            Preferences Summary
          </p>
          <h2 className="font-heading text-[length:var(--text-h3)] text-[var(--color-text-primary)]">
            Your wardrobe comfort &amp; brand profile
          </h2>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {isDirty ? (
            <Badge variant="warning" size="sm">
              Unsaved changes
            </Badge>
          ) : hasPersistedData ? (
            <Badge variant="success" size="sm" icon={<Check size={12} />}>
              Saved to profile
            </Badge>
          ) : (
            <Badge variant="neutral" size="sm">
              Not configured yet
            </Badge>
          )}
        </div>
      </div>

      {saveSuccess && (
        <ErrorMessage
          variant="success"
          title="Preferences saved"
          message={saveSuccess}
          dismissible
          onDismiss={onDismissSuccess}
        />
      )}

      {saveError && (
        <div className="space-y-2.5">
          <ErrorMessage
            variant="error"
            title={saveError.title}
            message={saveError.message}
            dismissible
            onDismiss={onDismissError}
          />
          {saveError.canRetry && (
            <div className="flex justify-end">
              <Button
                type="button"
                variant="outline"
                size="sm"
                leftIcon={<RefreshCw size={14} />}
                loading={isSaving}
                disabled={isSaving}
                onClick={onSave}
              >
                Try again
              </Button>
            </div>
          )}
        </div>
      )}

      {hasAnySelection ? (
        <div className="space-y-3">
          {selectedBrands.length > 0 && (
            <div className="space-y-1.5">
              <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-wider text-[var(--color-text-secondary)]">
                Preferred Brands ({selectedBrands.length})
              </p>
              <div className="flex flex-wrap gap-2">
                {selectedBrands.map((brand) => (
                  <button
                    key={brand.id}
                    type="button"
                    disabled={isSaving}
                    aria-label={`Remove ${brand.name}`}
                    onClick={() => onRemoveBrand?.(brand.id)}
                    className="inline-flex min-h-[38px] items-center gap-1.5 rounded-full border border-[var(--color-border-strong)] bg-[var(--color-accent)] px-3 py-1 text-[length:var(--text-small)] font-medium text-[var(--color-text-on-accent)] hover:bg-[var(--color-accent-subtle)] cursor-pointer disabled:cursor-not-allowed disabled:opacity-60"
                  >
                    <span>{brand.name}</span>
                    <X size={13} aria-hidden="true" />
                  </button>
                ))}
              </div>
            </div>
          )}

          {(preferredFit || preferredFabrics.length > 0 || comfortLabels.length > 0 || budgetLabel) && (
            <div className="flex flex-wrap gap-2">
              {preferredFit && (
                <button
                  type="button"
                  disabled={isSaving}
                  aria-label={`Remove ${formatFitLabel(preferredFit)}`}
                  onClick={onClearFit}
                  className="inline-flex min-h-[38px] items-center gap-1.5 rounded-full border border-[var(--color-border-strong)] bg-[var(--color-bg)] px-3 py-1 text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)] hover:bg-[var(--color-accent-subtle)] cursor-pointer disabled:cursor-not-allowed disabled:opacity-60"
                >
                  <span>Fit: {formatFitLabel(preferredFit)}</span>
                  <X size={13} aria-hidden="true" />
                </button>
              )}

              {preferredFabrics.map((fabric) => (
                <button
                  key={fabric}
                  type="button"
                  disabled={isSaving}
                  aria-label={`Remove ${formatFabricLabel(fabric)}`}
                  onClick={() => onRemoveFabric?.(fabric)}
                  className="inline-flex min-h-[38px] items-center gap-1.5 rounded-full border border-[var(--color-border-strong)] bg-[var(--color-bg)] px-3 py-1 text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)] hover:bg-[var(--color-accent-subtle)] cursor-pointer disabled:cursor-not-allowed disabled:opacity-60"
                >
                  <span>Fabric: {formatFabricLabel(fabric)}</span>
                  <X size={13} aria-hidden="true" />
                </button>
              ))}

              {comfortLabels.map((item) => (
                <button
                  key={item.key}
                  type="button"
                  disabled={isSaving}
                  aria-label={`Remove ${item.label}`}
                  onClick={() => onRemoveComfort?.(item.key)}
                  className="inline-flex min-h-[38px] items-center gap-1.5 rounded-full border border-[var(--color-border-strong)] bg-[var(--color-bg)] px-3 py-1 text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)] hover:bg-[var(--color-accent-subtle)] cursor-pointer disabled:cursor-not-allowed disabled:opacity-60"
                >
                  <span>Comfort: {item.label}</span>
                  <X size={13} aria-hidden="true" />
                </button>
              ))}

              {budgetLabel && (
                <button
                  type="button"
                  disabled={isSaving}
                  aria-label="Clear shopping budget"
                  onClick={onClearBudget}
                  className="inline-flex min-h-[38px] items-center gap-1.5 rounded-full border border-[var(--color-border-strong)] bg-[var(--color-bg)] px-3 py-1 text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)] hover:bg-[var(--color-accent-subtle)] cursor-pointer disabled:cursor-not-allowed disabled:opacity-60"
                >
                  <span>Budget: {budgetLabel}</span>
                  <X size={13} aria-hidden="true" />
                </button>
              )}
            </div>
          )}
        </div>
      ) : (
        <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
          No brand, fit, fabric, comfort, or budget preferences selected yet. Pick any options above to tailor your wardrobe recommendations.
        </p>
      )}

      <div className="flex items-start gap-2 rounded-[var(--radius-input)] border border-[var(--color-border)] bg-[var(--color-bg)] px-3.5 py-2.5 text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
        <Info
          size={16}
          aria-hidden="true"
          className="mt-0.5 shrink-0 text-[var(--color-primary)]"
        />
        <span>
          Saving here updates your brands &amp; comfort preferences independently and preserves your Style DNA identity, colours, styling direction, and fashion aesthetics.
        </span>
      </div>

      <div className="flex flex-col-reverse sm:flex-row sm:items-center sm:justify-between gap-2.5 border-t border-[var(--color-border)] pt-4">
        <div>
          {hasAnySelection && (
            <Button
              type="button"
              variant="ghost"
              size="md"
              leftIcon={<RotateCcw size={15} />}
              disabled={isSaving}
              onClick={onClearAll}
              className="w-full sm:w-auto"
            >
              Clear selection
            </Button>
          )}
        </div>

        <div className="flex flex-col-reverse sm:flex-row sm:items-center gap-2.5">
          <Button
            type="button"
            variant="outline"
            size="md"
            disabled={isSaving}
            onClick={onCancel}
            className="w-full sm:w-auto"
          >
            {isDirty ? 'Cancel' : 'Back to Style DNA'}
          </Button>

          <Button
            type="button"
            variant="primary"
            size="md"
            leftIcon={<Save size={16} />}
            loading={isSaving}
            disabled={!canSave}
            onClick={onSave}
            className="w-full sm:w-auto"
          >
            {isSaving ? 'Saving preferences...' : 'Save Preferences'}
          </Button>
        </div>
      </div>
    </Card>
  );
}

export default PreferencesSummary;
