import { useState } from 'react';
import {
  Check,
  ExternalLink,
  Eye,
  Heart,
  ShoppingBag,
  Sparkles,
} from 'lucide-react';
import Badge from '../../components/common/Badge.jsx';
import Button from '../../components/common/Button.jsx';
import Card from '../../components/common/Card.jsx';
import Modal from '../../components/common/Modal.jsx';
import {
  formatAvailabilityLabel,
  formatCategoryLabel,
  formatProductPrice,
  formatVerifiedDate,
  getProductSourceBadge,
  isSafeExternalUrl,
} from './shoppingApi.js';

function ProductThumb({ imageUrl, name, category, size = 'card' }) {
  const [failed, setFailed] = useState(false);
  const canLoad =
    !failed &&
    typeof imageUrl === 'string' &&
    (imageUrl.startsWith('https://') || imageUrl.startsWith('http://')) &&
    !imageUrl.includes('example.com');

  const heightClass = size === 'detail' ? 'aspect-[4/3] max-h-[240px]' : 'aspect-[4/3]';

  return (
    <div
      className={[
        'relative flex w-full items-center justify-center overflow-hidden rounded-[var(--radius-sm)] border border-[var(--color-border)] bg-[#F5F3EA]',
        heightClass,
      ].join(' ')}
    >
      {canLoad ? (
        <img
          src={imageUrl}
          alt={name || 'Catalog item'}
          loading="lazy"
          onError={() => setFailed(true)}
          className="h-full w-full object-contain p-2"
        />
      ) : (
        <div className="flex flex-col items-center justify-center gap-1.5 px-3 py-4 text-center">
          <span
            aria-hidden="true"
            className="inline-flex h-10 w-10 items-center justify-center rounded-full bg-[#DCE4D3]/85 text-[#55694C]"
          >
            <ShoppingBag size={18} />
          </span>
          <span className="text-[11px] font-medium text-[var(--color-text-secondary)]">
            {formatCategoryLabel(category)}
          </span>
        </div>
      )}
    </div>
  );
}

