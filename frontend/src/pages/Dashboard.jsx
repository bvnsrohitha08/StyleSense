import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Calendar,
  Compass,
  RefreshCw,
  Shirt,
  ShoppingBag,
  Sparkles,
} from 'lucide-react';
import Badge from '../components/common/Badge.jsx';
import Button from '../components/common/Button.jsx';
import Card from '../components/common/Card.jsx';
import ErrorMessage from '../components/common/ErrorMessage.jsx';
import Skeleton from '../components/common/Skeleton.jsx';
import {
  extractPreferencesError,
  getUserPreferencesBundleRequest,
} from '../features/preferences/preferencesApi.js';
import {
  formatBudgetRangeLabel,
  formatComfortLabels,
  formatFabricLabel,
  formatFitLabel,
} from '../features/preferences/preferencesConfig.js';
import {
  extractStyleDnaError,
  getStyleDnaRequest,
  resolveAestheticMedia,
} from '../features/styleDNA/styleDNAApi.js';
import { listCalendarEvents } from '../features/calendar/calendarApi.js';
import { addDaysIso, formatShortDate, todayIso } from '../features/calendar/calendarUtils.js';
import { listClosetItemsRequest } from '../features/closet/closetApi.js';
import { listRecommendations } from '../features/recommendations/recommendationApi.js';
import {
  COLOR_PALETTE_OPTIONS,
  formatColorDisplayLabel,
} from '../features/styleDNA/styleDNAConfig.js';
import { useAuth } from '../hooks/useAuth.js';
import { ROUTES } from '../utils/constants.js';

function getSwatchHex(colorName) {
  const clean = typeof colorName === 'string' ? colorName.trim().toLowerCase() : '';
  const match = COLOR_PALETTE_OPTIONS.find(
    (opt) => opt.name.toLowerCase() === clean
  );
  return match ? match.hex : null;
}

function getGreetingFirstName(user) {
  const full = typeof user?.fullName === 'string' ? user.fullName.trim() : '';
  if (full) {
    return full.split(/\s+/)[0];
  }
  return '';
}

function buildPreferenceSummaryTokens(preferences) {
  if (!preferences) return [];
  const tokens = [];
  if (preferences.preferredFit) {
    tokens.push(formatFitLabel(preferences.preferredFit));
  }
  for (const fabric of preferences.preferredFabrics || []) {
    tokens.push(formatFabricLabel(fabric));
  }
  for (const label of formatComfortLabels(preferences.comfortKeys || [])) {
    tokens.push(label);
  }
  if (Array.isArray(preferences.brands) && preferences.brands.length > 0) {
    const brandNames = preferences.brands.slice(0, 3).map((b) => b.name);
    if (preferences.brands.length > 3) {
      brandNames.push(`+${preferences.brands.length - 3} more`);
    }
    tokens.push(brandNames.join(', '));
  }
  const budgetLabel = formatBudgetRangeLabel(
    preferences.budgetMinRupees,
    preferences.budgetMaxRupees
  );
  if (budgetLabel) {
    tokens.push(budgetLabel);
  }
  return tokens;
}

