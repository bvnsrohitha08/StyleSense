import {
  AlertTriangle,
  Bookmark,
  Check,
  ExternalLink,
  Footprints,
  Layers,
  Shirt,
  ShoppingBag,
  Sparkles,
  Watch,
} from 'lucide-react';
import Badge from '../../components/common/Badge.jsx';
import Button from '../../components/common/Button.jsx';
import Card from '../../components/common/Card.jsx';
import { useAuthorizedClosetImage } from '../closet/useAuthorizedClosetImage.js';
import { formatCurrencyValue } from '../preferences/preferencesApi.js';
import { getGarmentColorHex } from '../recommendations/recommendationApi.js';
import {
  formatCategoryLabel,
  isApprovedMerchantUrl,
} from './shoppingApi.js';

function CategoryIcon({ category }) {
  const norm = String(category || '').toLowerCase();
  if (norm === 'outerwear') return <Layers size={13} aria-hidden="true" />;
  if (norm === 'footwear') return <Footprints size={13} aria-hidden="true" />;
  if (norm === 'accessory') return <Watch size={13} aria-hidden="true" />;
  if (norm === 'top' || norm === 'ethnic') return <Shirt size={13} aria-hidden="true" />;
  return <ShoppingBag size={13} aria-hidden="true" />;
}

function getPriorityMeta(priority) {
  if (priority === 'high') {
    return { label: 'High Priority', variant: 'primary' };
  }
  if (priority === 'low') {
    return { label: 'Low Priority', variant: 'neutral' };
  }
  return { label: 'Medium Priority', variant: 'neutral' };
}

function formatConceptBudgetRange(minMinor, maxMinor, currency = 'INR') {
  const hasMin = typeof minMinor === 'number' && minMinor >= 0;
  const hasMax = typeof maxMinor === 'number' && maxMinor >= 0;
  if (!hasMin && !hasMax) return '';
  if (hasMin && hasMax && maxMinor > minMinor) {
    return `${formatCurrencyValue(minMinor, currency)} – ${formatCurrencyValue(maxMinor, currency)}`;
  }
  return formatCurrencyValue(hasMax ? maxMinor : minMinor, currency);
}

function OwnedGarmentThumb({ garment }) {
  const { resolvedUrl } = useAuthorizedClosetImage(garment?.id, garment?.image_url);
  return (
    <div
      className="flex items-center gap-1.5 rounded-[var(--radius-sm)] border border-[var(--color-border)] bg-[var(--color-surface)] px-1.5 py-1 min-w-0 max-w-[165px]"
      title={`${garment?.name || 'Closet item'}${garment?.color ? ` (${garment.color})` : ''}`}
    >
      <div className="h-7 w-7 shrink-0 overflow-hidden rounded-[var(--radius-sm)] border border-[var(--color-border)] bg-[#F5F3EA] flex items-center justify-center">
        {resolvedUrl ? (
          <img
            src={resolvedUrl}
            alt={garment?.name || 'Closet piece'}
            className="h-full w-full object-cover"
          />
        ) : (
          <Shirt size={13} className="text-[#55694C]" aria-hidden="true" />
        )}
      </div>
      <span className="truncate text-[11px] font-medium text-[var(--color-text-primary)]">
        {garment?.name}
      </span>
    </div>
  );
}

