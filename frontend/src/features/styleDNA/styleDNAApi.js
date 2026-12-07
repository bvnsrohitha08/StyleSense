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

export function supportsBodyAnalysis() {
  return !isMockApiMode();
}

export async function listAesthetics(params = {}) {
  try {
    const response = await apiClient.get('/aesthetics', { params });
    return normalizeCollection(response.data);
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to load fashion aesthetics.'), {
      cause: error,
    });
  }
}

export async function getStyleDNA() {
  try {
    const response = await apiClient.get('/style-dna');
    return response.data;
  } catch (error) {
    if (error?.response?.status === 404) {
      return null;
    }
    throw new Error(extractApiError(error, 'Failed to load Style DNA profile.'), {
      cause: error,
    });
  }
}

export async function saveStyleDNA({
  user_type = null,
  preferred_colors = [],
  style_description = null,
  aesthetic_ids = null,
}) {
  try {
    if (isMockApiMode()) {
      const payload = {
        user_type: user_type || null,
        preferred_colors,
        style_description: style_description || null,
      };
      if (Array.isArray(aesthetic_ids)) {
        payload.aesthetic_ids = aesthetic_ids;
      }
      const response = await apiClient.put('/style-dna', payload);
      return response.data;
    }

    const dnaResponse = await apiClient.put('/style-dna', {
      user_type: user_type || null,
      preferred_colors,
      style_description: style_description || null,
    });

    if (Array.isArray(aesthetic_ids)) {
      const aestheticsResponse = await apiClient.put('/style-dna/aesthetics', {
        aesthetic_ids,
      });
      return {
        ...dnaResponse.data,
        selected_aesthetics: Array.isArray(aestheticsResponse.data)
          ? aestheticsResponse.data
          : [],
      };
    }

    return dnaResponse.data;
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to save Style DNA profile.'), {
      cause: error,
    });
  }
}

export async function getSelectedAesthetics() {
  try {
    if (isMockApiMode()) {
      const dna = await getStyleDNA();
      const ids = Array.isArray(dna?.aesthetic_ids) ? dna.aesthetic_ids : [];
      if (ids.length === 0) return [];
      const catalog = await listAesthetics({ limit: 100 });
      const idSet = new Set(ids);
      return catalog.items.filter((item) => idSet.has(item.id));
    }
    const response = await apiClient.get('/style-dna/aesthetics');
    return Array.isArray(response.data) ? response.data : [];
  } catch (error) {
    if (error?.response?.status === 404) {
      return [];
    }
    throw new Error(extractApiError(error, 'Failed to load selected aesthetics.'), {
      cause: error,
    });
  }
}

export async function listBodyAnalyses(params = {}) {
  if (isMockApiMode()) {
    throw new Error(
      'Body analysis records are only available on the production backend.'
    );
  }
  try {
    const response = await apiClient.get('/body-analyses', { params });
    return normalizeCollection(response.data);
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to load body analysis records.'), {
      cause: error,
    });
  }
}

export async function createBodyAnalysis(payload) {
  if (isMockApiMode()) {
    throw new Error(
      'Body analysis creation is only available on the production backend.'
    );
  }
  try {
    const response = await apiClient.post('/body-analyses', payload);
    return response.data;
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to save body analysis record.'), {
      cause: error,
    });
  }
}

export async function updateBodyAnalysis(analysisId, payload) {
  if (isMockApiMode()) {
    throw new Error(
      'Body analysis updates are only available on the production backend.'
    );
  }
  try {
    const response = await apiClient.patch(`/body-analyses/${analysisId}`, payload);
    return response.data;
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to update body analysis record.'), {
      cause: error,
    });
  }
}

export async function deleteBodyAnalysis(analysisId) {
  if (isMockApiMode()) {
    throw new Error(
      'Body analysis deletion is only available on the production backend.'
    );
  }
  try {
    const response = await apiClient.delete(`/body-analyses/${analysisId}`);
    return response.data;
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to delete body analysis record.'), {
      cause: error,
    });
  }
}
