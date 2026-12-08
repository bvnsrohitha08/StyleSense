import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Plus, RefreshCw, Shirt, Sparkles } from 'lucide-react';
import Badge from '../../components/common/Badge.jsx';
import Button from '../../components/common/Button.jsx';
import Card from '../../components/common/Card.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import Modal from '../../components/common/Modal.jsx';
import Skeleton from '../../components/common/Skeleton.jsx';
import { useAuth } from '../../hooks/useAuth.js';
import { getBrandsCatalogRequest } from '../preferences/preferencesApi.js';
import AddClothing from './AddClothing.jsx';
import ClosetFilters from './ClosetFilters.jsx';
import ClothingCard from './ClothingCard.jsx';
import ClothingDetailModal from './ClothingDetailModal.jsx';
import EditClothing from './EditClothing.jsx';
import {
  deleteClosetItemRequest,
  extractClosetError,
  listClosetItemsRequest,
} from './closetApi.js';
import { formatCategoryLabel } from './closetConfig.js';

function EmptyClosetIllustration() {
  return (
    <div
      aria-hidden="true"
      className="mx-auto mb-5 flex h-20 w-20 items-center justify-center rounded-[24px] border border-[#C9CFC0] bg-[#DCE4D3]/65 text-[#55694C] shadow-[var(--shadow-xs)]"
    >
      <Shirt size={34} strokeWidth={1.6} />
    </div>
  );
}

