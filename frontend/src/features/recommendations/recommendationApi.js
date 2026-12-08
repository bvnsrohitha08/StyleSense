import { apiClient, extractApiError, isMockApiMode } from '../../services/api.js';
import { COLOR_PALETTE_OPTIONS } from '../styleDNA/styleDNAConfig.js';

const FALLBACK_COLOR_SWATCHES = {
  black: '#232323',
  charcoal: '#41464B',
  white: '#FAF9F5',
  ivory: '#F5F3EA',
  cream: '#EFEBD9',
  offwhite: '#F4F1E6',
  beige: '#D6C7B2',
  tan: '#C1A17B',
  camel: '#B8926A',
  brown: '#6B4F3B',
  chocolate: '#4A3525',
  navy: '#25344F',
  blue: '#4D6D9A',
  denim: '#4F6988',
  sky: '#99B7D6',
  olive: '#55694C',
  sage: '#A4B494',
  green: '#4B6B50',
  emerald: '#2E5B48',
  grey: '#8A8D8B',
  gray: '#8A8D8B',
  burgundy: '#6B2D38',
  maroon: '#63262E',
  wine: '#5E2733',
  red: '#A63A3A',
  rust: '#A25238',
  terracotta: '#B5654B',
  pink: '#D9A1A8',
  blush: '#E4BDC0',
  mustard: '#C99E3A',
  yellow: '#DFC163',
  gold: '#C5A355',
  lavender: '#B2A4C7',
  purple: '#6B547D',
};

export function getGarmentColorHex(colorName) {
  if (typeof colorName !== 'string' || !colorName.trim()) return null;
  const clean = colorName.trim().toLowerCase();
  const paletteMatch = COLOR_PALETTE_OPTIONS.find(
    (opt) => opt.name.toLowerCase() === clean
  );
  if (paletteMatch) return paletteMatch.hex;

  const compact = clean.replace(/[\s_-]+/g, '');
  if (FALLBACK_COLOR_SWATCHES[compact]) {
    return FALLBACK_COLOR_SWATCHES[compact];
  }

  for (const [keyword, hex] of Object.entries(FALLBACK_COLOR_SWATCHES)) {
    if (clean.includes(keyword)) {
      return hex;
    }
  }
  return null;
}

export function deriveOutfitPalette(items = []) {
  const seen = new Set();
  const palette = [];
  for (const item of items) {
    const raw = typeof item?.color === 'string' ? item.color.trim() : '';
    if (!raw) continue;
    const key = raw.toLowerCase();
    if (seen.has(key)) continue;
    seen.add(key);
    palette.push({
      name: raw,
      hex: getGarmentColorHex(raw),
    });
  }
  return palette;
}

export function formatLabel(text) {
  if (typeof text !== 'string' || !text.trim()) return '';
  return text
    .trim()
    .replace(/[_-]+/g, ' ')
    .replace(/\b\w/g, (char) => char.toUpperCase());
}

export const OCCASION_OPTIONS = [
  { value: '', label: 'Any occasion' },
  { value: 'work', label: 'Work & Office' },
  { value: 'casual', label: 'Casual Everyday' },
  { value: 'smart casual', label: 'Smart Casual' },
  { value: 'dinner', label: 'Dinner' },
  { value: 'date night', label: 'Date Night' },
  { value: 'formal', label: 'Formal' },
  { value: 'festive', label: 'Festive' },
  { value: 'party', label: 'Party' },
  { value: 'travel', label: 'Travel' },
];

export const SEASON_OPTIONS = [
  { value: '', label: 'Any season' },
  { value: 'summer', label: 'Summer' },
  { value: 'monsoon', label: 'Monsoon' },
  { value: 'autumn', label: 'Autumn' },
  { value: 'winter', label: 'Winter' },
  { value: 'spring', label: 'Spring' },
];

export const ENGINE_MODES = [
  {
    value: 'ai_with_fallback',
    label: 'AI + Smart Fallback',
    prefer_ai: true,
    allow_fallback: true,
  },
  {
    value: 'rule_based_only',
    label: 'Wardrobe Rule Engine',
    prefer_ai: false,
    allow_fallback: true,
  },
  {
    value: 'strict_ai',
    label: 'Strict AI Only',
    prefer_ai: true,
    allow_fallback: false,
  },
];

