import { apiClient, extractApiError, isMockApiMode } from '../../services/api.js';
import { formatCurrencyValue, listBrands } from '../preferences/preferencesApi.js';

export const PRODUCT_CATEGORIES = [
  { value: '', label: 'All categories' },
  { value: 'top', label: 'Tops & Shirts' },
  { value: 'bottom', label: 'Bottoms & Trousers' },
  { value: 'outerwear', label: 'Outerwear & Blazers' },
  { value: 'footwear', label: 'Footwear' },
  { value: 'ethnic', label: 'Ethnic & Kurtas' },
  { value: 'activewear', label: 'Activewear' },
  { value: 'accessory', label: 'Accessories & Bags' },
];

export const MERCHANT_PLATFORM_OPTIONS = [
  { value: 'all', label: 'All Stores' },
  { value: 'amazon_india', label: 'Amazon India' },
  { value: 'myntra', label: 'Myntra' },
  { value: 'ajio', label: 'AJIO' },
];

export const APPROVED_MERCHANT_DOMAINS = new Set([
  'www.amazon.in',
  'www.myntra.com',
  'www.ajio.com',
]);

export function isApprovedMerchantUrl(rawUrl, expectedDomain = '') {
  if (typeof rawUrl !== 'string' || !rawUrl.trim()) return false;
  try {
    const parsed = new URL(rawUrl.trim());
    if (parsed.protocol !== 'https:') return false;
    const host = parsed.hostname.toLowerCase();
    if (!APPROVED_MERCHANT_DOMAINS.has(host)) return false;
    if (expectedDomain && host !== expectedDomain.toLowerCase()) return false;
    return true;
  } catch {
    return false;
  }
}

export const AESTHETIC_FILTER_OPTIONS = [
  'Minimalist',
  'Classic',
  'Smart Casual',
  'Casual',
  'Old Money',
  'Streetwear',
  'Contemporary',
  'Formal',
  'Athleisure',
  'Bohemian',
  'Vintage',
  'Y2K',
];

export function formatVerifiedDate(isoValue) {
  if (!isoValue) return '';
  const parsed = new Date(isoValue);
  if (Number.isNaN(parsed.getTime())) return '';
  return parsed.toLocaleDateString('en-IN', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  });
}

export function getProductSourceBadge(product) {
  const isDemo = Boolean(
    product?.is_demonstration ||
      product?.source === 'demo_catalog' ||
      product?.freshness_status === 'demonstration'
  );
  if (isDemo) {
    return { label: 'Demo', variant: 'warning' };
  }
  if (product?.freshness_status === 'stale') {
    return { label: 'Stale Snapshot', variant: 'warning' };
  }
  if (product?.freshness_status === 'unavailable') {
    return { label: 'Unavailable', variant: 'neutral' };
  }
  if (
    product?.source === 'curated_catalog' ||
    product?.freshness_status === 'curated_snapshot'
  ) {
    return { label: 'Catalog Snapshot', variant: 'neutral' };
  }
  if (product?.is_verified) {
    return { label: 'Merchant Feed', variant: 'neutral' };
  }
  return { label: 'Catalog', variant: 'neutral' };
}

export function formatAvailabilityLabel(availability) {
  if (availability === 'in_stock') return 'In Stock';
  if (availability === 'out_of_stock') return 'Out of Stock';
  return '';
}

export const SORT_OPTIONS = [
  { value: 'relevance', label: 'Best Profile Match' },
  { value: 'name_asc', label: 'Name (A–Z)' },
  { value: 'price_asc', label: 'Price: Low to High' },
  { value: 'price_desc', label: 'Price: High to Low' },
];

export const WISHLIST_STATUS_FILTERS = [
  { value: '', label: 'All saved' },
  { value: 'pending', label: 'Pending' },
  { value: 'purchased', label: 'Purchased' },
];

function normalizeCollection(data) {
  if (Array.isArray(data)) {
    return { items: data, count: data.length, limit: data.length, offset: 0 };
  }
  const items = Array.isArray(data?.items) ? data.items : [];
  return {
    items,
    count: typeof data?.count === 'number' ? data.count : items.length,
    limit: typeof data?.limit === 'number' ? data.limit : items.length,
    offset: typeof data?.offset === 'number' ? data.offset : 0,
  };
}

export function isSafeExternalUrl(url) {
  if (typeof url !== 'string' || !url.trim()) return false;
  try {
    const parsed = new URL(url.trim());
    return parsed.protocol === 'https:' || parsed.protocol === 'http:';
  } catch {
    return false;
  }
}

