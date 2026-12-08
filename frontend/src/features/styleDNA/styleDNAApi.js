import apiClient, {
  extractApiError,
  isMockApiMode,
  isRealBackendMode,
} from '../../services/api.js';
import { AESTHETIC_MEDIA_BY_NAME } from './styleDNAConfig.js';

/**
 * Style DNA & Aesthetics API endpoints.
 * Defaults match the FastAPI backend (/api/v1/style-dna, /api/v1/style-dna/aesthetics, /api/v1/aesthetics)
 * while preserving explicit opt-in Mock API compatibility.
 */
export const STYLE_DNA_ENDPOINTS = {
  STYLE_DNA: import.meta.env.VITE_STYLE_DNA_PATH || '/style-dna',
  STYLE_DNA_AESTHETICS:
    import.meta.env.VITE_STYLE_DNA_AESTHETICS_PATH || '/style-dna/aesthetics',
  AESTHETICS: import.meta.env.VITE_AESTHETICS_PATH || '/aesthetics',
  BODY_ANALYSES: '/body-analyses',
};

const REAL_BACKEND = isRealBackendMode();

export const SUPPORTS_INDEPENDENT_AESTHETICS = REAL_BACKEND;

export const STYLE_DNA_LIMITS = {
  USER_TYPE_MAX: REAL_BACKEND ? 100 : 60,
  COLORS_MAX: REAL_BACKEND ? 50 : 25,
  COLOR_ITEM_MAX: 50,
  DESCRIPTION_MAX: REAL_BACKEND ? 2000 : 600,
  AESTHETICS_MAX: REAL_BACKEND ? 100 : 20,
};

export const AESTHETIC_PERSISTENCE_BOUNDARY = {
  canSave: true,
  emptySelectionSupported: true,
  maxSelected: STYLE_DNA_LIMITS.AESTHETICS_MAX,
};

function cleanStringList(values) {
  if (!Array.isArray(values)) return [];
  const seen = new Set();
  const result = [];
  for (const raw of values) {
    if (typeof raw !== 'string') continue;
    const trimmed = raw.trim();
    const key = trimmed.toLowerCase();
    if (trimmed && !seen.has(key)) {
      seen.add(key);
      result.push(trimmed);
    }
  }
  return result;
}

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

function normalizeUserAestheticsList(raw) {
  const list = Array.isArray(raw)
    ? raw
    : Array.isArray(raw?.items)
      ? raw.items
      : [];

  const seen = new Set();
  const normalized = [];

  for (const entry of list) {
    if (!entry || typeof entry !== 'object') continue;
    const id = Number(entry.id);
    const name = typeof entry.name === 'string' ? entry.name.trim() : '';
    if (!Number.isInteger(id) || id < 1 || !name || seen.has(id)) {
      continue;
    }
    seen.add(id);
    normalized.push({
      id,
      name,
      description:
        typeof entry.description === 'string' ? entry.description.trim() : '',
      image_url:
        typeof entry.image_url === 'string' ? entry.image_url.trim() : null,
    });
  }

  return normalized;
}

export function normalizeStyleDna(raw) {
  const payload = raw && typeof raw === 'object' ? raw : {};
  const userType =
    typeof payload.user_type === 'string' && payload.user_type.trim()
      ? payload.user_type.trim()
      : '';

  const preferredColors = cleanStringList(payload.preferred_colors);
  const styleDescription =
    typeof payload.style_description === 'string'
      ? payload.style_description.trim()
      : '';

  const aesthetics = normalizeUserAestheticsList(payload.aesthetics);
  const aestheticIds =
    Array.isArray(payload.aesthetic_ids) && payload.aesthetic_ids.length > 0
      ? cleanIdList(payload.aesthetic_ids)
      : cleanIdList(aesthetics.map((aes) => aes.id));

  const hasSavedProfile = Boolean(
    userType ||
      preferredColors.length > 0 ||
      styleDescription ||
      aestheticIds.length > 0
  );

  const isIncomplete =
    hasSavedProfile &&
    (!userType || preferredColors.length === 0 || !styleDescription);

  return {
    id: payload.id ?? null,
    userId: payload.user_id || '',
    userType,
    preferredColors,
    styleDescription,
    aestheticIds,
    aesthetics,
    updatedAt: payload.updated_at || null,
    hasStyleDnaRecord: Boolean(payload.id || userType || preferredColors.length > 0 || styleDescription),
    hasSavedProfile,
    isIncomplete,
  };
}

