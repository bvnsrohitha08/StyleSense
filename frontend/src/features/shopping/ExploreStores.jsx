import {
  Bookmark,
  Check,
  Compass,
  ExternalLink,
  Info,
  RefreshCw,
  RotateCcw,
  Search,
  Shirt,
  Sparkles,
  Store,
} from 'lucide-react';
import Badge from '../../components/common/Badge.jsx';
import Button from '../../components/common/Button.jsx';
import Card from '../../components/common/Card.jsx';
import EmptyState from '../../components/common/EmptyState.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import Skeleton from '../../components/common/Skeleton.jsx';
import { formatCurrencyValue } from '../preferences/preferencesApi.js';
import {
  AESTHETIC_FILTER_OPTIONS,
  MERCHANT_PLATFORM_OPTIONS,
  PRODUCT_CATEGORIES,
  buildConceptKey,
  formatCategoryLabel,
  isApprovedMerchantUrl,
} from './shoppingApi.js';

function formatSuggestedBudget(minMinor, maxMinor, currency = 'INR') {
  const hasMin = typeof minMinor === 'number' && minMinor >= 0;
  const hasMax = typeof maxMinor === 'number' && maxMinor >= 0;
  if (!hasMin && !hasMax) return '';
  if (hasMin && hasMax) {
    return `${formatCurrencyValue(minMinor, currency)} – ${formatCurrencyValue(maxMinor, currency)}`;
  }
  if (hasMin) {
    return `From ${formatCurrencyValue(minMinor, currency)}`;
  }
  return `Up to ${formatCurrencyValue(maxMinor, currency)}`;
}

