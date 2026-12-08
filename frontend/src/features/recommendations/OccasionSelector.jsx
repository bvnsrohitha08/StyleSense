import { Link } from 'react-router-dom';
import { Fingerprint, Shirt, SlidersHorizontal, Sparkles, Wand2 } from 'lucide-react';
import Button from '../../components/common/Button.jsx';
import Card from '../../components/common/Card.jsx';
import { ROUTES } from '../../utils/constants.js';
import { formatFabricLabel, formatFitLabel } from '../preferences/preferencesConfig.js';
import {
  ENGINE_MODES,
  OCCASION_OPTIONS,
  SEASON_OPTIONS,
  formatLabel,
  getGarmentColorHex,
} from './recommendationApi.js';

const QUICK_OCCASIONS = [
  { value: '', label: 'Any' },
  { value: 'work', label: 'Work' },
  { value: 'casual', label: 'Casual' },
  { value: 'smart casual', label: 'Smart Casual' },
  { value: 'dinner', label: 'Dinner' },
  { value: 'date night', label: 'Date Night' },
  { value: 'formal', label: 'Formal' },
  { value: 'festive', label: 'Festive' },
  { value: 'travel', label: 'Travel' },
];

function OccasionSelector({
  occasion,
  season,
  count,
  engineMode,
  onOccasionChange,
  onSeasonChange,
  onCountChange,
  onEngineModeChange,
  onGenerate,
  generating = false,
  closetCount = null,
  styleDna = null,
  preferences = null,
  contextLoading = false,
}) {
  const savedAesthetics = Array.isArray(styleDna?.aesthetics) ? styleDna.aesthetics : [];
  const preferredColors = Array.isArray(styleDna?.preferredColors)
    ? styleDna.preferredColors
    : [];
  const preferredFabrics = Array.isArray(preferences?.preferredFabrics)
    ? preferences.preferredFabrics
    : [];
  const fitLabel = preferences?.preferredFit
    ? formatFitLabel(preferences.preferredFit)
    : '';

  const isClosetEmpty = typeof closetCount === 'number' && closetCount === 0;

  return (
    <Card
      surface="surface"
      padding="none"
      bordered
      className="overflow-hidden border-[#C9CFC0] bg-[var(--color-surface)]"
    >
      {/* Personalized Styling Context Strip */}
      <div className="border-b border-[var(--color-border)] bg-[#DCE4D3]/55 px-4 py-3 sm:px-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.08em] text-[#55694C]">
            <Sparkles size={13} aria-hidden="true" />
            <span>Active Personalization Context</span>
          </div>

          <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
            <Link
              to={ROUTES.CLOSET}
              className="inline-flex items-center gap-1 rounded-full border border-[#B9C5AE] bg-[var(--color-surface-elevated)] px-2.5 py-0.5 font-medium text-[var(--color-text-primary)] no-underline hover:bg-[var(--color-bg)]"
            >
              <Shirt size={12} className="text-[#55694C]" aria-hidden="true" />
              <span>
                {typeof closetCount === 'number'
                  ? `${closetCount} ${closetCount === 1 ? 'closet piece' : 'closet pieces'}`
                  : contextLoading
                    ? 'Loading closet...'
                    : 'My Closet'}
              </span>
            </Link>

            <Link
              to={ROUTES.STYLE_DNA}
              className="inline-flex items-center gap-1 rounded-full border border-[#B9C5AE] bg-[var(--color-surface-elevated)] px-2.5 py-0.5 font-medium text-[var(--color-text-primary)] no-underline hover:bg-[var(--color-bg)]"
            >
              <Fingerprint size={12} className="text-[#55694C]" aria-hidden="true" />
              <span className="max-w-[160px] truncate">
                {styleDna?.userType
                  ? formatLabel(styleDna.userType)
                  : 'Set Style DNA'}
              </span>
            </Link>

            {savedAesthetics.length > 0 ? (
              <Link
                to={ROUTES.STYLE_DNA_AESTHETICS}
                className="inline-flex items-center gap-1 rounded-full border border-[#B9C5AE] bg-[var(--color-surface-elevated)] px-2.5 py-0.5 font-medium text-[var(--color-text-primary)] no-underline hover:bg-[var(--color-bg)]"
              >
                <span className="max-w-[180px] truncate">
                  {savedAesthetics
                    .slice(0, 2)
                    .map((aes) => aes.name)
                    .join(' · ')}
                  {savedAesthetics.length > 2 ? ` +${savedAesthetics.length - 2}` : ''}
                </span>
              </Link>
            ) : (
              <Link
                to={ROUTES.STYLE_DNA_AESTHETICS}
                className="inline-flex items-center gap-1 rounded-full border border-dashed border-[#A4B494] bg-[var(--color-surface-elevated)]/70 px-2.5 py-0.5 font-medium text-[#55694C] no-underline hover:bg-[var(--color-bg)]"
              >
                <span>+ Aesthetics</span>
              </Link>
            )}

            {(fitLabel || preferredFabrics.length > 0) && (
              <Link
                to={ROUTES.PREFERENCES}
                className="inline-flex items-center gap-1 rounded-full border border-[#B9C5AE] bg-[var(--color-surface-elevated)] px-2.5 py-0.5 font-medium text-[var(--color-text-primary)] no-underline hover:bg-[var(--color-bg)]"
              >
                <SlidersHorizontal
                  size={11}
                  className="text-[#55694C]"
                  aria-hidden="true"
                />
                <span className="max-w-[170px] truncate">
                  {[
                    fitLabel,
                    ...preferredFabrics.slice(0, 2).map((f) => formatFabricLabel(f)),
                  ]
                    .filter(Boolean)
                    .join(' · ')}
                </span>
              </Link>
            )}

            {preferredColors.length > 0 && (
              <span
                className="inline-flex items-center gap-1 rounded-full border border-[#B9C5AE] bg-[var(--color-surface-elevated)] px-2 py-0.5"
                title={`Preferred colors: ${preferredColors.join(', ')}`}
              >
                {preferredColors.slice(0, 4).map((colorName) => (
                  <span
                    key={colorName}
                    style={{
                      backgroundColor: getGarmentColorHex(colorName) || '#A4B494',
                    }}
                    className="inline-block h-2.5 w-2.5 rounded-full border border-black/15"
                  />
                ))}
              </span>
            )}
          </div>
        </div>
      </div>

      {/* Generation Controls */}
      <form onSubmit={onGenerate} className="space-y-4 p-4 sm:p-5">
        {/* Quick Occasion Pills */}
        <div className="space-y-2">
          <span className="block text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.06em] text-[var(--color-text-secondary)]">
            Occasion focus
          </span>
          <div
            role="group"
            aria-label="Quick occasion selection"
            className="flex flex-wrap gap-1.5"
          >
            {QUICK_OCCASIONS.map((opt) => {
              const isSelected = occasion === opt.value;
              return (
                <button
                  key={opt.value || 'any'}
                  type="button"
                  onClick={() => onOccasionChange(opt.value)}
                  disabled={generating}
                  aria-pressed={isSelected}
                  className={[
                    'inline-flex min-h-[36px] items-center rounded-full border px-3 py-1 text-[length:var(--text-small)] font-medium transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)] disabled:opacity-60',
                    isSelected
                      ? 'border-[var(--color-primary)] bg-[var(--color-primary)] text-[var(--color-text-on-primary)]'
                      : 'border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] text-[var(--color-text-primary)] hover:bg-[var(--color-accent-subtle)]',
                  ].join(' ')}
                >
                  {opt.label}
                </button>
              );
            })}
          </div>
        </div>

        {/* Fine-grained controls + Generate CTA */}
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4 lg:items-end">
          <label className="block min-w-0 space-y-1">
            <span className="text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
              Occasion
            </span>
            <select
              value={occasion}
              onChange={(e) => onOccasionChange(e.target.value)}
              disabled={generating}
              className="min-h-[44px] w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
            >
              {OCCASION_OPTIONS.map((opt) => (
                <option key={opt.value || 'any'} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </label>

          <label className="block min-w-0 space-y-1">
            <span className="text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
              Season &amp; climate
            </span>
            <select
              value={season}
              onChange={(e) => onSeasonChange(e.target.value)}
              disabled={generating}
              className="min-h-[44px] w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
            >
              {SEASON_OPTIONS.map((opt) => (
                <option key={opt.value || 'any'} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </label>

          <div className="grid grid-cols-2 gap-2.5">
            <label className="block min-w-0 space-y-1">
              <span className="text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
                Looks
              </span>
              <select
                value={count}
                onChange={(e) => onCountChange(Number(e.target.value))}
                disabled={generating}
                aria-label="Number of outfits to generate"
                className="min-h-[44px] w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-2.5 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
              >
                {[1, 2, 3, 4, 5].map((num) => (
                  <option key={num} value={num}>
                    {num} {num === 1 ? 'look' : 'looks'}
                  </option>
                ))}
              </select>
            </label>

            <label className="block min-w-0 space-y-1">
              <span className="text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
                Mode
              </span>
              <select
                value={engineMode}
                onChange={(e) => onEngineModeChange(e.target.value)}
                disabled={generating}
                aria-label="Curation mode"
                className="min-h-[44px] w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-2.5 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
              >
                {ENGINE_MODES.map((mode) => (
                  <option key={mode.value} value={mode.value}>
                    {mode.label}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <Button
            type="submit"
            variant="primary"
            loading={generating}
            disabled={isClosetEmpty || generating}
            fullWidth
            leftIcon={<Wand2 size={16} />}
          >
            {generating ? 'Curating looks...' : 'Generate Outfits'}
          </Button>
        </div>
      </form>
    </Card>
  );
}

export default OccasionSelector;