export function formatProductPrice(
  price,
  currency = 'INR',
  priceMax = null,
  pricePrecision = null
) {
  if (price === null || price === undefined || Number.isNaN(Number(price))) {
    return 'Price not listed';
  }
  const formattedMin = formatCurrencyValue(price, currency);
  const precision = typeof pricePrecision === 'string' ? pricePrecision.trim().toLowerCase() : '';
  const hasRangeUpper =
    typeof priceMax === 'number' && !Number.isNaN(priceMax) && priceMax > Number(price);

  if (precision === 'range' && hasRangeUpper) {
    return `${formattedMin} – ${formatCurrencyValue(priceMax, currency)}`;
  }
  if (precision === 'starting_from' || (precision === 'range' && !hasRangeUpper)) {
    return `From ${formattedMin}`;
  }
  return formattedMin;
}

export function formatCategoryLabel(category) {
  if (typeof category !== 'string' || !category.trim()) return 'Apparel';
  return category
    .trim()
    .replace(/[_-]+/g, ' ')
    .replace(/\b\w/g, (ch) => ch.toUpperCase());
}

function normalizeCategoryBucket(category) {
  const clean = typeof category === 'string' ? category.trim().toLowerCase() : '';
  if (!clean) return '';
  if (['tops', 'shirt', 'shirts', 'tshirt', 'blouse'].includes(clean)) return 'top';
  if (['bottoms', 'pants', 'trousers', 'jeans', 'skirt'].includes(clean)) return 'bottom';
  if (['accessories', 'bag', 'bags', 'scarf'].includes(clean)) return 'accessory';
  if (['shoes', 'sneakers', 'loafers'].includes(clean)) return 'footwear';
  return clean;
}

export function buildClosetCategoryCounts(closetItems = []) {
  const counts = {
    top: 0,
    bottom: 0,
    outerwear: 0,
    footwear: 0,
    ethnic: 0,
    activewear: 0,
    accessory: 0,
  };
  for (const item of closetItems) {
    const bucket = normalizeCategoryBucket(item?.category);
    if (bucket) {
      counts[bucket] = (counts[bucket] || 0) + 1;
    }
  }
  return counts;
}

export function evaluateProductPersonalization(
  product,
  {
    preferredBrandIds = new Set(),
    budgetMinPaise = null,
    budgetMaxPaise = null,
    preferredColors = [],
    userAesthetics = [],
    closetCategoryCounts = null,
  } = {}
) {
  const reasons = [];
  let score = 0;

  if (product?.brand_id && preferredBrandIds.has(Number(product.brand_id))) {
    reasons.push('Preferred brand');
    score += 3;
  }

  if (
    typeof product?.price === 'number' &&
    typeof budgetMaxPaise === 'number' &&
    budgetMaxPaise > 0 &&
    product.price <= budgetMaxPaise &&
    (budgetMinPaise === null || product.price >= budgetMinPaise)
  ) {
    reasons.push('Within budget');
    score += 2;
  }

  const bucket = normalizeCategoryBucket(product?.category);
  if (
    closetCategoryCounts &&
    bucket &&
    closetCategoryCounts[bucket] === 0
  ) {
    const label = bucket.charAt(0).toUpperCase() + bucket.slice(1);
    reasons.push(`Missing: ${label}`);
    score += 2;
  }

  const productAesthetics = Array.isArray(product?.aesthetic_tags)
    ? product.aesthetic_tags.map((tag) => String(tag).trim().toLowerCase())
    : [];
  const matchedAesthetic = userAesthetics.find((name) =>
    productAesthetics.includes(String(name || '').trim().toLowerCase())
  );
  if (matchedAesthetic) {
    reasons.push(`${matchedAesthetic} fit`);
    score += 2;
  }

  const searchable = `${product?.color || ''} ${product?.name || ''} ${product?.description || ''}`.toLowerCase();
  const matchedColor = preferredColors.find((color) => {
    const c = String(color || '').trim().toLowerCase();
    return c && new RegExp(`\\b${c.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\b`).test(searchable);
  });
  if (matchedColor) {
    reasons.push(`Color: ${matchedColor}`);
    score += 1;
  }

  return {
    isAligned: score > 0,
    score,
    reasons,
  };
}