function ProductCard({
  product,
  brandName = '',
  alignment = null,
  recommendationMeta = null,
  inWishlist = false,
  isAdding = false,
  onAddToWishlist,
  onOpenDetail,
}) {
  const isDemo = Boolean(product?.is_demonstration || product?.source === 'demo_catalog');
  const isVerified = Boolean(product?.is_verified && !isDemo);
  const safeLink = isSafeExternalUrl(product?.product_url) ? product.product_url : '';
  const resolvedBrand = product?.brand_name || brandName || 'Catalog Brand';
  const verifiedDateLabel = formatVerifiedDate(product?.last_verified_at);
  const sourceBadge = getProductSourceBadge(product);
  const availabilityLabel = formatAvailabilityLabel(product?.availability);

  return (
    <Card
      as="article"
      surface="elevated"
      padding="none"
      bordered
      className="flex min-w-0 flex-col justify-between overflow-hidden transition-[border-color,box-shadow] duration-[var(--duration-fast)] hover:border-[var(--color-border-strong)] hover:shadow-[var(--shadow-sm)]"
    >
      <div>
        <div className="relative border-b border-[var(--color-border)] bg-[#EDEBE1]/70 p-2 sm:p-2.5">
          <div className="mb-2 flex flex-wrap items-center justify-between gap-1">
            <Badge
              variant={sourceBadge.variant}
              size="sm"
              className="whitespace-nowrap text-[10px]"
            >
              {sourceBadge.label}
            </Badge>

            {(recommendationMeta || alignment?.isAligned) && (
              <Badge
                variant="primary"
                size="sm"
                icon={<Sparkles size={10} />}
                className="whitespace-nowrap text-[10px]"
              >
                {recommendationMeta ? 'Picked' : 'Match'}
              </Badge>
            )}
          </div>

          <button
            type="button"
            onClick={() => onOpenDetail?.(product)}
            aria-label={`View details for ${product.name}`}
            className="block w-full text-left focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)] rounded-[var(--radius-sm)]"
          >
            <ProductThumb
              imageUrl={product.image_url}
              name={product.name}
              category={product.category}
            />
          </button>
        </div>

        <div className="space-y-1.5 sm:space-y-2 p-2.5 sm:p-3.5">
          <div className="flex flex-wrap items-center justify-between gap-1 text-[11px] font-medium text-[var(--color-text-secondary)]">
            <span className="truncate max-w-[115px] sm:max-w-[140px]">
              {resolvedBrand}
            </span>
            <span className="rounded-full bg-[var(--color-surface)] px-1.5 sm:px-2 py-0.5 border border-[var(--color-border)] text-[10px]">
              {formatCategoryLabel(product.category)}
            </span>
          </div>

          <h3 className="font-heading text-[14.5px] sm:text-[length:var(--text-h4)] leading-snug text-[var(--color-text-primary)] line-clamp-2 min-h-[2.45rem] sm:min-h-[2.6rem]">
            {product.name}
          </h3>

          <div className="flex flex-wrap items-baseline justify-between gap-1">
            <p className="text-[0.95rem] sm:text-[1rem] font-semibold text-[var(--color-primary)]">
              {formatProductPrice(
                product.price,
                product.currency,
                product.price_max,
                product.price_precision
              )}
            </p>
            {product?.color && (
              <span className="text-[11px] font-medium text-[var(--color-text-secondary)] truncate max-w-[90px]">
                {product.color}
              </span>
            )}
          </div>

          {recommendationMeta?.rationale && (
            <p className="text-[11.5px] leading-snug text-[var(--color-text-secondary)] line-clamp-2">
              {recommendationMeta.rationale}
            </p>
          )}

          {(recommendationMeta?.match_reasons?.length > 0 || alignment?.reasons?.length > 0) && (
            <div className="flex flex-wrap gap-1 pt-0.5">
              {(recommendationMeta?.match_reasons || alignment?.reasons || [])
                .slice(0, 2)
                .map((reason) => (
                  <span
                    key={reason}
                    className="inline-flex max-w-full items-center truncate rounded-[var(--radius-sm)] border border-[#C9CFC0] bg-[#DCE4D3]/60 px-1.5 sm:px-2 py-0.5 text-[10px] font-semibold leading-tight text-[#30392B]"
                    title={reason}
                  >
                    {reason}
                  </span>
                ))}
            </div>
          )}

          <div className="flex flex-wrap items-center justify-between gap-1">
            {verifiedDateLabel && isVerified && (
              <p className="text-[10px] text-[var(--color-text-muted)]">
                Last Checked {verifiedDateLabel}
              </p>
            )}
            {availabilityLabel && (
              <span className="text-[10px] font-medium text-[#55694C]">
                {availabilityLabel}
              </span>
            )}
          </div>
          {!isDemo && (
            <p className="text-[10px] text-[var(--color-text-muted)]">
              Check Store for Current Price
            </p>
          )}
        </div>
      </div>

      <div className="flex flex-col gap-1.5 sm:flex-row sm:items-center sm:justify-between border-t border-[var(--color-border)] bg-[var(--color-surface)] px-2.5 sm:px-3 py-2.5">
        <div className="flex items-center justify-between sm:justify-start gap-1">
          <Button
            type="button"
            size="sm"
            variant="ghost"
            leftIcon={<Eye size={13} />}
            onClick={() => onOpenDetail?.(product)}
            className="px-2"
          >
            Details
          </Button>
          {safeLink && !isDemo && (
            <a
              href={safeLink}
              target="_blank"
              rel="noopener noreferrer"
              aria-label={`Open direct product page for ${product.name}`}
              title="Open direct product page"
              className="inline-flex min-h-[38px] items-center gap-1 rounded-[var(--radius-btn)] px-2 text-[11.5px] font-semibold text-[var(--color-primary)] no-underline hover:bg-[var(--color-accent-subtle)]"
            >
              <ExternalLink size={13} aria-hidden="true" />
            </a>
          )}
        </div>

        <Button
          type="button"
          size="sm"
          variant={inWishlist ? 'secondary' : 'primary'}
          loading={isAdding}
          disabled={inWishlist || isAdding}
          onClick={() => onAddToWishlist?.(product.id)}
          leftIcon={inWishlist ? <Check size={13} /> : <Heart size={13} />}
          className={
            inWishlist
              ? 'w-full sm:w-auto disabled:!opacity-100 !border-[#6F8263] !bg-[#DCE4D3] !text-[#283322] font-semibold'
              : 'w-full sm:w-auto'
          }
        >
          {inWishlist ? 'Saved' : 'Wishlist'}
        </Button>
      </div>
    </Card>
  );
}

