import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Compass,
  Eye,
  Heart,
  Layers,
  RefreshCw,
  Shirt,
  ShoppingBag,
  SlidersHorizontal,
  Sparkles,
  Wallet,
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
  formatCurrencyValue,
  getUserPreferencesBundleRequest,
  toMinorUnits,
} from '../preferences/preferencesApi.js';
import { formatBudgetRangeLabel } from '../preferences/preferencesConfig.js';
import { listRecommendations } from '../recommendations/recommendationApi.js';
import { getStyleDnaRequest } from '../styleDNA/styleDNAApi.js';
import ExploreStores from './ExploreStores.jsx';
import ProductCard, { ProductDetailModal } from './ProductCard.jsx';
import ShopTheOutfit from './ShopTheOutfit.jsx';
import ShoppingConceptCard from './ShoppingConceptCard.jsx';
import ShoppingFilters from './ShoppingFilters.jsx';
import Wishlist from './Wishlist.jsx';
import {
  addToWishlist,
  buildClosetCategoryCounts,
  buildConceptKey,
  discoverMultiStoreShopping,
  evaluateProductPersonalization,
  listCatalogBrands,
  listCatalogProducts,
  listSavedShoppingConcepts,
  listWishlistItems,
  planShopping,
  recommendShopping,
  removeFromWishlist,
  removeSavedShoppingConcept,
  saveShoppingConcept,
  updateSavedShoppingConcept,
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
  const [savedConcepts, setSavedConcepts] = useState([]);
  const [conceptNoteDrafts, setConceptNoteDrafts] = useState({});
  const [busyConceptIds, setBusyConceptIds] = useState({});
  const [savingConceptKey, setSavingConceptKey] = useState('');
  const [brands, setBrands] = useState([]);
  const [closetItems, setClosetItems] = useState([]);
  const [savedOutfits, setSavedOutfits] = useState([]);
  const [styleDna, setStyleDna] = useState(null);
  const [preferences, setPreferences] = useState(null);

  const [planLoading, setPlanLoading] = useState(true);
  const [planError, setPlanError] = useState('');
  const [planData, setPlanData] = useState(null);
  const [planMode, setPlanMode] = useState('comprehensive');
  const [planBudgetMajor, setPlanBudgetMajor] = useState('');
  const [planPlatform, setPlanPlatform] = useState('all');

  const [outfitSelectedIds, setOutfitSelectedIds] = useState([]);
  const [outfitSelectedId, setOutfitSelectedId] = useState('');
  const [outfitOccasion, setOutfitOccasion] = useState('');
  const [outfitBudgetMajor, setOutfitBudgetMajor] = useState('');
  const [outfitPlatform, setOutfitPlatform] = useState('all');
  const [outfitPlanLoading, setOutfitPlanLoading] = useState(false);
  const [outfitPlanError, setOutfitPlanError] = useState('');
  const [outfitPlanData, setOutfitPlanData] = useState(null);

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
  const planInFlightRef = useRef(false);
  const planInitRef = useRef(false);
  const discoveryInFlightRef = useRef(false);
  const discoveryInitRef = useRef(false);
  const isMountedRef = useRef(true);

  const fetchShoppingPlan = useCallback(
    async ({ force = false, modeOverride, budgetMajorOverride, platformOverride } = {}) => {
      if (planInFlightRef.current) return;
      if (!force && planInitRef.current) return;
      planInitRef.current = true;
      planInFlightRef.current = true;
      setPlanLoading(true);
      setPlanError('');

      const activeMode = modeOverride ?? planMode;
      const activeBudget = budgetMajorOverride !== undefined ? budgetMajorOverride : planBudgetMajor;
      const activePlatform = platformOverride ?? planPlatform;

      try {
        const res = await planShopping({
          mode: activeMode,
          total_budget: activeBudget !== '' ? toMinorUnits(activeBudget) : null,
          platform: activePlatform,
          max_concepts: 6,
        });
        if (isMountedRef.current) {
          setPlanData(res);
        }
      } catch (err) {
        if (isMountedRef.current) {
          setPlanError(err.message || 'Could not generate personalized wardrobe plan.');
        }
      } finally {
        planInFlightRef.current = false;
        if (isMountedRef.current) {
          setPlanLoading(false);
        }
      }
    },
    [planBudgetMajor, planMode, planPlatform]
  );

  const handleToggleOutfitGarment = (itemId) => {
    setOutfitSelectedId('');
    setOutfitSelectedIds((prev) =>
      prev.includes(itemId) ? prev.filter((id) => id !== itemId) : [...prev, itemId].slice(0, 12)
    );
  };

  const handleSelectSavedOutfit = (rawOutfitId) => {
    setOutfitSelectedId(rawOutfitId);
    if (!rawOutfitId) return;
    const found = savedOutfits.find((o) => String(o.id) === String(rawOutfitId));
    if (found) {
      if (found.occasion) setOutfitOccasion(found.occasion);
      const itemIds = (found.items || [])
        .map((it) => it.clothing_item_id || it.id)
        .filter((id) => Number.isInteger(id) && id >= 1);
      if (itemIds.length > 0) setOutfitSelectedIds(itemIds);
    }
  };

  const handleGenerateOutfitPlan = async () => {
    if (outfitPlanLoading) return;
    setOutfitPlanLoading(true);
    setOutfitPlanError('');
    try {
      const res = await planShopping({
        mode: 'shop_the_outfit',
        selected_clothing_item_ids: outfitSelectedIds,
        outfit_id: outfitSelectedId ? Number(outfitSelectedId) : null,
        occasion: outfitOccasion || null,
        total_budget: outfitBudgetMajor !== '' ? toMinorUnits(outfitBudgetMajor) : null,
        platform: outfitPlatform,
        max_concepts: 5,
      });
      if (isMountedRef.current) {
        setOutfitPlanData(res);
      }
    } catch (err) {
      if (isMountedRef.current) {
        setOutfitPlanError(err.message || 'Could not find complementary outfit pieces.');
      }
    } finally {
      if (isMountedRef.current) {
        setOutfitPlanLoading(false);
      }
    }
  };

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
    try {
      const res = await recommendShopping({ max_recommendations: 6 });
      setRecData(res);
    } catch {
      // Keep existing recommendations or fallback quietly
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
        .catch(() => {})
        .finally(() => {
          recInFlightRef.current = false;
          if (isMountedRef.current) setRecLoading(false);
        });
    }

    if (!planInitRef.current && !planInFlightRef.current) {
      planInitRef.current = true;
      planInFlightRef.current = true;
      planShopping({ mode: 'comprehensive', max_concepts: 6 })
        .then((res) => {
          if (isMountedRef.current) setPlanData(res);
        })
        .catch((err) => {
          if (isMountedRef.current) {
            setPlanError(err.message || 'Could not generate personalized wardrobe plan.');
          }
        })
        .finally(() => {
          planInFlightRef.current = false;
          if (isMountedRef.current) setPlanLoading(false);
        });
    }

    Promise.allSettled([
      listCatalogProducts({ include_demo: false, limit: 60 }),
      listWishlistItems({ limit: 60 }),
      listSavedShoppingConcepts({ limit: 60 }),
      listCatalogBrands(),
      listClosetItemsRequest({ limit: 100 }),
      listRecommendations({ saved_only: true, limit: 20 }),
      getStyleDnaRequest(),
      getUserPreferencesBundleRequest(),
    ]).then(([catalogRes, wishlistRes, conceptsRes, brandsRes, closetRes, outfitsRes, dnaRes, prefsRes]) => {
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

      if (conceptsRes.status === 'fulfilled') {
        setSavedConcepts(conceptsRes.value.items);
        const cDrafts = {};
        for (const entry of conceptsRes.value.items) {
          cDrafts[entry.id] = entry.notes || '';
        }
        setConceptNoteDrafts(cDrafts);
      }
      setLoading(false);

      if (brandsRes.status === 'fulfilled') setBrands(brandsRes.value);
      if (closetRes.status === 'fulfilled') {
        setClosetItems(Array.isArray(closetRes.value?.items) ? closetRes.value.items : []);
      }
      if (outfitsRes.status === 'fulfilled') {
        setSavedOutfits(Array.isArray(outfitsRes.value?.items) ? outfitsRes.value.items : []);
      }
      if (dnaRes.status === 'fulfilled') setStyleDna(dnaRes.value);
      if (prefsRes.status === 'fulfilled') {
        setPreferences(prefsRes.value);
        if (prefsRes.value?.budgetMaxRupees) {
          setPlanBudgetMajor((prev) => prev || String(prefsRes.value.budgetMaxRupees));
        }
      }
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

  const savedConceptKeys = useMemo(
    () => new Set(savedConcepts.map((c) => c.concept_key || buildConceptKey(c.title, c.category))),
    [savedConcepts]
  );

  const handleSaveConcept = async (concept) => {
    const cKey = buildConceptKey(concept?.title, concept?.category);
    if (!cKey || savedConceptKeys.has(cKey) || savingConceptKey === cKey) return;
    setSavingConceptKey(cKey);
    setError('');
    setSuccess('');
    try {
      const saved = await saveShoppingConcept({
        title: concept.title,
        category: concept.category,
        priority: concept.priority,
        suggested_colors: concept.suggested_colors,
        occasions: concept.occasions,
        rationale: concept.reason || concept.rationale,
        search_keywords: concept.search_keywords,
        suggested_budget_min: concept.suggested_budget_min,
        suggested_budget_max: concept.suggested_budget_max,
        compatible_item_ids: concept.compatible_item_ids,
      });
      setSavedConcepts((prev) => [
        saved,
        ...prev.filter((item) => item.id !== saved.id),
      ]);
      setConceptNoteDrafts((prev) => ({ ...prev, [saved.id]: saved.notes || '' }));
      setSuccess(`Saved concept idea "${saved.title}" to Wishlist.`);
    } catch (err) {
      setError(err.message || 'Could not save shopping concept.');
    } finally {
      setSavingConceptKey('');
    }
  };

  const handleSaveConceptNote = async (conceptId) => {
    if (busyConceptIds[conceptId]) return;
    setBusyConceptIds((prev) => ({ ...prev, [conceptId]: true }));
    setError('');
    setSuccess('');
    try {
      const updated = await updateSavedShoppingConcept(
        conceptId,
        conceptNoteDrafts[conceptId] ?? ''
      );
      setSavedConcepts((prev) =>
        prev.map((item) => (item.id === conceptId ? updated : item))
      );
      setSuccess('Saved idea note updated.');
    } catch (err) {
      setError(err.message || 'Could not update saved idea note.');
    } finally {
      setBusyConceptIds((prev) => {
        const next = { ...prev };
        delete next[conceptId];
        return next;
      });
    }
  };

  const handleRemoveConcept = async (conceptId) => {
    if (busyConceptIds[conceptId]) return;
    setBusyConceptIds((prev) => ({ ...prev, [conceptId]: true }));
    setError('');
    setSuccess('');
    try {
      await removeSavedShoppingConcept(conceptId);
      setSavedConcepts((prev) => prev.filter((item) => item.id !== conceptId));
      setSuccess('Removed saved shopping idea.');
    } catch (err) {
      setError(err.message || 'Could not remove saved idea.');
    } finally {
      setBusyConceptIds((prev) => {
        const next = { ...prev };
        delete next[conceptId];
        return next;
      });
    }
  };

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
            aria-selected={activeTab === 'shop_outfit'}
            variant={activeTab === 'shop_outfit' ? 'primary' : 'outline'}
            size="sm"
            onClick={() => handleSelectTab('shop_outfit')}
            leftIcon={<Layers size={14} />}
          >
            Shop the Outfit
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
            Wishlist ({wishlist.length + savedConcepts.length})
          </Button>
          {(products.length > 0 || includeDemo) && (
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
          )}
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
        <section aria-label="Intelligent Wardrobe Shopping Plan" className="space-y-5">
          {/* Planning Mode & Smart Budget Bar */}
          <Card surface="surface" padding="none" bordered className="border-[#C9CFC0] bg-[#F5F3EA]/70 p-4 sm:p-5 space-y-3.5">
            <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <div className="min-w-0 space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <h2 className="font-heading text-[length:var(--text-h2)] leading-tight text-[var(--color-text-primary)]">
                    Intelligent Shopping Planner
                  </h2>
                  {planData && (
                    <Badge
                      variant={planData.generation_mode === 'ai' ? 'primary' : 'neutral'}
                      size="sm"
                      icon={<Sparkles size={10} />}
                    >
                      {planData.generation_mode === 'ai' ? 'AI Planned' : 'Rule-Based Plan'}
                    </Badge>
                  )}
                </div>
                <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
                  {planData?.summary ||
                    'Personalized wardrobe gap analysis, duplicate protection, capsule versatility, and INR budget planning.'}
                </p>
              </div>

              <div className="flex flex-wrap gap-1.5 shrink-0">
                {[
                  { id: 'comprehensive', label: 'All Priorities' },
                  { id: 'gap_analysis', label: 'Wardrobe Gaps' },
                  { id: 'capsule', label: 'Capsule Picks' },
                ].map((opt) => (
                  <Button
                    key={opt.id}
                    type="button"
                    size="sm"
                    variant={planMode === opt.id ? 'primary' : 'outline'}
                    onClick={() => {
                      setPlanMode(opt.id);
                      fetchShoppingPlan({ force: true, modeOverride: opt.id });
                    }}
                  >
                    {opt.label}
                  </Button>
                ))}
              </div>
            </div>

            {/* Smart Budget Planner Form */}
            <form
              onSubmit={(e) => {
                e.preventDefault();
                fetchShoppingPlan({ force: true });
              }}
              className="flex flex-col gap-2.5 border-t border-[var(--color-border)] pt-3 sm:flex-row sm:items-end"
            >
              <label className="block min-w-0 flex-1 space-y-1">
                <span className="inline-flex items-center gap-1 text-[12px] font-medium text-[var(--color-text-primary)]">
                  <Wallet size={13} className="text-[#55694C]" aria-hidden="true" />
                  <span>Total Shopping Budget (INR, Optional)</span>
                </span>
                <input
                  id="smart-plan-budget"
                  type="number"
                  min="0"
                  value={planBudgetMajor}
                  disabled={planLoading}
                  onChange={(e) => setPlanBudgetMajor(e.target.value)}
                  placeholder="Enter total INR budget (e.g. 6000)"
                  className="min-h-[40px] w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3 py-1.5 text-[length:var(--text-small)] text-[var(--color-text-primary)]"
                />
              </label>

              <label className="block min-w-0 sm:w-[165px] space-y-1">
                <span className="text-[12px] font-medium text-[var(--color-text-primary)]">
                  Store Links
                </span>
                <select
                  id="smart-plan-platform"
                  value={planPlatform}
                  disabled={planLoading}
                  onChange={(e) => setPlanPlatform(e.target.value)}
                  className="min-h-[40px] w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3 py-1.5 text-[length:var(--text-small)] text-[var(--color-text-primary)]"
                >
                  <option value="all">All Stores</option>
                  <option value="amazon_india">Amazon India</option>
                  <option value="myntra">Myntra</option>
                  <option value="ajio">AJIO</option>
                </select>
              </label>

              <div className="flex flex-wrap gap-2">
                <Button
                  type="submit"
                  size="sm"
                  variant="primary"
                  loading={planLoading}
                  disabled={planLoading}
                  leftIcon={<RefreshCw size={13} />}
                >
                  Apply Plan
                </Button>
                {planBudgetMajor !== '' && (
                  <Button
                    type="button"
                    size="sm"
                    variant="ghost"
                    disabled={planLoading}
                    onClick={() => {
                      setPlanBudgetMajor('');
                      fetchShoppingPlan({ force: true, budgetMajorOverride: '' });
                    }}
                  >
                    Clear Budget
                  </Button>
                )}
              </div>
            </form>

            {/* Real Wardrobe Stats, Identified Gaps, and Budget Allocation Summary */}
            {planData?.wardrobe_stats && (
              <div className="grid grid-cols-1 gap-3 border-t border-[var(--color-border)] pt-3 md:grid-cols-2">
                <div className="space-y-1.5 rounded-[var(--radius-sm)] border border-[var(--color-border)] bg-[var(--color-surface-elevated)] p-3">
                  <div className="flex flex-wrap items-center justify-between gap-1">
                    <span className="text-[11px] font-semibold uppercase tracking-[0.06em] text-[#55694C]">
                      Wardrobe Gap Analysis
                    </span>
                    <Badge variant="neutral" size="sm">
                      {planData.wardrobe_stats.total_active_items} active {planData.wardrobe_stats.total_active_items === 1 ? 'item' : 'items'}
                    </Badge>
                  </div>
                  <p className="text-[12px] text-[var(--color-text-secondary)]">
                    {planData.wardrobe_stats.sufficiency_note}
                  </p>
                  {Array.isArray(planData.identified_gaps) && planData.identified_gaps.length > 0 && (
                    <div className="flex flex-wrap gap-1.5 pt-1">
                      {planData.identified_gaps.map((g) => (
                        <span
                          key={g.category}
                          title={g.reason}
                          className="inline-flex items-center rounded-full border border-[#B9C5AE] bg-[#DCE4D3]/60 px-2.5 py-0.5 text-[11px] font-medium text-[#2E3C27] capitalize"
                        >
                          {g.category} ({g.priority})
                        </span>
                      ))}
                    </div>
                  )}
                </div>

                <div className="space-y-1.5 rounded-[var(--radius-sm)] border border-[var(--color-border)] bg-[var(--color-surface-elevated)] p-3">
                  <span className="text-[11px] font-semibold uppercase tracking-[0.06em] text-[#55694C]">
                    Smart Budget Planner
                  </span>
                  {planData.budget_summary?.has_budget ? (
                    <div className="space-y-1">
                      <p className="text-[13px] font-semibold text-[var(--color-text-primary)]">
                        Total: {formatCurrencyValue(planData.budget_summary.total_budget, planData.budget_summary.currency)} · Allocated:{' '}
                        {formatCurrencyValue(planData.budget_summary.total_allocated, planData.budget_summary.currency)} · Remaining:{' '}
                        {formatCurrencyValue(planData.budget_summary.remaining_budget, planData.budget_summary.currency)}
                      </p>
                      <p className="text-[11.5px] text-[var(--color-text-secondary)]">
                        {planData.budget_summary.note}
                      </p>
                    </div>
                  ) : (
                    <p className="text-[12px] text-[var(--color-text-secondary)]">
                      {planData.budget_summary?.note ||
                        'Enter an optional INR total budget above to split allocations across priority concepts.'}
                    </p>
                  )}
                </div>
              </div>
            )}
          </Card>

          {planError && (
            <ErrorMessage
              variant="info"
              title="Shopping planner notice"
              message={planError}
              onDismiss={() => setPlanError('')}
            />
          )}

          {planLoading ? (
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3" aria-busy="true">
              <Skeleton variant="card" />
              <Skeleton variant="card" />
              <Skeleton variant="card" />
            </div>
          ) : Array.isArray(planData?.concepts) && planData.concepts.length > 0 ? (
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {planData.concepts.map((concept) => {
                const cKey = buildConceptKey(concept.title, concept.category);
                return (
                  <ShoppingConceptCard
                    key={concept.concept_id}
                    concept={concept}
                    isSaved={savedConceptKeys.has(cKey)}
                    isSaving={savingConceptKey === cKey}
                    onSaveConcept={handleSaveConcept}
                    activePlatform={planPlatform}
                  />
                );
              })}
            </div>
          ) : (
            <EmptyState
              icon={<Sparkles size={24} />}
              title="Ready to build your personalized shopping plan"
              description="Generate wardrobe gap ideas, duplicate checks, and store search links tailored to your Style DNA."
              primaryAction={{
                label: 'Generate Shopping Plan',
                onClick: () => fetchShoppingPlan({ force: true }),
              }}
            />
          )}

          {/* Optional Authorized Catalog Product Picks (shown only when authorized catalog items exist) */}
          {Array.isArray(recData?.recommendations) && recData.recommendations.length > 0 && (
            <div className="space-y-3 border-t border-[var(--color-border)] pt-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="font-heading text-[length:var(--text-h3)] text-[var(--color-text-primary)]">
                  Authorized Catalog Picks
                </h3>
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  loading={recLoading}
                  onClick={() => fetchPersonalizedPicks({ force: true })}
                >
                  Refresh Catalog Picks
                </Button>
              </div>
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
            </div>
          )}
        </section>
      )}

      {activeTab === 'shop_outfit' && (
        <ShopTheOutfit
          closetItems={closetItems}
          savedOutfits={savedOutfits}
          selectedItemIds={outfitSelectedIds}
          selectedOutfitId={outfitSelectedId}
          occasion={outfitOccasion}
          budgetMajor={outfitBudgetMajor}
          platform={outfitPlatform}
          planData={outfitPlanData}
          loading={outfitPlanLoading}
          error={outfitPlanError}
          savedConceptKeys={savedConceptKeys}
          savingConceptKey={savingConceptKey}
          onToggleItem={handleToggleOutfitGarment}
          onSelectOutfit={handleSelectSavedOutfit}
          onOccasionChange={setOutfitOccasion}
          onBudgetChange={setOutfitBudgetMajor}
          onPlatformChange={setOutfitPlatform}
          onGenerate={handleGenerateOutfitPlan}
          onSaveConcept={handleSaveConcept}
        />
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
          savedConceptKeys={savedConceptKeys}
          savingConceptKey={savingConceptKey}
          onSaveConcept={handleSaveConcept}
        />
      )}

      {activeTab === 'wishlist' && (
        <Wishlist
          items={wishlist}
          savedConcepts={savedConcepts}
          conceptNoteDrafts={conceptNoteDrafts}
          busyConceptIds={busyConceptIds}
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
          onConceptNoteDraftChange={(conceptId, val) =>
            setConceptNoteDrafts((prev) => ({ ...prev, [conceptId]: val }))
          }
          onSaveConceptNote={handleSaveConceptNote}
          onRemoveConcept={handleRemoveConcept}
          onBrowseCatalog={products.length > 0 ? () => setActiveTab('catalog') : null}
          onExploreStores={() => setActiveTab('explore')}
          onExplorePlan={() => setActiveTab('for_you')}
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
