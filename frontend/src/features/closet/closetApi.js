import apiClient from '../../services/api.js';
import {
  CLOSET_FIELD_LIMITS,
  combineItemTags,
  validateClosetImageFile,
} from './closetConfig.js';

export const CLOSET_ENDPOINTS = {
  LIST: '/closet',
  CREATE: '/closet',
  ITEM: (id) => `/closet/${id}`,
  IMAGE: (id) => `/closet/${id}/image`,
  MEDIA: (id) => `/closet/${id}/media`,
};

function cleanNullableText(value, maxLength) {
  if (typeof value !== 'string') return null;
  const trimmed = value.trim();
  if (!trimmed) return null;
  return trimmed.slice(0, maxLength);
}

function normalizeClothingItem(raw) {
  if (!raw || typeof raw !== 'object') return null;
  return {
    id: raw.id,
    name: typeof raw.name === 'string' ? raw.name : '',
    category: typeof raw.category === 'string' ? raw.category : '',
    subcategory: raw.subcategory || null,
    color: raw.color || null,
    fabric: raw.fabric || null,
    brandId: raw.brand_id ?? null,
    size: raw.size || null,
    imageUrl: raw.image_url || null,
    aiDescription: raw.ai_description || null,
    tags: Array.isArray(raw.tags)
      ? raw.tags.filter((tag) => typeof tag === 'string' && tag.trim())
      : [],
    isActive: raw.is_active !== false,
    createdAt: raw.created_at || null,
    updatedAt: raw.updated_at || null,
  };
}

export function buildClothingItemPayload(formValues, { isUpdate = false } = {}) {
  const name = cleanNullableText(formValues?.name, CLOSET_FIELD_LIMITS.NAME_MAX);
  const category = cleanNullableText(
    formValues?.category,
    CLOSET_FIELD_LIMITS.CATEGORY_MAX
  )?.toLowerCase() ?? null;

  const brandRaw = formValues?.brandId;
  let brandId = null;
  if (brandRaw !== '' && brandRaw !== null && brandRaw !== undefined) {
    const parsedBrand = Number(brandRaw);
    if (Number.isInteger(parsedBrand) && parsedBrand >= 1) {
      brandId = parsedBrand;
    }
  }

  const tags = combineItemTags(
    formValues?.seasons || [],
    formValues?.occasions || [],
    formValues?.customTags || []
  );

  const payload = {
    name: name || '',
    category: category || '',
    subcategory: cleanNullableText(
      formValues?.subcategory,
      CLOSET_FIELD_LIMITS.SUBCATEGORY_MAX
    ),
    color: cleanNullableText(formValues?.color, CLOSET_FIELD_LIMITS.COLOR_MAX),
    fabric: cleanNullableText(formValues?.fabric, CLOSET_FIELD_LIMITS.FABRIC_MAX),
    brand_id: brandId,
    size: cleanNullableText(formValues?.size, CLOSET_FIELD_LIMITS.SIZE_MAX),
    tags,
  };

  if (!isUpdate && !payload.name) {
    throw new Error('Item name is required.');
  }
  if (!isUpdate && !payload.category) {
    throw new Error('Category is required.');
  }

  return payload;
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

export function extractClosetError(error, fallbackMessage) {
  if (!error) return fallbackMessage;

  const status = error.response?.status;
  const data = error.response?.data;
  const serverCode = data?.error_code || data?.code || '';
  const serverMessage =
    data?.message ||
    data?.error ||
    extractValidationDetail(data?.errors) ||
    extractValidationDetail(data?.detail);

  if (status === 401) {
    return 'Your session has expired. Please sign in again to manage your closet.';
  }
  if (status === 404) {
    return serverMessage || 'This clothing item could not be found.';
  }
  if (status === 503 || serverCode === 'image_storage_not_configured') {
    return (
      serverMessage ||
      'Photo upload service is currently unavailable because external image storage is not configured on the backend.'
    );
  }
  if (status === 413 || status === 415 || status === 422) {
    if (serverMessage) return serverMessage;
  }
  if (typeof error.message === 'string' && error.message.trim() && !error.response) {
    if (error.message.toLowerCase().includes('network error')) {
      return 'Unable to reach the server. Please check your connection and try again.';
    }
    return error.message;
  }

  return serverMessage || fallbackMessage;
}

export async function listClosetItemsRequest({
  category = '',
  season = '',
  occasion = '',
  search = '',
  brandId = null,
  limit = 100,
  offset = 0,
} = {}) {
  const params = { limit, offset };

  if (typeof category === 'string' && category.trim()) {
    params.category = category.trim();
  }
  if (typeof season === 'string' && season.trim()) {
    params.season = season.trim();
  }
  if (typeof occasion === 'string' && occasion.trim()) {
    params.occasion = occasion.trim();
  }
  if (typeof search === 'string' && search.trim()) {
    params.search = search.trim();
  }
  if (Number.isInteger(brandId) && brandId >= 1) {
    params.brand_id = brandId;
  }

  const response = await apiClient.get(CLOSET_ENDPOINTS.LIST, { params });
  const rawItems = Array.isArray(response.data?.items) ? response.data.items : [];
  const items = rawItems.map(normalizeClothingItem).filter(Boolean);

  return {
    items,
    count: typeof response.data?.count === 'number' ? response.data.count : items.length,
    limit: response.data?.limit ?? limit,
    offset: response.data?.offset ?? offset,
  };
}

export async function createClosetItemRequest(formValues) {
  const payload = buildClothingItemPayload(formValues, { isUpdate: false });
  const response = await apiClient.post(CLOSET_ENDPOINTS.CREATE, payload);
  return normalizeClothingItem(response.data);
}

export async function updateClosetItemRequest(itemId, formValues) {
  const payload = buildClothingItemPayload(formValues, { isUpdate: true });
  const response = await apiClient.patch(CLOSET_ENDPOINTS.ITEM(itemId), payload);
  return normalizeClothingItem(response.data);
}

export async function clearClosetItemImageRequest(itemId) {
  const response = await apiClient.patch(CLOSET_ENDPOINTS.MEDIA(itemId), {
    image_url: null,
  });
  return normalizeClothingItem(response.data);
}

export async function uploadClosetItemImageRequest(
  itemId,
  file,
  { onProgress } = {}
) {
  const check = validateClosetImageFile(file);
  if (!check.valid) {
    const err = new Error(check.error);
    err.code = 'VALIDATION_ERROR';
    throw err;
  }

  const buffer = await file.arrayBuffer();
  const response = await apiClient.post(CLOSET_ENDPOINTS.IMAGE(itemId), buffer, {
    headers: {
      'Content-Type': check.mimeType,
    },
    transformRequest: [(data) => data],
    onUploadProgress: (progressEvent) => {
      if (typeof onProgress !== 'function') return;
      const total = progressEvent.total || file.size || 0;
      if (total > 0) {
        const pct = Math.min(100, Math.round((progressEvent.loaded / total) * 100));
        onProgress(pct);
      }
    },
  });

  return normalizeClothingItem(response.data);
}

export async function deleteClosetItemRequest(itemId) {
  const response = await apiClient.delete(CLOSET_ENDPOINTS.ITEM(itemId));
  return response.data;
}
