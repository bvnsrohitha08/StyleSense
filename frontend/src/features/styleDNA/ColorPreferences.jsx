import { useState } from 'react';
import { Check, Plus, X } from 'lucide-react';
import Button from '../../components/common/Button.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import Input from '../../components/common/Input.jsx';
import { STYLE_DNA_LIMITS } from './styleDNAApi.js';
import {
  COLOR_PALETTE_GROUPS,
  COLOR_PALETTE_OPTIONS,
} from './styleDNAConfig.js';

function ColorPreferences({
  selectedColors = [],
  onChange,
  error = '',
  disabled = false,
}) {
  const [customColorInput, setCustomColorInput] = useState('');
  const [localError, setLocalError] = useState('');

  const normalizedSet = new Set(
    selectedColors.map((item) => item.trim().toLowerCase())
  );

  const presetKeys = new Set(
    COLOR_PALETTE_OPTIONS.map((option) => option.name.toLowerCase())
  );

  const customSelectedColors = selectedColors.filter(
    (item) => !presetKeys.has(item.trim().toLowerCase())
  );

  const handleTogglePreset = (colorName) => {
    if (disabled) return;
    setLocalError('');
    const targetKey = colorName.toLowerCase();
    if (normalizedSet.has(targetKey)) {
      onChange?.(
        selectedColors.filter((item) => item.trim().toLowerCase() !== targetKey)
      );
      return;
    }

    if (selectedColors.length >= STYLE_DNA_LIMITS.COLORS_MAX) {
      setLocalError(
        `You can select up to ${STYLE_DNA_LIMITS.COLORS_MAX} preferred colours.`
      );
      return;
    }

    onChange?.([...selectedColors, colorName]);
  };

  const handleAddCustomColor = () => {
    if (disabled) return;
    const trimmed = customColorInput.trim();
    if (!trimmed) {
      setLocalError('Enter a colour name before adding.');
      return;
    }
    if (trimmed.length > STYLE_DNA_LIMITS.COLOR_ITEM_MAX) {
      setLocalError(
        `Custom colour name must be ${STYLE_DNA_LIMITS.COLOR_ITEM_MAX} characters or fewer.`
      );
      return;
    }
    if (normalizedSet.has(trimmed.toLowerCase())) {
      setLocalError(`"${trimmed}" is already in your colour palette.`);
      return;
    }
    if (selectedColors.length >= STYLE_DNA_LIMITS.COLORS_MAX) {
      setLocalError(
        `You can select up to ${STYLE_DNA_LIMITS.COLORS_MAX} preferred colours.`
      );
      return;
    }

    setLocalError('');
    onChange?.([...selectedColors, trimmed]);
    setCustomColorInput('');
  };

  const handleRemoveCustom = (target) => {
    if (disabled) return;
    setLocalError('');
    const targetKey = target.trim().toLowerCase();
    onChange?.(
      selectedColors.filter((item) => item.trim().toLowerCase() !== targetKey)
    );
  };

  const countLabel = `${selectedColors.length} ${
    selectedColors.length === 1 ? 'colour' : 'colours'
  } selected`;
  const showLimitHint =
    selectedColors.length >= Math.max(STYLE_DNA_LIMITS.COLORS_MAX - 5, 1);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
          {countLabel}
        </span>
        <span className="text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
          {showLimitHint
            ? `Up to ${STYLE_DNA_LIMITS.COLORS_MAX} colours can be saved`
            : 'Optional · Pick any you wear'}
        </span>
      </div>

      <div
        role="group"
        aria-label="Preferred colour swatches"
        className="space-y-3.5"
      >
        {COLOR_PALETTE_GROUPS.map((group) => (
          <div key={group.key} className="space-y-1.5">
            <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.06em] text-[var(--color-text-secondary)]">
              {group.label}
            </p>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
              {group.options.map((swatch) => {
                const isSelected = normalizedSet.has(swatch.name.toLowerCase());

                return (
                  <button
                    key={swatch.name}
                    type="button"
                    aria-pressed={isSelected}
                    disabled={disabled}
                    onClick={() => handleTogglePreset(swatch.name)}
                    className={[
                      'flex min-h-[44px] min-w-0 items-center gap-2 rounded-[var(--radius-btn)] border px-2.5 py-1.5 text-left',
                      'transition-colors duration-[var(--duration-fast)] cursor-pointer',
                      'disabled:cursor-not-allowed disabled:opacity-60',
                      isSelected
                        ? 'border-[var(--color-primary)] bg-[var(--color-accent-subtle)] text-[var(--color-text-primary)] font-semibold shadow-[var(--shadow-xs)]'
                        : 'border-[var(--color-border)] bg-[var(--color-surface-elevated)] text-[var(--color-text-primary)] hover:border-[var(--color-border-strong)] hover:bg-[var(--color-bg)]',
                    ].join(' ')}
                  >
                    <span
                      aria-hidden="true"
                      style={{ backgroundColor: swatch.hex }}
                      className="relative inline-flex h-5 w-5 sm:h-6 sm:w-6 shrink-0 items-center justify-center rounded-full border border-[var(--color-border-strong)] shadow-[var(--shadow-xs)]"
                    >
                      {isSelected && (
                        <Check
                          size={13}
                          strokeWidth={2.75}
                          className={
                            swatch.isDark ? 'text-[#FFFDF8]' : 'text-[#30382D]'
                          }
                        />
                      )}
                    </span>

                    <span className="min-w-0 flex-1 truncate text-[length:var(--text-small)]">
                      {swatch.label}
                    </span>
                  </button>
                );
              })}
            </div>
          </div>
        ))}
      </div>

      {customSelectedColors.length > 0 && (
        <div className="space-y-1.5">
          <p className="text-[length:var(--text-caption)] font-medium text-[var(--color-text-secondary)]">
            Your custom colours
          </p>
          <div className="flex flex-wrap gap-2">
            {customSelectedColors.map((shade) => (
              <span
                key={shade}
                className="inline-flex min-h-[36px] items-center gap-1.5 rounded-full border border-[var(--color-border-strong)] bg-[var(--color-accent)] px-3 py-1 text-[length:var(--text-small)] font-medium text-[var(--color-text-on-accent)]"
              >
                <span>{shade}</span>
                <button
                  type="button"
                  disabled={disabled}
                  onClick={() => handleRemoveCustom(shade)}
                  aria-label={`Remove ${shade}`}
                  className="inline-flex h-6 w-6 items-center justify-center rounded-full hover:bg-[var(--color-surface)]/70 cursor-pointer"
                >
                  <X size={13} aria-hidden="true" />
                </button>
              </span>
            ))}
          </div>
        </div>
      )}

      <div className="flex flex-col sm:flex-row sm:items-end gap-2.5 pt-1">
        <div className="flex-1">
          <Input
            id="custom-color-input"
            name="customColor"
            label="Add a custom colour (optional)"
            placeholder="e.g., Ecru, Moss, Rust"
            value={customColorInput}
            onChange={(event) => {
              setCustomColorInput(event.target.value);
              if (localError) setLocalError('');
            }}
            onKeyDown={(event) => {
              if (event.key === 'Enter') {
                event.preventDefault();
                handleAddCustomColor();
              }
            }}
            disabled={disabled}
          />
        </div>
        <Button
          type="button"
          variant="outline"
          size="md"
          leftIcon={<Plus size={16} />}
          disabled={disabled}
          onClick={handleAddCustomColor}
          className="w-full sm:w-auto shrink-0"
        >
          Add colour
        </Button>
      </div>

      {(localError || error) && (
        <ErrorMessage variant="inline" message={localError || error} />
      )}
    </div>
  );
}

export default ColorPreferences;
