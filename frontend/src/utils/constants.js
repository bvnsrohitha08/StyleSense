import {
  Calendar,
  Compass,
  Fingerprint,
  Home,
  Settings,
  Shirt,
  ShoppingBag,
  SlidersHorizontal,
  Sparkles,
  User,
} from 'lucide-react';

export const ROUTES = {
  LANDING: '/',
  LOGIN: '/login',
  REGISTER: '/register',
  FORGOT_PASSWORD: '/forgot-password',
  RESET_PASSWORD: '/reset-password',
  DASHBOARD: '/dashboard',
  STYLE_DNA: '/style-dna',
  STYLE_DNA_AESTHETICS: '/style-dna/aesthetics',
  PREFERENCES: '/preferences',
  CLOSET: '/closet',
  RECOMMENDATIONS: '/recommendations',
  ASSISTANT: '/assistant',
  SHOPPING: '/shopping',
  CALENDAR: '/calendar',
  PROFILE: '/profile',
  SETTINGS: '/settings',
  DEV_COMPONENTS: '/dev/components',
};

export const NAV_DESTINATIONS = {
  dashboard: {
    key: 'dashboard',
    label: 'Home',
    title: 'Home Dashboard',
    path: ROUTES.DASHBOARD,
    icon: Home,
    description:
      'Your editorial StyleSense home base connecting daily outfit discovery, wardrobe curation, and upcoming occasion planning.',
  },
  styleDNA: {
    key: 'styleDNA',
    label: 'Style DNA',
    title: 'Style DNA',
    path: ROUTES.STYLE_DNA,
    icon: Fingerprint,
    description:
      'Define your personal aesthetic direction, preferred silhouettes, color harmony, and proportion profile.',
  },
  preferences: {
    key: 'preferences',
    label: 'Preferences',
    title: 'Preferences',
    path: ROUTES.PREFERENCES,
    icon: SlidersHorizontal,
    description:
      'Tailor favorite fabrics, fit comfort tolerances, preferred labels, and budget guidelines.',
  },
  closet: {
    key: 'closet',
    label: 'My Closet',
    mobileLabel: 'Closet',
    title: 'Digital Closet',
    path: ROUTES.CLOSET,
    icon: Shirt,
    description:
      'Organize, categorize, and revisit the pieces in your personal wardrobe for effortless everyday outfit pairing.',
  },
  recommendations: {
    key: 'recommendations',
    label: 'Outfits',
    drawerLabel: 'Outfit recommendations',
    title: 'Outfit Recommendations',
    path: ROUTES.RECOMMENDATIONS,
    icon: Compass,
    description:
      'Discover cohesive outfit pairings tailored to your Style DNA, wardrobe pieces, and upcoming occasions.',
  },
  assistant: {
    key: 'assistant',
    label: 'AI Stylist',
    title: 'AI Stylist',
    path: ROUTES.ASSISTANT,
    icon: Sparkles,
    description:
      'Converse with your multimodal AI personal stylist for thoughtful outfit feedback and styling guidance.',
  },
  shopping: {
    key: 'shopping',
    label: 'Shopping',
    title: 'Curated Shopping',
    path: ROUTES.SHOPPING,
    icon: ShoppingBag,
    description:
      'Explore wardrobe-completing additions aligned with your existing closet gaps, aesthetic preferences, and budget.',
  },
  calendar: {
    key: 'calendar',
    label: 'Calendar',
    title: 'Outfit Calendar',
    path: ROUTES.CALENDAR,
    icon: Calendar,
    description:
      'Plan looks ahead across workdays, travel, and upcoming social occasions in a seasonal calendar view.',
  },
  profile: {
    key: 'profile',
    label: 'My profile',
    drawerLabel: 'Profile',
    title: 'Your Profile',
    path: ROUTES.PROFILE,
    icon: User,
    description:
      'View your signed-in StyleSense account identity and manage your current session.',
  },
  settings: {
    key: 'settings',
    label: 'Settings',
    title: 'Account & App Settings',
    path: ROUTES.SETTINGS,
    icon: Settings,
    description:
      'Manage notification preferences, session privacy controls, and application settings.',
  },
};

/* Desktop & Laptop (>= 1024px) */
export const DESKTOP_PRIMARY_NAV = [
  NAV_DESTINATIONS.dashboard,
  NAV_DESTINATIONS.styleDNA,
  NAV_DESTINATIONS.closet,
  NAV_DESTINATIONS.recommendations,
  NAV_DESTINATIONS.assistant,
];

export const DESKTOP_EXPLORE_NAV = [
  NAV_DESTINATIONS.preferences,
  NAV_DESTINATIONS.shopping,
  NAV_DESTINATIONS.calendar,
];

/* Tablet (768px - 1023px) */
export const TABLET_PRIMARY_NAV = [
  NAV_DESTINATIONS.dashboard,
  NAV_DESTINATIONS.closet,
  NAV_DESTINATIONS.recommendations,
];

export const TABLET_MORE_NAV = [
  NAV_DESTINATIONS.styleDNA,
  NAV_DESTINATIONS.assistant,
  NAV_DESTINATIONS.preferences,
  NAV_DESTINATIONS.shopping,
  NAV_DESTINATIONS.calendar,
];

/* Mobile (< 768px) */
export const MOBILE_BOTTOM_NAV = [
  NAV_DESTINATIONS.dashboard,
  NAV_DESTINATIONS.styleDNA,
  NAV_DESTINATIONS.closet,
  NAV_DESTINATIONS.assistant,
];

export const ACCOUNT_NAV = [
  NAV_DESTINATIONS.profile,
  NAV_DESTINATIONS.settings,
];

export const DRAWER_NAV_GROUPS = [
  {
    title: 'Explore',
    items: [
      NAV_DESTINATIONS.recommendations,
      NAV_DESTINATIONS.preferences,
      NAV_DESTINATIONS.shopping,
      NAV_DESTINATIONS.calendar,
    ],
  },
];

export const MOBILE_MORE_PATHS = DRAWER_NAV_GROUPS.flatMap((group) =>
  group.items.map((item) => item.path)
);

export const PLACEHOLDER_DESTINATIONS = Object.values(NAV_DESTINATIONS);