export function ProductDetailModal({
  product,
  brandName = '',
  alignment = null,
  inWishlist = false,
  isBusy = false,
  isOpen,
  onClose,
  onAddToWishlist,
  onRemoveFromWishlist,
}) {
  if (!product) {
    return (
      <Modal isOpen={false} onClose={onClose} title="Product Details" size="md">
        {null}
      </Modal>
    );
  }

  const isDemo = Boolean(product.is_demonstration || product.source === 'demo_catalog');
  const isVerified = Boolean(product.is_verified && !isDemo);
  const safeLink = isSafeExternalUrl(product.product_url) ? product.product_url : '';
  const resolvedBrand = product.brand_name || brandName || 'Catalog Brand';
  const verifiedDateLabel = formatVerifiedDate(product.last_verified_at);
  const modalSourceBadge = getProductSourceBadge(product);
  const modalAvailability = formatAvailabilityLabel(product.availability);

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={product.name}
      description={`${resolvedBrand} · ${formatCategoryLabel(product.category)}${product.color ? ` · ${product.color}` : ''}`}
      size="md"
    >
      <div className="space-y-4">
        <ProductThumb
          imageUrl={product.image_url}
          name={product.name}
          category={product.category}
          size="detail"
        />

        <div className="flex flex-wrap items-center justify-between gap-2 rounded-[var(--radius-sm)] border border-[var(--color-border)] bg-[#F5F3EA] px-3.5 py-2.5">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-[0.06em] text-[var(--color-text-secondary)]">
              Catalog Price
            </p>
            <p className="text-[1.15rem] font-semibold text-[var(--color-primary)]">
              {formatProductPrice(
                product.price,
                product.currency,
                product.price_max,
                product.price_precision
              )}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-1.5">
            <Badge variant={modalSourceBadge.variant}>
              {isVerified
                ? verifiedDateLabel
                  ? `${modalSourceBadge.label} · Last Checked ${verifiedDateLabel}`
                  : modalSourceBadge.label
                : isDemo
                  ? 'Demonstration Entry (Not Live Store)'
                  : modalSourceBadge.label}
            </Badge>
            {modalAvailability && (
              <Badge variant="neutral">{modalAvailability}</Badge>
            )}
          </div>
        </div>

        {isVerified && (
          <p className="text-[11.5px] text-[var(--color-text-secondary)]">
            Check Store for Current Price — pricing and size availability come from a {modalSourceBadge.label.toLowerCase()} and may differ on the merchant site.
          </p>
        )}

        {Array.isArray(product.aesthetic_tags) && product.aesthetic_tags.length > 0 && (
          <div className="flex flex-wrap gap-1.5">
            {product.aesthetic_tags.map((tag) => (
              <span
                key={tag}
                className="inline-flex items-center rounded-full border border-[var(--color-border)] bg-[var(--color-surface)] px-2.5 py-0.5 text-[11px] font-medium text-[var(--color-text-secondary)]"
              >
                {tag}
              </span>
            ))}
          </div>
        )}

        {product.description && (
          <p className="text-[length:var(--text-small)] leading-relaxed text-[var(--color-text-primary)]">
            {product.description}
          </p>
        )}

        {alignment?.reasons?.length > 0 && (
          <div className="space-y-1.5 rounded-[var(--radius-sm)] border border-[#C9CFC0] bg-[#DCE4D3]/50 p-3">
            <p className="text-[11px] font-semibold uppercase tracking-[0.06em] text-[#55694C]">
              Why this fits your saved profile
            </p>
            <ul className="list-disc space-y-0.5 pl-4 text-[length:var(--text-small)] text-[var(--color-text-primary)]">
              {alignment.reasons.map((reason) => (
                <li key={reason}>{reason}</li>
              ))}
            </ul>
          </div>
        )}

        {isDemo && (
          <p className="text-[12px] text-[var(--color-text-secondary)]">
            This record belongs to the development demonstration catalog (`example.com`). It is not a live commercial merchant listing.
          </p>
        )}

        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[var(--color-border)] pt-3">
          {safeLink ? (
            <a
              href={safeLink}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex min-h-[40px] items-center gap-1.5 rounded-[var(--radius-btn)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3.5 py-2 text-[length:var(--text-small)] font-semibold text-[var(--color-primary)] no-underline hover:bg-[var(--color-accent-subtle)]"
            >
              <span>{isDemo ? 'Demo Reference URL' : 'Open Merchant Listing'}</span>
              <ExternalLink size={14} aria-hidden="true" />
            </a>
          ) : (
            <span />
          )}

          {inWishlist ? (
            <Button
              type="button"
              variant="outline"
              loading={isBusy}
              disabled={isBusy}
              onClick={() => onRemoveFromWishlist?.(product.id)}
            >
              Remove from Wishlist
            </Button>
          ) : (
            <Button
              type="button"
              variant="primary"
              loading={isBusy}
              disabled={isBusy}
              leftIcon={<Heart size={15} />}
              onClick={() => onAddToWishlist?.(product.id)}
            >
              Save to Wishlist
            </Button>
          )}
        </div>
      </div>
    </Modal>
  );
}

export default ProductCard;
