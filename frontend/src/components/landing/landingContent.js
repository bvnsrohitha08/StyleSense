import {
  CalendarDays,
  Compass,
  Fingerprint,
  Heart,
  MessageCircle,
  Shirt,
  ShoppingBag,
  Sparkles,
} from 'lucide-react';

export const LANDING_NAV_LINKS = [
  { label: 'Features', href: '#features' },
  { label: 'How it works', href: '#how-it-works' },
  { label: 'Explore styles', href: '#explore-styles' },
  { label: 'FAQ', href: '#faq' },
];

export const HERO_COLLAGE_IMAGES = [
  {
    src: '/images/landing/hero-minimalist.jpg',
    alt: 'Editorial look featuring a tailored warm ivory linen blazer and relaxed sage-olive pleated trousers',
    exampleLabel: 'Minimalist Linen',
    aspectClass: 'aspect-[4/5]',
    objectPosition: 'object-[center_18%]',
    width: 720,
    height: 960,
    isPriority: true,
  },
  {
    src: '/images/landing/hero-casual.jpg',
    alt: 'Casual everyday outfit pairing a cream cotton overshirt with neutral stone chinos',
    exampleLabel: 'Everyday Casual',
    aspectClass: 'aspect-[4/5]',
    objectPosition: 'object-[center_18%]',
    width: 720,
    height: 960,
    isPriority: false,
  },
  {
    src: '/images/landing/hero-streetwear.jpg',
    alt: 'Contemporary streetwear outfit with an olive structured overshirt, wide-leg ecru trousers, and minimal sneakers',
    exampleLabel: 'Soft Streetwear',
    aspectClass: 'aspect-[1/1]',
    objectPosition: 'object-[center_22%]',
    width: 720,
    height: 960,
    isPriority: false,
  },
  {
    src: '/images/landing/hero-accessories.jpg',
    alt: 'Editorial accessories flat-lay with a taupe leather tote bag, tortoiseshell sunglasses, and sage scarf',
    exampleLabel: 'Curated Details',
    aspectClass: 'aspect-[4/3]',
    objectPosition: 'object-center',
    width: 840,
    height: 627,
    isPriority: false,
  },
];

export const VALUE_PROPOSITIONS = [
  {
    key: 'personalized',
    title: 'Personalized to you',
    description:
      'Recommendations shaped around your personal aesthetic, fit comfort, and daily routine.',
    icon: Fingerprint,
  },
  {
    key: 'wardrobe',
    title: 'Inspired by your wardrobe',
    description:
      'Thoughtful outfit ideas designed to highlight and remix garments you already own.',
    icon: Shirt,
  },
  {
    key: 'ai',
    title: 'Powered by AI',
    description:
      'Multimodal styling guidance that adapts thoughtfully to your occasions and preferences.',
    icon: Sparkles,
  },
];

export const FEATURE_MODULES = [
  {
    key: 'style-dna',
    title: 'Style DNA',
    description:
      'Discover fashion aesthetics, personal style directions, and individual proportion preferences.',
    icon: Fingerprint,
    featured: true,
  },
  {
    key: 'preferences',
    title: 'Brands & Comfort Preferences',
    description:
      'Personalize upcoming recommendations around preferred brands, breathable fabrics, comfort, and budget.',
    icon: Heart,
    featured: false,
  },
  {
    key: 'closet',
    title: 'Digital Closet',
    description:
      'Organize your clothing items and uncover fresh everyday combinations from your existing wardrobe.',
    icon: Shirt,
    featured: false,
  },
  {
    key: 'recommendations',
    title: 'AI Outfit Recommendations',
    description:
      'Receive tailored outfit suggestions shaped by your style profile, wardrobe pieces, and occasion.',
    icon: Sparkles,
    featured: true,
  },
  {
    key: 'assistant',
    title: 'AI Fashion Assistant',
    description:
      'Explore styling guidance and thoughtful pairing ideas through a personal AI-powered fashion companion.',
    icon: MessageCircle,
    featured: false,
  },
  {
    key: 'shopping',
    title: 'Smart Shopping',
    description:
      'Discover complementary garments and accessories aligned with your existing closet and preferences.',
    icon: ShoppingBag,
    featured: false,
  },
  {
    key: 'calendar',
    title: 'Outfit Calendar',
    description:
      'Plan upcoming looks smoothly across workdays, travel, and special seasonal occasions.',
    icon: CalendarDays,
    featured: false,
  },
];

export const HOW_IT_WORKS_STEPS = [
  {
    step: '01',
    title: 'Define your style',
    description:
      'Share fashion preferences, preferred aesthetics, comfort requirements, and personal styling goals.',
    icon: Compass,
  },
  {
    step: '02',
    title: 'Build your digital closet',
    description:
      'Organize the clothes you already own and optionally provide visual inputs whenever you choose.',
    icon: Shirt,
  },
  {
    step: '03',
    title: 'Get personalized inspiration',
    description:
      'Discover intended AI-powered outfit ideas, styling guidance, and thoughtful outfit planning.',
    icon: Sparkles,
  },
];

