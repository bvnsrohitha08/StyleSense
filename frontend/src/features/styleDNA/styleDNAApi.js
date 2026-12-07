import apiClient from '../../services/api.js';
import { AESTHETIC_MEDIA_BY_NAME } from './styleDNAConfig.js';

/**
 * Style DNA & Aesthetics API endpoints.
 * Defaults match mock-api (/api/style-dna, /api/aesthetics) and remain configurable for /api/v1.
 */
export const STYLE_DNA_ENDPOINTS = {
  STYLE_DNA: import.meta.env.VITE_STYLE_DNA_PATH || '/style-dna',
  AESTHETICS: import.meta.env.VITE_AESTHETICS_PATH || '/aesthetics',
};

export const STYLE_DNA_LIMITS = {
  USER_TYPE_MAX: 60,
  COLORS_MAX: 25,
  DESCRIPTION_MAX: 600,
  AESTHETICS_MAX: 20,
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

export function normalizeStyleDna(raw) {
  const payload = raw && typeof raw === 'object' ? raw : {};
  const userType =
    typeof payload.user_type === 'string' && payload.user_type.trim() !== 'individual'
      ? payload.user_type.trim()
      : typeof payload.user_type === 'string' && payload.user_type.trim() === 'individual'
        ? 'individual'
        : '';

  const preferredColors = cleanStringList(payload.preferred_colors);
  const styleDescription =
    typeof payload.style_description === 'string'
      ? payload.style_description.trim()
      : '';
  const aestheticIds = cleanIdList(payload.aesthetic_ids);
  const aesthetics = Array.isArray(payload.aesthetics) ? payload.aesthetics : [];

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
    userId: payload.user_id || '',
    userType,
    preferredColors,
    styleDescription,
    aestheticIds,
    aesthetics,
    updatedAt: payload.updated_at || null,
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
  }

  if (description.length > STYLE_DNA_LIMITS.DESCRIPTION_MAX) {
    errors.styleDescription = `Style description must be ${STYLE_DNA_LIMITS.DESCRIPTION_MAX} characters or fewer.`;
  }

  return errors;
}

export function buildStyleDnaPayload(draft, preservedAestheticIds = []) {
  return {
    user_type: (draft?.userType || '').trim(),
    preferred_colors: cleanStringList(draft?.preferredColors).slice(
      0,
      STYLE_DNA_LIMITS.COLORS_MAX
    ),
    style_description: (draft?.styleDescription || '').trim(),
    aesthetic_ids: cleanIdList(preservedAestheticIds),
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

export function extractStyleDnaError(error, fallbackMessage) {
  if (!error) return fallbackMessage;

  const status = error.response?.status;
  const data = error.response?.data;
  const serverMessage =
    data?.message ||
    data?.error ||
    extractValidationDetail(data?.detail) ||
    extractValidationDetail(data?.errors);

  if (status === 401) {
    return 'Your session has expired. Please sign in again to manage your Style DNA.';
  }
  if (status === 404) {
    return (
      serverMessage ||
      'One or more referenced style selections could not be found.'
    );
  }
  if (status === 422 && serverMessage) {
    return serverMessage;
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
      hasImage: true,
    };
  }

  if (curated) {
    return {
      imageUrl: curated.imageUrl,
      altText: curated.altText,
      hasImage: true,
    };
  }

  return {
    imageUrl: '',
    altText: `${name || 'Fashion aesthetic'} inspiration preview`,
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
      hasImage: media.hasImage,
    });
  }

  return {
    items,
    total:
      typeof payload.total === 'number'
        ? payload.total
        : typeof payload.count === 'number'
          ? payload.count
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

export async function getStyleDnaRequest() {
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

  // Always retrieve the latest server Style DNA record so PUT preserves
  // identity, preferred colours, and styling direction without stale state.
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
  // Re-fetch to verify persisted state returned by the backend/mock API
  const verified = await getStyleDnaRequest();
  return verified;
}
