import { Search, X } from 'lucide-react';
import Input from '../../components/common/Input.jsx';
import {
  CLOSET_CATEGORY_OPTIONS,
  CLOSET_OCCASION_OPTIONS,
  CLOSET_SEASON_OPTIONS,
} from './closetConfig.js';

function ClosetFilters({
  searchQuery,
  selectedCategory,
  selectedSeason,
  selectedOccasion,
  onSearchChange,
  onCategoryChange,
  onSeasonChange,
  onOccasionChange,
  onClearFilters,
}) {
  const hasActiveFilters = Boolean(
    searchQuery.trim() ||
      selectedCategory ||
      selectedSeason ||
      selectedOccasion
  );

  return (
    <div className="space-y-3 rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-surface-elevated)] p-3.5 sm:p-4">
      {/* Search + Season & Occasion selects */}
      <div className="grid grid-cols-1 md:grid-cols-[minmax(0,1.5fr)_minmax(0,0.8fr)_minmax(0,0.8fr)] gap-2.5 sm:gap-3">
        <Input
          name="closet-search"
          aria-label="Search your closet"
          placeholder="Search by piece, colour, fabric, or tag..."
          leftIcon={<Search size={16} />}
          value={searchQuery}
          onChange={(event) => onSearchChange?.(event.target.value)}
        />

        <select
          aria-label="Filter by season"
          value={selectedSeason}
          onChange={(event) => onSeasonChange?.(event.target.value)}
          className="w-full min-h-[44px] rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface)] px-3 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:border-[var(--color-primary)] focus:outline-none focus:ring-4 focus:ring-[rgba(88,107,77,0.28)]"
        >
          <option value="">All seasons</option>
          {CLOSET_SEASON_OPTIONS.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>

        <select
          aria-label="Filter by occasion"
          value={selectedOccasion}
          onChange={(event) => onOccasionChange?.(event.target.value)}
          className="w-full min-h-[44px] rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface)] px-3 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:border-[var(--color-primary)] focus:outline-none focus:ring-4 focus:ring-[rgba(88,107,77,0.28)]"
        >
          <option value="">All occasions</option>
          {CLOSET_OCCASION_OPTIONS.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>
      </div>

      {/* Category pills */}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div
          role="group"
          aria-label="Filter by category"
          className="flex flex-wrap items-center gap-1.5"
        >
          <button
            type="button"
            aria-pressed={!selectedCategory}
            onClick={() => onCategoryChange?.('')}
            className={[
              'min-h-[34px] rounded-[var(--radius-btn)] border px-3 py-1 text-[length:var(--text-caption)] font-semibold transition-colors cursor-pointer',
              !selectedCategory
                ? 'border-[var(--color-primary)] bg-[var(--color-primary)] text-[var(--color-text-on-primary)]'
                : 'border-[var(--color-border)] bg-[var(--color-surface)] text-[var(--color-text-secondary)] hover:border-[var(--color-border-strong)]',
            ].join(' ')}
          >
            All pieces
          </button>

          {CLOSET_CATEGORY_OPTIONS.map((cat) => {
            const active = selectedCategory === cat.value;
            return (
              <button
                key={cat.value}
                type="button"
                aria-pressed={active}
                onClick={() => onCategoryChange?.(active ? '' : cat.value)}
                className={[
                  'min-h-[34px] rounded-[var(--radius-btn)] border px-3 py-1 text-[length:var(--text-caption)] font-medium transition-colors cursor-pointer',
                  active
                    ? 'border-[var(--color-primary)] bg-[var(--color-primary)] text-[var(--color-text-on-primary)]'
                    : 'border-[var(--color-border)] bg-[var(--color-surface)] text-[var(--color-text-secondary)] hover:border-[var(--color-border-strong)]',
                ].join(' ')}
              >
                {cat.label}
              </button>
            );
          })}
        </div>

        {hasActiveFilters && (
          <button
            type="button"
            onClick={onClearFilters}
            className="inline-flex min-h-[34px] shrink-0 items-center gap-1 rounded-[var(--radius-btn)] px-2.5 py-1 text-[length:var(--text-caption)] font-semibold text-[var(--color-primary)] hover:bg-[var(--color-accent)]/40 cursor-pointer"
          >
            <X size={13} aria-hidden="true" />
            <span>Clear filters</span>
          </button>
        )}
      </div>
    </div>
  );
}

export default ClosetFilters;
