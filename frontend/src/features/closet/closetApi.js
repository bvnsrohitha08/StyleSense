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

export function supportsGarmentVisionAnalysis() {
  return !isMockApiMode();
}

export async function listClosetItems(filters = {}) {
  try {
    const cleanParams = Object.fromEntries(
      Object.entries(filters).filter(
        ([, val]) => val !== '' && val !== null && val !== undefined
      )
    );
    const response = await apiClient.get('/closet', { params: cleanParams });
    return normalizeCollection(response.data);
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to load wardrobe items.'), {
      cause: error,
    });
  }
}

export async function createClosetItem(payload) {
  try {
    const cleanPayload = {
      name: payload.name,
      category: payload.category,
      subcategory: payload.subcategory || null,
      color: payload.color || null,
      fabric: payload.fabric || null,
      brand_id: payload.brand_id ? Number(payload.brand_id) : null,
      size: payload.size || null,
      image_url: payload.image_url || null,
      ai_description: payload.ai_description || null,
      tags: Array.isArray(payload.tags) ? payload.tags : [],
    };
    const response = await apiClient.post('/closet', cleanPayload);
    return response.data;
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to add wardrobe item.'), {
      cause: error,
    });
  }
}

export async function updateClosetItem(itemId, payload) {
  try {
    const response = await apiClient.patch(`/closet/${itemId}`, payload);
    return response.data;
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to update wardrobe item.'), {
      cause: error,
    });
  }
}

export async function deleteClosetItem(itemId) {
  try {
    const response = await apiClient.delete(`/closet/${itemId}`);
    return response.data;
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to remove wardrobe item.'), {
      cause: error,
    });
  }
}

export async function analyzeClosetItemImage(itemId, payload) {
  if (isMockApiMode()) {
    throw new Error(
      'AI garment vision analysis is only available on the production backend.'
    );
  }
  try {
    const response = await apiClient.post(`/closet/${itemId}/analyze`, {
      prompt:
        payload?.prompt ||
        'Describe the garment category, colors, fabric texture, and styling details concisely.',
      image_url: payload?.image_url || null,
      save_description: Boolean(payload?.save_description),
    });
    return response.data;
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to analyze garment image.'), {
      cause: error,
    });
  }
}