export function resolveGenerationModeMeta(mode) {
  switch (mode) {
    case 'ai':
      return {
        label: 'AI Curated',
        variant: 'primary',
        isFallback: false,
        summary: 'Generated with RAG knowledge retrieval and GroqCloud styling analysis.',
      };
    case 'rule_based_fallback':
      return {
        label: 'Rule-Based Fallback',
        variant: 'warning',
        isFallback: true,
        summary:
          'AI generation was unavailable; paired using StyleSense wardrobe color and silhouette rules.',
      };
    case 'rule_based':
    case 'mock_rule_based':
      return {
        label: 'Rule-Based Match',
        variant: 'neutral',
        isFallback: false,
        summary:
          'Paired directly from your closet using StyleSense color harmony and category rules.',
      };
    case 'none':
      return {
        label: 'No Match Found',
        variant: 'warning',
        isFallback: false,
        summary: 'No valid outfit combination matched the selected wardrobe constraints.',
      };
    default:
      return {
        label: 'Wardrobe Look',
        variant: 'neutral',
        isFallback: false,
        summary: 'Saved outfit combination built from your personal closet pieces.',
      };
  }
}

function normalizeOutfitItem(piece) {
  if (!piece || typeof piece !== 'object') return null;
  return {
    ...piece,
    id: piece.id,
    name: typeof piece.name === 'string' ? piece.name : 'Wardrobe piece',
    category: typeof piece.category === 'string' ? piece.category : '',
    subcategory: piece.subcategory || null,
    color: piece.color || null,
    fabric: piece.fabric || null,
    size: piece.size || null,
    image_url: piece.image_url || piece.imageUrl || null,
    updated_at: piece.updated_at || piece.updatedAt || null,
    tags: Array.isArray(piece.tags) ? piece.tags : [],
  };
}

export function normalizeOutfit(raw) {
  if (!raw || typeof raw !== 'object') return null;
  const rawItems = Array.isArray(raw.items) ? raw.items : [];
  return {
    ...raw,
    id: raw.id,
    name: typeof raw.name === 'string' && raw.name.trim() ? raw.name.trim() : `Outfit #${raw.id}`,
    occasion: raw.occasion || null,
    season: raw.season || null,
    explanation: raw.explanation || null,
    is_saved: Boolean(raw.is_saved),
    compatibility_score:
      typeof raw.compatibility_score === 'number' ? raw.compatibility_score : null,
    caveats: Array.isArray(raw.caveats)
      ? raw.caveats.filter((entry) => typeof entry === 'string' && entry.trim())
      : [],
    items: rawItems.map(normalizeOutfitItem).filter(Boolean),
    feedback: raw.feedback || null,
    created_at: raw.created_at || null,
    updated_at: raw.updated_at || null,
  };
}

function normalizeCollection(data) {
  if (Array.isArray(data)) {
    const items = data.map(normalizeOutfit).filter(Boolean);
    return { items, count: items.length, limit: items.length, offset: 0 };
  }
  const rawItems = Array.isArray(data?.items) ? data.items : [];
  const items = rawItems.map(normalizeOutfit).filter(Boolean);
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

export async function getRecommendation(outfitId) {
  try {
    const response = await apiClient.get(`${getEndpointBase()}/${outfitId}`);
    return normalizeOutfit(response.data);
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to load outfit details.'), {
      cause: error,
    });
  }
}

export async function generateRecommendations(payload = {}) {
  try {
    const clampedCount = Math.min(5, Math.max(1, Number(payload.count || 3)));
    const occasionValue =
      typeof payload.occasion === 'string' && payload.occasion.trim()
        ? payload.occasion.trim().slice(0, 100)
        : null;
    const seasonValue =
      typeof payload.season === 'string' && payload.season.trim()
        ? payload.season.trim().slice(0, 50)
        : null;

    const body = isMockApiMode()
      ? {
          occasion: occasionValue,
          season: seasonValue,
          count: clampedCount,
        }
      : {
          occasion: occasionValue,
          season: seasonValue,
          count: clampedCount,
          prefer_ai: payload.prefer_ai !== undefined ? Boolean(payload.prefer_ai) : true,
          allow_fallback:
            payload.allow_fallback !== undefined ? Boolean(payload.allow_fallback) : true,
        };

    const response = await apiClient.post(`${getEndpointBase()}/generate`, body, {
      timeout: 95000,
    });
    const data = response.data;
    if (Array.isArray(data)) {
      const items = data.map(normalizeOutfit).filter(Boolean);
      return {
        items,
        count: items.length,
        generation_mode: isMockApiMode() ? 'mock_rule_based' : 'rule_based',
        model: null,
        sources: [],
        fallback_reason: null,
        message: 'Recommendations generated.',
      };
    }

    const items = (Array.isArray(data?.items) ? data.items : [])
      .map(normalizeOutfit)
      .filter(Boolean);

    return {
      items,
      count: typeof data?.count === 'number' ? data.count : items.length,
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
    return normalizeOutfit(response.data);
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to update outfit recommendation.'), {
      cause: error,
    });
  }
}

export async function deleteRecommendation(outfitId) {
  try {
    const response = await apiClient.delete(`${getEndpointBase()}/${outfitId}`);
    return response.data;
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to delete outfit recommendation.'), {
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
      comments:
        typeof payload.comments === 'string' && payload.comments.trim()
          ? payload.comments.trim().slice(0, 2000)
          : null,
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