export function validateStyleDnaDraft(draft) {
  const errors = {};
  const userType = (draft?.userType || '').trim();
  const colors = cleanStringList(draft?.preferredColors);
  const description = (draft?.styleDescription || '').trim();

  if (!userType) {
    errors.userType = 'Please select or enter a personal fashion identity.';
  } else if (userType.length > STYLE_DNA_LIMITS.USER_TYPE_MAX) {
    errors.userType = `Fashion identity must be ${STYLE_DNA_LIMITS.USER_TYPE_MAX} characters or fewer.`;
  }

  if (colors.length > STYLE_DNA_LIMITS.COLORS_MAX) {
    errors.preferredColors = `Select at most ${STYLE_DNA_LIMITS.COLORS_MAX} preferred colours.`;
  } else if (colors.some((item) => item.length > STYLE_DNA_LIMITS.COLOR_ITEM_MAX)) {
    errors.preferredColors = `Each colour name must be ${STYLE_DNA_LIMITS.COLOR_ITEM_MAX} characters or fewer.`;
  }

  if (description.length > STYLE_DNA_LIMITS.DESCRIPTION_MAX) {
    errors.styleDescription = `Style description must be ${STYLE_DNA_LIMITS.DESCRIPTION_MAX} characters or fewer.`;
  }

  return errors;
}

