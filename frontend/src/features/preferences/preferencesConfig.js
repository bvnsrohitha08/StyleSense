export const FIT_OPTIONS = [
  {
    value: 'slim',
    label: 'Slim fit',
    description: 'Closer cut with sharp, streamlined proportions.',
  },
  {
    value: 'regular',
    label: 'Regular fit',
    description: 'Classic balanced silhouette for everyday wear.',
  },
  {
    value: 'relaxed',
    label: 'Relaxed fit',
    description: 'Easy drape with extra room through body and sleeves.',
  },
  {
    value: 'oversized',
    label: 'Oversized fit',
    description: 'Generous boxy proportions and street-inspired volume.',
  },
  {
    value: 'tailored',
    label: 'Tailored fit',
    description: 'Structured contours shaped cleanly at shoulders and waist.',
  },
];

export const FABRIC_OPTIONS = [
  { value: 'cotton', label: 'Cotton' },
  { value: 'linen', label: 'Linen' },
  { value: 'denim', label: 'Denim' },
  { value: 'silk', label: 'Silk' },
  { value: 'wool', label: 'Wool' },
  { value: 'polyester', label: 'Polyester' },
  { value: 'merino', label: 'Merino' },
];

export const COMFORT_OPTIONS = [
  {
    key: 'breathable',
    label: 'Breathable',
    aliases: ['breathability'],
  },
  {
    key: 'lightweight',
    label: 'Lightweight',
    aliases: [],
  },
  {
    key: 'stretchable',
    label: 'Stretchable',
    aliases: ['stretch'],
  },
  {
    key: 'soft_fabrics',
    label: 'Soft fabrics',
    aliases: ['soft', 'softness'],
  },
  {
    key: 'loose_fitting',
    label: 'Loose-fitting',
    aliases: ['loose'],
  },
  {
    key: 'easy_movement',
    label: 'Easy movement',
    aliases: ['mobility', 'movement'],
  },
];

export const BUDGET_LIMITS = {
  MIN_RUPEES: 0,
  MAX_RUPEES: 500000,
  CURRENCY: 'INR',
};

export const BUDGET_PRESETS = [
  { label: '₹500 – ₹2,000', minRupees: 500, maxRupees: 2000 },
  { label: '₹1,500 – ₹5,000', minRupees: 1500, maxRupees: 5000 },
  { label: '₹3,000 – ₹10,000', minRupees: 3000, maxRupees: 10000 },
  { label: '₹5,000 – ₹20,000', minRupees: 5000, maxRupees: 20000 },
];

export function paiseToRupees(minorUnits) {
  if (typeof minorUnits !== 'number' || !Number.isFinite(minorUnits)) {
    return null;
  }
  return Math.round(minorUnits / 100);
}

export function rupeesToPaise(rupees) {
  if (rupees === null || rupees === undefined || rupees === '') {
    return null;
  }
  const num = Number(rupees);
  if (!Number.isFinite(num) || num < 0) return null;
  return Math.round(num * 100);
}

export function formatInrAmount(rupees) {
  if (typeof rupees !== 'number' || !Number.isFinite(rupees)) return '';
  return `₹${Math.round(rupees).toLocaleString('en-IN')}`;
}

export function formatBudgetRangeLabel(minRupees, maxRupees) {
  const hasMin = typeof minRupees === 'number' && Number.isFinite(minRupees);
  const hasMax = typeof maxRupees === 'number' && Number.isFinite(maxRupees);
  if (hasMin && hasMax) {
    return `${formatInrAmount(minRupees)} – ${formatInrAmount(maxMaxSafe(minRupees, maxRupees))} per item`;
  }
  if (hasMin) {
    return `From ${formatInrAmount(minRupees)} per item`;
  }
  if (hasMax) {
    return `Up to ${formatInrAmount(maxRupees)} per item`;
  }
  return '';
}

function maxMaxSafe(minVal, maxVal) {
  return maxVal < minVal ? minVal : maxVal;
}

export function formatFitLabel(fitValue) {
  if (typeof fitValue !== 'string' || !fitValue.trim()) return '';
  const clean = fitValue.trim().toLowerCase();
  const match = FIT_OPTIONS.find((opt) => opt.value === clean);
  if (match) return match.label;
  return clean.charAt(0).toUpperCase() + clean.slice(1);
}

export function formatFabricLabel(fabricValue) {
  if (typeof fabricValue !== 'string' || !fabricValue.trim()) return '';
  const clean = fabricValue.trim().toLowerCase();
  const match = FABRIC_OPTIONS.find((opt) => opt.value === clean);
  if (match) return match.label;
  return clean.charAt(0).toUpperCase() + clean.slice(1);
}

export function formatComfortLabels(comfortKeys = []) {
  return comfortKeys.map((key) => {
    const match = COMFORT_OPTIONS.find((opt) => opt.key === key);
    return match ? match.label : key.replaceAll('_', ' ');
  });
}

export function getBrandMonogram(name = '') {
  const words = String(name || '')
    .replace(/&/g, ' ')
    .trim()
    .split(/\s+/)
    .filter(Boolean);
  if (words.length >= 2) {
    return `${words[0][0]}${words[1][0]}`.toUpperCase();
  }
  return (words[0] || 'BR').slice(0, 2).toUpperCase();
}
