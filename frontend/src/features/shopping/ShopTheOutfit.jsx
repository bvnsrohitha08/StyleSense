import { Link, useNavigate } from 'react-router-dom';
import { Check, Layers, RefreshCw, Shirt, Sparkles } from 'lucide-react';
import Button from '../../components/common/Button.jsx';
import Card from '../../components/common/Card.jsx';
import EmptyState from '../../components/common/EmptyState.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import Skeleton from '../../components/common/Skeleton.jsx';
import { ROUTES } from '../../utils/constants.js';
import { useAuthorizedClosetImage } from '../closet/useAuthorizedClosetImage.js';
import ShoppingConceptCard from './ShoppingConceptCard.jsx';
import { MERCHANT_PLATFORM_OPTIONS, buildConceptKey } from './shoppingApi.js';

const OUTFIT_OCCASIONS = [
  'Everyday',
  'Work',
  'Smart Casual',
  'Festive',
  'Wedding',
  'Weekend',
  'Travel',
];

function SelectableClosetTile({ item, selected, onToggle }) {
  const { resolvedUrl } = useAuthorizedClosetImage(item?.id, item?.imageUrl ?? item?.image_url);
  return (
    <button
      type="button"
      onClick={() => onToggle(item.id)}
      aria-pressed={selected}
      className={[
        'group relative flex min-h-[54px] items-center gap-2 rounded-[var(--radius-sm)] border p-2 text-left transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]',
        selected
          ? 'border-[var(--color-primary)] bg-[#DCE4D3]/70 ring-1 ring-[var(--color-primary)]'
          : 'border-[var(--color-border)] bg-[var(--color-surface-elevated)] hover:border-[var(--color-border-strong)]',
      ].join(' ')}
    >
      <div className="h-10 w-10 shrink-0 overflow-hidden rounded-[var(--radius-sm)] border border-[var(--color-border)] bg-[#F5F3EA] flex items-center justify-center">
        {resolvedUrl ? (
          <img
            src={resolvedUrl}
            alt={item.name}
            className="h-full w-full object-cover"
          />
        ) : (
          <Shirt size={16} className="text-[#55694C]" aria-hidden="true" />
        )}
      </div>
      <div className="min-w-0 flex-1">
        <p className="truncate text-[12px] font-semibold text-[var(--color-text-primary)]">
          {item.name}
        </p>
        <p className="truncate text-[10.5px] text-[var(--color-text-secondary)] capitalize">
          {item.category}{item.color ? ` · ${item.color}` : ''}
        </p>
      </div>
      {selected && (
        <span className="inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-[var(--color-primary)] text-[var(--color-text-on-primary)]">
          <Check size={11} aria-hidden="true" />
        </span>
      )}
    </button>
  );
}