function ClosetContent() {
  const deleteLockRef = useRef(false);

  const [items, setItems] = useState([]);
  const [brands, setBrands] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [hasLoadedOnce, setHasLoadedOnce] = useState(false);
  const [loadError, setLoadError] = useState('');
  const [actionFeedback, setActionFeedback] = useState({ variant: '', message: '' });

  // Filter state (used only when closet has >= 1 item)
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('');
  const [selectedSeason, setSelectedSeason] = useState('');
  const [selectedOccasion, setSelectedOccasion] = useState('');

  // Modal state
  const [isAddOpen, setIsAddOpen] = useState(false);
  const [detailItem, setDetailItem] = useState(null);
  const [editingItem, setEditingItem] = useState(null);
  const [deletingItem, setDeletingItem] = useState(null);
  const [isDeleting, setIsDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState('');

  const brandNameById = useMemo(() => {
    const map = new Map();
    for (const brand of brands) {
      map.set(brand.id, brand.name);
    }
    return map;
  }, [brands]);

  const fetchCloset = useCallback(async () => {
    setIsLoading(true);
    setLoadError('');

    try {
      const [closetRes, brandsRes] = await Promise.all([
        listClosetItemsRequest({ limit: 100 }),
        getBrandsCatalogRequest({ limit: 100 }).catch(() => ({ items: [] })),
      ]);
      setItems(closetRes.items);
      setBrands(brandsRes.items || []);
      setHasLoadedOnce(true);
    } catch (error) {
      setLoadError(
        extractClosetError(
          error,
          'We could not load your personal closet right now.'
        )
      );
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;

    Promise.all([
      listClosetItemsRequest({ limit: 100 }),
      getBrandsCatalogRequest({ limit: 100 }).catch(() => ({ items: [] })),
    ])
      .then(([closetRes, brandsRes]) => {
        if (!active) return;
        setItems(closetRes.items);
        setBrands(brandsRes.items || []);
        setHasLoadedOnce(true);
        setLoadError('');
      })
      .catch((error) => {
        if (!active) return;
        setLoadError(
          extractClosetError(
            error,
            'We could not load your personal closet right now.'
          )
        );
      })
      .finally(() => {
        if (active) setIsLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  const filteredItems = useMemo(() => {
    if (items.length === 0) return [];
    const q = searchQuery.trim().toLowerCase();

    return items.filter((item) => {
      if (
        selectedCategory &&
        item.category.toLowerCase() !== selectedCategory.toLowerCase()
      ) {
        return false;
      }

      const lowerTags = (item.tags || []).map((t) => t.toLowerCase());
      if (selectedSeason && !lowerTags.includes(selectedSeason.toLowerCase())) {
        return false;
      }
      if (
        selectedOccasion &&
        !lowerTags.includes(selectedOccasion.toLowerCase())
      ) {
        return false;
      }

      if (q) {
        const brandLabel = item.brandId
          ? brandNameById.get(item.brandId) || ''
          : '';
        const haystack = [
          item.name,
          item.category,
          formatCategoryLabel(item.category),
          item.subcategory,
          item.color,
          item.fabric,
          item.size,
          brandLabel,
          ...(item.tags || []),
        ]
          .filter(Boolean)
          .join(' ')
          .toLowerCase();
        if (!haystack.includes(q)) return false;
      }

      return true;
    });
  }, [
    items,
    searchQuery,
    selectedCategory,
    selectedSeason,
    selectedOccasion,
    brandNameById,
  ]);

  const categoryCount = useMemo(() => {
    const unique = new Set(
      items.map((item) => item.category?.toLowerCase()).filter(Boolean)
    );
    return unique.size;
  }, [items]);

  const handleCreated = ({ item, imageWarning, imagePending, isRetryUpdate }) => {
    if (item) {
      setItems((prev) => {
        const exists = prev.some((existing) => existing.id === item.id);
        if (exists) {
          return prev.map((existing) => (existing.id === item.id ? item : existing));
        }
        return [item, ...prev];
      });
    }
    if (imagePending) return;
    if (imageWarning) {
      setActionFeedback({
        variant: 'warning',
        message: `${item?.name || 'Item'} was saved to your closet without a photo: ${imageWarning}`,
      });
    } else if (item) {
      setActionFeedback({
        variant: 'success',
        message: isRetryUpdate
          ? `${item?.name || 'Clothing item'} updated in your closet.`
          : `${item?.name || 'Clothing item'} added to your closet.`,
      });
    }
  };

  const handleUpdated = ({ item, imageWarning, imagePending }) => {
    if (item) {
      setItems((prev) =>
        prev.map((existing) => (existing.id === item.id ? item : existing))
      );
      if (detailItem?.id === item.id) {
        setDetailItem(item);
      }
      if (editingItem?.id === item.id) {
        setEditingItem(item);
      }
    }
    if (imagePending) return;
    if (imageWarning) {
      setActionFeedback({
        variant: 'warning',
        message: `Details for ${item?.name || 'item'} were updated, but the photo change could not be completed: ${imageWarning}`,
      });
    } else if (item) {
      setActionFeedback({
        variant: 'success',
        message: `${item?.name || 'Clothing item'} updated.`,
      });
    }
  };

  const handleConfirmDelete = async () => {
    if (!deletingItem || deleteLockRef.current || isDeleting) return;
    deleteLockRef.current = true;
    setIsDeleting(true);
    setDeleteError('');

    const targetId = deletingItem.id;
    const targetName = deletingItem.name;

    try {
      await deleteClosetItemRequest(targetId);
      setItems((prev) => {
        const next = prev.filter((item) => item.id !== targetId);
        if (next.length === 0) {
          setSearchQuery('');
          setSelectedCategory('');
          setSelectedSeason('');
          setSelectedOccasion('');
        }
        return next;
      });
      if (detailItem?.id === targetId) setDetailItem(null);
      if (editingItem?.id === targetId) setEditingItem(null);
      setDeletingItem(null);
      setActionFeedback({
        variant: 'success',
        message: `"${targetName}" was removed from your closet.`,
      });
    } catch (error) {
      setDeleteError(
        extractClosetError(
          error,
          'Could not remove this item. Please try again.'
        )
      );
    } finally {
      deleteLockRef.current = false;
      setIsDeleting(false);
    }
  };

  const clearFilters = () => {
    setSearchQuery('');
    setSelectedCategory('');
    setSelectedSeason('');
    setSelectedOccasion('');
  };

  const hasSavedItems = items.length > 0;

  return (
    <div className="mx-auto w-full max-w-[1200px] min-w-0 space-y-6">
      {/* Page Header */}
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div className="min-w-0 space-y-1">
          <p className="text-[11px] sm:text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.08em] text-[var(--color-primary)]">
            PERSONAL WARDROBE
          </p>
          <h1 className="font-heading text-[1.75rem] sm:text-[length:var(--text-h1)] leading-[1.12] text-[var(--color-text-primary)]">
            My Closet
          </h1>
        </div>

        {hasSavedItems && (
          <Button
            type="button"
            variant="primary"
            size="md"
            leftIcon={<Plus size={16} />}
            onClick={() => setIsAddOpen(true)}
          >
            Add clothing item
          </Button>
        )}
      </header>

      {/* Action / Image upload feedback banner */}
      {actionFeedback.message && (
        <div className="space-y-2">
          <ErrorMessage
            variant={actionFeedback.variant === 'warning' ? 'warning' : 'success'}
            message={actionFeedback.message}
          />
        </div>
      )}

      {/* State 1: Initial Loading */}
      {isLoading && !hasLoadedOnce ? (
        <div
          aria-busy="true"
          aria-label="Loading your wardrobe"
          className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 min-[1440px]:grid-cols-5 gap-3 sm:gap-4"
        >
          {Array.from({ length: 8 }).map((_, idx) => (
            <Skeleton key={idx} variant="card" />
          ))}
        </div>
      ) : loadError && !hasSavedItems ? (
        /* State 2: Load Error separated cleanly from Empty State */
        <Card surface="surface" padding="md" bordered className="space-y-4">
          <ErrorMessage
            variant="error"
            title="Unable to load My Closet"
            message={loadError}
          />
          <div>
            <Button
              type="button"
              variant="outline"
              size="sm"
              leftIcon={<RefreshCw size={14} />}
              onClick={fetchCloset}
            >
              Try again
            </Button>
          </div>
        </Card>
      ) : !hasSavedItems ? (
        /* State 3: Mandatory Fresh User / 0-Item Empty State (no stats, filters, or dummy cards) */
        <Card
          surface="surface"
          padding="none"
          bordered
          className="mx-auto max-w-[640px] border-dashed border-[#C9CFC0] bg-[var(--color-surface-elevated)] px-6 py-12 sm:px-10 sm:py-16 text-center"
        >
          <EmptyClosetIllustration />

          <h2 className="font-heading text-[1.5rem] sm:text-[1.85rem] leading-[1.2] text-[var(--color-text-primary)]">
            Every great outfit starts with your closet.
          </h2>

          <p className="mx-auto mt-3 max-w-[46ch] text-[length:var(--text-body)] leading-[var(--leading-body)] text-[var(--color-text-secondary)]">
            Upload clothes you already own to organize your personal wardrobe, track colours and fabrics, and unlock outfit pairings tailored to what you wear.
          </p>

          <div className="mt-7 flex justify-center">
            <Button
              type="button"
              variant="primary"
              size="lg"
              leftIcon={<Plus size={18} />}
              onClick={() => setIsAddOpen(true)}
            >
              Create My Closet
            </Button>
          </div>

          <p className="mt-5 inline-flex items-center gap-1.5 text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.12em] text-[var(--color-primary)]">
            <Sparkles size={13} aria-hidden="true" />
            <span>Snap. Upload. Organize. Style.</span>
          </p>
        </Card>
      ) : (
        /* State 4: Populated Wardrobe View */
        <div className="space-y-4 sm:space-y-5">
          {/* Compact wardrobe summary strip (only shown when items exist) */}
          <div className="flex flex-wrap items-center justify-between gap-2.5 rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[#DCE4D3]/45 px-4 py-3">
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="primary" size="sm">
                {items.length} {items.length === 1 ? 'piece' : 'pieces'}
              </Badge>
              <Badge variant="neutral" size="sm">
                {categoryCount} {categoryCount === 1 ? 'category' : 'categories'}
              </Badge>
              {filteredItems.length !== items.length && (
                <span className="text-[length:var(--text-caption)] font-medium text-[var(--color-text-secondary)]">
                  Showing {filteredItems.length} of {items.length}
                </span>
              )}
            </div>

            {loadError && (
              <button
                type="button"
                onClick={fetchCloset}
                className="inline-flex items-center gap-1 text-[length:var(--text-caption)] font-semibold text-[var(--color-primary)] hover:underline cursor-pointer"
              >
                <RefreshCw size={12} aria-hidden="true" />
                <span>Refresh</span>
              </button>
            )}
          </div>

          {/* Search & filters */}
          <ClosetFilters
            searchQuery={searchQuery}
            selectedCategory={selectedCategory}
            selectedSeason={selectedSeason}
            selectedOccasion={selectedOccasion}
            onSearchChange={setSearchQuery}
            onCategoryChange={setSelectedCategory}
            onSeasonChange={setSelectedSeason}
            onOccasionChange={setSelectedOccasion}
            onClearFilters={clearFilters}
          />

          {filteredItems.length === 0 ? (
            <Card
              surface="surface"
              padding="lg"
              bordered
              className="text-center space-y-3"
            >
              <h2 className="font-heading text-[length:var(--text-h3)] text-[var(--color-text-primary)]">
                No pieces match these filters
              </h2>
              <p className="mx-auto max-w-[44ch] text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
                Try adjusting your search or clearing active category, season, or occasion filters.
              </p>
              <div className="pt-1">
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={clearFilters}
                >
                  Clear filters
                </Button>
              </div>
            </Card>
          ) : (
            <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 min-[1440px]:grid-cols-5 gap-3 sm:gap-4">
              {filteredItems.map((item) => (
                <ClothingCard
                  key={item.id}
                  item={item}
                  onSelect={(selected) => setDetailItem(selected)}
                  onEdit={(target) => setEditingItem(target)}
                  onDelete={(target) => {
                    setDeleteError('');
                    setDeletingItem(target);
                  }}
                />
              ))}
            </div>
          )}
        </div>
      )}

      {/* Add Clothing Modal */}
      <AddClothing
        isOpen={isAddOpen}
        onClose={() => setIsAddOpen(false)}
        brands={brands}
        onCreated={handleCreated}
      />

      {/* Detail Modal */}
      <ClothingDetailModal
        item={detailItem}
        isOpen={Boolean(detailItem)}
        onClose={() => setDetailItem(null)}
        brandName={
          detailItem?.brandId ? brandNameById.get(detailItem.brandId) || '' : ''
        }
        onEdit={(target) => {
          setDetailItem(null);
          setEditingItem(target);
        }}
        onDelete={(target) => {
          setDeleteError('');
          setDeletingItem(target);
        }}
      />

      {/* Edit Clothing Modal */}
      <EditClothing
        item={editingItem}
        isOpen={Boolean(editingItem)}
        onClose={() => setEditingItem(null)}
        brands={brands}
        onUpdated={handleUpdated}
      />

      {/* Delete Confirmation Modal */}
      <Modal
        isOpen={Boolean(deletingItem)}
        onClose={() => {
          if (!isDeleting) {
            setDeletingItem(null);
            setDeleteError('');
          }
        }}
        title={deletingItem ? `Delete "${deletingItem.name}"?` : 'Delete item?'}
        description="This removes the clothing piece from your personal closet."
        size="sm"
        closeOnOverlay={!isDeleting}
        closeOnEscape={!isDeleting}
        footer={
          <>
            <Button
              type="button"
              variant="outline"
              disabled={isDeleting}
              onClick={() => {
                setDeletingItem(null);
                setDeleteError('');
              }}
            >
              Cancel
            </Button>
            <Button
              type="button"
              variant="danger"
              isLoading={isDeleting}
              disabled={isDeleting}
              onClick={handleConfirmDelete}
            >
              {isDeleting ? 'Deleting...' : 'Delete item'}
            </Button>
          </>
        }
      >
        <div className="space-y-3">
          <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
            You can always upload this garment again later if you change your mind.
          </p>
          {deleteError && (
            <ErrorMessage variant="error" message={deleteError} />
          )}
        </div>
      </Modal>
    </div>
  );
}

function Closet() {
  const { user } = useAuth();
  const userKey = user?.id ?? user?.email ?? 'anonymous';
  return <ClosetContent key={userKey} />;
}

export default Closet;
