import apiClient, {
  extractApiError,
  isMockApiMode,
} from '../../services/api.js';
import {
  BUDGET_LIMITS,
  COMFORT_OPTIONS,
  paiseToRupees,
  rupeesToPaise,
} from './preferencesConfig.js';

export const PREFERENCES_ENDPOINTS = {
  BRANDS_CATALOG: '/brands',
  PREFERENCES: '/preferences',
  PREFERRED_BRANDS: '/preferences/brands',
};

export const PREFERENCES_LIMITS = {
  BRANDS_MAX: 100,
  FIT_MAX: 100,
  FABRICS_MAX: 50,
};

function cleanIdList(values) {
  if (!Array.isArray(values)) return [];
  const seen = new Set();
  const result = [];
  for (const raw of values) {
    const num = Number(raw);
    if (Number.isInteger(num) && num >= 1 && !seen.has(num)) {
      seen.add(num);
      result.push(num);
    }
  }
  return result;
}

function cleanFabricList(values) {
  if (!Array.isArray(values)) return [];
  const seen = new Set();
  const result = [];
  for (const raw of values) {
    if (typeof raw !== 'string') continue;
    const key = raw.trim().toLowerCase();
    if (key && !seen.has(key)) {
      seen.add(key);
      result.push(key);
    }
  }
  return result;
}

function extractComfortKeysFromServer(rawComfort) {
  if (!rawComfort || typeof rawComfort !== 'object') {
    return { selectedKeys: [], extraFields: {} };
  }

  const selected = new Set();
  const knownKeys = new Set();

  for (const opt of COMFORT_OPTIONS) {
    knownKeys.add(opt.key);
    for (const alias of opt.aliases) knownKeys.add(alias);

    const directVal = rawComfort[opt.key];
    if (directVal === true || directVal === 'high' || directVal === 'medium') {
      selected.add(opt.key);
    }

    for (const alias of opt.aliases) {
      const aliasVal = rawComfort[alias];
      if (aliasVal === true || aliasVal === 'high' || aliasVal === 'medium') {
        selected.add(opt.key);
      }
    }
  }

  const extraFields = {};
  for (const [k, v] of Object.entries(rawComfort)) {
    if (!knownKeys.has(k) && v !== null && v !== undefined) {
      extraFields[k] = v;
    }
  }

  return {
    selectedKeys: COMFORT_OPTIONS.map((o) => o.key).filter((k) => selected.has(k)),
    extraFields,
  };
}

export function buildComfortPayload(selectedKeys = [], preservedExtra = {}) {
  const cleanKeys = new Set(
    Array.isArray(selectedKeys)
      ? selectedKeys.filter((k) => COMFORT_OPTIONS.some((opt) => opt.key === k))
      : []
  );

  const payload = { ...preservedExtra };
  for (const opt of COMFORT_OPTIONS) {
    if (cleanKeys.has(opt.key)) {
      payload[opt.key] = true;
    }
  }
  return payload;
}

export function normalizeBrandRecord(raw) {
  if (!raw || typeof raw !== 'object') return null;
  const id = Number(raw.id);
  const name = typeof raw.name === 'string' ? raw.name.trim() : '';
  if (!Number.isInteger(id) || id < 1 || !name) return null;

  const rawLogo = typeof raw.logo_url === 'string' ? raw.logo_url.trim() : '';
  const isPlaceholderLogo =
    !rawLogo ||
    rawLogo.includes('example.com') ||
    rawLogo.includes('mock.stylesense.local');

  return {
    id,
    name,
    logoUrl: isPlaceholderLogo ? '' : rawLogo,
  };
}

export function normalizeBrandsList(raw) {
  const list = Array.isArray(raw)
    ? raw
    : Array.isArray(raw?.items)
      ? raw.items
      : [];
  const seen = new Set();
  const items = [];
  for (const entry of list) {
    const normalized = normalizeBrandRecord(entry);
    if (!normalized || seen.has(normalized.id)) continue;
    seen.add(normalized.id);
    items.push(normalized);
  }
  return items;
}

export function normalizePreferencesBundle(rawPref, rawBrands = []) {
  const pref = rawPref && typeof rawPref === 'object' ? rawPref : {};
  const brands = normalizeBrandsList(rawBrands);
  const brandIds = brands.map((b) => b.id);

  const preferredFabrics = cleanFabricList(pref.preferred_fabrics);
  const preferredFit =
    typeof pref.preferred_fit === 'string' && pref.preferred_fit.trim()
      ? pref.preferred_fit.trim().toLowerCase()
      : null;

  const { selectedKeys, extraFields } = extractComfortKeysFromServer(
    pref.comfort_preferences
  );

  const budgetMinRupees = paiseToRupees(pref.budget_min);
  const budgetMaxRupees = paiseToRupees(pref.budget_max);
  const currency =
    typeof pref.currency === 'string' && pref.currency.trim()
      ? pref.currency.trim().toUpperCase()
      : BUDGET_LIMITS.CURRENCY;

  const hasSavedPreferences = Boolean(
    brandIds.length > 0 ||
      preferredFabrics.length > 0 ||
      preferredFit ||
      selectedKeys.length > 0 ||
      budgetMinRupees !== null ||
      budgetMaxRupees !== null
  );

  return {
    id: pref.id ?? null,
    brandIds,
    brands,
    preferredFabrics,
    preferredFit,
    comfortKeys: selectedKeys,
    comfortExtraFields: extraFields,
    budgetMinRupees,
    budgetMaxRupees,
    currency,
    updatedAt: pref.updated_at || null,
    hasPreferenceRecord: Boolean(pref.id),
    hasSavedPreferences,
  };
}