function DashboardContent({ user }) {
  const firstName = getGreetingFirstName(user);

  const [dnaState, setDnaState] = useState({
    loading: true,
    error: '',
    data: null,
  });
  const [prefsState, setPrefsState] = useState({
    loading: true,
    error: '',
    data: null,
  });
  const [closetCount, setClosetCount] = useState(null);
  const [outfitCount, setOutfitCount] = useState(null);
  const [upcomingEvents, setUpcomingEvents] = useState([]);

  const fetchStyleDnaSection = useCallback(async () => {
    setDnaState((prev) => ({ ...prev, loading: true, error: '' }));
    try {
      const data = await getStyleDnaRequest();
      setDnaState({ loading: false, error: '', data });
    } catch (error) {
      setDnaState({
        loading: false,
        error: extractStyleDnaError(
          error,
          'Unable to load your Style DNA summary right now.'
        ),
        data: null,
      });
    }
  }, []);

  const fetchPrefsSection = useCallback(async () => {
    setPrefsState((prev) => ({ ...prev, loading: true, error: '' }));
    try {
      const data = await getUserPreferencesBundleRequest();
      setPrefsState({ loading: false, error: '', data });
    } catch (error) {
      setPrefsState({
        loading: false,
        error: extractPreferencesError(
          error,
          'Unable to load your brand and comfort preferences right now.'
        ),
        data: null,
      });
    }
  }, []);

  useEffect(() => {
    let active = true;

    const today = todayIso();

    Promise.allSettled([
      getStyleDnaRequest(),
      getUserPreferencesBundleRequest(),
      listClosetItemsRequest({ limit: 100 }),
      listRecommendations({ limit: 50 }),
      listCalendarEvents({
        start_date: today,
        end_date: addDaysIso(today, 30),
        limit: 20,
      }),
    ]).then(([dnaRes, prefsRes, closetRes, recRes, calRes]) => {
      if (!active) return;

      if (dnaRes.status === 'fulfilled') {
        setDnaState({ loading: false, error: '', data: dnaRes.value });
      } else {
        setDnaState({
          loading: false,
          error: extractStyleDnaError(
            dnaRes.reason,
            'Unable to load your Style DNA summary right now.'
          ),
          data: null,
        });
      }

      if (prefsRes.status === 'fulfilled') {
        setPrefsState({ loading: false, error: '', data: prefsRes.value });
      } else {
        setPrefsState({
          loading: false,
          error: extractPreferencesError(
            prefsRes.reason,
            'Unable to load your brand and comfort preferences right now.'
          ),
          data: null,
        });
      }

      if (closetRes.status === 'fulfilled') {
        setClosetCount(closetRes.value.items?.length ?? closetRes.value.count ?? 0);
      }

      if (recRes.status === 'fulfilled') {
        setOutfitCount(recRes.value.count ?? recRes.value.items?.length ?? 0);
      }

      if (calRes.status === 'fulfilled') {
        setUpcomingEvents(Array.isArray(calRes.value?.items) ? calRes.value.items : []);
      }
    });

    return () => {
      active = false;
    };
  }, []);

  const styleDna = dnaState.data;
  const savedAesthetics = styleDna?.aesthetics || [];
  const previewAesthetics = savedAesthetics.slice(0, 3);
  const preferences = prefsState.data;

  const hasDnaIdentity = Boolean(styleDna?.userType);
  const hasAesthetics = savedAesthetics.length > 0;
  const hasPreferences = Boolean(preferences?.hasSavedPreferences);

  const journeyReady =
    !dnaState.loading &&
    !prefsState.loading &&
    !dnaState.error &&
    !prefsState.error;

  const completedModulesCount =
    (hasDnaIdentity ? 1 : 0) +
    (hasAesthetics ? 1 : 0) +
    (hasPreferences ? 1 : 0);

  const progressPercent = journeyReady
    ? Math.round((completedModulesCount / 3) * 100)
    : 0;

  const nextPersonalizationRoute = !hasDnaIdentity
    ? ROUTES.STYLE_DNA
    : !hasAesthetics
      ? ROUTES.STYLE_DNA_AESTHETICS
      : !hasPreferences
        ? ROUTES.PREFERENCES
        : ROUTES.STYLE_DNA;

  const nextPersonalizationCopy = !journeyReady
    ? 'Finish loading your personalization progress.'
    : completedModulesCount === 3
      ? 'Style DNA, Fashion Aesthetics, and Comfort Preferences are all set.'
      : !hasDnaIdentity
        ? 'Start by defining your Style DNA identity and colour harmony.'
        : !hasAesthetics
          ? 'Explore curated fashion aesthetics to sharpen your look.'
          : 'Add your preferred brands, fabrics, fit, and INR budget.';

  const prefTokens = buildPreferenceSummaryTokens(preferences);

  const closetBadgeLabel =
    typeof closetCount === 'number' && closetCount > 0
      ? `${closetCount} ${closetCount === 1 ? 'piece' : 'pieces'}`
      : 'Open';

  const outfitsBadgeLabel =
    typeof outfitCount === 'number' && outfitCount > 0
      ? `${outfitCount} ${outfitCount === 1 ? 'look' : 'looks'}`
      : 'Open';

  const nextScheduled = upcomingEvents[0] || null;
  const calendarBadgeLabel =
    upcomingEvents.length > 0
      ? `${upcomingEvents.length} upcoming`
      : 'Open';
  const calendarDescription = nextScheduled
    ? `Next: ${nextScheduled.title} (${formatShortDate(nextScheduled.event_date)})`
    : 'Plan your looks ahead';

  const styleEssentials = [
    {
      key: 'closet',
      title: 'My Closet',
      description: 'Manage your wardrobe',
      path: ROUTES.CLOSET,
      icon: Shirt,
      badgeLabel: closetBadgeLabel,
      badgeVariant: 'success',
    },
    {
      key: 'recommendations',
      title: 'AI Outfits',
      description: 'Curate wardrobe pairings',
      path: ROUTES.RECOMMENDATIONS,
      icon: Compass,
      badgeLabel: outfitsBadgeLabel,
      badgeVariant: 'success',
    },
    {
      key: 'calendar',
      title: 'Outfit Planner',
      description: calendarDescription,
      path: ROUTES.CALENDAR,
      icon: Calendar,
      badgeLabel: calendarBadgeLabel,
      badgeVariant: 'success',
    },
    {
      key: 'shopping',
      title: 'Shopping',
      description: 'Wardrobe additions & wishlist',
      path: ROUTES.SHOPPING,
      icon: ShoppingBag,
      badgeLabel: 'Open',
      badgeVariant: 'success',
    },
    {
      key: 'assistant',
      title: 'AI Stylist',
      description: 'Personal styling studio',
      path: ROUTES.ASSISTANT,
      icon: Sparkles,
      badgeLabel: 'Open',
      badgeVariant: 'success',
    },
  ];

  return (
    <div className="mx-auto w-full max-w-[1200px] min-w-0 space-y-6 sm:space-y-7">
      {/* Section A — Personalized Welcome */}
      <section aria-labelledby="dashboard-welcome-heading">
        <Card
          surface="surface"
          padding="none"
          bordered
          className="overflow-hidden p-5 sm:p-6 lg:p-7"
        >
          <div className="grid grid-cols-1 md:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)] items-center gap-5 md:gap-6">
            <div className="min-w-0 space-y-2.5">
              <p className="text-[11px] sm:text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.08em] text-[var(--color-primary)]">
                YOUR PERSONAL FASHION SPACE
              </p>
              <h1
                id="dashboard-welcome-heading"
                className="font-heading text-[1.75rem] sm:text-[length:var(--text-h1)] leading-[1.12] text-[var(--color-text-primary)]"
              >
                {firstName ? `Hello, ${firstName}.` : 'Hello there.'}
              </h1>
              <p className="max-w-[44ch] text-[length:var(--text-small)] sm:text-[length:var(--text-body)] leading-[var(--leading-body)] text-[var(--color-text-secondary)]">
                Discover your style. Dress with confidence.
              </p>
            </div>

            <div className="w-full overflow-hidden rounded-[var(--radius-image)] border border-[var(--color-border)] bg-[#F5F3EA] aspect-[4/3] max-h-[190px] sm:max-h-[210px]">
              <img
                src="/images/landing/hero-accessories.jpg"
                alt="Minimalist beige leather tote, sage linen scarf, and sunlit editorial accessories"
                className="h-full w-full object-cover object-center"
              />
            </div>
          </div>
        </Card>
      </section>

      {/* Section B — Style DNA & Style Journey */}
      <section
        aria-label="Style DNA and personalization progress"
        className="grid grid-cols-1 md:grid-cols-2 gap-4 sm:gap-5"
      >
        {/* Card 1: Your Style DNA */}
        <Card
          surface="surface"
          padding="none"
          bordered
          className="flex min-h-[172px] flex-col justify-between bg-[#DCE4D3]/65 border-[#C9CFC0] p-5 sm:p-6"
        >
          {dnaState.loading ? (
            <div className="space-y-3" aria-busy="true">
              <Skeleton width="120px" height="14px" />
              <Skeleton width="210px" height="28px" />
              <Skeleton width="80%" height="20px" />
            </div>
          ) : dnaState.error ? (
            <div className="space-y-3">
              <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.08em] text-[#55694C]">
                YOUR STYLE DNA
              </p>
              <ErrorMessage
                variant="error"
                title="Could not load Style DNA"
                message={dnaState.error}
              />
              <Button
                type="button"
                variant="outline"
                size="sm"
                leftIcon={<RefreshCw size={14} />}
                onClick={fetchStyleDnaSection}
              >
                Try again
              </Button>
            </div>
          ) : hasDnaIdentity ? (
            <>
              <div className="space-y-3">
                <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.08em] text-[#55694C]">
                  YOUR STYLE DNA
                </p>
                <h2 className="font-heading text-[length:var(--text-h3)] leading-snug text-[#30392B]">
                  {styleDna.userType}
                </h2>
                {styleDna.preferredColors.length > 0 ? (
                  <div className="flex flex-wrap items-center gap-x-3.5 gap-y-1.5">
                    {styleDna.preferredColors.slice(0, 6).map((color) => {
                      const hex = getSwatchHex(color);
                      return (
                        <span
                          key={color}
                          className="inline-flex items-center gap-1.5 text-[length:var(--text-small)] font-medium text-[#30392B]"
                        >
                          <span
                            aria-hidden="true"
                            style={{ backgroundColor: hex || '#A4B494' }}
                            className="h-3 w-3 shrink-0 rounded-full border border-[#30392B]/25"
                          />
                          <span>{formatColorDisplayLabel(color)}</span>
                        </span>
                      );
                    })}
                    {styleDna.preferredColors.length > 6 && (
                      <span className="text-[length:var(--text-caption)] font-medium text-[#55694C]">
                        +{styleDna.preferredColors.length - 6} more
                      </span>
                    )}
                  </div>
                ) : (
                  <p className="text-[length:var(--text-small)] text-[#55694C]">
                    No preferred colours added yet.
                  </p>
                )}
              </div>

              <div className="pt-4">
                <Link
                  to={ROUTES.STYLE_DNA}
                  className="inline-flex min-h-[36px] items-center gap-1.5 text-[length:var(--text-small)] font-semibold text-[#30392B] no-underline hover:text-[#55694C] transition-colors"
                >
                  <span>Explore your profile</span>
                  <ArrowRight size={15} aria-hidden="true" />
                </Link>
              </div>
            </>
          ) : (
            <>
              <div className="space-y-2">
                <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.08em] text-[#55694C]">
                  YOUR STYLE DNA
                </p>
                <h2 className="font-heading text-[length:var(--text-h3)] leading-snug text-[#30392B]">
                  Define your style identity.
                </h2>
                <p className="text-[length:var(--text-small)] text-[#55694C]">
                  Complete your Style DNA questionnaire to anchor your wardrobe role and colour harmony.
                </p>
              </div>

              <div className="pt-4">
                <Link
                  to={ROUTES.STYLE_DNA}
                  className="inline-flex min-h-[36px] items-center gap-1.5 text-[length:var(--text-small)] font-semibold text-[#30392B] no-underline hover:text-[#55694C] transition-colors"
                >
                  <span>Explore your profile</span>
                  <ArrowRight size={15} aria-hidden="true" />
                </Link>
              </div>
            </>
          )}
        </Card>

        {/* Card 2: Style Journey */}
        <Card
          surface="elevated"
          padding="none"
          bordered
          className="flex min-h-[172px] flex-col justify-between p-5 sm:p-6"
        >
          {dnaState.loading || prefsState.loading ? (
            <div className="space-y-3" aria-busy="true">
              <Skeleton width="120px" height="14px" />
              <Skeleton width="180px" height="28px" />
              <Skeleton width="100%" height="8px" />
              <Skeleton width="70%" height="16px" />
            </div>
          ) : (
            <>
              <div className="space-y-3">
                <div className="flex items-center justify-between gap-2">
                  <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.08em] text-[var(--color-primary)]">
                    STYLE JOURNEY
                  </p>
                  {journeyReady ? (
                    <span className="text-[length:var(--text-caption)] font-semibold text-[var(--color-text-secondary)]">
                      {completedModulesCount} of 3 complete
                    </span>
                  ) : (
                    <span className="text-[length:var(--text-caption)] font-medium text-[var(--color-text-secondary)]">
                      Status partial
                    </span>
                  )}
                </div>

                <h2 className="font-heading text-[length:var(--text-h3)] leading-snug text-[var(--color-text-primary)]">
                  Make it yours.
                </h2>

                {journeyReady ? (
                  <div className="space-y-1.5">
                    <div
                      role="progressbar"
                      aria-label="Personalization progress"
                      aria-valuemin={0}
                      aria-valuemax={3}
                      aria-valuenow={completedModulesCount}
                      className="h-2 w-full overflow-hidden rounded-full bg-[var(--color-accent)]/60"
                    >
                      <div
                        style={{ width: `${progressPercent}%` }}
                        className="h-full rounded-full bg-[var(--color-primary)] transition-[width] duration-300"
                      />
                    </div>
                    <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
                      {nextPersonalizationCopy}
                    </p>
                  </div>
                ) : (
                  <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
                    Some personalization details could not be loaded right now. Retry the affected section below to refresh progress.
                  </p>
                )}
              </div>

              <div className="pt-4">
                <Link
                  to={nextPersonalizationRoute}
                  className="inline-flex min-h-[36px] items-center gap-1.5 text-[length:var(--text-small)] font-semibold text-[var(--color-primary)] no-underline hover:text-[var(--color-primary-hover)] transition-colors"
                >
                  <span>Continue personalizing</span>
                  <ArrowRight size={15} aria-hidden="true" />
                </Link>
              </div>
            </>
          )}
        </Card>
      </section>

      {/* Section C — Your Fashion Aesthetics */}
      <section aria-labelledby="dashboard-aesthetics-heading" className="space-y-3.5">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <div className="flex flex-wrap items-baseline gap-2.5">
            <h2
              id="dashboard-aesthetics-heading"
              className="font-heading text-[length:var(--text-h2)] text-[var(--color-text-primary)]"
            >
              Your fashion aesthetics
            </h2>
            {!dnaState.loading && savedAesthetics.length > 3 && (
              <span className="text-[length:var(--text-caption)] font-medium text-[var(--color-text-secondary)]">
                Showing 3 of {savedAesthetics.length} saved
              </span>
            )}
          </div>

          <Link
            to={ROUTES.STYLE_DNA_AESTHETICS}
            className="inline-flex min-h-[36px] items-center gap-1.5 text-[length:var(--text-small)] font-semibold text-[var(--color-primary)] no-underline hover:text-[var(--color-primary-hover)] transition-colors"
          >
            <span>{savedAesthetics.length > 0 ? 'View all' : 'Edit aesthetics'}</span>
            <ArrowRight size={15} aria-hidden="true" />
          </Link>
        </div>

        {dnaState.loading ? (
          <div
            aria-busy="true"
            className="grid grid-cols-1 min-[360px]:grid-cols-2 lg:grid-cols-3 gap-4 sm:gap-5"
          >
            {Array.from({ length: 3 }).map((_, idx) => (
              <Skeleton key={idx} variant="card" className="h-[220px]" />
            ))}
          </div>
        ) : dnaState.error ? (
          <Card surface="surface" padding="md" bordered className="space-y-3">
            <ErrorMessage
              variant="error"
              title="Could not load saved aesthetics"
              message={dnaState.error}
            />
            <Button
              type="button"
              variant="outline"
              size="sm"
              leftIcon={<RefreshCw size={14} />}
              onClick={fetchStyleDnaSection}
            >
              Try again
            </Button>
          </Card>
        ) : previewAesthetics.length > 0 ? (
          <div className="grid grid-cols-1 min-[360px]:grid-cols-2 lg:grid-cols-3 gap-4 sm:gap-5">
            {previewAesthetics.map((aes) => {
              const media = resolveAestheticMedia(aes);
              return (
                <Link
                  key={aes.id}
                  to={ROUTES.STYLE_DNA_AESTHETICS}
                  className="group block overflow-hidden rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-surface)] shadow-[var(--shadow-xs)] no-underline transition-[border-color,box-shadow] duration-[var(--duration-fast)] hover:border-[var(--color-border-strong)] hover:shadow-[var(--shadow-sm)] focus:outline-none focus-visible:ring-4 focus-visible:ring-[rgba(88,107,77,0.3)]"
                >
                  <div className="aspect-[4/3] max-h-[210px] w-full overflow-hidden bg-[var(--color-accent-subtle)]">
                    {media.hasImage ? (
                      <img
                        src={media.imageUrl}
                        alt={media.altText}
                        style={{ objectPosition: media.objectPosition || '50% 10%' }}
                        className="h-full w-full object-cover transition-transform duration-300 group-hover:scale-[1.02]"
                      />
                    ) : (
                      <div className="flex h-full w-full items-center justify-center bg-[var(--color-bg)] text-[var(--color-primary)]">
                        <Compass size={22} aria-hidden="true" />
                      </div>
                    )}
                  </div>
                  <div className="px-4 py-3">
                    <h3 className="font-heading text-[length:var(--text-h4)] text-[var(--color-text-primary)] truncate">
                      {aes.name}
                    </h3>
                  </div>
                </Link>
              );
            })}
          </div>
        ) : (
          <Card surface="surface" padding="md" bordered className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div className="space-y-1">
              <h3 className="font-heading text-[length:var(--text-h4)] text-[var(--color-text-primary)]">
                No fashion aesthetics selected yet
              </h3>
              <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
                Explore curated editorial aesthetics to pinpoint the silhouettes and moods that resonate with you.
              </p>
            </div>
            <Link
              to={ROUTES.STYLE_DNA_AESTHETICS}
              className="inline-flex min-h-[44px] shrink-0 items-center gap-1.5 rounded-[var(--radius-btn)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-4 py-2 text-[length:var(--text-small)] font-semibold text-[var(--color-text-primary)] no-underline hover:bg-[var(--color-bg)] transition-colors"
            >
              <span>Discover your aesthetics</span>
              <ArrowRight size={15} aria-hidden="true" />
            </Link>
          </Card>
        )}
      </section>

      {/* Section D — Your Style Essentials */}
      <section aria-labelledby="dashboard-essentials-heading" className="space-y-3.5">
        <h2
          id="dashboard-essentials-heading"
          className="font-heading text-[length:var(--text-h2)] text-[var(--color-text-primary)]"
        >
          Your style essentials
        </h2>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3.5 sm:gap-4 lg:gap-5">
          {styleEssentials.map((item) => {
            const Icon = item.icon;
            return (
              <Link
                key={item.key}
                to={item.path}
                className="group flex min-h-[108px] items-center justify-between gap-3 rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-surface-elevated)] px-4 py-4 shadow-[var(--shadow-xs)] no-underline transition-[border-color,box-shadow] duration-[var(--duration-fast)] hover:border-[var(--color-border-strong)] hover:shadow-[var(--shadow-sm)] focus:outline-none focus-visible:ring-4 focus-visible:ring-[rgba(88,107,77,0.3)]"
              >
                <div className="flex min-w-0 items-center gap-3.5">
                  <span
                    aria-hidden="true"
                    className="inline-flex h-11 w-11 shrink-0 items-center justify-center rounded-[var(--radius-btn)] bg-[var(--color-accent-subtle)] text-[var(--color-primary)]"
                  >
                    <Icon size={20} />
                  </span>
                  <div className="min-w-0 space-y-0.5">
                    <h3 className="font-heading text-[length:var(--text-h4)] text-[var(--color-text-primary)] truncate">
                      {item.title}
                    </h3>
                    <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)] truncate">
                      {item.description}
                    </p>
                  </div>
                </div>

                <Badge variant={item.badgeVariant} size="sm" className="shrink-0">
                  {item.badgeLabel}
                </Badge>
              </Link>
            );
          })}
        </div>
      </section>

      {/* Section E — Personalized Preferences */}
      <section aria-labelledby="dashboard-preferences-heading">
        <Card
          surface="surface"
          padding="none"
          bordered
          className="bg-[#DCE4D3]/65 border-[#C9CFC0] p-5 sm:p-6"
        >
          {prefsState.loading ? (
            <div className="space-y-3" aria-busy="true">
              <Skeleton width="150px" height="14px" />
              <Skeleton width="240px" height="28px" />
              <Skeleton width="75%" height="18px" />
            </div>
          ) : prefsState.error ? (
            <div className="space-y-3">
              <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.08em] text-[#55694C]">
                PERSONALIZED FOR YOU
              </p>
              <ErrorMessage
                variant="error"
                title="Could not load your preferences"
                message={prefsState.error}
              />
              <Button
                type="button"
                variant="outline"
                size="sm"
                leftIcon={<RefreshCw size={14} />}
                onClick={fetchPrefsSection}
              >
                Try again
              </Button>
            </div>
          ) : (
            <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
              <div className="min-w-0 space-y-2">
                <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.08em] text-[#55694C]">
                  PERSONALIZED FOR YOU
                </p>
                <h2
                  id="dashboard-preferences-heading"
                  className="font-heading text-[length:var(--text-h2)] leading-snug text-[#30392B]"
                >
                  Comfort meets confidence.
                </h2>
                {hasPreferences && prefTokens.length > 0 ? (
                  <p className="text-[length:var(--text-small)] sm:text-[length:var(--text-body)] font-medium text-[#30392B]/90 break-words">
                    {prefTokens.join(' · ')}
                  </p>
                ) : (
                  <p className="text-[length:var(--text-small)] sm:text-[length:var(--text-body)] text-[#55694C]">
                    Personalize your preferred brands, clothing fit, fabrics, comfort priorities, and INR shopping budget.
                  </p>
                )}
              </div>

              <Link
                to={ROUTES.PREFERENCES}
                className="inline-flex min-h-[40px] shrink-0 items-center gap-1.5 self-start md:self-end text-[length:var(--text-small)] font-semibold text-[#30392B] no-underline hover:text-[#55694C] transition-colors"
              >
                <span>Manage preferences</span>
                <ArrowRight size={15} aria-hidden="true" />
              </Link>
            </div>
          )}
        </Card>
      </section>
    </div>
  );
}

function Dashboard() {
  const { user } = useAuth();
  const userKey = user?.id ?? user?.email ?? 'guest';
  return <DashboardContent key={userKey} user={user} />;
}

export default Dashboard;
