import { useId } from 'react';
import { Check, PencilLine } from 'lucide-react';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import Input from '../../components/common/Input.jsx';
import { STYLE_DNA_LIMITS } from './styleDNAApi.js';
import {
  CUSTOM_USER_TYPE_KEY,
  USER_TYPE_OPTIONS,
} from './styleDNAConfig.js';

function isPresetUserType(value) {
  if (!value) return false;
  const normalized = value.trim().toLowerCase();
  return USER_TYPE_OPTIONS.some(
    (option) => option.value.toLowerCase() === normalized
  );
}

function UserTypeSelector({
  value = '',
  customMode = false,
  onSelectPreset,
  onSelectCustomMode,
  onCustomChange,
  error = '',
  disabled = false,
}) {
  const groupLabelId = useId();

  const resolvedCustomMode =
    customMode || (Boolean(value) && !isPresetUserType(value));

  return (
    <div className="space-y-3 sm:space-y-4">
      <div
        id={groupLabelId}
        className="flex flex-wrap items-center justify-between gap-2"
      >
        <span className="text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
          Primary fashion identity <span className="text-[var(--color-error)]">*</span>
        </span>
        <span className="text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
          Required
        </span>
      </div>

      <div
        role="radiogroup"
        aria-labelledby={groupLabelId}
        className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 sm:gap-3"
      >
        {USER_TYPE_OPTIONS.map((option) => {
          const isSelected =
            !resolvedCustomMode &&
            value.trim().toLowerCase() === option.value.toLowerCase();

          return (
            <button
              key={option.value}
              type="button"
              role="radio"
              aria-checked={isSelected}
              disabled={disabled}
              onClick={() => onSelectPreset?.(option.value)}
              className={[
                'group relative flex min-h-[44px] min-w-0 flex-col justify-between gap-1.5 sm:gap-2 rounded-[var(--radius-card)] border p-3 sm:p-4 text-left',
                'transition-colors duration-[var(--duration-fast)] ease-[var(--ease-default)] cursor-pointer',
                'disabled:cursor-not-allowed disabled:opacity-60',
                isSelected
                  ? 'border-[var(--color-primary)] bg-[var(--color-accent-subtle)] shadow-[var(--shadow-xs)]'
                  : 'border-[var(--color-border)] bg-[var(--color-surface-elevated)] hover:border-[var(--color-border-strong)] hover:bg-[var(--color-bg)]',
              ].join(' ')}
            >
              <div className="flex w-full items-start justify-between gap-2">
                <span className="text-[length:var(--text-body)] font-semibold text-[var(--color-text-primary)] leading-snug">
                  {option.label}
                </span>
                <span
                  aria-hidden="true"
                  className={[
                    'mt-0.5 inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full border transition-colors',
                    isSelected
                      ? 'border-[var(--color-primary)] bg-[var(--color-primary)] text-[var(--color-text-on-primary)]'
                      : 'border-[var(--color-border-strong)] bg-[var(--color-surface)] text-transparent',
                  ].join(' ')}
                >
                  <Check size={12} strokeWidth={2.5} />
                </span>
              </div>

              <p className="text-[length:var(--text-small)] leading-[var(--leading-tight)] text-[var(--color-text-secondary)]">
                {option.description}
              </p>

              <span className="inline-flex self-start rounded-full border border-[var(--color-border)] bg-[var(--color-surface)] px-2.5 py-0.5 text-[11px] font-medium text-[var(--color-text-secondary)]">
                {option.tag}
              </span>
            </button>
          );
        })}

        {/* Custom / Other card */}
        <button
          type="button"
          role="radio"
          aria-checked={resolvedCustomMode}
          disabled={disabled}
          onClick={() => onSelectCustomMode?.(CUSTOM_USER_TYPE_KEY)}
          className={[
            'group relative flex min-h-[44px] min-w-0 flex-col justify-between gap-1.5 sm:gap-2 rounded-[var(--radius-card)] border p-3 sm:p-4 text-left',
            'transition-colors duration-[var(--duration-fast)] ease-[var(--ease-default)] cursor-pointer',
            'disabled:cursor-not-allowed disabled:opacity-60',
            resolvedCustomMode
              ? 'border-[var(--color-primary)] bg-[var(--color-accent-subtle)] shadow-[var(--shadow-xs)]'
              : 'border-[var(--color-border)] bg-[var(--color-surface-elevated)] hover:border-[var(--color-border-strong)] hover:bg-[var(--color-bg)]',
          ].join(' ')}
        >
          <div className="flex w-full items-start justify-between gap-2">
            <span className="inline-flex items-center gap-1.5 text-[length:var(--text-body)] font-semibold text-[var(--color-text-primary)] leading-snug">
              <PencilLine size={16} aria-hidden="true" />
              <span>Custom Identity</span>
            </span>
            <span
              aria-hidden="true"
              className={[
                'mt-0.5 inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full border transition-colors',
                resolvedCustomMode
                  ? 'border-[var(--color-primary)] bg-[var(--color-primary)] text-[var(--color-text-on-primary)]'
                  : 'border-[var(--color-border-strong)] bg-[var(--color-surface)] text-transparent',
              ].join(' ')}
            >
              <Check size={12} strokeWidth={2.5} />
            </span>
          </div>

          <p className="text-[length:var(--text-small)] leading-[var(--leading-tight)] text-[var(--color-text-secondary)]">
            Enter your own wardrobe role, such as Tech Founder, Architect, or Remote Designer.
          </p>

          <span className="inline-flex self-start rounded-full border border-[var(--color-border)] bg-[var(--color-surface)] px-2.5 py-0.5 text-[11px] font-medium text-[var(--color-text-secondary)]">
            Custom title
          </span>
        </button>
      </div>

      {resolvedCustomMode && (
        <div className="rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-bg)] p-4">
          <Input
            id="custom-user-type"
            name="customUserType"
            label="Your fashion identity title"
            placeholder="e.g., Tech Founder, Architectural Stylist"
            value={isPresetUserType(value) ? '' : value}
            onChange={(event) => onCustomChange?.(event.target.value)}
            maxLength={STYLE_DNA_LIMITS.USER_TYPE_MAX}
            disabled={disabled}
            required
            helperText={`${(isPresetUserType(value) ? '' : value).length}/${STYLE_DNA_LIMITS.USER_TYPE_MAX} characters`}
          />
        </div>
      )}

      {error && <ErrorMessage variant="inline" message={error} />}
    </div>
  );
}

export default UserTypeSelector;
