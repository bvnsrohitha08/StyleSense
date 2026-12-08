import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Compass,
  Eye,
  Heart,
  RefreshCw,
  Shirt,
  ShoppingBag,
  SlidersHorizontal,
  Sparkles,
} from 'lucide-react';
import Badge from '../../components/common/Badge.jsx';
import Button from '../../components/common/Button.jsx';
import Card from '../../components/common/Card.jsx';
import EmptyState from '../../components/common/EmptyState.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import Skeleton from '../../components/common/Skeleton.jsx';
import { useAuth } from '../../hooks/useAuth.js';
import { ROUTES } from '../../utils/constants.js';
import { listClosetItemsRequest } from '../closet/closetApi.js';
import {
  getUserPreferencesBundleRequest,
  toMinorUnits,
} from '../preferences/preferencesApi.js';
import { formatBudgetRangeLabel } from '../preferences/preferencesConfig.js';
import { getStyleDnaRequest } from '../styleDNA/styleDNAApi.js';
import ExploreStores from './ExploreStores.jsx';
import ProductCard, { ProductDetailModal } from './ProductCard.jsx';
import ShoppingFilters from './ShoppingFilters.jsx';
import Wishlist from './Wishlist.jsx';
import {
  addToWishlist,
  buildClosetCategoryCounts,
  discoverMultiStoreShopping,
  evaluateProductPersonalization,
  listCatalogBrands,
  listCatalogProducts,
  listWishlistItems,
  recommendShopping,
  removeFromWishlist,
  updateWishlistItem,
  updateWishlistStatus,
} from './shoppingApi.js';

const IS_PROD_BUILD = Boolean(import.meta.env.PROD);