export const AESTHETIC_CARDS = [
  {
    key: 'minimalist',
    name: 'Minimalist',
    description: 'Clean tailoring, tonal ivory layers, and calm architectural lines.',
    image: '/images/landing/aesthetic-minimalist.jpg',
    alt: 'Minimalist fashion look featuring a structured cream wool coat layered over tonal ivory knitwear',
    objectPosition: 'object-[center_14%]',
    width: 672,
    height: 900,
  },
  {
    key: 'classic',
    name: 'Classic',
    description: 'Structured navy tailoring, crisp shirting, and timeless staples.',
    image: '/images/landing/aesthetic-classic.jpg',
    alt: 'Classic fashion look featuring a structured deep navy wool blazer over a white poplin shirt and charcoal pleated trousers',
    objectPosition: 'object-[center_14%]',
    width: 672,
    height: 900,
  },
  {
    key: 'smart-casual',
    name: 'Smart Casual',
    description: 'Relaxed linen blazers paired with fine knits and versatile trousers.',
    image: '/images/landing/aesthetic-smart-casual.jpg',
    alt: 'Smart casual outfit pairing an unstructured olive linen blazer with a cream knit tee and taupe trousers',
    objectPosition: 'object-[center_14%]',
    width: 672,
    height: 900,
  },
  {
    key: 'streetwear',
    name: 'Streetwear',
    description: 'Oversized silhouettes, cargo trousers, and sneakers in urban settings.',
    image: '/images/landing/aesthetic-streetwear.jpg',
    alt: 'Contemporary streetwear outfit with an oversized charcoal geometric sweatshirt, sage cargo trousers, and sneakers on concrete steps',
    objectPosition: 'object-[center_18%]',
    width: 840,
    height: 627,
  },
  {
    key: 'ethnic',
    name: 'Ethnic & Fusion',
    description: 'Handloom textures, contemporary kurtas, and effortless cultural fusion.',
    image: '/images/landing/aesthetic-ethnic.jpg',
    alt: 'Indian ethnic and fusion outfit with an ivory handloom cotton kurta layered with a sage tailored waistcoat',
    objectPosition: 'object-[center_14%]',
    width: 672,
    height: 900,
  },
  {
    key: 'vintage',
    name: 'Vintage',
    description: 'Warm earth-toned corduroy, ribbed knits, and retro-inspired textures.',
    image: '/images/landing/aesthetic-vintage.jpg',
    alt: 'Vintage-inspired look with a rust-brown corduroy overshirt layered over a cream ribbed turtleneck',
    objectPosition: 'object-[center_18%]',
    width: 672,
    height: 900,
  },
];

export const STYLIST_PREVIEW_MESSAGES = [
  {
    role: 'user',
    label: 'Example prompt',
    text: 'What can I wear for a casual college day?',
  },
  {
    role: 'assistant',
    label: 'Illustrative stylist response',
    text: 'Try a relaxed cotton shirt, straight-leg jeans and comfortable sneakers. Add a lightweight layer for a polished everyday look.',
  },
];

export const PRIVACY_PRINCIPLES = [
  {
    title: 'Optional visual inputs',
    description:
      'Photographs are intended to remain optional—you can shape your style profile using preferences and garment details alone.',
  },
  {
    title: 'Preferences guide every suggestion',
    description:
      'Your comfort rules, favorite fabrics, and personal aesthetic boundaries guide how recommendations are formed.',
  },
  {
    title: 'Control over what you share',
    description:
      'StyleSense is designed so individuals decide what wardrobe or profile context they choose to include.',
  },
  {
    title: 'Built around comfort and inclusivity',
    description:
      'Styling ideas are intended to respect personal modesty, budget, climate, and everyday practicality.',
  },
];

export const FAQ_ITEMS = [
  {
    id: 'what-is-stylesense',
    question: 'What is StyleSense?',
    answer:
      'StyleSense is a generative AI-powered fashion recommendation and personal styling platform designed to bring together your style identity, existing wardrobe, and everyday outfit planning in one calm workspace.',
  },
  {
    id: 'how-personalization-works',
    question: 'How will StyleSense personalize outfit recommendations?',
    answer:
      'Planned recommendations will combine your Style DNA preferences, fabric and comfort priorities, budget settings, and digital closet items so suggested looks align with your real wardrobe and occasions.',
  },
  {
    id: 'upload-photo-required',
    question: 'Do I need to upload a photograph?',
    answer:
      'No. Visual inputs are intended to be optional. You will be able to explore style aesthetics, build a closet, and receive guidance using preference selections and garment descriptions alone.',
  },
  {
    id: 'use-existing-clothes',
    question: 'Can StyleSense recommend outfits using clothes I already own?',
    answer:
      'Yes, that is a core goal of the Digital Closet and AI Outfit Recommendation modules—helping you pair and rediscover garments already in your wardrobe before considering new additions.',
  },
  {
    id: 'multiple-aesthetics',
    question: 'Will StyleSense support different fashion aesthetics?',
    answer:
      'Yes. StyleSense is designed to be gender-inclusive and support diverse aesthetics ranging from Minimalist, Classic, and Smart Casual to Streetwear, Vintage, and Indian Ethnic & Fusion looks.',
  },
  {
    id: 'plan-upcoming-events',
    question: 'Can I plan outfits for upcoming events?',
    answer:
      'The planned Outfit Calendar module will allow you to organize and schedule outfits ahead of workdays, college schedules, trips, and special occasions.',
  },
  {
    id: 'current-availability',
    question: 'Is StyleSense currently available?',
    answer:
      'StyleSense is actively under development. The visual design system, navigation shell, and public landing page are complete, while authentication, wardrobe management, and AI styling features will be rolled out across upcoming phases.',
  },
];