function ShopTheOutfit({
  closetItems = [],
  savedOutfits = [],
  selectedItemIds = [],
  selectedOutfitId = '',
  occasion = '',
  budgetMajor = '',
  platform = 'all',
  planData = null,
  loading = false,
  error = '',
  savedConceptKeys,
  savingConceptKey = '',
  onToggleItem,
  onSelectOutfit,
  onOccasionChange,
  onBudgetChange,
  onPlatformChange,
  onGenerate,
  onSaveConcept,
}) {
  const navigate = useNavigate();
  const hasSelection = selectedItemIds.length > 0 || Boolean(selectedOutfitId);
  const concepts = Array.isArray(planData?.concepts) ? planData.concepts : [];

  if (closetItems.length === 0) {
    return (
      <EmptyState
        icon={<Shirt size={24} />}
        title="Add closet pieces to unlock Shop the Outfit"
        description="Upload at least one garment to your Digital Closet so StyleSense can suggest tailored additions that pair cleanly with items you actually own."
        primaryAction={{
          label: 'Go to Digital Closet',
          onClick: () => navigate(ROUTES.CLOSET),
        }}
      />
    );
  }

  return (
    <div className="space-y-5">
      <Card
        surface="surface"
        padding="none"
        bordered
        className="border-[#C9CFC0] bg-[#F5F3EA]/70 p-4 sm:p-5 space-y-4"
      >
        <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
          <div className="min-w-0 space-y-1">
            <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-[0.08em] text-[#55694C]">
              <Layers size={13} aria-hidden="true" />
              <span>Outfit Completion Mode</span>
            </span>
            <h2 className="font-heading text-[length:var(--text-h2)] leading-tight text-[var(--color-text-primary)]">
              Shop Around What You Already Own
            </h2>
            <p className="max-w-[66ch] text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
              Pick one or more garments from your closet (or a saved outfit) to discover complementary pieces that complete the look.
            </p>
          </div>
          <Link
            to={ROUTES.CLOSET}
            className="shrink-0 text-[12px] font-semibold text-[#55694C] no-underline hover:underline"
          >
            Manage closet ({closetItems.length})
          </Link>
        </div>

        {/* Optional Saved Outfit Selector + Occasion / Budget Controls */}
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {savedOutfits.length > 0 && (
            <label className="block min-w-0 space-y-1">
              <span className="text-[12px] font-medium text-[var(--color-text-primary)]">
                Saved Outfit (Optional)
              </span>
              <select
                id="shop-outfit-saved-select"
                value={selectedOutfitId}
                disabled={loading}
                onChange={(e) => onSelectOutfit?.(e.target.value)}
                className="min-h-[42px] w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)]"
              >
                <option value="">Custom garment selection</option>
                {savedOutfits.map((outfit) => (
                  <option key={outfit.id} value={String(outfit.id)}>
                    {outfit.name}{outfit.occasion ? ` (${outfit.occasion})` : ''}
                  </option>
                ))}
              </select>
            </label>
          )}

          <label className="block min-w-0 space-y-1">
            <span className="text-[12px] font-medium text-[var(--color-text-primary)]">
              Occasion
            </span>
            <select
              id="shop-outfit-occasion"
              value={occasion}
              disabled={loading}
              onChange={(e) => onOccasionChange?.(e.target.value)}
              className="min-h-[42px] w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)]"
            >
              <option value="">Any occasion</option>
              {OUTFIT_OCCASIONS.map((occ) => (
                <option key={occ} value={occ}>
                  {occ}
                </option>
              ))}
            </select>
          </label>

          <label className="block min-w-0 space-y-1">
            <span className="text-[12px] font-medium text-[var(--color-text-primary)]">
              Max Budget (INR, Optional)
            </span>
            <input
              id="shop-outfit-budget"
              type="number"
              min="0"
              value={budgetMajor}
              disabled={loading}
              onChange={(e) => onBudgetChange?.(e.target.value)}
              placeholder="e.g. 5000"
              className="min-h-[42px] w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)]"
            />
          </label>

          <label className="block min-w-0 space-y-1">
            <span className="text-[12px] font-medium text-[var(--color-text-primary)]">
              Preferred Store
            </span>
            <select
              id="shop-outfit-platform"
              value={platform}
              disabled={loading}
              onChange={(e) => onPlatformChange?.(e.target.value)}
              className="min-h-[42px] w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)]"
            >
              {MERCHANT_PLATFORM_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </label>
        </div>

        {/* Garment Grid */}
        <div className="space-y-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-[11px] font-semibold uppercase tracking-[0.06em] text-[var(--color-text-secondary)]">
              Select Anchor Garments ({selectedItemIds.length} selected)
            </span>
          </div>
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4">
            {closetItems.slice(0, 12).map((item) => (
              <SelectableClosetTile
                key={item.id}
                item={item}
                selected={selectedItemIds.includes(item.id)}
                onToggle={onToggleItem}
              />
            ))}
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
          <p className="text-[11.5px] text-[var(--color-text-secondary)]">
            {hasSelection
              ? 'Ready to find complementary pieces grounded in your selected garment(s).'
              : 'Select at least one closet garment or saved outfit above.'}
          </p>
          <Button
            type="button"
            variant="primary"
            size="sm"
            loading={loading}
            disabled={loading || !hasSelection}
            leftIcon={<Sparkles size={14} />}
            onClick={() => onGenerate?.()}
          >
            Find Complementary Pieces
          </Button>
        </div>
      </Card>

      {error && (
        <ErrorMessage
          variant="error"
          title="Could not analyze outfit"
          message={error}
        />
      )}

      {loading ? (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3" aria-busy="true">
          <Skeleton variant="card" />
          <Skeleton variant="card" />
          <Skeleton variant="card" />
        </div>
      ) : concepts.length > 0 ? (
        <section aria-label="Complementary shopping concepts" className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
              {planData.summary}
            </p>
            <Button
              type="button"
              size="sm"
              variant="outline"
              leftIcon={<RefreshCw size={13} />}
              onClick={() => onGenerate?.()}
            >
              Refresh Outfit Plan
            </Button>
          </div>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {concepts.map((concept) => {
              const cKey = buildConceptKey(concept.title, concept.category);
              return (
                <ShoppingConceptCard
                  key={concept.concept_id}
                  concept={concept}
                  isSaved={savedConceptKeys?.has(cKey)}
                  isSaving={savingConceptKey === cKey}
                  onSaveConcept={onSaveConcept}
                  activePlatform={platform}
                />
              );
            })}
          </div>
        </section>
      ) : null}
    </div>
  );
}

export default ShopTheOutfit;
