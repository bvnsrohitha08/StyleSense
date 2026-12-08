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

function getEndpointBase() {
  return isMockApiMode() ? '/outfits' : '/recommendations';
}

export async function listRecommendations(params = {}) {
  try {
    const cleanParams = Object.fromEntries(
      Object.entries(params).filter(
        ([, val]) => val !== '' && val !== null && val !== undefined
      )
    );
    const response = await apiClient.get(getEndpointBase(), { params: cleanParams });
    return normalizeCollection(response.data);
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to load outfit recommendations.'), {
      cause: error,
    });
  }
}

export async function generateRecommendations(payload = {}) {
  try {
    const body = {
      occasion: payload.occasion || null,
      season: payload.season || null,
      count: Number(payload.count || 3),
    };
    const response = await apiClient.post(`${getEndpointBase()}/generate`, body);
    const data = response.data;
    if (Array.isArray(data)) {
      return {
        items: data,
        count: data.length,
        generation_mode: isMockApiMode() ? 'mock_rule_based' : 'rule_based',
        message: 'Recommendations generated.',
      };
    }
    return {
      items: Array.isArray(data?.items) ? data.items : [],
      count: typeof data?.count === 'number' ? data.count : 0,
      generation_mode: data?.generation_mode || 'rule_based',
      model: data?.model || null,
      sources: Array.isArray(data?.sources) ? data.sources : [],
      fallback_reason: data?.fallback_reason || null,
      message: data?.message || '',
    };
  } catch (error) {
    throw new Error(
      extractApiError(error, 'Failed to generate outfit recommendations.'),
      { cause: error }
    );
  }
}

export async function updateRecommendation(outfitId, payload) {
  try {
    const response = await apiClient.patch(`${getEndpointBase()}/${outfitId}`, payload);
    return response.data;
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to update outfit recommendation.'), {
      cause: error,
    });
  }
}

export async function getRecommendationFeedback(outfitId) {
  try {
    const response = await apiClient.get(`${getEndpointBase()}/${outfitId}/feedback`);
    return response.data;
  } catch (error) {
    if (error?.response?.status === 404) {
      return null;
    }
    throw new Error(extractApiError(error, 'Failed to load outfit feedback.'), {
      cause: error,
    });
  }
}

export async function submitRecommendationFeedback(outfitId, payload) {
  try {
    const body = {
      rating: payload.rating ?? null,
      feedback_type: payload.feedback_type ?? null,
      comments: payload.comments || null,
    };
    const response = await apiClient.post(
      `${getEndpointBase()}/${outfitId}/feedback`,
      body
    );
    return response.data;
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to submit outfit feedback.'), {
      cause: error,
    });
  }
}