export async function listCatalogProducts(filters = {}) {
  try {
    const cleanParams = {};
    if (typeof filters.search === 'string' && filters.search.trim()) {
      cleanParams.search = filters.search.trim().slice(0, 200);
    }
    if (typeof filters.category === 'string' && filters.category.trim()) {
      cleanParams.category = filters.category.trim().slice(0, 100);
    }
    if (typeof filters.color === 'string' && filters.color.trim()) {
      cleanParams.color = filters.color.trim().slice(0, 60);
    }
    if (typeof filters.aesthetic === 'string' && filters.aesthetic.trim()) {
      cleanParams.aesthetic = filters.aesthetic.trim().slice(0, 100);
    }
    if (filters.brand_id !== '' && filters.brand_id !== null && filters.brand_id !== undefined) {
      const parsedBrand = Number(filters.brand_id);
      if (Number.isInteger(parsedBrand) && parsedBrand >= 1) {
        cleanParams.brand_id = parsedBrand;
      }
    }
    if (typeof filters.merchant === 'string' && filters.merchant.trim()) {
      cleanParams.merchant = filters.merchant.trim().toLowerCase().slice(0, 80);
    }
    const hasMin =
      filters.min_price !== '' && filters.min_price !== null && filters.min_price !== undefined;
    const hasMax =
      filters.max_price !== '' && filters.max_price !== null && filters.max_price !== undefined;
    if (hasMin) cleanParams.min_price = Number(filters.min_price);
    if (hasMax) cleanParams.max_price = Number(filters.max_price);
    // Backend requires explicit currency whenever min_price or max_price is supplied
    if (hasMin || hasMax) {
      cleanParams.currency = (filters.currency || 'INR').toUpperCase();
    } else if (filters.currency) {
      cleanParams.currency = String(filters.currency).toUpperCase();
    }
    if (typeof filters.include_demo === 'boolean') {
      cleanParams.include_demo = filters.include_demo;
    }
    cleanParams.limit = Math.min(100, Math.max(1, Number(filters.limit || 50)));
    if (typeof filters.offset === 'number' && filters.offset >= 0) {
      cleanParams.offset = filters.offset;
    }

    const response = await apiClient.get('/products', { params: cleanParams });
    return normalizeCollection(response.data);
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to load shopping catalog.'), {
      cause: error,
    });
  }
}

export async function listCatalogBrands() {
  try {
    const res = await listBrands({ limit: 100 });
    return Array.isArray(res?.items) ? res.items : [];
  } catch {
    return [];
  }
}

export async function listWishlistItems(params = {}) {
  try {
    const path = isMockApiMode() ? '/wishlist' : '/shopping';
    const cleanParams = Object.fromEntries(
      Object.entries(params).filter(
        ([, val]) => val !== '' && val !== null && val !== undefined
      )
    );
    const response = await apiClient.get(path, { params: cleanParams });
    return normalizeCollection(response.data);
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to load shopping wishlist.'), {
      cause: error,
    });
  }
}

export async function addToWishlist({ product_id, notes = null, status = 'pending' }) {
  try {
    const path = isMockApiMode() ? '/wishlist' : '/shopping';
    const cleanNotes =
      typeof notes === 'string' && notes.trim() ? notes.trim().slice(0, 2000) : null;
    const response = await apiClient.post(path, {
      product_id: Number(product_id),
      notes: cleanNotes,
      status: status === 'purchased' ? 'purchased' : 'pending',
    });
    return response.data;
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to add product to wishlist.'), {
      cause: error,
    });
  }
}

export async function updateWishlistItem(productId, payload) {
  if (isMockApiMode()) {
    throw new Error('Updating wishlist notes is only supported on the production backend.');
  }
  try {
    const response = await apiClient.patch(`/shopping/${productId}`, payload);
    return response.data;
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to update wishlist item.'), {
      cause: error,
    });
  }
}

export async function updateWishlistStatus(productId, status) {
  if (isMockApiMode()) {
    throw new Error(
      'Toggling purchase status is only supported on the production backend.'
    );
  }
  try {
    const response = await apiClient.patch(`/shopping/${productId}/status`, {
      status,
    });
    return response.data;
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to update purchase status.'), {
      cause: error,
    });
  }
}

export async function removeFromWishlist(productId) {
  try {
    const path = isMockApiMode() ? `/wishlist/${productId}` : `/shopping/${productId}`;
    const response = await apiClient.delete(path);
    return response.data;
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to remove item from wishlist.'), {
      cause: error,
    });
  }
}

