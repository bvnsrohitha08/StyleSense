import { useState } from 'react';
import { Pencil, Shirt, Trash2 } from 'lucide-react';
import Badge from '../../components/common/Badge.jsx';
import Button from '../../components/common/Button.jsx';
import Modal from '../../components/common/Modal.jsx';
import {
  formatCategoryLabel,
  formatTitleCase,
  partitionItemTags,
} from './closetConfig.js';
import { useAuthorizedClosetImage } from './useAuthorizedClosetImage.js';

function formatTimestamp(isoString) {
  if (!isoString) return '';
  const parsed = new Date(isoString);
  if (Number.isNaN(parsed.getTime())) return '';
  return parsed.toLocaleDateString(undefined, {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  });
}

function MetadataRow({ label, value }) {
  if (!value) return null;
  return (
    <div className="rounded-[var(--radius-input)] border border-[var(--color-border)] bg-[var(--color-surface)] px-3 py-2">
      <dt className="text-[11px] font-semibold uppercase tracking-[0.06em] text-[var(--color-text-secondary)]">
        {label}
      </dt>
      <dd className="mt-0.5 text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
        {value}
      </dd>
    </div>
  );
}

function ClothingDetailModal({
  item,
  isOpen,
  onClose,
  brandName = '',
  onEdit,
  onDelete,
}) {
  const [failedRenderUrl, setFailedRenderUrl] = useState('');
  const { resolvedUrl, isLoading: imageLoading, hasError } =
    useAuthorizedClosetImage(
      isOpen ? item?.id : null,
      isOpen ? item?.imageUrl : null,
      item?.updatedAt
    );

  if (!item) return null;

  const showImage =
    Boolean(resolvedUrl) && !hasError && failedRenderUrl !== resolvedUrl;
  const { seasons, occasions, custom } = partitionItemTags(item.tags || []);
  const updatedLabel = formatTimestamp(item.updatedAt || item.createdAt);

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={item.name || 'Clothing piece'}
      description={formatCategoryLabel(item.category)}
      size="lg"
      footer={
        <>
          <Button
            type="button"
            variant="outline"
            leftIcon={<Trash2 size={15} />}
            onClick={() => onDelete?.(item)}
            className="text-[var(--color-error)] border-[var(--color-error-border)] hover:bg-[var(--color-error-bg)]"
          >
            Delete
          </Button>
          <Button
            type="button"
            variant="primary"
            leftIcon={<Pencil size={15} />}
            onClick={() => onEdit?.(item)}
          >
            Edit item
          </Button>
        </>
      }
    >
      <div className="grid grid-cols-1 md:grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)] gap-5 items-start">
        {/* Garment image */}
        <div className="flex h-[240px] sm:h-[270px] w-full items-center justify-center overflow-hidden rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[#F5F3EA] p-3">
          {showImage ? (
            <img
              src={resolvedUrl}
              alt={item.name}
              onError={() => setFailedRenderUrl(resolvedUrl || '')}
              className="h-full w-full object-contain"
            />
          ) : imageLoading ? (
            <div
              aria-hidden="true"
              className="skeleton-pulse h-full w-full rounded-[var(--radius-image)] bg-[var(--color-accent-subtle)]"
            />
          ) : (
            <div className="flex flex-col items-center justify-center gap-2 text-center text-[var(--color-text-secondary)]">
              <span className="inline-flex h-12 w-12 items-center justify-center rounded-full bg-[var(--color-accent)] text-[var(--color-primary)]">
                <Shirt size={24} strokeWidth={1.75} aria-hidden="true" />
              </span>
              <p className="text-[length:var(--text-caption)] font-medium">
                No garment photo uploaded yet
              </p>
            </div>
          )}
        </div>

        {/* Full metadata */}
        <div className="space-y-4 min-w-0">
          <dl className="grid grid-cols-2 gap-2.5">
            <MetadataRow
              label="Category"
              value={formatCategoryLabel(item.category)}
            />
            <MetadataRow
              label="Subcategory"
              value={item.subcategory ? formatTitleCase(item.subcategory) : ''}
            />
            <MetadataRow
              label="Colour"
              value={item.color ? formatTitleCase(item.color) : ''}
            />
            <MetadataRow
              label="Fabric"
              value={item.fabric ? formatTitleCase(item.fabric) : ''}
            />
            <MetadataRow label="Size" value={item.size} />
            <MetadataRow label="Brand" value={brandName} />
          </dl>

          {seasons.length > 0 && (
            <div className="space-y-1.5">
              <p className="text-[11px] font-semibold uppercase tracking-[0.06em] text-[var(--color-text-secondary)]">
                Seasons
              </p>
              <div className="flex flex-wrap gap-1.5">
                {seasons.map((season) => (
                  <Badge key={season} variant="neutral" size="sm">
                    {formatTitleCase(season)}
                  </Badge>
                ))}
              </div>
            </div>
          )}

          {occasions.length > 0 && (
            <div className="space-y-1.5">
              <p className="text-[11px] font-semibold uppercase tracking-[0.06em] text-[var(--color-text-secondary)]">
                Occasions
              </p>
              <div className="flex flex-wrap gap-1.5">
                {occasions.map((occ) => (
                  <Badge key={occ} variant="primary" size="sm">
                    {formatTitleCase(occ)}
                  </Badge>
                ))}
              </div>
            </div>
          )}

          {custom.length > 0 && (
            <div className="space-y-1.5">
              <p className="text-[11px] font-semibold uppercase tracking-[0.06em] text-[var(--color-text-secondary)]">
                Tags
              </p>
              <div className="flex flex-wrap gap-1.5">
                {custom.map((tag) => (
                  <Badge key={tag} variant="neutral" size="sm">
                    {tag}
                  </Badge>
                ))}
              </div>
            </div>
          )}

          {item.aiDescription && (
            <div className="rounded-[var(--radius-input)] border border-[var(--color-border)] bg-[var(--color-surface)] p-3">
              <p className="text-[11px] font-semibold uppercase tracking-[0.06em] text-[var(--color-text-secondary)]">
                Notes
              </p>
              <p className="mt-1 text-[length:var(--text-small)] text-[var(--color-text-primary)]">
                {item.aiDescription}
              </p>
            </div>
          )}

          {updatedLabel && (
            <p className="text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
              Updated {updatedLabel}
            </p>
          )}
        </div>
      </div>
    </Modal>
  );
}

export default ClothingDetailModal;
