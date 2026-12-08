import {
  Compass,
  Fingerprint,
  Palette,
  SlidersHorizontal,
  Sparkles,
} from 'lucide-react';

export const STYLE_DNA_STEPS = [
  {
    id: 'identity',
    shortLabel: 'Identity',
    title: 'How does fashion fit your daily rhythm?',
    subtitle:
      'Pick the wardrobe role that best fits how you dress most days, or add your own.',
    required: true,
    editorialTag: 'Step 01 · Identity',
    editorialImage: '/images/landing/hero-minimalist.jpg',
    editorialAlt: 'Tailored beige coat layered over minimal ivory knitwear',
    editorialTip:
      'Your fashion identity anchors silhouette structure, formality balance, and everyday practicality across future outfit suggestions.',
  },
  {
    id: 'palette',
    shortLabel: 'Palette',
    title: 'Select colours you feel most effortless in.',
    subtitle:
      'Select colours you naturally reach for, or add your own custom colours.',
    required: false,
    editorialTag: 'Step 02 · Colour Harmony',
    editorialImage: '/images/landing/hero-accessories.jpg',
    editorialAlt: 'Curated neutral accessories, leather bag, and warm woven textures',
    editorialTip:
      'A focused colour palette helps keep wardrobe pieces naturally mixable so fewer garments create more cohesive outfits.',
  },
  {
    id: 'direction',
    shortLabel: 'Direction',
    title: 'Describe your styling direction.',
    subtitle:
      'Share the cuts, fabrics, occasions, or mood you want your wardrobe to lean toward.',
    required: false,
    editorialTag: 'Step 03 · Styling Vision',
    editorialImage: '/images/landing/stylist-preview.jpg',
    editorialAlt: 'Warm neutral capsule garments arranged neatly on wooden hangers',
    editorialTip:
      'Mention whether you favour relaxed drape, crisp tailoring, breathable fabrics, or polished casual versatility.',
  },
  {
    id: 'review',
    shortLabel: 'Review',
    title: 'Review your Style DNA profile.',
    subtitle:
      'Confirm your choices before saving. Any saved fashion aesthetics stay preserved.',
    required: false,
    editorialTag: 'Step 04 · Review & Save',
    editorialImage: '/images/landing/aesthetic-classic.jpg',
    editorialAlt: 'Classic tailored ivory blazer and pleated neutral trousers',
    editorialTip:
      'Your saved Style DNA guides future aesthetic pairings, fabric picks, and outfit recommendations.',
  },
];

export const USER_TYPE_OPTIONS = [
  {
    value: 'Creative Professional',
    label: 'Creative Professional',
    description:
      'Expressive tailoring, relaxed smart layers, and tactile fabrics suited for studio to dinner.',
    tag: 'Flexible & expressive',
  },
  {
    value: 'Corporate & Tailored',
    label: 'Corporate & Tailored',
    description:
      'Clean lines, refined suiting, and structured essentials built for polished workdays.',
    tag: 'Structured & crisp',
  },
  {
    value: 'Minimalist Everyday',
    label: 'Minimalist Everyday',
    description:
      'Timeless neutral staples, restrained proportions, and calm, repeatable outfits.',
    tag: 'Effortless & tonal',
  },
  {
    value: 'Student & Campus',
    label: 'Student & Campus',
    description:
      'Comfortable all-day layers, approachable denim, and versatile grab-and-go pairings.',
    tag: 'Grounded & practical',
  },
  {
    value: 'Occasion & Cultural',
    label: 'Occasion & Cultural',
    description:
      'Elevated silhouettes blending contemporary ease with celebratory or heritage styling.',
    tag: 'Elevated & expressive',
  },
];

export const CUSTOM_USER_TYPE_KEY = '__custom__';

