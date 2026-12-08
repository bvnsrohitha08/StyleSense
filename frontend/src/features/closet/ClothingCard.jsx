import { useEffect, useRef, useState } from 'react';
import { Eye, MoreVertical, Pencil, Shirt, Trash2 } from 'lucide-react';
import { formatCategoryLabel } from './closetConfig.js';
import { useAuthorizedClosetImage } from './useAuthorizedClosetImage.js';

function ClothingCard({ item, onSelect, onEdit, onDelete }) {
  const [menuOpen, setMenuOpen] = useState(false);
  const [failedRenderUrl, setFailedRenderUrl] = useState('');
  const menuContainerRef = useRef(null);

  const { resolvedUrl, isLoading: imageLoading, hasError } =
    useAuthorizedClosetImage(item?.id, item?.imageUrl, item?.updatedAt);

  useEffect(() => {
    if (!menuOpen) return undefined;

    const handlePointerDown = (event) => {
      if (
        menuContainerRef.current &&
        !menuContainerRef.current.contains(event.target)
      ) {
        setMenuOpen(false);
      }
    };

    const handleEscape = (event) => {
      if (event.key === 'Escape') {
        setMenuOpen(false);
      }
    };

    document.addEventListener('mousedown', handlePointerDown);
    document.addEventListener('keydown', handleEscape);
    return () => {
      document.removeEventListener('mousedown', handlePointerDown);
      document.removeEventListener('keydown', handleEscape);
    };
  }, [menuOpen]);

  const showImage =
    Boolean(resolvedUrl) && !hasError && failedRenderUrl !== resolvedUrl;
  const categoryLabel = formatCategoryLabel(item?.category);

  return (
    <article className="group relative flex flex-col rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-surface-elevated)] shadow-[var(--shadow-xs)] transition-[border-color,box-shadow] duration-[var(--duration-fast)] hover:border-[var(--color-border-strong)] hover:shadow-[var(--shadow-sm)]">
      {/* Clickable image + summary surface */}
      <button
        type="button"
        onClick={() => onSelect?.(item)}
        className="flex flex-1 flex-col text-left focus:outline-none focus-visible:ring-4 focus-visible:ring-[rgba(88,107,77,0.3)] rounded-[var(--radius-card)] cursor-pointer"
        aria-label={`View details for ${item?.name || 'clothing item'}`}
      >
        <div className="flex w-full items-center justify-center overflow-hidden rounded-t-[var(--radius-card)] border-b border-[var(--color-border)] bg-[#F5F3EA] p-2 h-[120px] min-[360px]:h-[140px] md:h-[150px] lg:h-[160px] xl:h-[170px] min-[1440px]:h-[180px]">
          {showImage ? (
            <img
              src={resolvedUrl}
              alt={item.name || 'Wardrobe piece'}
              loading="lazy"
              onError={() => setFailedRenderUrl(resolvedUrl || '')}
              className="h-full w-full object-contain transition-transform duration-300 group-hover:scale-[1.02]"
            />
          ) : imageLoading ? (
            <div
              aria-hidden="true"
              className="skeleton-pulse h-full w-full rounded-[var(--radius-sm)] bg-[var(--color-accent-subtle)]"
            />
          ) : (
            <div className="flex flex-col items-center justify-center gap-1.5 text-[var(--color-text-secondary)]">
              <span className="inline-flex h-10 w-10 items-center justify-center rounded-full bg-[var(--color-accent)]/60 text-[var(--color-primary)]">
                <Shirt size={20} strokeWidth={1.75} aria-hidden="true" />
              </span>
              <span className="text-[11px] font-medium tracking-[0.02em] text-[var(--color-text-secondary)]">
                No photo yet
              </span>
            </div>
          )}
        </div>

        <div className="flex flex-col gap-0.5 px-3 py-2.5 pr-10 min-w-0">
          <h3 className="truncate text-[length:var(--text-small)] font-semibold text-[var(--color-text-primary)]">
            {item?.name || 'Untitled piece'}
          </h3>
          <p className="truncate text-[length:var(--text-caption)] font-medium text-[var(--color-text-secondary)]">
            {categoryLabel}
          </p>
        </div>
      </button>

      {/* Compact action menu */}
      <div
        ref={menuContainerRef}
        className="absolute bottom-2 right-1.5 z-10"
      >
        <button
          type="button"
          aria-haspopup="menu"
          aria-expanded={menuOpen}
          aria-label={`Actions for ${item?.name || 'item'}`}
          onClick={(event) => {
            event.stopPropagation();
            setMenuOpen((prev) => !prev);
          }}
          className="inline-flex h-9 w-9 items-center justify-center rounded-[var(--radius-btn)] text-[var(--color-text-secondary)] hover:bg-[var(--color-accent)]/50 hover:text-[var(--color-text-primary)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)] cursor-pointer"
        >
          <MoreVertical size={16} aria-hidden="true" />
        </button>

        {menuOpen && (
          <div
            role="menu"
            aria-label="Clothing item actions"
            className="absolute bottom-10 right-0 z-20 w-40 rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-surface-elevated)] p-1 shadow-[var(--shadow-md)]"
          >
            <button
              type="button"
              role="menuitem"
              onClick={() => {
                setMenuOpen(false);
                onSelect?.(item);
              }}
              className="flex w-full min-h-[36px] items-center gap-2 rounded-[var(--radius-sm)] px-2.5 py-1.5 text-left text-[length:var(--text-small)] text-[var(--color-text-primary)] hover:bg-[var(--color-accent)]/40 cursor-pointer"
            >
              <Eye size={14} aria-hidden="true" />
              <span>View details</span>
            </button>

            <button
              type="button"
              role="menuitem"
              onClick={() => {
                setMenuOpen(false);
                onEdit?.(item);
              }}
              className="flex w-full min-h-[36px] items-center gap-2 rounded-[var(--radius-sm)] px-2.5 py-1.5 text-left text-[length:var(--text-small)] text-[var(--color-text-primary)] hover:bg-[var(--color-accent)]/40 cursor-pointer"
            >
              <Pencil size={14} aria-hidden="true" />
              <span>Edit item</span>
            </button>

            <button
              type="button"
              role="menuitem"
              onClick={() => {
                setMenuOpen(false);
                onDelete?.(item);
              }}
              className="flex w-full min-h-[36px] items-center gap-2 rounded-[var(--radius-sm)] px-2.5 py-1.5 text-left text-[length:var(--text-small)] text-[var(--color-error)] hover:bg-[var(--color-error-bg)] cursor-pointer"
            >
              <Trash2 size={14} aria-hidden="true" />
              <span>Delete</span>
            </button>
          </div>
        )}
      </div>
    </article>
  );
}

export default ClothingCard;
