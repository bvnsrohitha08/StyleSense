import { RotateCcw, Search, SlidersHorizontal } from 'lucide-react';
import Button from '../../components/common/Button.jsx';
import Card from '../../components/common/Card.jsx';
import {
  AESTHETIC_FILTER_OPTIONS,
  PRODUCT_CATEGORIES,
  SORT_OPTIONS,
} from './shoppingApi.js';

function ShoppingFilters({
  search = '',
  category = '',
  brandId = '',
  color = '',
  aesthetic = '',
  minPriceMajor = '',
  maxPriceMajor = '',
  sortBy = 'relevance',
  includeDemo = false,
  showDemoToggle = !import.meta.env.PROD,
  brands = [],
  loading = false,
  onSearchChange,
  onCategoryChange,
  onBrandChange,
  onColorChange,
  onAestheticChange,
  onMinPriceChange,
  onMaxPriceChange,
  onSortChange,
  onToggleDemo,
  onApply,
  onReset,
}) {
  return (
    <Card
      surface="surface"
      padding="none"
      bordered
      className="overflow-hidden border-[#C9CFC0] bg-[var(--color-surface)] p-4 sm:p-5"
    >
      <form onSubmit={onApply} className="space-y-3.5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.08em] text-[#55694C]">
            <SlidersHorizontal size={13} aria-hidden="true" />
            <span>Catalog Discovery Filters</span>
          </div>

          {showDemoToggle && (
            <label htmlFor="shopping-include-demo" className="inline-flex cursor-pointer items-center gap-2 text-[12px] font-medium text-[var(--color-text-secondary)]">
              <input
                id="shopping-include-demo"
                name="includeDemo"
                type="checkbox"
                checked={includeDemo}
                disabled={loading}
                onChange={(e) => onToggleDemo?.(e.target.checked)}
                className="h-4 w-4 rounded border-[var(--color-border-strong)] accent-[var(--color-primary)]"
              />
              <span>Include demonstration catalog</span>
            </label>
          )}
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4 lg:items-end">
          <label className="block min-w-0 space-y-1 lg:col-span-2">
            <span className="text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
              Search products
            </span>
            <div className="relative">
              <Search
                size={15}
                className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-[var(--color-text-muted)]"
                aria-hidden="true"
              />
              <input
                id="shopping-search"
                name="search"
                type="search"
                value={search}
                disabled={loading}
                onChange={(e) => onSearchChange?.(e.target.value)}
                placeholder="Search linen shirt, blazer, sneakers..."
                className="min-h-[44px] w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] pl-9 pr-3 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
              />
            </div>
          </label>

          <label className="block min-w-0 space-y-1">
            <span className="text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
              Category
            </span>
            <select
              id="shopping-category"
              name="category"
              value={category}
              disabled={loading}
              onChange={(e) => onCategoryChange?.(e.target.value)}
              className="min-h-[44px] w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
            >
              {PRODUCT_CATEGORIES.map((opt) => (
                <option key={opt.value || 'all'} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </label>

          <label className="block min-w-0 space-y-1">
            <span className="text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
              Brand
            </span>
            <select
              id="shopping-brand"
              name="brandId"
              value={brandId}
              disabled={loading}
              onChange={(e) => onBrandChange?.(e.target.value)}
              className="min-h-[44px] w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
            >
              <option value="">All brands</option>
              {brands.map((b) => (
                <option key={b.id} value={String(b.id)}>
                  {b.name}
                </option>
              ))}
            </select>
          </label>

          <label className="block min-w-0 space-y-1">
            <span className="text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
              Aesthetic
            </span>
            <select
              id="shopping-aesthetic"
              name="aesthetic"
              value={aesthetic}
              disabled={loading}
              onChange={(e) => onAestheticChange?.(e.target.value)}
              className="min-h-[44px] w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
            >
              <option value="">All aesthetics</option>
              {AESTHETIC_FILTER_OPTIONS.map((name) => (
                <option key={name} value={name}>
                  {name}
                </option>
              ))}
            </select>
          </label>

          <label className="block min-w-0 space-y-1">
            <span className="text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
              Color
            </span>
            <input
              id="shopping-color"
              name="color"
              type="text"
              value={color}
              disabled={loading}
              onChange={(e) => onColorChange?.(e.target.value)}
              placeholder="e.g. Navy, Beige, Black"
              className="min-h-[44px] w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
            />
          </label>

          <div className="grid grid-cols-2 gap-2">
            <label className="block min-w-0 space-y-1">
              <span className="text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
                Min (INR)
              </span>
              <input
                id="shopping-min-price"
                name="minPrice"
                type="number"
                min="0"
                value={minPriceMajor}
                disabled={loading}
                onChange={(e) => onMinPriceChange?.(e.target.value)}
                placeholder="0"
                className="min-h-[44px] w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-2.5 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
              />
            </label>

            <label className="block min-w-0 space-y-1">
              <span className="text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
                Max (INR)
              </span>
              <input
                id="shopping-max-price"
                name="maxPrice"
                type="number"
                min="0"
                value={maxPriceMajor}
                disabled={loading}
                onChange={(e) => onMaxPriceChange?.(e.target.value)}
                placeholder="5000"
                className="min-h-[44px] w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-2.5 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
              />
            </label>
          </div>

          <label className="block min-w-0 space-y-1">
            <span className="text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
              Sort order
            </span>
            <select
              id="shopping-sort"
              name="sortBy"
              value={sortBy}
              disabled={loading}
              onChange={(e) => onSortChange?.(e.target.value)}
              className="min-h-[44px] w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
            >
              {SORT_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </label>
        </div>

        <div className="flex flex-wrap items-center justify-end gap-2 pt-0.5">
          <Button
            type="button"
            size="sm"
            variant="ghost"
            disabled={loading}
            leftIcon={<RotateCcw size={14} />}
            onClick={onReset}
          >
            Reset
          </Button>
          <Button type="submit" size="sm" variant="secondary" loading={loading}>
            Apply Filters
          </Button>
        </div>
      </form>
    </Card>
  );
}

export default ShoppingFilters;
