export const CLOSET_CATEGORY_OPTIONS = [
  { value: 'tops', label: 'Tops & Shirts' },
  { value: 'bottoms', label: 'Bottoms & Trousers' },
  { value: 'dresses', label: 'Dresses & Jumpsuits' },
  { value: 'outerwear', label: 'Outerwear & Layers' },
  { value: 'ethnic', label: 'Ethnic & Fusion' },
  { value: 'footwear', label: 'Footwear' },
  { value: 'accessories', label: 'Accessories & Bags' },
  { value: 'activewear', label: 'Activewear' },
  { value: 'loungewear', label: 'Loungewear' },
];

export const CLOSET_SEASON_OPTIONS = [
  { value: 'spring', label: 'Spring' },
  { value: 'summer', label: 'Summer' },
  { value: 'monsoon', label: 'Monsoon' },
  { value: 'autumn', label: 'Autumn' },
  { value: 'winter', label: 'Winter' },
  { value: 'all-season', label: 'All-Season' },
];

export const CLOSET_OCCASION_OPTIONS = [
  { value: 'casual', label: 'Casual' },
  { value: 'work', label: 'Work & Office' },
  { value: 'formal', label: 'Formal' },
  { value: 'party', label: 'Evening & Party' },
  { value: 'festive', label: 'Festive' },
  { value: 'travel', label: 'Travel' },
  { value: 'workout', label: 'Workout' },
];

export const CLOSET_COLOR_SUGGESTIONS = [
  { value: 'ivory', label: 'Ivory', hex: '#F4F1EA' },
  { value: 'white', label: 'White', hex: '#FFFFFF' },
  { value: 'black', label: 'Black', hex: '#232323' },
  { value: 'beige', label: 'Beige', hex: '#D8C7AE' },
  { value: 'sage', label: 'Sage', hex: '#98A889' },
  { value: 'olive', label: 'Olive', hex: '#55694C' },
  { value: 'navy', label: 'Navy', hex: '#25354E' },
  { value: 'blue', label: 'Blue', hex: '#4B6F99' },
  { value: 'brown', label: 'Brown', hex: '#6E4F3A' },
  { value: 'terracotta', label: 'Terracotta', hex: '#B96449' },
  { value: 'burgundy', label: 'Burgundy', hex: '#6D2C3A' },
  { value: 'charcoal', label: 'Charcoal', hex: '#4A4E52' },
];

export const CLOSET_FABRIC_SUGGESTIONS = [
  'cotton',
  'linen',
  'silk',
  'wool',
  'denim',
  'viscose',
  'cashmere',
  'khadi',
  'knit',
  'leather',
  'polyester',
];

export const CLOSET_SIZE_SUGGESTIONS = [
  'XS',
  'S',
  'M',
  'L',
  'XL',
  'XXL',
  'Free Size',
  '28',
  '30',
  '32',
  '34',
];

export const CLOSET_IMAGE_CONSTRAINTS = {
  ALLOWED_TYPES: ['image/jpeg', 'image/png', 'image/webp'],
  MAX_SIZE_BYTES: 5 * 1024 * 1024,
  MAX_SIZE_MB: 5,
};

export const CLOSET_FIELD_LIMITS = {
  NAME_MAX: 150,
  CATEGORY_MAX: 100,
  SUBCATEGORY_MAX: 100,
  COLOR_MAX: 100,
  FABRIC_MAX: 100,
  SIZE_MAX: 50,
  TAG_MAX: 40,
  TAGS_MAX_COUNT: 20,
};

const CATEGORY_LABELS = new Map(
  CLOSET_CATEGORY_OPTIONS.map((opt) => [opt.value, opt.label])
);
const SEASON_SET = new Set(CLOSET_SEASON_OPTIONS.map((opt) => opt.value));
const OCCASION_SET = new Set(CLOSET_OCCASION_OPTIONS.map((opt) => opt.value));

export function formatCategoryLabel(value) {
  if (!value || typeof value !== 'string') return 'Uncategorized';
  const clean = value.trim().toLowerCase();
  if (CATEGORY_LABELS.has(clean)) {
    return CATEGORY_LABELS.get(clean);
  }
  return clean
    .split(/[-_\s]+/)
    .filter(Boolean)
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(' ');
}

export function formatTitleCase(value) {
  if (!value || typeof value !== 'string') return '';
  return value
    .trim()
    .split(/[-_\s]+/)
    .filter(Boolean)
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(' ');
}

export function partitionItemTags(tags = []) {
  const seasons = [];
  const occasions = [];
  const custom = [];
  const seen = new Set();

  if (!Array.isArray(tags)) {
    return { seasons, occasions, custom };
  }

  for (const raw of tags) {
    if (typeof raw !== 'string') continue;
    const clean = raw.trim().toLowerCase();
    if (!clean || seen.has(clean)) continue;
    seen.add(clean);

    if (SEASON_SET.has(clean)) {
      seasons.push(clean);
    } else if (OCCASION_SET.has(clean)) {
      occasions.push(clean);
    } else {
      custom.push(clean);
    }
  }

  return { seasons, occasions, custom };
}

export function combineItemTags(seasons = [], occasions = [], custom = []) {
  const seen = new Set();
  const combined = [];

  for (const raw of [...seasons, ...occasions, ...custom]) {
    if (typeof raw !== 'string') continue;
    const clean = raw.trim().toLowerCase().slice(0, CLOSET_FIELD_LIMITS.TAG_MAX);
    if (!clean || seen.has(clean)) continue;
    seen.add(clean);
    combined.push(clean);
    if (combined.length >= CLOSET_FIELD_LIMITS.TAGS_MAX_COUNT) break;
  }

  return combined;
}

export function validateClosetImageFile(file) {
  if (!file) {
    return { valid: false, error: 'Please select an image file.' };
  }

  const mime = typeof file.type === 'string' ? file.type.toLowerCase().trim() : '';
  const nameLower = typeof file.name === 'string' ? file.name.toLowerCase() : '';
  const inferredMime =
    mime ||
    (nameLower.endsWith('.jpg') || nameLower.endsWith('.jpeg')
      ? 'image/jpeg'
      : nameLower.endsWith('.png')
        ? 'image/png'
        : nameLower.endsWith('.webp')
          ? 'image/webp'
          : '');

  if (!CLOSET_IMAGE_CONSTRAINTS.ALLOWED_TYPES.includes(inferredMime)) {
    return {
      valid: false,
      error:
        'Unsupported image format. Please choose a JPEG, PNG, or WebP photo.',
    };
  }

  if (file.size <= 0) {
    return { valid: false, error: 'Selected image file is empty.' };
  }

  if (file.size > CLOSET_IMAGE_CONSTRAINTS.MAX_SIZE_BYTES) {
    return {
      valid: false,
      error: `Image exceeds the ${CLOSET_IMAGE_CONSTRAINTS.MAX_SIZE_MB} MB size limit.`,
    };
  }

  return { valid: true, mimeType: inferredMime, error: '' };
}
