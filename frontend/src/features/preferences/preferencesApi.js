import { apiClient, extractApiError, isMockApiMode } from '../../services/api.js';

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
    const cleanParams = Object.fromEntries(
      Object.entries(params).filter(
        ([, val]) => val !== '' && val !== null && val !== undefined
      )
    );
    const response = await apiClient.get('/brands', { params: cleanParams });
    return normalizeCollection(response.data);
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to load fashion brands.'), {
      cause: error,
    });
  }
}

export async function getPreferences() {
  try {
    const response = await apiClient.get('/preferences');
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
    if (isMockApiMode()) {
      const prefs = await getPreferences();
      const ids = Array.isArray(prefs?.brand_ids) ? prefs.brand_ids : [];
      if (ids.length === 0) return [];
      const catalog = await listBrands({ limit: 100 });
      const idSet = new Set(ids);
      return catalog.items.filter((brand) => idSet.has(brand.id));
    }
    const response = await apiClient.get('/preferences/brands');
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
    if (isMockApiMode()) {
      const payload = {
        preferred_fabrics,
        preferred_fit: preferred_fit || null,
        comfort_preferences: comfort_preferences || {},
        budget_min,
        budget_max,
        currency,
      };
      if (Array.isArray(brand_ids)) {
        payload.brand_ids = brand_ids;
      }
      const response = await apiClient.put('/preferences', payload);
      return response.data;
    }

    const prefResponse = await apiClient.put('/preferences', {
      preferred_fabrics,
      preferred_fit: preferred_fit || null,
      comfort_preferences: comfort_preferences || {},
      budget_min,
      budget_max,
      currency,
    });

    if (Array.isArray(brand_ids)) {
      const brandsResponse = await apiClient.put('/preferences/brands', {
        brand_ids,
      });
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
