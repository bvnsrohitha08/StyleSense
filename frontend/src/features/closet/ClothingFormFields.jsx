import { useId, useState } from 'react';
import { Plus, X } from 'lucide-react';
import Input from '../../components/common/Input.jsx';
import {
  CLOSET_CATEGORY_OPTIONS,
  CLOSET_COLOR_SUGGESTIONS,
  CLOSET_FABRIC_SUGGESTIONS,
  CLOSET_FIELD_LIMITS,
  CLOSET_OCCASION_OPTIONS,
  CLOSET_SEASON_OPTIONS,
  CLOSET_SIZE_SUGGESTIONS,
  formatTitleCase,
} from './closetConfig.js';

function ClothingFormFields({
  values,
  onChange,
  brands = [],
  fieldErrors = {},
  disabled = false,
}) {
  const categoryId = useId();
  const brandSelectId = useId();
  const customTagInputId = useId();
  const [customTagInput, setCustomTagInput] = useState('');

  const updateField = (key, nextVal) => {
    onChange({
      ...values,
      [key]: nextVal,
    });
  };

  const toggleArrayValue = (key, target) => {
    const current = Array.isArray(values[key]) ? values[key] : [];
    const exists = current.includes(target);
    const next = exists
      ? current.filter((v) => v !== target)
      : [...current, target];
    updateField(key, next);
  };

  const addCustomTag = () => {
    const clean = customTagInput
      .trim()
      .toLowerCase()
      .slice(0, CLOSET_FIELD_LIMITS.TAG_MAX);
    if (!clean) return;
    const existing = Array.isArray(values.customTags) ? values.customTags : [];
    if (
      !existing.includes(clean) &&
      !values.seasons?.includes(clean) &&
      !values.occasions?.includes(clean)
    ) {
      updateField('customTags', [...existing, clean]);
    }
    setCustomTagInput('');
  };

  const removeCustomTag = (tagToRemove) => {
    const existing = Array.isArray(values.customTags) ? values.customTags : [];
    updateField(
      'customTags',
      existing.filter((tag) => tag !== tagToRemove)
    );
  };

  return (
    <div className="space-y-4">
      {/* Primary details */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
        <Input
          label="Item name"
          name="name"
          required
          disabled={disabled}
          maxLength={CLOSET_FIELD_LIMITS.NAME_MAX}
          placeholder="e.g., Ivory Linen Relaxed Shirt"
          value={values.name}
          error={fieldErrors.name}
          onChange={(event) => updateField('name', event.target.value)}
        />

        <div>
          <label
            htmlFor={categoryId}
            className="mb-1.5 block text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]"
          >
            Category
            <span className="ml-1 text-[var(--color-error)]" aria-hidden="true">
              *
            </span>
          </label>
          <select
            id={categoryId}
            name="category"
            required
            disabled={disabled}
            value={values.category}
            onChange={(event) => updateField('category', event.target.value)}
            className={[
              'w-full min-h-[44px] rounded-[var(--radius-input)] border px-3.5 py-2.5',
              'text-[length:var(--text-small)] text-[var(--color-text-primary)] bg-[var(--color-surface)]',
              'focus:outline-none focus:ring-4 focus:ring-[rgba(88,107,77,0.28)]',
              fieldErrors.category
                ? 'border-[var(--color-error)]'
                : 'border-[var(--color-border-strong)] focus:border-[var(--color-primary)]',
            ]
              .filter(Boolean)
              .join(' ')}
          >
            <option value="">Select a category</option>
            {CLOSET_CATEGORY_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
          {fieldErrors.category && (
            <p className="mt-1.5 text-[length:var(--text-caption)] text-[var(--color-error)]">
              {fieldErrors.category}
            </p>
          )}
        </div>
      </div>

      {/* Subcategory & Brand */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
        <Input
          label="Subcategory"
          name="subcategory"
          disabled={disabled}
          maxLength={CLOSET_FIELD_LIMITS.SUBCATEGORY_MAX}
          placeholder="e.g., Button-down, Kurta, Midi Skirt"
          value={values.subcategory}
          onChange={(event) => updateField('subcategory', event.target.value)}
        />

        <div>
          <label
            htmlFor={brandSelectId}
            className="mb-1.5 block text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]"
          >
            Brand
          </label>
          <select
            id={brandSelectId}
            name="brandId"
            disabled={disabled}
            value={values.brandId === null || values.brandId === undefined ? '' : String(values.brandId)}
            onChange={(event) => updateField('brandId', event.target.value)}
            className="w-full min-h-[44px] rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface)] px-3.5 py-2.5 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:border-[var(--color-primary)] focus:outline-none focus:ring-4 focus:ring-[rgba(88,107,77,0.28)]"
          >
            <option value="">Unbranded / Optional</option>
            {brands.map((brand) => (
              <option key={brand.id} value={String(brand.id)}>
                {brand.name}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Color, Fabric & Size */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3.5">
        <div className="space-y-1.5">
          <Input
            label="Colour"
            name="color"
            disabled={disabled}
            maxLength={CLOSET_FIELD_LIMITS.COLOR_MAX}
            placeholder="e.g., Sage, Ivory"
            value={values.color}
            onChange={(event) => updateField('color', event.target.value)}
          />
          <div className="flex flex-wrap gap-1.5 pt-0.5">
            {CLOSET_COLOR_SUGGESTIONS.slice(0, 8).map((swatch) => {
              const selected =
                values.color?.trim().toLowerCase() === swatch.value;
              return (
                <button
                  key={swatch.value}
                  type="button"
                  disabled={disabled}
                  title={swatch.label}
                  aria-label={`Select colour ${swatch.label}`}
                  onClick={() => updateField('color', swatch.label)}
                  className={[
                    'h-5 w-5 rounded-full border transition-transform cursor-pointer',
                    selected
                      ? 'ring-2 ring-[var(--color-primary)] ring-offset-1 scale-105 border-[var(--color-primary)]'
                      : 'border-[var(--color-border-strong)] hover:scale-105',
                  ].join(' ')}
                  style={{ backgroundColor: swatch.hex }}
                />
              );
            })}
          </div>
        </div>

        <div className="space-y-1.5">
          <Input
            label="Fabric"
            name="fabric"
            disabled={disabled}
            maxLength={CLOSET_FIELD_LIMITS.FABRIC_MAX}
            placeholder="e.g., Linen, Cotton"
            value={values.fabric}
            onChange={(event) => updateField('fabric', event.target.value)}
          />
          <div className="flex flex-wrap gap-1">
            {CLOSET_FABRIC_SUGGESTIONS.slice(0, 5).map((fab) => {
              const selected = values.fabric?.trim().toLowerCase() === fab;
              return (
                <button
                  key={fab}
                  type="button"
                  disabled={disabled}
                  onClick={() => updateField('fabric', formatTitleCase(fab))}
                  className={[
                    'rounded-[var(--radius-sm)] border px-2 py-0.5 text-[11px] font-medium transition-colors cursor-pointer',
                    selected
                      ? 'border-[var(--color-primary)] bg-[var(--color-primary)] text-[var(--color-text-on-primary)]'
                      : 'border-[var(--color-border)] bg-[var(--color-surface)] text-[var(--color-text-secondary)] hover:bg-[var(--color-accent)]/40',
                  ].join(' ')}
                >
                  {formatTitleCase(fab)}
                </button>
              );
            })}
          </div>
        </div>

        <div className="space-y-1.5">
          <Input
            label="Size"
            name="size"
            disabled={disabled}
            maxLength={CLOSET_FIELD_LIMITS.SIZE_MAX}
            placeholder="e.g., M, 32"
            value={values.size}
            onChange={(event) => updateField('size', event.target.value)}
          />
          <div className="flex flex-wrap gap-1">
            {CLOSET_SIZE_SUGGESTIONS.slice(0, 5).map((sz) => {
              const selected =
                values.size?.trim().toLowerCase() === sz.toLowerCase();
              return (
                <button
                  key={sz}
                  type="button"
                  disabled={disabled}
                  onClick={() => updateField('size', sz)}
                  className={[
                    'rounded-[var(--radius-sm)] border px-2 py-0.5 text-[11px] font-medium transition-colors cursor-pointer',
                    selected
                      ? 'border-[var(--color-primary)] bg-[var(--color-primary)] text-[var(--color-text-on-primary)]'
                      : 'border-[var(--color-border)] bg-[var(--color-surface)] text-[var(--color-text-secondary)] hover:bg-[var(--color-accent)]/40',
                  ].join(' ')}
                >
                  {sz}
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {/* Season tags */}
      <div className="space-y-2">
        <span className="block text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
          Seasons
        </span>
        <div className="flex flex-wrap gap-1.5">
          {CLOSET_SEASON_OPTIONS.map((opt) => {
            const active = values.seasons?.includes(opt.value);
            return (
              <button
                key={opt.value}
                type="button"
                disabled={disabled}
                aria-pressed={active}
                onClick={() => toggleArrayValue('seasons', opt.value)}
                className={[
                  'min-h-[34px] rounded-[var(--radius-btn)] border px-3 py-1 text-[length:var(--text-caption)] font-medium transition-colors cursor-pointer',
                  active
                    ? 'border-[var(--color-primary)] bg-[var(--color-primary)] text-[var(--color-text-on-primary)]'
                    : 'border-[var(--color-border)] bg-[var(--color-surface)] text-[var(--color-text-secondary)] hover:border-[var(--color-border-strong)]',
                ].join(' ')}
              >
                {opt.label}
              </button>
            );
          })}
        </div>
      </div>

      {/* Occasion tags */}
      <div className="space-y-2">
        <span className="block text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
          Occasions
        </span>
        <div className="flex flex-wrap gap-1.5">
          {CLOSET_OCCASION_OPTIONS.map((opt) => {
            const active = values.occasions?.includes(opt.value);
            return (
              <button
                key={opt.value}
                type="button"
                disabled={disabled}
                aria-pressed={active}
                onClick={() => toggleArrayValue('occasions', opt.value)}
                className={[
                  'min-h-[34px] rounded-[var(--radius-btn)] border px-3 py-1 text-[length:var(--text-caption)] font-medium transition-colors cursor-pointer',
                  active
                    ? 'border-[var(--color-primary)] bg-[var(--color-primary)] text-[var(--color-text-on-primary)]'
                    : 'border-[var(--color-border)] bg-[var(--color-surface)] text-[var(--color-text-secondary)] hover:border-[var(--color-border-strong)]',
                ].join(' ')}
              >
                {opt.label}
              </button>
            );
          })}
        </div>
      </div>

      {/* Custom tags */}
      <div className="space-y-2">
        <label
          htmlFor={customTagInputId}
          className="block text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]"
        >
          Custom tags
        </label>
        <div className="flex items-center gap-2">
          <input
            id={customTagInputId}
            type="text"
            disabled={disabled}
            maxLength={CLOSET_FIELD_LIMITS.TAG_MAX}
            placeholder="Add a styling tag (e.g., breathable, pleated)"
            value={customTagInput}
            onChange={(event) => setCustomTagInput(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter' || event.key === ',') {
                event.preventDefault();
                addCustomTag();
              }
            }}
            className="flex-1 min-h-[40px] rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface)] px-3 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)] placeholder:text-[var(--color-text-secondary)] focus:border-[var(--color-primary)] focus:outline-none focus:ring-4 focus:ring-[rgba(88,107,77,0.28)]"
          />
          <button
            type="button"
            disabled={disabled || !customTagInput.trim()}
            onClick={addCustomTag}
            className="inline-flex min-h-[40px] items-center gap-1 rounded-[var(--radius-btn)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3 py-2 text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)] hover:bg-[var(--color-bg)] disabled:opacity-50 cursor-pointer"
          >
            <Plus size={14} aria-hidden="true" />
            <span>Add</span>
          </button>
        </div>

        {Array.isArray(values.customTags) && values.customTags.length > 0 && (
          <div className="flex flex-wrap gap-1.5 pt-1">
            {values.customTags.map((tag) => (
              <span
                key={tag}
                className="inline-flex items-center gap-1 rounded-[var(--radius-sm)] border border-[var(--color-border-strong)] bg-[var(--color-accent)]/50 px-2.5 py-1 text-[length:var(--text-caption)] font-medium text-[var(--color-text-primary)]"
              >
                <span>{tag}</span>
                <button
                  type="button"
                  disabled={disabled}
                  aria-label={`Remove tag ${tag}`}
                  onClick={() => removeCustomTag(tag)}
                  className="inline-flex h-4 w-4 items-center justify-center rounded-full hover:bg-[var(--color-surface)] cursor-pointer"
                >
                  <X size={12} aria-hidden="true" />
                </button>
              </span>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

export default ClothingFormFields;
