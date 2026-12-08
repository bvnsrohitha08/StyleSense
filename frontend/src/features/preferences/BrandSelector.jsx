import { Check, Search, Store, X } from 'lucide-react';
import Button from '../../components/common/Button.jsx';
import Card from '../../components/common/Card.jsx';
import EmptyState from '../../components/common/EmptyState.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import Skeleton from '../../components/common/Skeleton.jsx';
import { getBrandMonogram } from './preferencesConfig.js';

function BrandSelector({
  brands = [],
  selectedIds = [],
  searchQuery = '',
  isLoading = false,
  isSearching = false,
  error = '',
  disabled = false,
  maxSelection = 100,
  onSearchChange,
  onClearSearch,
  onToggleBrand,
  onRetryLoad,
}) {
  const selectedSet = new Set(selectedIds);
  const atLimit = selectedIds.length >= maxSelection;

  return (
    <Card surface="surface" padding="none" bordered className="p-4 sm:p-5 space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
        <div className="min-w-0 space-y-1">
          <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.06em] text-[var(--color-primary)]">
            Preferred Brands
          </p>
          <h2 className="font-heading text-[length:var(--text-h3)] text-[var(--color-text-primary)]">
            Labels you gravitate toward
          </h2>
          <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
            Search the catalogue and select the brands you enjoy wearing.
          </p>
        </div>

        <span className="inline-flex shrink-0 items-center self-start sm:self-auto rounded-full border border-[var(--color-border)] bg-[var(--color-bg)] px-3 py-1 text-[length:var(--text-caption)] font-semibold text-[var(--color-text-primary)]">
          {selectedIds.length} selected
        </span>
      </div>

      {/* Brand Search Input */}
      <div className="relative">
        <label htmlFor="brand-search-input" className="sr-only">
          Search fashion brands
        </label>
        <Search
          size={16}
          aria-hidden="true"
          className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-[var(--color-text-secondary)]"
        />
        <input
          id="brand-search-input"
          type="search"
          value={searchQuery}
          disabled={disabled}
          onChange={(event) => onSearchChange?.(event.target.value)}
          placeholder="Search brands (e.g., Uniqlo, Fabindia, Zara, Nike)..."
          className="w-full min-h-[44px] rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] pl-10 pr-10 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)] placeholder:text-[var(--color-text-secondary)] transition-colors duration-[var(--duration-fast)] focus:border-[var(--color-primary)] focus:outline-none focus:ring-3 focus:ring-[rgba(88,107,77,0.22)] disabled:cursor-not-allowed disabled:opacity-60"
        />
        {searchQuery.trim() && (
          <button
            type="button"
            aria-label="Clear brand search"
            onClick={() => onClearSearch?.()}
            className="absolute right-1.5 top-1/2 -translate-y-1/2 inline-flex h-9 w-9 items-center justify-center rounded-full text-[var(--color-text-secondary)] hover:bg-[var(--color-bg)] hover:text-[var(--color-text-primary)] cursor-pointer"
          >
            <X size={15} aria-hidden="true" />
          </button>
        )}
      </div>

      {atLimit && (
        <p role="status" className="text-[length:var(--text-caption)] font-medium text-[var(--color-warning)]">
          Maximum of {maxSelection} preferred brands reached.
        </p>
      )}

      {error ? (
        <div className="space-y-3">
          <ErrorMessage
            variant="error"
            title="Could not load brand catalogue"
            message={error}
          />
          {onRetryLoad && (
            <Button type="button" variant="outline" size="sm" onClick={onRetryLoad}>
              Try again
            </Button>
          )}
        </div>
      ) : isLoading || isSearching ? (
        <div
          aria-busy="true"
          aria-label="Loading brands"
          className="grid grid-cols-1 min-[360px]:grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-2.5 sm:gap-3"
        >
          {Array.from({ length: 5 }).map((_, idx) => (
            <Skeleton key={idx} variant="card" className="h-[64px]" />
          ))}
        </div>
      ) : brands.length === 0 ? (
        <EmptyState
          icon={<Store size={20} />}
          title={searchQuery.trim() ? 'No matching brands found' : 'No brands available'}
          description={
            searchQuery.trim()
              ? `No catalogue brands matched "${searchQuery.trim()}". Try a different term or clear the filter.`
              : 'The brand catalogue is currently empty.'
          }
          primaryAction={
            searchQuery.trim()
              ? { label: 'Clear search', onClick: () => onClearSearch?.() }
              : undefined
          }
        />
      ) : (
        <div
          role="group"
          aria-label="Selectable fashion brands"
          className="grid grid-cols-1 min-[360px]:grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-2.5 sm:gap-3"
        >
          {brands.map((brand) => {
            const isSelected = selectedSet.has(brand.id);
            const isDisabled = disabled || (!isSelected && atLimit);

            return (
              <button
                key={brand.id}
                type="button"
                aria-pressed={isSelected}
                aria-label={`${brand.name}${isSelected ? ', selected' : ', not selected'}`}
                disabled={isDisabled}
                onClick={() => onToggleBrand?.(brand)}
                className={[
                  'group flex min-h-[60px] min-w-0 items-center justify-between gap-2.5 rounded-[var(--radius-input)] border-2 px-3 py-2.5 text-left',
                  'transition-[border-color,background-color,box-shadow] duration-[var(--duration-fast)] cursor-pointer',
                  'focus:outline-none focus-visible:ring-4 focus-visible:ring-[rgba(88,107,77,0.3)]',
                  'disabled:cursor-not-allowed disabled:opacity-55',
                  isSelected
                    ? 'border-[var(--color-primary)] bg-[var(--color-accent-subtle)]/70 shadow-[var(--shadow-xs)]'
                    : 'border-[var(--color-border)] bg-[var(--color-surface-elevated)] hover:border-[var(--color-border-strong)] hover:bg-[var(--color-bg)]/60',
                ].join(' ')}
              >
                <div className="flex min-w-0 items-center gap-2.5">
                  {brand.logoUrl ? (
                    <img
                      src={brand.logoUrl}
                      alt=""
                      aria-hidden="true"
                      className="h-8 w-8 shrink-0 rounded-full border border-[var(--color-border)] bg-white object-contain p-1"
                    />
                  ) : (
                    <span
                      aria-hidden="true"
                      className={[
                        'inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full border text-[11px] font-semibold tracking-wider',
                        isSelected
                          ? 'border-[var(--color-primary)] bg-[var(--color-primary)] text-[var(--color-text-on-primary)]'
                          : 'border-[var(--color-border-strong)] bg-[var(--color-bg)] text-[var(--color-text-primary)]',
                      ].join(' ')}
                    >
                      {getBrandMonogram(brand.name)}
                    </span>
                  )}
                  <span className="min-w-0 text-[length:var(--text-small)] font-semibold text-[var(--color-text-primary)] leading-tight break-words">
                    {brand.name}
                  </span>
                </div>

                <span
                  aria-hidden="true"
                  className={[
                    'inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full border transition-colors',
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
      )}
    </Card>
  );
}

export default BrandSelector;
