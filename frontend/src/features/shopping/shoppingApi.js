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

export async function listCatalogProducts(filters = {}) {
  try {
    const cleanParams = Object.fromEntries(
      Object.entries(filters).filter(
        ([, val]) => val !== '' && val !== null && val !== undefined
      )
    );
    const response = await apiClient.get('/products', { params: cleanParams });
    return normalizeCollection(response.data);
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to load shopping catalog.'), {
      cause: error,
    });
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
    const payload = {
      product_id: Number(product_id),
      notes: notes || null,
      status,
    };
    const response = await apiClient.post(path, payload);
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