export const COLOR_PALETTE_GROUPS = [
  {
    key: 'neutrals-earth',
    label: 'Neutrals & Earth',
    options: [
      { name: 'ivory', label: 'Ivory', hex: '#F6F2E6', isDark: false },
      { name: 'white', label: 'Crisp White', hex: '#FFFFFF', isDark: false },
      { name: 'sand', label: 'Warm Sand', hex: '#DED2BC', isDark: false },
      { name: 'camel', label: 'Camel', hex: '#B99364', isDark: false },
      { name: 'espresso', label: 'Espresso', hex: '#4B382D', isDark: true },
      { name: 'charcoal', label: 'Charcoal', hex: '#404543', isDark: true },
      { name: 'black', label: 'Obsidian Black', hex: '#1E201E', isDark: true },
    ],
  },
  {
    key: 'greens-blues',
    label: 'Greens & Blues',
    options: [
      { name: 'sage', label: 'Sage', hex: '#9CAF88', isDark: false },
      { name: 'olive', label: 'Olive', hex: '#5D6B48', isDark: true },
      { name: 'emerald', label: 'Emerald', hex: '#1D6E4C', isDark: true },
      { name: 'teal', label: 'Teal', hex: '#1F6870', isDark: true },
      { name: 'sky blue', label: 'Sky Blue', hex: '#8EC0E8', isDark: false },
      { name: 'slate blue', label: 'Slate Blue', hex: '#5F778D', isDark: true },
      { name: 'royal blue', label: 'Royal Blue', hex: '#2B509E', isDark: true },
      { name: 'navy', label: 'Midnight Navy', hex: '#28364A', isDark: true },
    ],
  },
  {
    key: 'warm-jewel',
    label: 'Warm & Jewel Tones',
    options: [
      { name: 'peach', label: 'Peach', hex: '#F2B494', isDark: false },
      { name: 'terracotta', label: 'Terracotta', hex: '#B86649', isDark: true },
      { name: 'mustard', label: 'Mustard', hex: '#C9982B', isDark: false },
      { name: 'blush pink', label: 'Blush Pink', hex: '#F2C6CE', isDark: false },
      { name: 'rose', label: 'Rose', hex: '#B55368', isDark: true },
      { name: 'cherry red', label: 'Cherry Red', hex: '#9E2235', isDark: true },
      { name: 'burgundy', label: 'Burgundy', hex: '#6E2D35', isDark: true },
      { name: 'lilac', label: 'Lilac', hex: '#D7C4E8', isDark: false },
      { name: 'lavender', label: 'Lavender', hex: '#C4B3DF', isDark: false },
      { name: 'plum', label: 'Plum', hex: '#5C3352', isDark: true },
    ],
  },
];

export const COLOR_PALETTE_OPTIONS = COLOR_PALETTE_GROUPS.flatMap(
  (group) => group.options
);