export function validateBudgetInputs(minInput, maxInput) {
  const errors = {};
  const minEmpty = minInput === '' || minInput === null || minInput === undefined;
  const maxEmpty = maxInput === '' || maxInput === null || maxInput === undefined;

  let minVal = null;
  let maxVal = null;

  if (!minEmpty) {
    const parsed = Number(minInput);
    if (!Number.isFinite(parsed) || !Number.isInteger(parsed) || parsed < 0) {
      errors.budgetMin = 'Enter a whole non-negative INR amount.';
    } else if (parsed > BUDGET_LIMITS.MAX_RUPEES) {
      errors.budgetMin = `Minimum budget cannot exceed ₹${BUDGET_LIMITS.MAX_RUPEES.toLocaleString('en-IN')}.`;
    } else {
      minVal = parsed;
    }
  }

  if (!maxEmpty) {
    const parsed = Number(maxInput);
    if (!Number.isFinite(parsed) || !Number.isInteger(parsed) || parsed < 0) {
      errors.budgetMax = 'Enter a whole non-negative INR amount.';
    } else if (parsed > BUDGET_LIMITS.MAX_RUPEES) {
      errors.budgetMax = `Maximum budget cannot exceed ₹${BUDGET_LIMITS.MAX_RUPEES.toLocaleString('en-IN')}.`;
    } else {
      maxVal = parsed;
    }
  }

  if (minVal !== null && maxVal !== null && maxVal < minVal) {
    errors.budgetMax = 'Maximum budget must be greater than or equal to minimum budget.';
  }

  return {
    isValid: Object.keys(errors).length === 0,
    errors,
    minRupees: minVal,
    maxRupees: maxVal,
  };
}

function extractValidationDetail(detail) {
  if (typeof detail === 'string') return detail.trim();
  if (Array.isArray(detail) && detail.length > 0) {
    const first = detail[0];
    if (typeof first === 'string') return first.trim();
    if (first && typeof first.msg === 'string') {
      return first.msg.replace(/^Value error,\s*/i, '').trim();
    }
  }
  return '';
}

export function extractPreferencesError(error, fallbackMessage) {
  if (!error) return fallbackMessage;

  const status = error.response?.status;
  const data = error.response?.data;
  const serverMessage =
    data?.message ||
    data?.error ||
    extractValidationDetail(data?.errors) ||
    extractValidationDetail(data?.detail);

  if (status === 401) {
    return 'Your session has expired. Please sign in again to manage preferences.';
  }
  if (status === 404) {
    return serverMessage || 'One or more selected brands could not be found.';
  }
  if (status === 422 && serverMessage) {
    return serverMessage;
  }
  if (status >= 500) {
    return (
      serverMessage ||
      'StyleSense is experiencing a temporary server issue. Please try again shortly.'
    );
  }
  if (status && serverMessage) {
    return serverMessage;
  }
  if (error.code === 'ECONNABORTED') {
    return 'Taking longer than expected to reach StyleSense. Please try again.';
  }
  if (error.code === 'ERR_NETWORK' || !error.response) {
    return "We're having trouble connecting to StyleSense right now. Please try again in a moment.";
  }
  return fallbackMessage;
}

export async function getBrandsCatalogRequest({
  search = '',
  limit = 100,
  offset = 0,
} = {}) {
  const params = { limit, offset };
  const cleanSearch = typeof search === 'string' ? search.trim() : '';
  if (cleanSearch) {
    params.search = cleanSearch;
  }
  const response = await apiClient.get(PREFERENCES_ENDPOINTS.BRANDS_CATALOG, {
    params,
  });
  return {
    items: normalizeBrandsList(response.data),
    count:
      typeof response.data?.count === 'number'
        ? response.data.count
        : normalizeBrandsList(response.data).length,
  };
}

export async function getUserPreferencesBundleRequest() {
  const prefPromise = apiClient
    .get(PREFERENCES_ENDPOINTS.PREFERENCES)
    .then((res) => res.data)
    .catch((error) => {
      if (error?.response?.status === 404) {
        return null;
      }
      throw error;
    });

  const brandsPromise = apiClient
    .get(PREFERENCES_ENDPOINTS.PREFERRED_BRANDS)
    .then((res) => res.data);

  const [prefData, brandsData] = await Promise.all([
    prefPromise,
    brandsPromise,
  ]);

  return normalizePreferencesBundle(prefData, brandsData);
}

