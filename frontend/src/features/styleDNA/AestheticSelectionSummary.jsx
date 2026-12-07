import { ArrowRight, Check, Info, RefreshCw, RotateCcw, Save, X } from 'lucide-react';
import Badge from '../../components/common/Badge.jsx';
import Button from '../../components/common/Button.jsx';
import Card from '../../components/common/Card.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';

function AestheticSelectionSummary({
  selectedItems = [],
  persistedCount = 0,
  isDirty = false,
  isSaving = false,
  requiresQuestionnaire = false,
  profileUnavailable = false,
  limitNotice = '',
  saveError = null,
  onDismissSaveError,
  onRemove,
  onClearAll,
  onBack,
  onSave,
  onRefreshProfile,
  onCompleteQuestionnaire,
}) {
  const countText =
    selectedItems.length === 0
      ? 'No aesthetics selected'
      : `${selectedItems.length} ${
          selectedItems.length === 1 ? 'aesthetic' : 'aesthetics'
        } selected`;

  const canSave =
    isDirty && !isSaving && !requiresQuestionnaire && !profileUnavailable;

  return (
    <Card
      surface="surface"
      padding="none"
      bordered
      className="p-4 sm:p-6 space-y-4"
    >
      <div className="flex flex-wrap items-center justify-between gap-2.5 border-b border-[var(--color-border)] pb-3.5">
        <div className="min-w-0 space-y-0.5">
          <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.06em] text-[var(--color-primary)]">
            Selection Summary
          </p>
          <h2 className="font-heading text-[length:var(--text-h3)] text-[var(--color-text-primary)]">
            {countText}
          </h2>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {isDirty ? (
            <Badge variant="warning" size="sm">
              Unsaved changes
            </Badge>
          ) : persistedCount > 0 ? (
            <Badge variant="success" size="sm" icon={<Check size={12} />}>
              Saved in Style DNA
            </Badge>
          ) : (
            <Badge variant="neutral" size="sm">
              No saved aesthetics
            </Badge>
          )}
        </div>
      </div>

      {selectedItems.length > 0 ? (
        <div
          role="list"
          aria-label="Selected fashion aesthetics"
          className="flex flex-wrap gap-2"
        >
          {selectedItems.map((item) => (
            <button
              key={item.id}
              type="button"
              role="listitem"
              disabled={isSaving}
              aria-label={`Remove ${item.name}`}
              onClick={() => onRemove?.(item.id)}
              className="inline-flex min-h-[44px] items-center gap-2 rounded-full border border-[var(--color-border-strong)] bg-[var(--color-accent)] px-3.5 py-1.5 text-[length:var(--text-small)] font-medium text-[var(--color-text-on-accent)] transition-colors duration-[var(--duration-fast)] hover:bg-[var(--color-accent-subtle)] disabled:cursor-not-allowed disabled:opacity-60 cursor-pointer"
            >
              <span>{item.name}</span>
              <X size={14} aria-hidden="true" className="shrink-0" />
            </button>
          ))}
        </div>
      ) : (
        <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
          Tap any style card above to highlight the looks that feel most like you. You can save multiple aesthetics or clear your selection anytime.
        </p>
      )}

      {limitNotice && (
        <p
          role="status"
          className="text-[length:var(--text-caption)] font-medium text-[var(--color-warning)]"
        >
          {limitNotice}
        </p>
      )}

      {saveError && (
        <div className="space-y-2.5">
          <ErrorMessage
            variant={saveError.canRefreshConfirmation ? 'warning' : 'error'}
            title={saveError.title}
            message={saveError.message}
            dismissible
            onDismiss={onDismissSaveError}
          />
          <div className="flex flex-wrap justify-end gap-2">
            {saveError.canRefreshConfirmation && (
              <Button
                type="button"
                variant="outline"
                size="sm"
                leftIcon={<RefreshCw size={14} />}
                disabled={isSaving}
                onClick={onRefreshProfile}
              >
                Refresh profile
              </Button>
            )}
            {saveError.canRetryWrite && (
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
            )}
          </div>
        </div>
      )}

      {requiresQuestionnaire ? (
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 rounded-[var(--radius-input)] border border-[var(--color-border)] bg-[var(--color-bg)] px-3.5 py-3 text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
          <div className="flex items-start gap-2">
            <Info
              size={16}
              aria-hidden="true"
              className="mt-0.5 shrink-0 text-[var(--color-primary)]"
            />
            <span>
              Complete your Style DNA questionnaire first so your fashion aesthetics can be saved to your profile.
            </span>
          </div>
          <Button
            type="button"
            variant="outline"
            size="sm"
            rightIcon={<ArrowRight size={14} />}
            onClick={onCompleteQuestionnaire}
            className="w-full sm:w-auto shrink-0"
          >
            Complete Style DNA
          </Button>
        </div>
      ) : profileUnavailable ? (
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 rounded-[var(--radius-input)] border border-[var(--color-border)] bg-[var(--color-bg)] px-3.5 py-3 text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
          <div className="flex items-start gap-2">
            <Info
              size={16}
              aria-hidden="true"
              className="mt-0.5 shrink-0 text-[var(--color-primary)]"
            />
            <span>
              Refresh your profile before saving so your existing Style DNA details remain protected.
            </span>
          </div>
          <Button
            type="button"
            variant="outline"
            size="sm"
            leftIcon={<RefreshCw size={14} />}
            onClick={onRefreshProfile}
            className="w-full sm:w-auto shrink-0"
          >
            Refresh profile
          </Button>
        </div>
      ) : (
        <div className="flex items-start gap-2 rounded-[var(--radius-input)] border border-[var(--color-border)] bg-[var(--color-bg)] px-3.5 py-2.5 text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
          <Info
            size={16}
            aria-hidden="true"
            className="mt-0.5 shrink-0 text-[var(--color-primary)]"
          />
          <span>
            {isDirty
              ? 'Save your selections to update your personal style profile.'
              : persistedCount > 0
                ? 'These aesthetics are part of your Style DNA.'
                : 'Select one or more styles above to add fashion aesthetics to your Style DNA.'}
          </span>
        </div>
      )}

      <div className="flex flex-col-reverse sm:flex-row sm:items-center sm:justify-between gap-2.5 border-t border-[var(--color-border)] pt-4">
        <div>
          {selectedItems.length > 0 && (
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
            onClick={onBack}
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
            {isSaving ? 'Saving aesthetics...' : 'Save Aesthetics'}
          </Button>
        </div>
      </div>
    </Card>
  );
}

export default AestheticSelectionSummary;
