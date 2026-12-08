import { useState } from 'react';
import {
  Bookmark,
  CheckCircle2,
  ExternalLink,
  Heart,
  Save,
  Trash2,
} from 'lucide-react';
import Badge from '../../components/common/Badge.jsx';
import Button from '../../components/common/Button.jsx';
import Card from '../../components/common/Card.jsx';
import EmptyState from '../../components/common/EmptyState.jsx';
import Skeleton from '../../components/common/Skeleton.jsx';
import { isMockApiMode } from '../../services/api.js';
import { formatCurrencyValue } from '../preferences/preferencesApi.js';
import {
  PRODUCT_CATEGORIES,
  WISHLIST_STATUS_FILTERS,
  formatCategoryLabel,
  formatProductPrice,
  isApprovedMerchantUrl,
  isSafeExternalUrl,
} from './shoppingApi.js';

function Wishlist({
  items = [],
  savedConcepts = [],
  conceptNoteDrafts = {},
  busyConceptIds = {},
  brandMap = {},
  noteDrafts = {},
  statusFilter = '',
  categoryFilter = '',
  loading = false,
  busyIds = {},
  onStatusFilterChange,
  onCategoryFilterChange,
  onNoteDraftChange,
  onSaveNotes,
  onToggleStatus,
  onRemove,
  onConceptNoteDraftChange,
  onSaveConceptNote,
  onRemoveConcept,
  onBrowseCatalog,
  onExploreStores,
  onExplorePlan,
}) {
  const [confirmRemoveId, setConfirmRemoveId] = useState(null);
  const mockMode = isMockApiMode();

  const filteredItems = items.filter((item) => {
    if (statusFilter && item.status !== statusFilter) return false;
    if (
      categoryFilter &&
      String(item.category || '').toLowerCase() !== categoryFilter.toLowerCase()
    ) {
      return false;
    }
    return true;
  });

  if (loading) {
    return (
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2" aria-busy="true">
        <Skeleton variant="card" />
        <Skeleton variant="card" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Saved Shopping Concepts / Ideas (distinct from real catalog products) */}
      <section aria-label="Saved shopping concept ideas" className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="space-y-0.5">
            <h2 className="font-heading text-[length:var(--text-h3)] text-[var(--color-text-primary)]">
              Saved Shopping Ideas ({savedConcepts.length})
            </h2>
            <p className="text-[12px] text-[var(--color-text-secondary)]">
              Wardrobe concepts bookmarked for future shopping — not live merchant SKU listings.
            </p>
          </div>
          {onExplorePlan && (
            <Button type="button" size="sm" variant="outline" onClick={onExplorePlan}>
              Plan New Ideas
            </Button>
          )}
        </div>

        {savedConcepts.length === 0 ? (
          <Card surface="surface" padding="md" bordered className="border-dashed border-[#C9CFC0] text-[12.5px] text-[var(--color-text-secondary)]">
            No shopping concepts saved yet. Click <strong>Save Idea</strong> on any wardrobe concept in For You, Shop the Outfit, or Explore Stores.
          </Card>
        ) : (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {savedConcepts.map((concept) => {
              const busy = Boolean(busyConceptIds[concept.id]);
              const budgetRange =
                typeof concept.suggested_budget_min === 'number' || typeof concept.suggested_budget_max === 'number'
                  ? formatCurrencyValue(
                      concept.suggested_budget_max ?? concept.suggested_budget_min,
                      concept.currency || 'INR'
                    )
                  : '';
              const safeLinks = (concept.merchant_links || []).filter((l) =>
                isApprovedMerchantUrl(l.url, l.approved_domain)
              );

              return (
                <Card
                  key={`concept-${concept.id}`}
                  surface="elevated"
                  padding="md"
                  bordered
                  className="flex flex-col justify-between gap-3 border-[#C9CFC0]"
                >
                  <div className="space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-1.5">
                      <span className="inline-flex items-center gap-1 text-[10.5px] font-semibold uppercase tracking-[0.06em] text-[#55694C]">
                        <Bookmark size={12} aria-hidden="true" />
                        <span>Concept Idea · {formatCategoryLabel(concept.category)}</span>
                      </span>
                      <Badge variant={concept.priority === 'high' ? 'primary' : 'neutral'} size="sm">
                        {concept.priority} priority
                      </Badge>
                    </div>
                    <h3 className="font-heading text-[length:var(--text-h4)] leading-snug text-[var(--color-text-primary)]">
                      {concept.title}
                    </h3>
                    {budgetRange && (
                      <p className="text-[12px] font-semibold text-[#55694C]">
                        Target Budget: up to {budgetRange} · Check store for actual price
                      </p>
                    )}
                    {concept.rationale && (
                      <p className="text-[12px] leading-snug text-[var(--color-text-secondary)]">
                        {concept.rationale}
                      </p>
                    )}

                    <div className="flex flex-col gap-2 sm:flex-row sm:items-center pt-1">
                      <input
                        id={`concept-note-${concept.id}`}
                        type="text"
                        maxLength={1000}
                        disabled={busy}
                        placeholder="Add personal shopping note..."
                        aria-label={`Note for ${concept.title}`}
                        value={conceptNoteDrafts[concept.id] ?? ''}
                        onChange={(e) => onConceptNoteDraftChange?.(concept.id, e.target.value)}
                        className="min-h-[38px] flex-1 rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-bg)] px-3 py-1.5 text-[length:var(--text-small)] text-[var(--color-text-primary)]"
                      />
                      <Button
                        type="button"
                        size="sm"
                        variant="outline"
                        disabled={busy}
                        leftIcon={<Save size={12} />}
                        onClick={() => onSaveConceptNote?.(concept.id)}
                      >
                        Save Note
                      </Button>
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[var(--color-border)] pt-2.5">
                    <div className="flex flex-wrap gap-1.5">
                      {safeLinks.map((link) => (
                        <a
                          key={link.merchant_id}
                          href={link.url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex min-h-[34px] items-center gap-1 rounded-[var(--radius-btn)] border border-[#B9C5AE] bg-[var(--color-surface)] px-2.5 py-1 text-[11px] font-semibold text-[var(--color-primary)] no-underline hover:bg-[#DCE4D3]/60"
                        >
                          <span>{link.display_name}</span>
                          <ExternalLink size={11} aria-hidden="true" />
                        </a>
                      ))}
                    </div>
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      loading={busy}
                      disabled={busy}
                      leftIcon={<Trash2 size={13} />}
                      onClick={() => onRemoveConcept?.(concept.id)}
                      className="border-[#D8A8A8] !text-[#A33B3B] hover:!bg-[#FBF0F0]"
                    >
                      Remove
                    </Button>
                  </div>
                </Card>
              );
            })}
          </div>
        )}
      </section>

      {/* Saved Catalog Product Listings */}
      <section aria-label="Saved product wishlist" className="space-y-4">
        <div className="space-y-0.5">
          <h2 className="font-heading text-[length:var(--text-h3)] text-[var(--color-text-primary)]">
            Saved Catalog Products ({items.length})
          </h2>
          <p className="text-[12px] text-[var(--color-text-secondary)]">
            Bookmarked product entries linked to catalog IDs.
          </p>
        </div>

      {/* Wishlist Filter Bar */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-wrap gap-1.5" role="group" aria-label="Wishlist status filter">
          {WISHLIST_STATUS_FILTERS.map((opt) => {
            const active = statusFilter === opt.value;
            return (
              <button
                key={opt.value || 'all'}
                type="button"
                aria-pressed={active}
                onClick={() => onStatusFilterChange?.(opt.value)}
                className={[
                  'inline-flex min-h-[38px] items-center rounded-full border px-3.5 py-1 text-[length:var(--text-small)] font-semibold transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]',
                  active
                    ? 'border-[var(--color-primary)] bg-[var(--color-primary)] text-[var(--color-text-on-primary)]'
                    : 'border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] text-[var(--color-text-primary)] hover:bg-[var(--color-accent-subtle)]',
                ].join(' ')}
              >
                {opt.label}
              </button>
            );
          })}
        </div>

        <label htmlFor="wishlist-category-filter" className="flex items-center gap-2">
          <span className="text-[length:var(--text-caption)] font-medium text-[var(--color-text-secondary)]">
            Category:
          </span>
          <select
            id="wishlist-category-filter"
            name="wishlistCategoryFilter"
            value={categoryFilter}
            onChange={(e) => onCategoryFilterChange?.(e.target.value)}
            aria-label="Filter wishlist by category"
            className="min-h-[38px] rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3 py-1 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
          >
            {PRODUCT_CATEGORIES.map((opt) => (
              <option key={opt.value || 'all'} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </label>
      </div>

      {items.length === 0 ? (
        <EmptyState
          icon={<Heart size={24} />}
          title="No saved catalog products yet"
          description={
            onBrowseCatalog
              ? 'Save items from the catalog to track sizing notes, styling ideas, and pending vs purchased status.'
              : 'When authorized catalog products are enabled, bookmarked catalog items appear here separately from your Saved Shopping Ideas.'
          }
          primaryAction={
            onBrowseCatalog
              ? {
                  label: 'Explore Catalog',
                  onClick: onBrowseCatalog,
                }
              : onExploreStores
                ? {
                    label: 'Explore Stores',
                    onClick: onExploreStores,
                  }
                : null
          }
        />
      ) : filteredItems.length === 0 ? (
        <EmptyState
          icon={<Heart size={24} />}
          title="No saved items match these filters"
          description="Clear the status or category filter to view all items in your wishlist."
          primaryAction={{
            label: 'Show All Saved Items',
            onClick: () => {
              onStatusFilterChange?.('');
              onCategoryFilterChange?.('');
            },
          }}
        />
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {filteredItems.map((item) => {
            const isBusy = Boolean(busyIds[item.product_id]);
            const isConfirming = confirmRemoveId === item.product_id;
            const isDemo = Boolean(
              item.is_demonstration || item.source === 'demo_catalog'
            );
            const brandName = item.brand_name || (item.brand_id ? brandMap[item.brand_id] : '');
            const safeLink = isSafeExternalUrl(item.product_url)
              ? item.product_url
              : '';

            return (
              <Card
                key={item.product_id}
                surface="elevated"
                padding="md"
                bordered
                className="flex flex-col justify-between gap-3.5"
              >
                <div className="space-y-3">
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0 space-y-0.5">
                      <div className="flex flex-wrap items-center gap-1.5 text-[11px] font-medium text-[var(--color-text-secondary)]">
                        {brandName && <span>{brandName}</span>}
                        {brandName && <span>·</span>}
                        <span>{formatCategoryLabel(item.category)}</span>
                        {isDemo && (
                          <Badge variant="warning" size="sm">
                            Demo Catalog
                          </Badge>
                        )}
                      </div>
                      <h3 className="font-heading text-[length:var(--text-h4)] leading-snug text-[var(--color-text-primary)] line-clamp-2">
                        {item.name}
                      </h3>
                      <p className="text-[length:var(--text-small)] font-semibold text-[var(--color-primary)]">
                        {formatProductPrice(
                          item.price,
                          item.currency,
                          item.price_max,
                          item.price_precision
                        )}
                      </p>
                    </div>

                    <Badge
                      variant={item.status === 'purchased' ? 'success' : 'neutral'}
                      size="sm"
                      className="shrink-0 capitalize"
                    >
                      {item.status || 'pending'}
                    </Badge>
                  </div>

                  {!mockMode && (
                    <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
                      <input
                        id={`wishlist-notes-${item.product_id}`}
                        name={`wishlistNote-${item.product_id}`}
                        type="text"
                        maxLength={2000}
                        disabled={isBusy}
                        placeholder="Add sizing or styling note..."
                        aria-label={`Notes for ${item.name}`}
                        value={noteDrafts[item.product_id] ?? ''}
                        onChange={(e) =>
                          onNoteDraftChange?.(item.product_id, e.target.value)
                        }
                        className="min-h-[40px] flex-1 rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-bg)] px-3 py-1.5 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
                      />
                      <Button
                        type="button"
                        size="sm"
                        variant="outline"
                        disabled={isBusy}
                        leftIcon={<Save size={13} />}
                        onClick={() => onSaveNotes?.(item.product_id)}
                      >
                        Save Note
                      </Button>
                    </div>
                  )}
                </div>

                <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[var(--color-border)] pt-3">
                  <div className="flex flex-wrap items-center gap-2">
                    {!mockMode && (
                      <Button
                        type="button"
                        size="sm"
                        variant="secondary"
                        disabled={isBusy}
                        onClick={() => onToggleStatus?.(item)}
                        leftIcon={<CheckCircle2 size={14} />}
                      >
                        {item.status === 'purchased'
                          ? 'Mark Pending'
                          : 'Mark Purchased'}
                      </Button>
                    )}

                    {safeLink && !isDemo && (
                      <a
                        href={safeLink}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex min-h-[36px] items-center gap-1 rounded-[var(--radius-btn)] px-2 text-[12px] font-semibold text-[var(--color-primary)] no-underline hover:bg-[var(--color-accent-subtle)]"
                      >
                        <span>View</span>
                        <ExternalLink size={12} aria-hidden="true" />
                      </a>
                    )}
                  </div>

                  {!isConfirming ? (
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      disabled={isBusy}
                      onClick={() => setConfirmRemoveId(item.product_id)}
                      leftIcon={<Trash2 size={14} />}
                      className="border-[#D8A8A8] !text-[#A33B3B] hover:!bg-[#FBF0F0]"
                    >
                      Remove
                    </Button>
                  ) : (
                    <div className="flex items-center gap-1.5">
                      <Button
                        type="button"
                        size="sm"
                        variant="ghost"
                        disabled={isBusy}
                        onClick={() => setConfirmRemoveId(null)}
                      >
                        Keep
                      </Button>
                      <Button
                        type="button"
                        size="sm"
                        variant="danger"
                        loading={isBusy}
                        onClick={() => {
                          setConfirmRemoveId(null);
                          onRemove?.(item.product_id);
                        }}
                      >
                        Confirm
                      </Button>
                    </div>
                  )}
                </div>
              </Card>
            );
          })}
        </div>
      )}
      </section>
    </div>
  );
}

export default Wishlist;