export async function recommendShopping(payload = {}) {
  if (isMockApiMode()) {
    return {
      recommendations: [],
      generation_mode: 'rule_based',
      model: null,
      fallback_reason: null,
      sources: [],
      wardrobe_gaps: [],
      message: 'Personalized shopping recommendations require live backend catalog data.',
    };
  }
  try {
    const response = await apiClient.post(
      '/shopping/recommendations',
      {
        occasion: payload.occasion || null,
        category: payload.category || null,
        max_recommendations: Math.min(6, Math.max(1, Number(payload.max_recommendations || 6))),
        use_ai: payload.use_ai !== false,
        allow_fallback: payload.allow_fallback !== false,
      },
      { timeout: 95000 }
    );
    return response.data;
  } catch (error) {
    throw new Error(
      extractApiError(error, 'Unable to load personalized shopping recommendations.'),
      { cause: error }
    );
  }
}

export async function discoverMultiStoreShopping(payload = {}) {
  if (isMockApiMode()) {
    return {
      suggestions: [],
      generation_mode: 'rule_based',
      model: null,
      fallback_reason: null,
      sources: [],
      wardrobe_gaps: [],
      recommended_categories: [],
      selected_platform: payload.platform || 'all',
      supported_platforms: [],
      message: 'Multi-store shopping discovery requires the live backend service.',
    };
  }
  try {
    const body = {
      category: typeof payload.category === 'string' && payload.category.trim() ? payload.category.trim() : null,
      occasion: typeof payload.occasion === 'string' && payload.occasion.trim() ? payload.occasion.trim() : null,
      color: typeof payload.color === 'string' && payload.color.trim() ? payload.color.trim() : null,
      aesthetic: typeof payload.aesthetic === 'string' && payload.aesthetic.trim() ? payload.aesthetic.trim() : null,
      budget_min:
        typeof payload.budget_min === 'number' && Number.isFinite(payload.budget_min)
          ? Math.max(0, Math.round(payload.budget_min))
          : null,
      budget_max:
        typeof payload.budget_max === 'number' && Number.isFinite(payload.budget_max)
          ? Math.max(0, Math.round(payload.budget_max))
          : null,
      budget_currency: 'INR',
      platform: ['all', 'amazon_india', 'myntra', 'ajio'].includes(payload.platform)
        ? payload.platform
        : 'all',
      search_description:
        typeof payload.search_description === 'string' && payload.search_description.trim()
          ? payload.search_description.trim().slice(0, 250)
          : null,
      max_suggestions: Math.min(6, Math.max(4, Number(payload.max_suggestions || 5))),
      use_ai: payload.use_ai !== false,
      allow_fallback: payload.allow_fallback !== false,
    };
    const response = await apiClient.post('/shopping/discover', body, { timeout: 95000 });
    return response.data;
  } catch (error) {
    throw new Error(
      extractApiError(error, 'Unable to generate multi-store shopping suggestions.'),
      { cause: error }
    );
  }
}

export async function listShoppingProviders() {
  if (isMockApiMode()) {
    return {
      catalog_providers: [],
      explore_stores_platforms: [],
      merchant_feed_authorizations: [],
    };
  }
  try {
    const response = await apiClient.get('/shopping/providers');
    return response.data;
  } catch {
    return null;
  }
}

export function buildConceptKey(title, category) {
  const cleanCat = String(category || '').trim().toLowerCase();
  const cleanTitle = String(title || '').trim().toLowerCase();
  return `${cleanCat}|${cleanTitle}`
    .replace(/[^a-z0-9|]+/g, '-')
    .replace(/--+/g, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 120);
}