function ShoppingContent() {
  const [activeTab, setActiveTab] = useState('for_you');
  const [loading, setLoading] = useState(true);
  const [contextLoading, setContextLoading] = useState(true);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const [products, setProducts] = useState([]);
  const [wishlist, setWishlist] = useState([]);
  const [brands, setBrands] = useState([]);
  const [closetItems, setClosetItems] = useState([]);
  const [styleDna, setStyleDna] = useState(null);
  const [preferences, setPreferences] = useState(null);

  const [searchFilter, setSearchFilter] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');
  const [brandFilter, setBrandFilter] = useState('');
  const [colorFilter, setColorFilter] = useState('');
  const [aestheticFilter, setAestheticFilter] = useState('');
  const [minPriceMajor, setMinPriceMajor] = useState('');
  const [maxPriceMajor, setMaxPriceMajor] = useState('');
  const [sortBy, setSortBy] = useState('relevance');
  const [includeDemo, setIncludeDemo] = useState(false);

  const [recLoading, setRecLoading] = useState(true);
  const [recError, setRecError] = useState('');
  const [recData, setRecData] = useState(null);

  const [discoveryFilters, setDiscoveryFilters] = useState({
    searchDescription: '',
    category: '',
    occasion: '',
    color: '',
    aesthetic: '',
    minBudgetMajor: '',
    maxBudgetMajor: '',
    platform: 'all',
  });
  const [discoveryLoading, setDiscoveryLoading] = useState(false);
  const [discoveryError, setDiscoveryError] = useState('');
  const [discoveryData, setDiscoveryData] = useState(null);

  const [wishlistStatusFilter, setWishlistStatusFilter] = useState('');
  const [wishlistCategoryFilter, setWishlistCategoryFilter] = useState('');
  const [noteDrafts, setNoteDrafts] = useState({});
  const [busyProductIds, setBusyProductIds] = useState({});
  const [detailProduct, setDetailProduct] = useState(null);

  const fetchSeqRef = useRef(0);
  const recInFlightRef = useRef(false);
  const recInitRef = useRef(false);
  const discoveryInFlightRef = useRef(false);
  const discoveryInitRef = useRef(false);
  const isMountedRef = useRef(true);

  const triggerDiscovery = useCallback(
    async ({ force = false, filters: customFilters } = {}) => {
      if (discoveryInFlightRef.current) return;
      if (!force && discoveryInitRef.current) return;
      discoveryInitRef.current = true;
      discoveryInFlightRef.current = true;
      setDiscoveryLoading(true);
      setDiscoveryError('');

      const activeFilters = customFilters || discoveryFilters;
      try {
        const res = await discoverMultiStoreShopping({
          category: activeFilters.category,
          occasion: activeFilters.occasion,
          color: activeFilters.color,
          aesthetic: activeFilters.aesthetic,
          budget_min: toMinorUnits(activeFilters.minBudgetMajor),
          budget_max: toMinorUnits(activeFilters.maxBudgetMajor),
          platform: activeFilters.platform,
          search_description: activeFilters.searchDescription,
          max_suggestions: 5,
        });
        if (isMountedRef.current) {
          setDiscoveryData(res);
        }
      } catch (err) {
        if (isMountedRef.current) {
          setDiscoveryError(
            err.message || 'Could not generate multi-store discovery suggestions.'
          );
        }
      } finally {
        discoveryInFlightRef.current = false;
        if (isMountedRef.current) {
          setDiscoveryLoading(false);
        }
      }
    },
    [discoveryFilters]
  );

  const handleResetDiscoveryFilters = () => {
    const emptyFilters = {
      searchDescription: '',
      category: '',
      occasion: '',
      color: '',
      aesthetic: '',
      minBudgetMajor: '',
      maxBudgetMajor: '',
      platform: 'all',
    };
    setDiscoveryFilters(emptyFilters);
    triggerDiscovery({ force: true, filters: emptyFilters });
  };

  const handleSelectTab = (nextTab) => {
    setActiveTab(nextTab);
    if (nextTab === 'explore' && !discoveryInitRef.current) {
      triggerDiscovery({ force: false });
    }
  };

  const fetchPersonalizedPicks = useCallback(async ({ force = false } = {}) => {
    if (recInFlightRef.current) return;
    if (!force && recInitRef.current) return;
    recInitRef.current = true;
    recInFlightRef.current = true;
    setRecLoading(true);
    setRecError('');
    try {
      const res = await recommendShopping({ max_recommendations: 6 });
      setRecData(res);
    } catch (err) {
      setRecError(err.message || 'Could not load personalized recommendations.');
    } finally {
      recInFlightRef.current = false;
      setRecLoading(false);
    }
  }, []);

  const fetchCatalogAndWishlist = useCallback(
    async (overrides = {}) => {
      const seq = ++fetchSeqRef.current;
      setLoading(true);
      setError('');

      const nextSearch = overrides.search !== undefined ? overrides.search : searchFilter;
      const nextCategory =
        overrides.category !== undefined ? overrides.category : categoryFilter;
      const nextBrand = overrides.brandId !== undefined ? overrides.brandId : brandFilter;
      const nextColor = overrides.color !== undefined ? overrides.color : colorFilter;
      const nextAesthetic =
        overrides.aesthetic !== undefined ? overrides.aesthetic : aestheticFilter;
      const nextMinMajor =
        overrides.minPriceMajor !== undefined ? overrides.minPriceMajor : minPriceMajor;
      const nextMaxMajor =
        overrides.maxPriceMajor !== undefined ? overrides.maxPriceMajor : maxPriceMajor;
      const nextIncludeDemo = IS_PROD_BUILD
        ? false
        : overrides.includeDemo !== undefined
          ? overrides.includeDemo
          : includeDemo;

      try {
        const [catalogRes, wishlistRes] = await Promise.all([
          listCatalogProducts({
            search: nextSearch,
            category: nextCategory,
            brand_id: nextBrand || null,
            color: nextColor,
            aesthetic: nextAesthetic,
            min_price: toMinorUnits(nextMinMajor),
            max_price: toMinorUnits(nextMaxMajor),
            currency: 'INR',
            include_demo: nextIncludeDemo,
            limit: 60,
          }),
          listWishlistItems({ limit: 60 }),
        ]);

        if (seq !== fetchSeqRef.current) return;
        setProducts(catalogRes.items);
        setWishlist(wishlistRes.items);
        const drafts = {};
        for (const entry of wishlistRes.items) {
          drafts[entry.product_id] = entry.notes || '';
        }
        setNoteDrafts(drafts);
      } catch (err) {
        if (seq === fetchSeqRef.current) {
          setError(err.message || 'Unable to load shopping catalog.');
        }
      } finally {
        if (seq === fetchSeqRef.current) {
          setLoading(false);
        }
      }
    },
    [
      aestheticFilter,
      brandFilter,
      categoryFilter,
      colorFilter,
      includeDemo,
      maxPriceMajor,
      minPriceMajor,
      searchFilter,
    ]
  );

  useEffect(() => {
    let active = true;
    isMountedRef.current = true;
    const seq = ++fetchSeqRef.current;

    if (!recInitRef.current && !recInFlightRef.current) {
      recInitRef.current = true;
      recInFlightRef.current = true;
      recommendShopping({ max_recommendations: 6 })
        .then((res) => {
          if (isMountedRef.current) setRecData(res);
        })
        .catch((err) => {
          if (isMountedRef.current) {
            setRecError(err.message || 'Could not load personalized recommendations.');
          }
        })
        .finally(() => {
          recInFlightRef.current = false;
          if (isMountedRef.current) setRecLoading(false);
        });
    }

    Promise.allSettled([
      listCatalogProducts({ include_demo: false, limit: 60 }),
      listWishlistItems({ limit: 60 }),
      listCatalogBrands(),
      listClosetItemsRequest({ limit: 100 }),
      getStyleDnaRequest(),
      getUserPreferencesBundleRequest(),
    ]).then(([catalogRes, wishlistRes, brandsRes, closetRes, dnaRes, prefsRes]) => {
      if (!active || seq !== fetchSeqRef.current) return;

      if (catalogRes.status === 'fulfilled') {
        setProducts(catalogRes.value.items);
      } else {
        setError(catalogRes.reason?.message || 'Unable to load shopping catalog.');
      }

      if (wishlistRes.status === 'fulfilled') {
        setWishlist(wishlistRes.value.items);
        const drafts = {};
        for (const entry of wishlistRes.value.items) {
          drafts[entry.product_id] = entry.notes || '';
        }
        setNoteDrafts(drafts);
      }
      setLoading(false);

      if (brandsRes.status === 'fulfilled') setBrands(brandsRes.value);
      if (closetRes.status === 'fulfilled') {
        setClosetItems(Array.isArray(closetRes.value?.items) ? closetRes.value.items : []);
      }
      if (dnaRes.status === 'fulfilled') setStyleDna(dnaRes.value);
      if (prefsRes.status === 'fulfilled') setPreferences(prefsRes.value);
      setContextLoading(false);
    });

    return () => {
      active = false;
      isMountedRef.current = false;
    };
  }, []);

  const brandMap = useMemo(() => {
    const map = {};
    for (const b of brands) {
      map[b.id] = b.name;
    }
    return map;
  }, [brands]);

  const wishlistProductIds = useMemo(
    () => new Set(wishlist.map((item) => item.product_id)),
    [wishlist]
  );

  const preferredBrandIds = useMemo(
    () => new Set((preferences?.brands || []).map((b) => Number(b.id))),
    [preferences]
  );

  const closetCategoryCounts = useMemo(
    () => (contextLoading ? null : buildClosetCategoryCounts(closetItems)),
    [closetItems, contextLoading]
  );

  const personalizationInput = useMemo(
    () => ({
      preferredBrandIds,
      budgetMinPaise:
        preferences?.budgetMinRupees !== null && preferences?.budgetMinRupees !== undefined
          ? toMinorUnits(preferences.budgetMinRupees)
          : null,
      budgetMaxPaise:
        preferences?.budgetMaxRupees !== null && preferences?.budgetMaxRupees !== undefined
          ? toMinorUnits(preferences.budgetMaxRupees)
          : null,
      preferredColors: Array.isArray(styleDna?.preferredColors)
        ? styleDna.preferredColors
        : [],
      userAesthetics: Array.isArray(styleDna?.aesthetics)
        ? styleDna.aesthetics.map((a) => a?.name || a).filter(Boolean)
        : [],
      closetCategoryCounts,
    }),
    [closetCategoryCounts, preferences, preferredBrandIds, styleDna]
  );

  const annotatedProducts = useMemo(() => {
    const enriched = products.map((product) => ({
      product,
      alignment: evaluateProductPersonalization(product, personalizationInput),
    }));

    return [...enriched].sort((a, b) => {
      if (sortBy === 'price_asc') {
        const pa = typeof a.product.price === 'number' ? a.product.price : Number.MAX_SAFE_INTEGER;
        const pb = typeof b.product.price === 'number' ? b.product.price : Number.MAX_SAFE_INTEGER;
        return pa - pb || a.product.name.localeCompare(b.product.name);
      }
      if (sortBy === 'price_desc') {
        const pa = typeof a.product.price === 'number' ? a.product.price : -1;
        const pb = typeof b.product.price === 'number' ? b.product.price : -1;
        return pb - pa || a.product.name.localeCompare(b.product.name);
      }
      if (sortBy === 'relevance') {
        if (b.alignment.score !== a.alignment.score) {
          return b.alignment.score - a.alignment.score;
        }
      }
      return a.product.name.localeCompare(b.product.name);
    });
  }, [personalizationInput, products, sortBy]);

  const setProductBusy = (productId, busy) => {
    setBusyProductIds((prev) => {
      if (busy) return { ...prev, [productId]: true };
      const next = { ...prev };
      delete next[productId];
      return next;
    });
  };

  const handleAddToWishlist = async (productId) => {
    if (busyProductIds[productId] || wishlistProductIds.has(productId)) return;
    setProductBusy(productId, true);
    setError('');
    setSuccess('');
    try {
      const added = await addToWishlist({ product_id: productId });
      setWishlist((prev) => [added, ...prev]);
      setNoteDrafts((prev) => ({ ...prev, [productId]: added.notes || '' }));
      setSuccess(`Saved "${added.name}" to your wishlist.`);
    } catch (err) {
      setError(err.message || 'Could not add item to wishlist.');
    } finally {
      setProductBusy(productId, false);
    }
  };

  const handleToggleStatus = async (item) => {
    if (busyProductIds[item.product_id]) return;
    setProductBusy(item.product_id, true);
    setError('');
    setSuccess('');
    const nextStatus = item.status === 'purchased' ? 'pending' : 'purchased';
    try {
      const updated = await updateWishlistStatus(item.product_id, nextStatus);
      setWishlist((prev) =>
        prev.map((entry) =>
          entry.product_id === item.product_id ? updated : entry
        )
      );
      setSuccess(`Marked "${item.name}" as ${nextStatus}.`);
    } catch (err) {
      setError(err.message || 'Could not update purchase status.');
    } finally {
      setProductBusy(item.product_id, false);
    }
  };

  const handleSaveNotes = async (productId) => {
    if (busyProductIds[productId]) return;
    setProductBusy(productId, true);
    setError('');
    setSuccess('');
    try {
      const updated = await updateWishlistItem(productId, {
        notes: noteDrafts[productId]?.trim() || null,
      });
      setWishlist((prev) =>
        prev.map((entry) => (entry.product_id === productId ? updated : entry))
      );
      setSuccess('Wishlist note saved.');
    } catch (err) {
      setError(err.message || 'Could not update wishlist notes.');
    } finally {
      setProductBusy(productId, false);
    }
  };

  const handleRemoveWishlist = async (productId) => {
    if (busyProductIds[productId]) return;
    setProductBusy(productId, true);
    setError('');
    setSuccess('');
    try {
      await removeFromWishlist(productId);
      setWishlist((prev) => prev.filter((item) => item.product_id !== productId));
      setSuccess('Removed item from wishlist.');
    } catch (err) {
      setError(err.message || 'Could not remove item from wishlist.');
    } finally {
      setProductBusy(productId, false);
    }
  };

  const handleApplyFilters = (event) => {
    event?.preventDefault?.();
    fetchCatalogAndWishlist();
  };

  const handleResetFilters = () => {
    setSearchFilter('');
    setCategoryFilter('');
    setBrandFilter('');
    setColorFilter('');
    setAestheticFilter('');
    setMinPriceMajor('');
    setMaxPriceMajor('');
    setSortBy('relevance');
    fetchCatalogAndWishlist({
      search: '',
      category: '',
      brandId: '',
      color: '',
      aesthetic: '',
      minPriceMajor: '',
      maxPriceMajor: '',
    });
  };

  const handleToggleDemo = (checked) => {
    if (IS_PROD_BUILD) return;
    setIncludeDemo(checked);
    fetchCatalogAndWishlist({ includeDemo: checked });
  };

  const handleApplyUserBudget = () => {
    const nextMin =
      preferences?.budgetMinRupees !== null && preferences?.budgetMinRupees !== undefined
        ? String(preferences.budgetMinRupees)
        : '';
    const nextMax =
      preferences?.budgetMaxRupees !== null && preferences?.budgetMaxRupees !== undefined
        ? String(preferences.budgetMaxRupees)
        : '';
    setMinPriceMajor(nextMin);
    setMaxPriceMajor(nextMax);
    fetchCatalogAndWishlist({
      minPriceMajor: nextMin,
      maxPriceMajor: nextMax,
    });
  };

  const hasActiveFilter = Boolean(
    searchFilter ||
      categoryFilter ||
      brandFilter ||
      colorFilter ||
      aestheticFilter ||
      minPriceMajor ||
      maxPriceMajor
  );
  const budgetLabel = formatBudgetRangeLabel(
    preferences?.budgetMinRupees,
    preferences?.budgetMaxRupees
  );
  const alignedCount = annotatedProducts.filter((entry) => entry.alignment.isAligned).length;
  const missingCategories = closetCategoryCounts
    ? Object.entries(closetCategoryCounts)
        .filter(([, count]) => count === 0)
        .map(([cat]) => cat)
    : [];

  return (
    <div className="mx-auto w-full max-w-[1200px] min-w-0 space-y-5 sm:space-y-6">
      {/* Editorial Header */}
      <header className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div className="min-w-0 space-y-1.5">
          <p className="text-[11px] sm:text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.08em] text-[var(--color-primary)]">
            CURATED WARDROBE ADDITIONS
          </p>
          <h1 className="font-heading text-[1.75rem] sm:text-[length:var(--text-h1)] leading-[1.12] text-[var(--color-text-primary)]">
            Shopping Recommendations
          </h1>
          <p className="max-w-[62ch] text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
            Discover pieces that complement your wardrobe and personal style.
          </p>
        </div>

        <div className="flex flex-wrap gap-1.5 sm:gap-2 shrink-0" role="tablist" aria-label="Shopping views">
          <Button
            type="button"
            role="tab"
            aria-selected={activeTab === 'for_you'}
            variant={activeTab === 'for_you' ? 'primary' : 'outline'}
            size="sm"
            onClick={() => handleSelectTab('for_you')}
            leftIcon={<Sparkles size={14} />}
          >
            For You
          </Button>
          <Button
            type="button"
            role="tab"
            aria-selected={activeTab === 'catalog'}
            variant={activeTab === 'catalog' ? 'primary' : 'outline'}
            size="sm"
            onClick={() => handleSelectTab('catalog')}
            leftIcon={<ShoppingBag size={14} />}
          >
            Browse Catalog ({products.length})
          </Button>
          <Button
            type="button"
            role="tab"
            aria-selected={activeTab === 'explore'}
            variant={activeTab === 'explore' ? 'primary' : 'outline'}
            size="sm"
            onClick={() => handleSelectTab('explore')}
            leftIcon={<Compass size={14} />}
          >
            Explore Stores
          </Button>
          <Button
            type="button"
            role="tab"
            aria-selected={activeTab === 'wishlist'}
            variant={activeTab === 'wishlist' ? 'primary' : 'outline'}
            size="sm"
            onClick={() => handleSelectTab('wishlist')}
            leftIcon={<Heart size={14} />}
          >
            Wishlist ({wishlist.length})
          </Button>
        </div>
      </header>

      {/* Personalization & Wardrobe Alignment Summary */}
      <Card
        surface="surface"
        padding="none"
        bordered
        className="border-[#C9CFC0] bg-[#DCE4D3]/45 px-4 py-3.5 sm:px-5"
      >
        <div className="flex flex-col gap-2.5 sm:flex-row sm:items-center sm:justify-between">
          <div className="min-w-0 space-y-1">
            <div className="flex flex-wrap items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.08em] text-[#55694C]">
              <Sparkles size={13} aria-hidden="true" />
              <span>Profile &amp; Wardrobe Context</span>
              {alignedCount > 0 && (
                <Badge variant="success" size="sm">
                  {alignedCount} profile-aligned
                </Badge>
              )}
            </div>

            <div className="flex flex-wrap items-center gap-1.5 text-[12px]">
              <Link
                to={ROUTES.CLOSET}
                className="inline-flex items-center gap-1 rounded-full border border-[#B9C5AE] bg-[var(--color-surface-elevated)] px-2.5 py-0.5 font-medium text-[var(--color-text-primary)] no-underline hover:bg-[var(--color-bg)]"
              >
                <Shirt size={12} className="text-[#55694C]" aria-hidden="true" />
                <span>
                  {contextLoading
                    ? 'Loading closet...'
                    : `${closetItems.length} closet ${closetItems.length === 1 ? 'item' : 'items'}`}
                </span>
              </Link>

              {budgetLabel && (
                <button
                  type="button"
                  onClick={handleApplyUserBudget}
                  className="inline-flex items-center gap-1 rounded-full border border-[#B9C5AE] bg-[var(--color-surface-elevated)] px-2.5 py-0.5 font-medium text-[var(--color-primary)] hover:bg-[var(--color-bg)]"
                  title="Filter catalog to your saved INR budget"
                >
                  <SlidersHorizontal size={11} aria-hidden="true" />
                  <span>Budget: {budgetLabel} (Apply)</span>
                </button>
              )}

              {(preferences?.brands || []).length > 0 && (
                <span className="inline-flex items-center rounded-full border border-[#B9C5AE] bg-[var(--color-surface-elevated)] px-2.5 py-0.5 font-medium text-[var(--color-text-primary)]">
                  Brands:{' '}
                  {preferences.brands
                    .slice(0, 2)
                    .map((b) => b.name)
                    .join(', ')}
                </span>
              )}

              {missingCategories.length > 0 && (
                <span className="inline-flex items-center rounded-full border border-dashed border-[#A4B494] bg-[var(--color-surface-elevated)]/80 px-2.5 py-0.5 font-medium text-[#55694C]">
                  0 closet pieces in: {missingCategories.slice(0, 3).join(', ')}
                </span>
              )}
            </div>
          </div>

          <Link
            to={ROUTES.PREFERENCES}
            className="inline-flex shrink-0 items-center text-[12px] font-semibold text-[#55694C] no-underline hover:underline"
          >
            Update budget &amp; brands
          </Link>
        </div>
      </Card>

      {/* Feedback & Retry Banners */}
      {error && (
        <div className="space-y-2">
          <ErrorMessage
            variant="error"
            title="Shopping request failed"
            message={error}
            onDismiss={() => setError('')}
          />
          <div className="flex justify-end">
            <Button
              type="button"
              size="sm"
              variant="outline"
              leftIcon={<RefreshCw size={14} />}
              onClick={() => fetchCatalogAndWishlist()}
            >
              Retry
            </Button>
          </div>
        </div>
      )}

      {success && (
        <ErrorMessage
          variant="success"
          title="Updated"
          message={success}
          onDismiss={() => setSuccess('')}
        />
      )}

      {activeTab === 'for_you' && (
        <section aria-label="Recommended for Your Wardrobe" className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="min-w-0 space-y-0.5">
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="font-heading text-[length:var(--text-h3)] text-[var(--color-text-primary)]">
                  Recommended for Your Wardrobe
                </h2>
                {recData && (
                  <Badge
                    variant={recData.generation_mode === 'ai' ? 'primary' : 'neutral'}
                    size="sm"
                    icon={<Sparkles size={10} />}
                  >
                    {recData.generation_mode === 'ai' ? 'AI Curated' : 'Rule-Based Match'}
                  </Badge>
                )}
              </div>
              <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
                {recData?.generation_mode === 'rule_based_fallback'
                  ? 'Matched using your saved Style DNA, budget, and closet gaps while AI stylist is temporarily busy.'
                  : 'Ranked against your closet inventory, aesthetics, palette, and budget.'}
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <Button
                type="button"
                size="sm"
                variant="ghost"
                leftIcon={<Compass size={13} />}
                onClick={() => handleSelectTab('explore')}
              >
                Explore Stores
              </Button>
              <Button
                type="button"
                size="sm"
                variant="outline"
                loading={recLoading}
                disabled={recLoading}
                leftIcon={<RefreshCw size={13} />}
                onClick={() => fetchPersonalizedPicks({ force: true })}
              >
                Refresh Picks
              </Button>
            </div>
          </div>

          {recLoading ? (
            <div
              className="grid grid-cols-2 gap-3 sm:gap-4 md:grid-cols-3"
              aria-busy="true"
              aria-label="Loading personalized shopping picks"
            >
              {[1, 2, 3].map((slot) => (
                <Skeleton key={slot} variant="card" />
              ))}
            </div>
          ) : recError ? (
            <ErrorMessage
              variant="info"
              title="Personalized picks unavailable"
              message={recError}
              onDismiss={() => setRecError('')}
            />
          ) : Array.isArray(recData?.recommendations) && recData.recommendations.length > 0 ? (
            <div className="grid grid-cols-2 gap-3 sm:gap-4 md:grid-cols-3">
              {recData.recommendations.slice(0, 6).map((entry) => (
                <ProductCard
                  key={`rec-${entry.product.id}`}
                  product={entry.product}
                  brandName={
                    entry.product.brand_name ||
                    (entry.product.brand_id ? brandMap[entry.product.brand_id] : '')
                  }
                  recommendationMeta={entry}
                  inWishlist={wishlistProductIds.has(entry.product.id)}
                  isAdding={Boolean(busyProductIds[entry.product.id])}
                  onAddToWishlist={handleAddToWishlist}
                  onOpenDetail={setDetailProduct}
                />
              ))}
            </div>
          ) : (
            <EmptyState
              icon={<Sparkles size={24} />}
              title="No catalog picks available right now"
              description="Direct brand catalog items are currently suppressed pending merchant permission. Use Explore Stores to discover personalized outfit ideas across Amazon India, Myntra, and AJIO."
              primaryAction={{
                label: products.length > 0 ? 'Browse Catalog' : 'Explore Stores',
                onClick: () => handleSelectTab(products.length > 0 ? 'catalog' : 'explore'),
              }}
            />
          )}
        </section>
      )}

      {activeTab === 'catalog' && (
        <>

          <ShoppingFilters
            search={searchFilter}
            category={categoryFilter}
            brandId={brandFilter}
            color={colorFilter}
            aesthetic={aestheticFilter}
            minPriceMajor={minPriceMajor}
            maxPriceMajor={maxPriceMajor}
            sortBy={sortBy}
            includeDemo={includeDemo}
            showDemoToggle={!IS_PROD_BUILD}
            brands={brands}
            loading={loading}
            onSearchChange={setSearchFilter}
            onCategoryChange={setCategoryFilter}
            onBrandChange={setBrandFilter}
            onColorChange={setColorFilter}
            onAestheticChange={setAestheticFilter}
            onMinPriceChange={setMinPriceMajor}
            onMaxPriceChange={setMaxPriceMajor}
            onSortChange={setSortBy}
            onToggleDemo={handleToggleDemo}
            onApply={handleApplyFilters}
            onReset={handleResetFilters}
          />

          {!IS_PROD_BUILD && includeDemo && products.some((p) => p.is_demonstration) && (
            <ErrorMessage
              variant="info"
              title="Demonstration catalog preview active"
              message="Items labeled Demo Catalog come from development seed records (example.com) rather than merchant feed records. Wishlist actions still persist to your account."
            />
          )}

          {loading ? (
            <div
              className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4"
              aria-busy="true"
              aria-label="Loading catalog products"
            >
              {[1, 2, 3, 4].map((slot) => (
                <Skeleton key={slot} variant="card" />
              ))}
            </div>
          ) : annotatedProducts.length === 0 ? (
            hasActiveFilter ? (
              <EmptyState
                icon={<ShoppingBag size={24} />}
                title="No matching products found"
                description="Try broadening your search keywords, category, brand, or INR price limits."
                primaryAction={{
                  label: 'Reset Filters',
                  onClick: handleResetFilters,
                }}
              />
            ) : (
              <EmptyState
                icon={<ShoppingBag size={24} />}
                title="No curated catalog listings available yet"
                description={
                  IS_PROD_BUILD
                    ? 'Curated catalog inventory is temporarily unavailable. Check back shortly.'
                    : 'Curated external merchant catalog feeds have not been imported yet. You can preview the seeded demonstration catalog items in development mode to test filtering and wishlist saving.'
                }
                primaryAction={
                  IS_PROD_BUILD
                    ? undefined
                    : {
                        label: 'Preview Demonstration Catalog',
                        icon: <Eye size={16} />,
                        onClick: () => handleToggleDemo(true),
                      }
                }
              />
            )
          ) : (
            <section aria-label="Shopping catalog">
              <div className="grid grid-cols-2 gap-3 sm:gap-4 md:grid-cols-3 lg:grid-cols-4">
                {annotatedProducts.map(({ product, alignment }) => (
                  <ProductCard
                    key={product.id}
                    product={product}
                    brandName={product.brand_id ? brandMap[product.brand_id] : ''}
                    alignment={alignment}
                    inWishlist={wishlistProductIds.has(product.id)}
                    isAdding={Boolean(busyProductIds[product.id])}
                    onAddToWishlist={handleAddToWishlist}
                    onOpenDetail={setDetailProduct}
                  />
                ))}
              </div>
            </section>
          )}
        </>
      )}

      {activeTab === 'explore' && (
        <ExploreStores
          filters={discoveryFilters}
          onFiltersChange={setDiscoveryFilters}
          discoveryData={discoveryData}
          loading={discoveryLoading}
          error={discoveryError}
          onDismissError={() => setDiscoveryError('')}
          onGenerate={triggerDiscovery}
          onResetFilters={handleResetDiscoveryFilters}
        />
      )}

      {activeTab === 'wishlist' && (
        <Wishlist
          items={wishlist}
          brandMap={brandMap}
          noteDrafts={noteDrafts}
          statusFilter={wishlistStatusFilter}
          categoryFilter={wishlistCategoryFilter}
          loading={loading}
          busyIds={busyProductIds}
          onStatusFilterChange={setWishlistStatusFilter}
          onCategoryFilterChange={setWishlistCategoryFilter}
          onNoteDraftChange={(productId, val) =>
            setNoteDrafts((prev) => ({ ...prev, [productId]: val }))
          }
          onSaveNotes={handleSaveNotes}
          onToggleStatus={handleToggleStatus}
          onRemove={handleRemoveWishlist}
          onBrowseCatalog={() => setActiveTab('catalog')}
        />
      )}

      {/* Product Detail Modal */}
      <ProductDetailModal
        product={detailProduct}
        brandName={
          detailProduct?.brand_id ? brandMap[detailProduct.brand_id] : ''
        }
        alignment={
          detailProduct
            ? evaluateProductPersonalization(detailProduct, personalizationInput)
            : null
        }
        inWishlist={Boolean(detailProduct && wishlistProductIds.has(detailProduct.id))}
        isBusy={Boolean(detailProduct && busyProductIds[detailProduct.id])}
        isOpen={Boolean(detailProduct)}
        onClose={() => setDetailProduct(null)}
        onAddToWishlist={handleAddToWishlist}
        onRemoveFromWishlist={handleRemoveWishlist}
      />
    </div>
  );
}

function Shopping() {
  const { user } = useAuth();
  const userKey = user?.id ?? user?.email ?? 'anonymous';
  return <ShoppingContent key={userKey} />;
}

export default Shopping;