function ShoppingConceptCard({
  concept,
  isSaved = false,
  isSaving = false,
  onSaveConcept,
  activePlatform = 'all',
}) {
  const priorityMeta = getPriorityMeta(concept?.priority);
  const budgetText = formatConceptBudgetRange(
    concept?.suggested_budget_min,
    concept?.suggested_budget_max,
    concept?.budget_currency || 'INR'
  );
  const ownedGarments = Array.isArray(concept?.compatible_garments)
    ? concept.compatible_garments
    : [];
  const colors = Array.isArray(concept?.suggested_colors) ? concept.suggested_colors : [];
  const occasions = Array.isArray(concept?.occasions) ? concept.occasions : [];
  const visibleLinks = (concept?.merchant_links || []).filter(
    (link) =>
      isApprovedMerchantUrl(link.url, link.approved_domain) &&
      (activePlatform === 'all' || link.merchant_id === activePlatform)
  );
  const linksToRender =
    visibleLinks.length > 0
      ? visibleLinks
      : (concept?.merchant_links || []).filter((link) =>
          isApprovedMerchantUrl(link.url, link.approved_domain)
        );

  return (
    <Card
      as="article"
      surface="elevated"
      padding="none"
      bordered
      className="flex min-w-0 flex-col justify-between overflow-hidden border-[#C9CFC0] transition-[border-color,box-shadow] duration-[var(--duration-fast)] hover:border-[var(--color-border-strong)] hover:shadow-[var(--shadow-sm)]"
    >
      <div>
        {/* Distinct Concept Header (not a fake product card) */}
        <div className="border-b border-[var(--color-border)] bg-[#F5F3EA] px-3.5 py-3">
          <div className="flex flex-wrap items-center justify-between gap-1.5">
            <div className="flex flex-wrap items-center gap-1.5">
              <span className="inline-flex h-6 w-6 items-center justify-center rounded-full bg-[#DCE4D3] text-[#415338]">
                <CategoryIcon category={concept?.category} />
              </span>
              <span className="text-[10.5px] font-semibold uppercase tracking-[0.06em] text-[#55694C]">
                Wardrobe Concept Idea
              </span>
            </div>

            <Badge variant={priorityMeta.variant} size="sm">
              {priorityMeta.label}
            </Badge>
          </div>

          <h3 className="mt-2 font-heading text-[1.05rem] leading-snug text-[var(--color-text-primary)]">
            {concept.title}
          </h3>

          <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
            <span className="rounded-full border border-[var(--color-border)] bg-[var(--color-surface-elevated)] px-2 py-0.5 text-[10.5px] font-semibold text-[var(--color-text-secondary)]">
              {formatCategoryLabel(concept.category)}
            </span>
            {concept.suggestion_label && (
              <Badge
                variant={concept.suggestion_label.startsWith('AI') ? 'primary' : 'neutral'}
                size="sm"
                icon={<Sparkles size={10} />}
              >
                {concept.suggestion_label}
              </Badge>
            )}
            {Number(concept.estimated_new_outfits) > 0 && (
              <span className="rounded-full border border-[#B9C5AE] bg-[#DCE4D3]/65 px-2 py-0.5 text-[10.5px] font-semibold text-[#2E3C27]">
                +{concept.estimated_new_outfits} validated {concept.estimated_new_outfits === 1 ? 'pairing' : 'pairings'}
              </span>
            )}
          </div>
        </div>

        <div className="space-y-2.5 p-3.5">
          {budgetText && (
            <div className="rounded-[var(--radius-sm)] border border-[#D4DACB] bg-[#DCE4D3]/45 px-2.5 py-1.5">
              <p className="text-[12px] font-semibold text-[#30392B]">
                Suggested Budget: {budgetText}
              </p>
              <p className="text-[10.5px] text-[var(--color-text-secondary)]">
                Target planning range · Check store for actual price
              </p>
            </div>
          )}

          <p className="text-[length:var(--text-small)] leading-relaxed text-[var(--color-text-primary)]">
            {concept.reason}
          </p>

          {concept.versatility_note && (
            <p className="text-[11.5px] leading-snug text-[var(--color-text-secondary)]">
              {concept.versatility_note}
            </p>
          )}

          {concept.duplicate_warning && (
            <div className="flex items-start gap-1.5 rounded-[var(--radius-sm)] border border-[#E5CE8B] bg-[#FDF7E3] px-2.5 py-2 text-[11.5px] text-[#5B4716]">
              <AlertTriangle size={13} className="mt-0.5 shrink-0" aria-hidden="true" />
              <span>{concept.duplicate_warning}</span>
            </div>
          )}

          {(colors.length > 0 || occasions.length > 0) && (
            <div className="flex flex-wrap gap-1.5">
              {colors.map((c) => {
                const hex = getGarmentColorHex(c);
                return (
                  <span
                    key={`col-${c}`}
                    className="inline-flex items-center gap-1 rounded-full border border-[var(--color-border-strong)] bg-[var(--color-surface)] px-2 py-0.5 text-[11px] font-medium text-[var(--color-text-primary)]"
                  >
                    {hex && (
                      <span
                        aria-hidden="true"
                        className="h-2.5 w-2.5 rounded-full border border-black/15"
                        style={{ backgroundColor: hex }}
                      />
                    )}
                    <span>{c}</span>
                  </span>
                );
              })}
              {occasions.map((occ) => (
                <span
                  key={`occ-${occ}`}
                  className="inline-flex items-center rounded-full border border-[var(--color-border)] bg-[var(--color-bg)] px-2 py-0.5 text-[11px] text-[var(--color-text-secondary)]"
                >
                  {occ}
                </span>
              ))}
            </div>
          )}

          {ownedGarments.length > 0 && (
            <div className="space-y-1 pt-0.5">
              <p className="text-[10.5px] font-semibold uppercase tracking-[0.06em] text-[var(--color-text-muted)]">
                Pairs with your closet pieces
              </p>
              <div className="flex flex-wrap gap-1.5">
                {ownedGarments.slice(0, 3).map((g) => (
                  <OwnedGarmentThumb key={g.id} garment={g} />
                ))}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Footer: Save Idea + Approved Store Search Links */}
      <div className="space-y-2 border-t border-[var(--color-border)] bg-[var(--color-surface)] px-3.5 py-3">
        <div className="flex items-center justify-between gap-2">
          <span className="truncate text-[10.5px] text-[var(--color-text-muted)]" title={concept.search_keywords}>
            Search: <strong className="font-medium text-[var(--color-text-secondary)]">{concept.search_keywords}</strong>
          </span>
          {onSaveConcept && (
            <Button
              type="button"
              size="sm"
              variant={isSaved ? 'secondary' : 'outline'}
              disabled={isSaved || isSaving}
              loading={isSaving}
              leftIcon={isSaved ? <Check size={13} /> : <Bookmark size={13} />}
              onClick={() => onSaveConcept(concept)}
              className={isSaved ? 'shrink-0 !bg-[#DCE4D3] !text-[#283322]' : 'shrink-0'}
            >
              {isSaved ? 'Idea Saved' : 'Save Idea'}
            </Button>
          )}
        </div>

        <div className="flex flex-wrap gap-1.5">
          {linksToRender.map((link) => (
            <a
              key={link.merchant_id}
              href={link.url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex min-h-[38px] flex-1 basis-[105px] items-center justify-center gap-1 rounded-[var(--radius-btn)] border border-[#B9C5AE] bg-[var(--color-surface-elevated)] px-2 py-1.5 text-[11.5px] font-semibold text-[var(--color-primary)] no-underline transition-colors hover:border-[var(--color-primary)] hover:bg-[#DCE4D3]/60 focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
            >
              <span>{link.cta_label}</span>
              <ExternalLink size={11} aria-hidden="true" />
            </a>
          ))}
        </div>
      </div>
    </Card>
  );
}

export default ShoppingConceptCard;
export { OwnedGarmentThumb };