export const AESTHETIC_MEDIA_BY_NAME = {
  athleisure: {
    imageUrl: '/images/aesthetics/athleisure.jpg',
    altText:
      'Athleisure charcoal cropped zip track jacket over a ribbed oat top, sleek sage-slate leggings, and crisp white sneakers',
    objectPosition: '50% 8%',
  },
  bohemian: {
    imageUrl: '/images/aesthetics/bohemian.jpg',
    altText:
      'Bohemian embroidered terracotta blouse with an earthy ochre tiered skirt, woven raffia bag, and layered brass bangles',
    objectPosition: '50% 8%',
  },
  casual: {
    imageUrl: '/images/landing/stylist-preview.jpg',
    altText:
      'Casual olive cotton overshirt over a relaxed collared shirt paired with everyday blue denim jeans and white sneakers',
    objectPosition: '50% 8%',
  },
  classic: {
    imageUrl: '/images/landing/aesthetic-classic.jpg',
    altText:
      'Classic structured navy blazer over a crisp white shirt with charcoal wool trousers and leather loafers',
    objectPosition: '50% 10%',
  },
  contemporary: {
    imageUrl: '/images/aesthetics/contemporary.jpg',
    altText:
      'Contemporary sculptural slate asymmetrical cropped trench over an ink-black mock-neck knit and wide ivory trousers',
    objectPosition: '50% 10%',
  },
  formal: {
    imageUrl: '/images/aesthetics/formal.jpg',
    altText:
      'Formal tailored midnight-black worsted wool two-piece business suit with crisp white dress shirt and silk tie',
    objectPosition: '50% 8%',
  },
  minimalist: {
    imageUrl: '/images/landing/aesthetic-minimalist.jpg',
    altText:
      'Minimalist monochrome ivory wool overcoat layered over a textured cream knit and tailored trousers',
    objectPosition: '50% 10%',
  },
  'old money': {
    imageUrl: '/images/aesthetics/old-money.jpg',
    altText:
      'Old Money cream cable-knit cashmere sweater layered over a striped Oxford shirt and pleated camel wool trousers',
    objectPosition: '50% 12%',
  },
  'smart casual': {
    imageUrl: '/images/landing/aesthetic-smart-casual.jpg',
    altText:
      'Smart Casual olive linen blazer layered over a cream knit top and relaxed taupe trousers',
    objectPosition: '50% 8%',
  },
  streetwear: {
    imageUrl: '/images/landing/aesthetic-streetwear.jpg',
    altText:
      'Streetwear oversized charcoal graphic sweatshirt paired with olive cargo trousers and sneakers',
    objectPosition: '50% 8%',
  },
  vintage: {
    imageUrl: '/images/landing/aesthetic-vintage.jpg',
    altText:
      'Vintage warm rust corduroy overshirt styled with a ribbed cream turtleneck and heritage wool trousers',
    objectPosition: '50% 14%',
  },
  y2k: {
    imageUrl: '/images/aesthetics/y2k.jpg',
    altText:
      'Y2K sky-blue ringer baby tee, low-slung wide-leg indigo cargo denim, tinted oval sunglasses, and silver shoulder bag',
    objectPosition: '50% 10%',
  },
  'ethnic fusion': {
    imageUrl: '/images/landing/aesthetic-ethnic.jpg',
    altText:
      'Ethnic Fusion sage bandhgala waistcoat paired with cream tailored separates',
    objectPosition: '50% 8%',
  },
};

const PRESET_COLOR_LABELS = new Map(
  [
    ...COLOR_PALETTE_OPTIONS.map((option) => [
      option.name.toLowerCase(),
      option.label,
    ]),
    ['white', 'White'],
    ['black', 'Black'],
  ]
);

export function formatColorDisplayLabel(colorName) {
  if (typeof colorName !== 'string') return '';
  const trimmed = colorName.trim();
  if (!trimmed) return '';
  return PRESET_COLOR_LABELS.get(trimmed.toLowerCase()) || trimmed;
}

export const STYLE_PROMPT_CHIPS = [
  'Relaxed minimalist layers with breathable natural textiles',
  'Structured tailored silhouettes for office and meetings',
  'Warm neutral tones with subtle earthy accents',
  'Versatile smart-casual pieces that mix effortlessly',
  'Comfortable all-day fits without sacrificing polish',
];

export const PERSONALIZATION_PILLARS = [
  {
    key: 'identity',
    title: 'Personal fashion identity',
    description: 'Your lifestyle rhythm and wardrobe direction.',
    icon: Fingerprint,
    status: 'Available',
  },
  {
    key: 'aesthetics',
    title: 'Fashion aesthetics',
    description: 'Visual moodboards curated around minimalist to tailored cuts.',
    icon: Compass,
    status: 'Available',
  },
  {
    key: 'lifestyle',
    title: 'Colour harmony',
    description: 'Shades and tonal anchors that coordinate seamlessly.',
    icon: Palette,
    status: 'Available',
  },
  {
    key: 'preferences',
    title: 'Brands and comfort',
    description: 'Fit tolerances, fabric priorities, and trusted labels.',
    icon: SlidersHorizontal,
    status: 'Available',
  },
  {
    key: 'recommendations',
    title: 'Personalized recommendations',
    description: 'Context-aware outfit pairings built from your preferences.',
    icon: Sparkles,
    status: 'Coming soon',
  },
];