export async function saveUserPreferencesBundleRequest(draft) {
  const brandIds = cleanIdList(draft?.brandIds).slice(
    0,
    PREFERENCES_LIMITS.BRANDS_MAX
  );
  const preferredFabrics = cleanFabricList(draft?.preferredFabrics).slice(
    0,
    PREFERENCES_LIMITS.FABRICS_MAX
  );
  const preferredFit =
    typeof draft?.preferredFit === 'string' && draft.preferredFit.trim()
      ? draft.preferredFit.trim().toLowerCase().slice(0, PREFERENCES_LIMITS.FIT_MAX)
      : null;

  const budgetCheck = validateBudgetInputs(draft?.budgetMinInput, draft?.budgetMaxInput);
  if (!budgetCheck.isValid) {
    const err = new Error(
      budgetCheck.errors.budgetMax ||
        budgetCheck.errors.budgetMin ||
        'Please enter a valid INR budget range.'
    );
    err.code = 'VALIDATION_ERROR';
    throw err;
  }

  const prefPayload = {
    preferred_fabrics: preferredFabrics,
    preferred_fit: preferredFit,
    comfort_preferences: buildComfortPayload(
      draft?.comfortKeys,
      draft?.comfortExtraFields || {}
    ),
    budget_min: rupeesToPaise(budgetCheck.minRupees),
    budget_max: rupeesToPaise(budgetCheck.maxRupees),
    currency: BUDGET_LIMITS.CURRENCY,
  };

  await Promise.all([
    apiClient.put(PREFERENCES_ENDPOINTS.PREFERRED_BRANDS, {
      brand_ids: brandIds,
    }),
    apiClient.put(PREFERENCES_ENDPOINTS.PREFERENCES, prefPayload),
  ]);

  return getUserPreferencesBundleRequest();
}

export function fromMinorUnits(amount) {
  if (amount === null || amount === undefined || Number.isNaN(Number(amount))) {
    return '';
  }
  if (isMockApiMode()) {
    return String(amount);
  }
  const major = Number(amount) / 100;
  return Number.isInteger(major) ? String(major) : major.toFixed(2);
}

export function toMinorUnits(majorInput) {
  if (majorInput === '' || majorInput === null || majorInput === undefined) {
    return null;
  }
  const parsed = Number(majorInput);
  if (Number.isNaN(parsed) || parsed < 0) {
    return null;
  }
  return isMockApiMode() ? Math.round(parsed) : Math.round(parsed * 100);
}

export function formatCurrencyValue(amount, currency = 'INR') {
  if (amount === null || amount === undefined || Number.isNaN(Number(amount))) {
    return 'Not specified';
  }
  const major = isMockApiMode() ? Number(amount) : Number(amount) / 100;
  try {
    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: (currency || 'INR').toUpperCase(),
      maximumFractionDigits: Number.isInteger(major) ? 0 : 2,
    }).format(major);
  } catch {
    return `${(currency || 'INR').toUpperCase()} ${major.toFixed(2)}`;
  }
}

export async function listBrands(params = {}) {
  try {
    return await getBrandsCatalogRequest(params);
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to load fashion brands.'), {
      cause: error,
    });
  }
}

export async function getPreferences() {
  try {
    const response = await apiClient.get(PREFERENCES_ENDPOINTS.PREFERENCES);
    return response.data;
  } catch (error) {
    if (error?.response?.status === 404) {
      return null;
    }
    throw new Error(extractApiError(error, 'Failed to load preferences.'), {
      cause: error,
    });
  }
}

export async function getPreferredBrands() {
  try {
    const response = await apiClient.get(PREFERENCES_ENDPOINTS.PREFERRED_BRANDS);
    return Array.isArray(response.data) ? response.data : [];
  } catch (error) {
    if (error?.response?.status === 404) {
      return [];
    }
    throw new Error(extractApiError(error, 'Failed to load preferred brands.'), {
      cause: error,
    });
  }
}

export async function savePreferences({
  preferred_fabrics = [],
  preferred_fit = null,
  comfort_preferences = {},
  budget_min = null,
  budget_max = null,
  currency = 'INR',
  brand_ids = null,
}) {
  try {
    const prefResponse = await apiClient.put(PREFERENCES_ENDPOINTS.PREFERENCES, {
      preferred_fabrics,
      preferred_fit: preferred_fit || null,
      comfort_preferences: comfort_preferences || {},
      budget_min,
      budget_max,
      currency,
    });
    if (Array.isArray(brand_ids)) {
      const brandsResponse = await apiClient.put(
        PREFERENCES_ENDPOINTS.PREFERRED_BRANDS,
        { brand_ids }
      );
      return {
        ...prefResponse.data,
        selected_brands: Array.isArray(brandsResponse.data)
          ? brandsResponse.data
          : [],
      };
    }
    return prefResponse.data;
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to save preferences.'), {
      cause: error,
    });
  }
}