export async function planShopping(payload = {}) {
  if (isMockApiMode()) {
    return {
      mode: payload.mode || 'comprehensive',
      summary: 'Connect the live backend service for AI wardrobe planning.',
      generation_mode: 'rule_based',
      model: null,
      fallback_reason: null,
      sources: [],
      wardrobe_stats: {
        total_active_items: 0,
        category_counts: {},
        top_colors: [],
        seasons_detected: [],
        occasions_detected: [],
        data_sufficiency: 'empty',
        sufficiency_note: 'Mock mode active.',
      },
      identified_gaps: [],
      selected_anchor_garments: [],
      budget_summary: {
        has_budget: false,
        total_budget: null,
        total_allocated: null,
        remaining_budget: null,
        currency: 'INR',
        note: 'Supply an INR budget to enable smart allocation.',
      },
      concepts: [],
      supported_platforms: [],
      message: 'Live shopping planning requires the backend API.',
    };
  }
  try {
    const body = {
      mode: ['comprehensive', 'gap_analysis', 'shop_the_outfit', 'budget_plan', 'capsule'].includes(payload.mode)
        ? payload.mode
        : 'comprehensive',
      selected_clothing_item_ids: Array.isArray(payload.selected_clothing_item_ids)
        ? payload.selected_clothing_item_ids
            .map((id) => Number(id))
            .filter((id) => Number.isInteger(id) && id >= 1)
            .slice(0, 12)
        : [],
      outfit_id:
        Number.isInteger(Number(payload.outfit_id)) && Number(payload.outfit_id) >= 1
          ? Number(payload.outfit_id)
          : null,
      occasion:
        typeof payload.occasion === 'string' && payload.occasion.trim()
          ? payload.occasion.trim().slice(0, 100)
          : null,
      total_budget:
        typeof payload.total_budget === 'number' && Number.isFinite(payload.total_budget) && payload.total_budget >= 0
          ? Math.round(payload.total_budget)
          : null,
      currency: 'INR',
      platform: ['all', 'amazon_india', 'myntra', 'ajio'].includes(payload.platform)
        ? payload.platform
        : 'all',
      max_concepts: Math.min(8, Math.max(2, Number(payload.max_concepts || 6))),
      use_ai: payload.use_ai !== false,
      allow_fallback: payload.allow_fallback !== false,
    };
    const response = await apiClient.post('/shopping/plan', body, { timeout: 95000 });
    return response.data;
  } catch (error) {
    throw new Error(
      extractApiError(error, 'Could not generate personalized shopping plan.'),
      { cause: error }
    );
  }
}

export async function listSavedShoppingConcepts(params = {}) {
  if (isMockApiMode()) {
    return { items: [], count: 0, limit: 50, offset: 0 };
  }
  try {
    const response = await apiClient.get('/shopping/concepts', {
      params: { limit: params.limit || 50, offset: params.offset || 0 },
    });
    return normalizeCollection(response.data);
  } catch (error) {
    throw new Error(
      extractApiError(error, 'Failed to load saved shopping ideas.'),
      { cause: error }
    );
  }
}

export async function saveShoppingConcept(payload) {
  try {
    const body = {
      title: String(payload?.title || '').trim().slice(0, 200),
      category: String(payload?.category || 'top').trim().toLowerCase().slice(0, 80),
      priority: ['high', 'medium', 'low'].includes(payload?.priority) ? payload.priority : 'medium',
      suggested_colors: Array.isArray(payload?.suggested_colors)
        ? payload.suggested_colors.slice(0, 5)
        : [],
      occasions: Array.isArray(payload?.occasions) ? payload.occasions.slice(0, 5) : [],
      rationale: typeof payload?.rationale === 'string' ? payload.rationale.trim().slice(0, 2000) : null,
      search_keywords: String(payload?.search_keywords || '').trim().slice(0, 160),
      suggested_budget_min:
        typeof payload?.suggested_budget_min === 'number' && payload.suggested_budget_min >= 0
          ? Math.round(payload.suggested_budget_min)
          : null,
      suggested_budget_max:
        typeof payload?.suggested_budget_max === 'number' && payload.suggested_budget_max >= 0
          ? Math.round(payload.suggested_budget_max)
          : null,
      currency: 'INR',
      compatible_item_ids: Array.isArray(payload?.compatible_item_ids)
        ? payload.compatible_item_ids.filter((id) => Number.isInteger(id) && id >= 1).slice(0, 20)
        : [],
      notes: typeof payload?.notes === 'string' && payload.notes.trim() ? payload.notes.trim().slice(0, 1000) : null,
    };
    const response = await apiClient.post('/shopping/concepts', body);
    return response.data;
  } catch (error) {
    throw new Error(
      extractApiError(error, 'Could not save shopping concept idea.'),
      { cause: error }
    );
  }
}

export async function updateSavedShoppingConcept(conceptId, notes) {
  try {
    const response = await apiClient.patch(`/shopping/concepts/${conceptId}`, {
      notes: typeof notes === 'string' && notes.trim() ? notes.trim().slice(0, 1000) : null,
    });
    return response.data;
  } catch (error) {
    throw new Error(
      extractApiError(error, 'Could not update saved concept note.'),
      { cause: error }
    );
  }
}

export async function removeSavedShoppingConcept(conceptId) {
  try {
    const response = await apiClient.delete(`/shopping/concepts/${conceptId}`);
    return response.data;
  } catch (error) {
    throw new Error(
      extractApiError(error, 'Could not remove saved shopping idea.'),
      { cause: error }
    );
  }
}