export function buildStyleDnaPayload(draft, preservedAestheticIds = []) {
  const basePayload = {
    user_type: (draft?.userType || '').trim(),
    preferred_colors: cleanStringList(draft?.preferredColors).slice(
      0,
      STYLE_DNA_LIMITS.COLORS_MAX
    ),
    style_description: (draft?.styleDescription || '').trim(),
  };

  if (!REAL_BACKEND) {
    return {
      ...basePayload,
      aesthetic_ids: cleanIdList(preservedAestheticIds),
    };
  }

  return basePayload;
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

export function extractStyleDnaError(error, fallbackMessage) {
  if (!error) return fallbackMessage;

  const status = error.response?.status;
  const data = error.response?.data;
  const serverMessage =
    data?.message ||
    data?.error ||
    extractValidationDetail(data?.errors) ||
    extractValidationDetail(data?.detail);

  if (status === 400) {
    return serverMessage || 'Invalid request details. Please review and try again.';
  }
  if (status === 401) {
    return 'Your session has expired. Please sign in again to manage your Style DNA.';
  }
  if (status === 403) {
    return serverMessage || 'Your account does not have permission to manage Style DNA.';
  }
  if (status === 404) {
    return (
      serverMessage ||
      'One or more referenced style selections could not be found.'
    );
  }
  if (status === 409) {
    return serverMessage || 'Your Style DNA update conflicted with an existing record.';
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

export function resolveAestheticMedia(rawItem) {
  const name = typeof rawItem?.name === 'string' ? rawItem.name.trim() : '';
  const rawUrl =
    typeof rawItem?.image_url === 'string' ? rawItem.image_url.trim() : '';
  const isPlaceholderRemote =
    !rawUrl ||
    rawUrl.includes('example.com') ||
    rawUrl.includes('mock.stylesense.local');

  const curated = name ? AESTHETIC_MEDIA_BY_NAME[name.toLowerCase()] : null;

  if (!isPlaceholderRemote) {
    return {
      imageUrl: rawUrl,
      altText:
        curated?.altText ||
        `${name || 'Fashion aesthetic'} editorial outfit inspiration`,
      objectPosition: curated?.objectPosition || '50% 10%',
      hasImage: true,
    };
  }

  if (curated) {
    return {
      imageUrl: curated.imageUrl,
      altText: curated.altText,
      objectPosition: curated.objectPosition || '50% 10%',
      hasImage: true,
    };
  }

  return {
    imageUrl: '',
    altText: `${name || 'Fashion aesthetic'} inspiration preview`,
    objectPosition: '50% 10%',
    hasImage: false,
  };
}

export function normalizeAestheticsCatalog(raw) {
  const payload = raw && typeof raw === 'object' ? raw : {};
  const list = Array.isArray(payload.items)
    ? payload.items
    : Array.isArray(raw)
      ? raw
      : [];

  const seenIds = new Set();
  const items = [];

  for (const entry of list) {
    if (!entry || typeof entry !== 'object') continue;
    const id = Number(entry.id);
    const name = typeof entry.name === 'string' ? entry.name.trim() : '';
    if (!Number.isInteger(id) || id < 1 || !name || seenIds.has(id)) {
      continue;
    }
    seenIds.add(id);

    const media = resolveAestheticMedia(entry);
    items.push({
      id,
      name,
      description:
        typeof entry.description === 'string' ? entry.description.trim() : '',
      rawImageUrl:
        typeof entry.image_url === 'string' ? entry.image_url.trim() : '',
      imageUrl: media.imageUrl,
      altText: media.altText,
      objectPosition: media.objectPosition,
      hasImage: media.hasImage,
    });
  }

  return {
    items,
    count:
      typeof payload.count === 'number'
        ? payload.count
        : typeof payload.total === 'number'
          ? payload.total
          : items.length,
    limit: typeof payload.limit === 'number' ? payload.limit : items.length,
    offset: typeof payload.offset === 'number' ? payload.offset : 0,
  };
}

export async function getAestheticsCatalogRequest({
  limit = 100,
  offset = 0,
} = {}) {
  const response = await apiClient.get(STYLE_DNA_ENDPOINTS.AESTHETICS, {
    params: { limit, offset },
  });
  return normalizeAestheticsCatalog(response.data);
}

async function fetchRealStyleDnaBundle() {
  const styleDnaPromise = apiClient
    .get(STYLE_DNA_ENDPOINTS.STYLE_DNA)
    .then((res) => res.data)
    .catch((error) => {
      if (error?.response?.status === 404) {
        // Real backend returns 404 when a newly registered user has not created Style DNA yet.
        return {
          user_type: null,
          preferred_colors: [],
          style_description: null,
          updated_at: null,
        };
      }
      throw error;
    });

  const aestheticsPromise = apiClient
    .get(STYLE_DNA_ENDPOINTS.STYLE_DNA_AESTHETICS)
    .then((res) => normalizeUserAestheticsList(res.data));

  const [dnaData, userAesthetics] = await Promise.all([
    styleDnaPromise,
    aestheticsPromise,
  ]);

  return normalizeStyleDna({
    ...dnaData,
    aesthetics: userAesthetics,
    aesthetic_ids: userAesthetics.map((aes) => aes.id),
  });
}

export async function getStyleDnaRequest() {
  if (REAL_BACKEND) {
    return fetchRealStyleDnaBundle();
  }
  const response = await apiClient.get(STYLE_DNA_ENDPOINTS.STYLE_DNA);
  return normalizeStyleDna(response.data);
}

function haveSameIdSet(left = [], right = []) {
  if (left.length !== right.length) return false;
  const rightSet = new Set(right);
  return left.every((id) => rightSet.has(id));
}

export async function saveAestheticPreferencesRequest(draftAestheticIds = []) {
  const normalizedIds = cleanIdList(draftAestheticIds);
  if (normalizedIds.length > STYLE_DNA_LIMITS.AESTHETICS_MAX) {
    const validationErr = new Error(
      `Select at most ${STYLE_DNA_LIMITS.AESTHETICS_MAX} fashion aesthetics.`
    );
    validationErr.code = 'VALIDATION_ERROR';
    throw validationErr;
  }

  if (REAL_BACKEND) {
    const putResponse = await apiClient.put(
      STYLE_DNA_ENDPOINTS.STYLE_DNA_AESTHETICS,
      { aesthetic_ids: normalizedIds }
    );
    const putAesthetics = normalizeUserAestheticsList(putResponse.data);

    let verifiedAesthetics;
    try {
      const verifyResponse = await apiClient.get(
        STYLE_DNA_ENDPOINTS.STYLE_DNA_AESTHETICS
      );
      verifiedAesthetics = normalizeUserAestheticsList(verifyResponse.data);
    } catch (confirmError) {
      const confirmErr = new Error(
        'Your fashion aesthetics were saved, but we could not refresh your selections right away. Please refresh to confirm.'
      );
      confirmErr.code = 'CONFIRMATION_FAILED';
      confirmErr.cause = confirmError;
      confirmErr.savedProfile = normalizeStyleDna({
        aesthetics: putAesthetics,
        aesthetic_ids: putAesthetics.map((aes) => aes.id),
      });
      throw confirmErr;
    }

    const verifiedIds = verifiedAesthetics.map((aes) => aes.id);
    if (!haveSameIdSet(verifiedIds, normalizedIds)) {
      const mismatchErr = new Error(
        'Saved aesthetics returned from StyleSense did not match your selection. Please refresh and try again.'
      );
      mismatchErr.code = 'UNEXPECTED_RESPONSE';
      throw mismatchErr;
    }

    return getStyleDnaRequest();
  }

  // Explicit Mock API compatibility path when VITE_API_BASE_URL points to mock-api
  const latestProfile = await getStyleDnaRequest();

  if (!latestProfile.userType) {
    const incompleteErr = new Error(
      'Complete your Style DNA identity before saving fashion aesthetics.'
    );
    incompleteErr.code = 'STYLE_DNA_INCOMPLETE';
    throw incompleteErr;
  }

  const payload = {
    user_type: latestProfile.userType,
    preferred_colors: cleanStringList(latestProfile.preferredColors).slice(
      0,
      STYLE_DNA_LIMITS.COLORS_MAX
    ),
    style_description: latestProfile.styleDescription || '',
    aesthetic_ids: normalizedIds,
  };

  const putResponse = await apiClient.put(STYLE_DNA_ENDPOINTS.STYLE_DNA, payload);
  const putNormalized = normalizeStyleDna(putResponse?.data);

  let verifiedProfile;
  try {
    verifiedProfile = await getStyleDnaRequest();
  } catch (confirmError) {
    const confirmErr = new Error(
      'Your fashion aesthetics were saved, but we could not refresh your Style DNA profile right away. Please refresh to confirm.'
    );
    confirmErr.code = 'CONFIRMATION_FAILED';
    confirmErr.cause = confirmError;
    confirmErr.savedProfile = putNormalized;
    throw confirmErr;
  }

  if (!haveSameIdSet(verifiedProfile.aestheticIds, normalizedIds)) {
    const mismatchErr = new Error(
      'Saved aesthetics returned from StyleSense did not match your selection. Please refresh and try again.'
    );
    mismatchErr.code = 'UNEXPECTED_RESPONSE';
    throw mismatchErr;
  }

  return verifiedProfile;
}

export async function saveStyleDnaRequest(draft, preservedAestheticIds = []) {
  const payload = buildStyleDnaPayload(draft, preservedAestheticIds);
  await apiClient.put(STYLE_DNA_ENDPOINTS.STYLE_DNA, payload);
  return getStyleDnaRequest();
}

export function supportsBodyAnalysis() {
  return !isMockApiMode();
}

export async function listBodyAnalyses(params = {}) {
  if (isMockApiMode()) {
    throw new Error(
      'Body analysis records are only available on the production backend.'
    );
  }
  try {
    const response = await apiClient.get(STYLE_DNA_ENDPOINTS.BODY_ANALYSES, {
      params,
    });
    const data = response.data;
    const items = Array.isArray(data?.items)
      ? data.items
      : Array.isArray(data)
        ? data
        : [];
    return {
      items,
      count: typeof data?.count === 'number' ? data.count : items.length,
      limit: typeof data?.limit === 'number' ? data.limit : items.length,
      offset: typeof data?.offset === 'number' ? data.offset : 0,
    };
  } catch (error) {
    throw new Error(
      extractApiError(error, 'Failed to load body analysis records.'),
      { cause: error }
    );
  }
}

export async function createBodyAnalysis(payload) {
  if (isMockApiMode()) {
    throw new Error(
      'Body analysis creation is only available on the production backend.'
    );
  }
  try {
    const response = await apiClient.post(
      STYLE_DNA_ENDPOINTS.BODY_ANALYSES,
      payload
    );
    return response.data;
  } catch (error) {
    throw new Error(
      extractApiError(error, 'Failed to save body analysis record.'),
      { cause: error }
    );
  }
}

export async function updateBodyAnalysis(analysisId, payload) {
  if (isMockApiMode()) {
    throw new Error(
      'Body analysis updates are only available on the production backend.'
    );
  }
  try {
    const response = await apiClient.patch(
      `${STYLE_DNA_ENDPOINTS.BODY_ANALYSES}/${analysisId}`,
      payload
    );
    return response.data;
  } catch (error) {
    throw new Error(
      extractApiError(error, 'Failed to update body analysis record.'),
      { cause: error }
    );
  }
}

export async function deleteBodyAnalysis(analysisId) {
  if (isMockApiMode()) {
    throw new Error(
      'Body analysis deletion is only available on the production backend.'
    );
  }
  try {
    const response = await apiClient.delete(
      `${STYLE_DNA_ENDPOINTS.BODY_ANALYSES}/${analysisId}`
    );
    return response.data;
  } catch (error) {
    throw new Error(
      extractApiError(error, 'Failed to delete body analysis record.'),
      { cause: error }
    );
  }
}