function ExploreStores({
  filters,
  onFiltersChange,
  discoveryData,
  loading = false,
  error = '',
  onDismissError,
  onGenerate,
  onResetFilters,
  savedConceptKeys,
  savingConceptKey = '',
  onSaveConcept,
}) {
  const activePlatform = filters?.platform || 'all';
  const suggestions = Array.isArray(discoveryData?.suggestions) ? discoveryData.suggestions : [];
  const generationMode = discoveryData?.generation_mode || '';
  const wardrobeGaps = Array.isArray(discoveryData?.wardrobe_gaps) ? discoveryData.wardrobe_gaps : [];
  const recommendedCategories = Array.isArray(discoveryData?.recommended_categories)
    ? discoveryData.recommended_categories
    : [];

  const updateField = (field, value) => {
    onFiltersChange?.((prev) => ({ ...prev, [field]: value }));
  };

  const handleSubmit = (event) => {
    event?.preventDefault?.();
    onGenerate?.({ force: true, filters });
  };

  return (
    <div className="space-y-5">
      {/* Discover Your Next Look Editorial Header */}
      <Card
        surface="surface"
        padding="none"
        bordered
        className="border-[#C9CFC0] bg-[#DCE4D3]/40 p-4 sm:p-5"
      >
        <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
          <div className="min-w-0 space-y-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-[0.08em] text-[#55694C]">
                <Compass size={13} aria-hidden="true" />
                <span>Multi-Store Discovery</span>
              </span>
              {discoveryData && (
                <Badge
                  variant={generationMode === 'ai' ? 'primary' : 'neutral'}
                  size="sm"
                  icon={<Sparkles size={10} />}
                >
                  {generationMode === 'ai' ? 'AI Style Suggestion' : 'Rule-Based Style Suggestion'}
                </Badge>
              )}
            </div>

            <h2 className="font-heading text-[length:var(--text-h2)] leading-tight text-[var(--color-text-primary)]">
              Discover Your Next Look
            </h2>
            <p className="max-w-[66ch] text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
              Explore personalized clothing concepts tailored to your Style DNA and closet gaps, then open search results on Amazon India, Myntra, or AJIO.
            </p>
          </div>

          <Button
            type="button"
            size="sm"
            variant="primary"
            loading={loading}
            disabled={loading}
            leftIcon={<RefreshCw size={13} />}
            onClick={() => onGenerate?.({ force: true, filters })}
            className="shrink-0"
          >
            {discoveryData ? 'Refresh Suggestions' : 'Discover Looks'}
          </Button>
        </div>

        {/* Preferred Shopping Platform Pills */}
        <div className="mt-3.5 flex flex-wrap items-center gap-1.5" role="group" aria-label="Preferred shopping platform">
          <span className="mr-1 inline-flex items-center gap-1 text-[11px] font-semibold uppercase tracking-[0.06em] text-[var(--color-text-secondary)]">
            <Store size={12} aria-hidden="true" />
            <span>Preferred Store:</span>
          </span>
          {MERCHANT_PLATFORM_OPTIONS.map((opt) => {
            const isSelected = activePlatform === opt.value;
            return (
              <button
                key={opt.value}
                type="button"
                aria-pressed={isSelected}
                onClick={() => updateField('platform', opt.value)}
                className={[
                  'inline-flex min-h-[34px] items-center rounded-full border px-3 py-1 text-[12px] font-semibold transition-colors',
                  isSelected
                    ? 'border-[var(--color-primary)] bg-[var(--color-primary)] text-[var(--color-primary-contrast)]'
                    : 'border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] text-[var(--color-text-primary)] hover:bg-[var(--color-bg)]',
                ].join(' ')}
              >
                {opt.label}
              </button>
            );
          })}
        </div>

        {(wardrobeGaps.length > 0 || recommendedCategories.length > 0) && (
          <div className="mt-3 flex flex-wrap items-center gap-1.5 border-t border-[#C9CFC0]/80 pt-3 text-[11.5px]">
            {wardrobeGaps.length > 0 && (
              <span className="inline-flex items-center gap-1 rounded-full border border-[#B9C5AE] bg-[var(--color-surface-elevated)] px-2.5 py-0.5 font-medium text-[#30392B]">
                <Shirt size={11} className="text-[#55694C]" aria-hidden="true" />
                Wardrobe gaps: {wardrobeGaps.slice(0, 4).map(formatCategoryLabel).join(', ')}
              </span>
            )}
            {recommendedCategories.length > 0 && (
              <span className="inline-flex items-center rounded-full border border-[#B9C5AE] bg-[var(--color-surface-elevated)] px-2.5 py-0.5 font-medium text-[var(--color-text-secondary)]">
                Suggested categories: {recommendedCategories.slice(0, 4).map(formatCategoryLabel).join(', ')}
              </span>
            )}
          </div>
        )}
      </Card>

      {/* Optional Discovery Filters (never triggers LLM while typing) */}
      <Card
        surface="surface"
        padding="none"
        bordered
        className="overflow-hidden border-[#C9CFC0] bg-[var(--color-surface)] p-4 sm:p-5"
      >
        <form onSubmit={handleSubmit} className="space-y-3.5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-[11px] font-semibold uppercase tracking-[0.08em] text-[#55694C]">
              Optional Discovery Preferences
            </span>
            <span className="text-[11.5px] text-[var(--color-text-secondary)]">
              All fields are optional — leave blank to use your saved Style DNA.
            </span>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4 lg:items-end">
            <label className="block min-w-0 space-y-1 sm:col-span-2">
              <span className="text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
                What are you looking for?
              </span>
              <div className="relative">
                <Search
                  size={15}
                  className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-[var(--color-text-muted)]"
                  aria-hidden="true"
                />
                <input
                  id="explore-search-desc"
                  name="searchDescription"
                  type="text"
                  maxLength={250}
                  value={filters.searchDescription}
                  disabled={loading}
                  onChange={(e) => updateField('searchDescription', e.target.value)}
                  placeholder="e.g. breathable linen shirt for summer office"
                  className="min-h-[44px] w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] pl-9 pr-3 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
                />
              </div>
            </label>

            <label className="block min-w-0 space-y-1">
              <span className="text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
                Category
              </span>
              <select
                id="explore-category"
                name="category"
                value={filters.category}
                disabled={loading}
                onChange={(e) => updateField('category', e.target.value)}
                className="min-h-[44px] w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
              >
                {PRODUCT_CATEGORIES.map((opt) => (
                  <option key={opt.value || 'any'} value={opt.value}>
                    {opt.value ? opt.label : 'Any category'}
                  </option>
                ))}
              </select>
            </label>

            <label className="block min-w-0 space-y-1">
              <span className="text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
                Occasion
              </span>
              <input
                id="explore-occasion"
                name="occasion"
                type="text"
                maxLength={100}
                value={filters.occasion}
                disabled={loading}
                onChange={(e) => updateField('occasion', e.target.value)}
                placeholder="e.g. Work, Wedding, Travel"
                className="min-h-[44px] w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
              />
            </label>

            <label className="block min-w-0 space-y-1">
              <span className="text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
                Colour
              </span>
              <input
                id="explore-color"
                name="color"
                type="text"
                maxLength={60}
                value={filters.color}
                disabled={loading}
                onChange={(e) => updateField('color', e.target.value)}
                placeholder="e.g. Navy, Olive, Beige"
                className="min-h-[44px] w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
              />
            </label>

            <label className="block min-w-0 space-y-1">
              <span className="text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
                Aesthetic
              </span>
              <select
                id="explore-aesthetic"
                name="aesthetic"
                value={filters.aesthetic}
                disabled={loading}
                onChange={(e) => updateField('aesthetic', e.target.value)}
                className="min-h-[44px] w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
              >
                <option value="">Saved aesthetics</option>
                {AESTHETIC_FILTER_OPTIONS.map((name) => (
                  <option key={name} value={name}>
                    {name}
                  </option>
                ))}
              </select>
            </label>

            <div className="grid grid-cols-2 gap-2 sm:col-span-2 lg:col-span-2">
              <label className="block min-w-0 space-y-1">
                <span className="text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
                  Min Budget (INR)
                </span>
                <input
                  id="explore-min-budget"
                  name="minBudget"
                  type="number"
                  min="0"
                  value={filters.minBudgetMajor}
                  disabled={loading}
                  onChange={(e) => updateField('minBudgetMajor', e.target.value)}
                  placeholder="Optional"
                  className="min-h-[44px] w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-2.5 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
                />
              </label>

              <label className="block min-w-0 space-y-1">
                <span className="text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
                  Max Budget (INR)
                </span>
                <input
                  id="explore-max-budget"
                  name="maxBudget"
                  type="number"
                  min="0"
                  value={filters.maxBudgetMajor}
                  disabled={loading}
                  onChange={(e) => updateField('maxBudgetMajor', e.target.value)}
                  placeholder="Optional"
                  className="min-h-[44px] w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-2.5 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
                />
              </label>
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-end gap-2 pt-0.5">
            <Button
              type="button"
              size="sm"
              variant="ghost"
              disabled={loading}
              leftIcon={<RotateCcw size={14} />}
              onClick={onResetFilters}
            >
              Reset
            </Button>
            <Button
              type="submit"
              size="sm"
              variant="secondary"
              loading={loading}
              leftIcon={<Sparkles size={14} />}
            >
              Discover Looks
            </Button>
          </div>
        </form>
      </Card>

      {generationMode === 'rule_based_fallback' && discoveryData && (
        <ErrorMessage
          variant="info"
          title="Showing rule-based discovery suggestions"
          message="These look ideas and store search links were generated deterministically from your saved Style DNA and wardrobe gaps while the AI service is unavailable."
        />
      )}

      {error && (
        <div className="space-y-2">
          <ErrorMessage
            variant="error"
            title="Could not load store discovery"
            message={error}
            onDismiss={onDismissError}
          />
          <div className="flex justify-end">
            <Button
              type="button"
              size="sm"
              variant="outline"
              leftIcon={<RefreshCw size={14} />}
              onClick={() => onGenerate?.({ force: true, filters })}
            >
              Retry Discovery
            </Button>
          </div>
        </div>
      )}

      {loading ? (
        <div
          className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3"
          aria-busy="true"
          aria-label="Generating personalized multi-store suggestions"
        >
          {[1, 2, 3, 4].map((slot) => (
            <Skeleton key={slot} variant="card" />
          ))}
        </div>
      ) : suggestions.length === 0 ? (
        <EmptyState
          icon={<Compass size={24} />}
          title="Ready to discover outfits across stores"
          description="Generate personalized clothing concepts from your wardrobe profile and jump directly to Amazon India, Myntra, or AJIO search pages."
          primaryAction={{
            label: 'Discover Looks',
            icon: <Sparkles size={15} />,
            onClick: () => onGenerate?.({ force: true, filters }),
          }}
        />
      ) : (
        <section aria-label="Personalized multi-store shopping suggestions" className="space-y-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {suggestions.map((card) => {
              const budgetText = formatSuggestedBudget(
                card.suggested_budget_min,
                card.suggested_budget_max,
                card.suggested_currency
              );
              const visibleLinks = (card.merchant_links || []).filter(
                (link) =>
                  isApprovedMerchantUrl(link.url, link.approved_domain) &&
                  (activePlatform === 'all' || link.merchant_id === activePlatform)
              );
              const linksToShow =
                visibleLinks.length > 0
                  ? visibleLinks
                  : (card.merchant_links || []).filter((link) =>
                      isApprovedMerchantUrl(link.url, link.approved_domain)
                    );
              const priceInstructions = linksToShow
                .map((l) => l.filter_instruction)
                .filter(Boolean);

              return (
                <Card
                  key={card.suggestion_id}
                  as="article"
                  surface="elevated"
                  padding="none"
                  bordered
                  className="flex min-w-0 flex-col justify-between overflow-hidden border-[#C9CFC0]"
                >
                  <div>
                    {/* Editorial Concept Header (clearly distinct from product inventory cards) */}
                    <div className="border-b border-[var(--color-border)] bg-[#F5F3EA] px-4 py-3">
                      <div className="flex flex-wrap items-center justify-between gap-1.5">
                        <Badge
                          variant={card.suggestion_label === 'AI Style Suggestion' ? 'primary' : 'neutral'}
                          size="sm"
                          icon={<Sparkles size={10} />}
                        >
                          {card.suggestion_label}
                        </Badge>
                        <span className="rounded-full border border-[var(--color-border)] bg-[var(--color-surface-elevated)] px-2 py-0.5 text-[10.5px] font-semibold text-[var(--color-text-secondary)]">
                          {formatCategoryLabel(card.category)}
                        </span>
                      </div>

                      <h3 className="mt-2 font-heading text-[1.08rem] leading-snug text-[var(--color-text-primary)]">
                        {card.title}
                      </h3>

                      {budgetText && (
                        <p className="mt-1 text-[12px] font-semibold text-[#55694C]">
                          Suggested Budget: {budgetText}
                        </p>
                      )}
                    </div>

                    <div className="space-y-3 p-4">
                      <p className="text-[length:var(--text-small)] leading-relaxed text-[var(--color-text-primary)]">
                        {card.styling_explanation}
                      </p>

                      {card.wardrobe_gap_explanation && (
                        <p className="rounded-[var(--radius-sm)] border border-[#D4DACB] bg-[#DCE4D3]/45 px-2.5 py-2 text-[12px] leading-snug text-[#30392B]">
                          {card.wardrobe_gap_explanation}
                        </p>
                      )}

                      <div className="flex flex-wrap gap-1.5">
                        {(card.recommended_colors || []).map((c) => (
                          <span
                            key={`col-${c}`}
                            className="inline-flex items-center rounded-full border border-[var(--color-border-strong)] bg-[var(--color-surface)] px-2 py-0.5 text-[11px] font-medium text-[var(--color-text-primary)]"
                          >
                            {c}
                          </span>
                        ))}
                        {(card.aesthetics || []).map((a) => (
                          <span
                            key={`aes-${a}`}
                            className="inline-flex items-center rounded-full border border-[#B9C5AE] bg-[#DCE4D3]/60 px-2 py-0.5 text-[11px] font-medium text-[#30392B]"
                          >
                            {a}
                          </span>
                        ))}
                        {(card.occasions || []).map((occ) => (
                          <span
                            key={`occ-${occ}`}
                            className="inline-flex items-center rounded-full border border-[var(--color-border)] bg-[var(--color-bg)] px-2 py-0.5 text-[11px] text-[var(--color-text-secondary)]"
                          >
                            {occ}
                          </span>
                        ))}
                      </div>

                      <p className="text-[11px] text-[var(--color-text-muted)]">
                        Search terms: <span className="font-medium text-[var(--color-text-secondary)]">{card.search_keywords}</span>
                      </p>
                    </div>
                  </div>

                  {/* External Merchant Search CTAs */}
                  <div className="space-y-2 border-t border-[var(--color-border)] bg-[var(--color-surface)] px-4 py-3">
                    <div className="flex items-center justify-between gap-2">
                      <p className="text-[10.5px] font-semibold uppercase tracking-[0.06em] text-[var(--color-text-muted)]">
                        Store Search Links (External Results)
                      </p>
                      {onSaveConcept && (() => {
                        const cKey = buildConceptKey(card.title, card.category);
                        const saved = Boolean(savedConceptKeys?.has(cKey));
                        return (
                          <Button
                            type="button"
                            size="sm"
                            variant={saved ? 'secondary' : 'ghost'}
                            disabled={saved || savingConceptKey === cKey}
                            loading={savingConceptKey === cKey}
                            leftIcon={saved ? <Check size={12} /> : <Bookmark size={12} />}
                            onClick={() =>
                              onSaveConcept({
                                title: card.title,
                                category: card.category,
                                priority: 'medium',
                                suggested_colors: card.recommended_colors || [],
                                occasions: card.occasions || [],
                                rationale: card.styling_explanation,
                                search_keywords: card.search_keywords,
                                suggested_budget_min: card.suggested_budget_min,
                                suggested_budget_max: card.suggested_budget_max,
                              })
                            }
                            className="px-2 text-[11px]"
                          >
                            {saved ? 'Saved' : 'Save Idea'}
                          </Button>
                        );
                      })()}
                    </div>
                    <div className="flex flex-wrap gap-2">
                      {linksToShow.map((link) => (
                        <a
                          key={link.merchant_id}
                          href={link.url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex min-h-[38px] flex-1 basis-[120px] items-center justify-center gap-1.5 rounded-[var(--radius-btn)] border border-[#B9C5AE] bg-[var(--color-surface-elevated)] px-2.5 py-1.5 text-[12px] font-semibold text-[var(--color-primary)] no-underline transition-colors hover:border-[var(--color-primary)] hover:bg-[#DCE4D3]/60 focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
                        >
                          <span>{link.cta_label}</span>
                          <ExternalLink size={12} aria-hidden="true" />
                        </a>
                      ))}
                    </div>
                    {priceInstructions.length > 0 && (
                      <p className="text-[11px] leading-snug text-[var(--color-text-muted)]">
                        {priceInstructions[0]}
                      </p>
                    )}
                  </div>
                </Card>
              );
            })}
          </div>

          {/* Transparent External Link & Wishlist Disclosure */}
          <div className="flex items-start gap-2 rounded-[var(--radius-sm)] border border-[var(--color-border)] bg-[var(--color-surface)] px-3.5 py-2.5 text-[12px] text-[var(--color-text-secondary)]">
            <Info size={14} className="mt-0.5 shrink-0 text-[#55694C]" aria-hidden="true" />
            <p>
              Store buttons open official HTTPS search pages in a new browser tab or your installed shopping app when supported by your device OS. Concept cards are styling suggestions — live prices and stock appear directly on each store. Use Save Idea on any card to bookmark it into your Wishlist.
            </p>
          </div>
        </section>
      )}
    </div>
  );
}

export default ExploreStores;
