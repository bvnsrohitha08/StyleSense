import { useCallback, useEffect, useRef, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { useReducedMotion } from 'framer-motion';
import {
  ArrowRight,
  CheckCircle2,
  Compass,
  Edit3,
  Fingerprint,
  RefreshCw,
  SlidersHorizontal,
} from 'lucide-react';
import Badge from '../../components/common/Badge.jsx';
import Button from '../../components/common/Button.jsx';
import Card from '../../components/common/Card.jsx';
import EmptyState from '../../components/common/EmptyState.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import Loader from '../../components/common/Loader.jsx';
import Skeleton from '../../components/common/Skeleton.jsx';
import { getUserPreferencesBundleRequest } from '../preferences/preferencesApi.js';
import {
  formatBudgetRangeLabel,
  formatComfortLabels,
  formatFabricLabel,
  formatFitLabel,
} from '../preferences/preferencesConfig.js';
import {
  extractStyleDnaError,
  getStyleDnaRequest,
} from './styleDNAApi.js';
import {
  COLOR_PALETTE_OPTIONS,
  PERSONALIZATION_PILLARS,
  formatColorDisplayLabel,
} from './styleDNAConfig.js';
import StyleQuiz from './StyleQuiz.jsx';
import { ROUTES } from '../../utils/constants.js';

function getSwatchHex(colorName) {
  const found = COLOR_PALETTE_OPTIONS.find(
    (opt) => opt.name.toLowerCase() === colorName.trim().toLowerCase()
  );
  return found ? found.hex : null;
}

function formatUpdatedAt(isoString) {
  if (!isoString) return null;
  const parsed = new Date(isoString);
  if (Number.isNaN(parsed.getTime())) return null;
  return parsed.toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

function StyleDNA() {
  const navigate = useNavigate();
  const location = useLocation();
  const shouldReduceMotion = useReducedMotion();
  const activeProfileRef = useRef(null);
  const initialRouteState = location.state;
  const scrollToProfilePendingRef = useRef(
    Boolean(initialRouteState?.scrollToActiveProfile)
  );

  const [profile, setProfile] = useState(
    () => initialRouteState?.verifiedProfile || null
  );
  const [preferences, setPreferences] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState('');
  const [mode, setMode] = useState('intro'); // 'intro' | 'quiz'
  const [quizInitialStep, setQuizInitialStep] = useState(0);
  const [saveSuccessNotice, setSaveSuccessNotice] = useState(
    () =>
      initialRouteState?.aestheticsSuccess
        ? {
            ...initialRouteState.aestheticsSuccess,
            placement: 'profile',
          }
        : null
  );

  useEffect(() => {
    if (
      location.state?.aestheticsSuccess ||
      location.state?.verifiedProfile ||
      location.state?.scrollToActiveProfile
    ) {
      navigate(location.pathname, { replace: true, state: null });
    }
  }, [location.pathname, location.state, navigate]);

  const scrollToActiveProfile = useCallback(() => {
    const el = activeProfileRef.current;
    if (!el || typeof window === 'undefined') return;
    const navOffset = window.innerWidth >= 768 ? 88 : 76;
    const rect = el.getBoundingClientRect();
    const targetY = Math.max(0, window.scrollY + rect.top - navOffset);
    window.scrollTo({
      top: targetY,
      behavior: shouldReduceMotion ? 'auto' : 'smooth',
    });
  }, [shouldReduceMotion]);

  useEffect(() => {
    if (!isLoading && profile && scrollToProfilePendingRef.current) {
      scrollToProfilePendingRef.current = false;
      const frame = window.requestAnimationFrame(() => {
        scrollToActiveProfile();
      });
      return () => window.cancelAnimationFrame(frame);
    }
    return undefined;
  }, [isLoading, profile, scrollToActiveProfile]);

  const loadStyleDna = useCallback(async () => {
    setIsLoading(true);
    setLoadError('');
    const [dnaResult, prefsResult] = await Promise.allSettled([
      getStyleDnaRequest(),
      getUserPreferencesBundleRequest(),
    ]);

    if (dnaResult.status === 'fulfilled') {
      setProfile(dnaResult.value);
    } else {
      setLoadError(
        extractStyleDnaError(
          dnaResult.reason,
          'Unable to load your Style DNA profile right now.'
        )
      );
    }

    if (prefsResult.status === 'fulfilled') {
      setPreferences(prefsResult.value);
    } else {
      setPreferences(null);
    }

    setIsLoading(false);
  }, []);

  useEffect(() => {
    let active = true;
    (async () => {
      const [dnaResult, prefsResult] = await Promise.allSettled([
        getStyleDnaRequest(),
        getUserPreferencesBundleRequest(),
      ]);

      if (!active) return;

      if (dnaResult.status === 'fulfilled') {
        setProfile(dnaResult.value);
      } else {
        setLoadError(
          extractStyleDnaError(
            dnaResult.reason,
            'Unable to load your Style DNA profile right now.'
          )
        );
      }

      if (prefsResult.status === 'fulfilled') {
        setPreferences(prefsResult.value);
      } else {
        setPreferences(null);
      }

      setIsLoading(false);
    })();
    return () => {
      active = false;
    };
  }, []);

  const handleOpenQuiz = (stepIndex = 0) => {
    setSaveSuccessNotice(null);
    setQuizInitialStep(stepIndex);
    setMode('quiz');
  };

  const handleSavedProfile = (verifiedProfile) => {
    setProfile(verifiedProfile);
    setMode('intro');
    setSaveSuccessNotice({
      title: 'Style DNA saved',
      message: 'Your Style DNA has been saved to your account.',
      placement: 'top',
    });
  };

  if (isLoading) {
    return (
      <div className="mx-auto w-full max-w-[1060px] space-y-6">
        <Card surface="surface" padding="lg" bordered className="space-y-4">
          <Loader
            mode="section"
            size="md"
            message="Loading your Style DNA profile..."
          />
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
            <Skeleton variant="text" lines={3} />
            <Skeleton variant="card" className="h-44" />
          </div>
        </Card>
      </div>
    );
  }

  if (loadError) {
    return (
      <div className="mx-auto w-full max-w-[820px] space-y-5">
        <Card surface="surface" padding="lg" bordered className="space-y-5">
          <ErrorMessage
            variant="error"
            title="Could not load your Style DNA"
            message={loadError}
          />
          <div className="flex flex-wrap gap-3">
            <Button
              type="button"
              variant="primary"
              size="md"
              leftIcon={<RefreshCw size={16} />}
              onClick={loadStyleDna}
            >
              Try again
            </Button>
          </div>
        </Card>
      </div>
    );
  }

  if (mode === 'quiz') {
    return (
      <StyleQuiz
        initialProfile={profile}
        initialStep={quizInitialStep}
        onSaved={handleSavedProfile}
        onExit={() => setMode('intro')}
      />
    );
  }

  const hasSavedProfile = Boolean(profile?.hasSavedProfile);
  const hasSavedPreferences = Boolean(preferences?.hasSavedPreferences);
  const isIncomplete = Boolean(profile?.isIncomplete);
  const formattedUpdated = formatUpdatedAt(profile?.updatedAt);
  const budgetSummaryLabel = preferences
    ? formatBudgetRangeLabel(
        preferences.budgetMinRupees,
        preferences.budgetMaxRupees
      )
    : '';
  const comfortSummaryLabels = preferences
    ? formatComfortLabels(preferences.comfortKeys)
    : [];

  const primaryCtaLabel = !hasSavedProfile
    ? 'Begin Style DNA'
    : isIncomplete
      ? 'Continue questionnaire'
      : 'Update Style DNA';

  return (
    <div className="mx-auto w-full max-w-[1100px] space-y-6 sm:space-y-8">
      {saveSuccessNotice && saveSuccessNotice.placement !== 'profile' && (
        <ErrorMessage
          variant="success"
          title={saveSuccessNotice.title}
          message={saveSuccessNotice.message}
          dismissible
          onDismiss={() => setSaveSuccessNotice(null)}
        />
      )}

      {/* A. Compact Editorial Introduction */}
      <section aria-labelledby="style-dna-hero-heading">
        <Card
          surface="surface"
          padding="none"
          bordered
          className="overflow-hidden p-5 sm:p-7 lg:p-8"
        >
          <div className="grid grid-cols-1 lg:grid-cols-[minmax(0,1.15fr)_minmax(0,0.85fr)] gap-6 lg:gap-8 items-center">
            <div className="min-w-0 space-y-4">
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.08em] text-[var(--color-primary)]">
                  Personalization Studio
                </span>
                {hasSavedProfile ? (
                  <Badge
                    variant={isIncomplete ? 'warning' : 'success'}
                    size="sm"
                    icon={<CheckCircle2 size={12} />}
                  >
                    {isIncomplete
                      ? 'Profile partially completed'
                      : 'Saved profile active'}
                  </Badge>
                ) : (
                  <Badge variant="neutral" size="sm">
                    Not configured yet
                  </Badge>
                )}
              </div>

              <h1
                id="style-dna-hero-heading"
                className="font-heading text-[length:var(--text-h1)] leading-[var(--leading-heading)] text-[var(--color-text-primary)]"
              >
                Discover your Style DNA.
              </h1>

              <p className="max-w-[54ch] text-[length:var(--text-small)] sm:text-[length:var(--text-body)] leading-[var(--leading-body)] text-[var(--color-text-secondary)]">
                Define your everyday wardrobe role, preferred colour harmony, and
                styling direction so every future recommendation reflects how you
                actually dress and feel best.
              </p>

              <div className="flex flex-wrap items-center gap-3 pt-1">
                <Button
                  type="button"
                  variant="primary"
                  size="md"
                  rightIcon={<ArrowRight size={16} />}
                  onClick={() => handleOpenQuiz(0)}
                  className="w-full sm:w-auto"
                >
                  {primaryCtaLabel}
                </Button>

                {hasSavedProfile && (
                  <a
                    href="#saved-style-dna"
                    className="inline-flex min-h-[44px] w-full sm:w-auto items-center justify-center gap-2 rounded-[var(--radius-btn)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-5 py-2.5 text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)] no-underline transition-colors duration-[var(--duration-fast)] hover:bg-[var(--color-bg)]"
                  >
                    <span>Review saved profile</span>
                  </a>
                )}
              </div>
            </div>

            {/* Editorial Photography Pair */}
            <div className="grid grid-cols-2 gap-3 sm:gap-4">
              <div className="overflow-hidden rounded-[var(--radius-image)] border border-[var(--color-border)] bg-[var(--color-accent-subtle)] aspect-[4/5] max-h-[250px] lg:max-h-[280px]">
                <img
                  src="/images/landing/hero-minimalist.jpg"
                  alt="Editorial beige trench coat layered over warm ivory essentials"
                  className="h-full w-full object-cover object-top"
                />
              </div>
              <div className="overflow-hidden rounded-[var(--radius-image)] border border-[var(--color-border)] bg-[var(--color-accent-subtle)] aspect-[4/5] max-h-[250px] lg:max-h-[280px] sm:mt-4">
                <img
                  src="/images/landing/aesthetic-smart-casual.jpg"
                  alt="Polished smart-casual olive jacket and linen neutral trousers"
                  className="h-full w-full object-cover object-top"
                />
              </div>
            </div>
          </div>
        </Card>
      </section>

      {/* C. Saved Style DNA Profile State or Clean Empty State */}
      <section
        ref={activeProfileRef}
        id="saved-style-dna"
        aria-labelledby="saved-style-dna-heading"
        className="scroll-mt-[80px] md:scroll-mt-[92px] space-y-4"
      >
        {saveSuccessNotice && saveSuccessNotice.placement === 'profile' && (
          <ErrorMessage
            variant="success"
            title={saveSuccessNotice.title}
            message={saveSuccessNotice.message}
            dismissible
            onDismiss={() => setSaveSuccessNotice(null)}
          />
        )}
        {hasSavedProfile ? (
          <Card
            surface="surface"
            padding="none"
            bordered
            className="p-5 sm:p-6 lg:p-7 space-y-5"
          >
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 border-b border-[var(--color-border)] pb-4">
              <div className="space-y-1">
                <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.06em] text-[var(--color-primary)]">
                  Your Saved Foundation
                </p>
                <h2
                  id="saved-style-dna-heading"
                  className="font-heading text-[length:var(--text-h2)] leading-[var(--leading-heading)] text-[var(--color-text-primary)]"
                >
                  Active Style Profile
                </h2>
              </div>

              <div className="flex flex-wrap items-center gap-3">
                {formattedUpdated && (
                  <span className="text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
                    Last updated {formattedUpdated}
                  </span>
                )}
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  leftIcon={<Edit3 size={15} />}
                  onClick={() => handleOpenQuiz(0)}
                >
                  Edit answers
                </Button>
              </div>
            </div>

            {isIncomplete && (
              <ErrorMessage
                variant="info"
                title="Add remaining details when ready"
                message="Some optional sections—such as preferred colours or styling description—are still empty. You can add them anytime to sharpen future recommendations."
              />
            )}

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="rounded-[var(--radius-input)] border border-[var(--color-border)] bg-[var(--color-bg)] p-4 space-y-1.5">
                <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-wider text-[var(--color-text-secondary)]">
                  Fashion Identity
                </p>
                <p className="font-heading text-[length:var(--text-h3)] text-[var(--color-text-primary)] break-words">
                  {profile.userType || 'Not set yet'}
                </p>
              </div>

              <div className="rounded-[var(--radius-input)] border border-[var(--color-border)] bg-[var(--color-bg)] p-4 space-y-2 md:col-span-2">
                <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-wider text-[var(--color-text-secondary)]">
                  Preferred Colours
                </p>
                {profile.preferredColors.length > 0 ? (
                  <div className="flex flex-wrap gap-2">
                    {profile.preferredColors.map((color) => {
                      const hex = getSwatchHex(color);
                      return (
                        <span
                          key={color}
                          className="inline-flex items-center gap-2 rounded-full border border-[var(--color-border)] bg-[var(--color-surface)] px-3 py-1 text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]"
                        >
                          {hex && (
                            <span
                              aria-hidden="true"
                              style={{ backgroundColor: hex }}
                              className="h-3.5 w-3.5 rounded-full border border-[var(--color-border-strong)]"
                            />
                          )}
                          <span>{formatColorDisplayLabel(color)}</span>
                        </span>
                      );
                    })}
                  </div>
                ) : (
                  <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
                    No colour swatches saved yet.
                  </p>
                )}
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="rounded-[var(--radius-input)] border border-[var(--color-border)] bg-[var(--color-bg)] p-4 space-y-1.5">
                <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-wider text-[var(--color-text-secondary)]">
                  Styling Direction
                </p>
                <p className="text-[length:var(--text-small)] sm:text-[length:var(--text-body)] leading-[var(--leading-body)] text-[var(--color-text-primary)] break-words">
                  {profile.styleDescription ||
                    'No custom styling direction saved yet.'}
                </p>
              </div>

              <div className="rounded-[var(--radius-input)] border border-[var(--color-border)] bg-[var(--color-bg)] p-4 flex flex-col justify-between gap-3">
                <div className="space-y-2">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-wider text-[var(--color-text-secondary)]">
                      Fashion Aesthetics
                    </p>
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      leftIcon={<Compass size={14} />}
                      onClick={() => navigate(ROUTES.STYLE_DNA_AESTHETICS)}
                    >
                      {profile.aesthetics.length > 0
                        ? 'Edit Aesthetics'
                        : 'Explore Fashion Aesthetics'}
                    </Button>
                  </div>
                  {profile.aesthetics.length > 0 ? (
                    <div className="flex flex-wrap gap-2">
                      {profile.aesthetics.map((aes) => (
                        <Badge key={aes.id} variant="primary" size="sm">
                          {aes.name}
                        </Badge>
                      ))}
                    </div>
                  ) : (
                    <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
                      No fashion aesthetics selected yet. Explore curated styles to discover looks that fit you.
                    </p>
                  )}
                </div>
              </div>
            </div>

            {/* Integrated Brands & Comfort Preferences Summary */}
            <div className="rounded-[var(--radius-input)] border border-[var(--color-border)] bg-[var(--color-bg)] p-4 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-wider text-[var(--color-text-secondary)]">
                  Brands &amp; Comfort Preferences
                </p>
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  leftIcon={<SlidersHorizontal size={14} />}
                  onClick={() => navigate(ROUTES.PREFERENCES)}
                >
                  {hasSavedPreferences ? 'Edit Preferences' : 'Set Preferences'}
                </Button>
              </div>

              {hasSavedPreferences ? (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-[length:var(--text-small)]">
                  {preferences.brands.length > 0 && (
                    <div className="space-y-1">
                      <span className="text-[length:var(--text-caption)] font-medium text-[var(--color-text-secondary)]">
                        Preferred Brands
                      </span>
                      <div className="flex flex-wrap gap-1.5">
                        {preferences.brands.map((brand) => (
                          <Badge key={brand.id} variant="neutral" size="sm">
                            {brand.name}
                          </Badge>
                        ))}
                      </div>
                    </div>
                  )}

                  {(preferences.preferredFit || budgetSummaryLabel) && (
                    <div className="space-y-1">
                      <span className="text-[length:var(--text-caption)] font-medium text-[var(--color-text-secondary)]">
                        Fit &amp; Budget
                      </span>
                      <div className="flex flex-wrap gap-1.5">
                        {preferences.preferredFit && (
                          <Badge variant="neutral" size="sm">
                            {formatFitLabel(preferences.preferredFit)}
                          </Badge>
                        )}
                        {budgetSummaryLabel && (
                          <Badge variant="neutral" size="sm">
                            {budgetSummaryLabel}
                          </Badge>
                        )}
                      </div>
                    </div>
                  )}

                  {(preferences.preferredFabrics.length > 0 || comfortSummaryLabels.length > 0) && (
                    <div className="space-y-1 md:col-span-2">
                      <span className="text-[length:var(--text-caption)] font-medium text-[var(--color-text-secondary)]">
                        Fabrics &amp; Comfort
                      </span>
                      <div className="flex flex-wrap gap-1.5">
                        {preferences.preferredFabrics.map((fabric) => (
                          <Badge key={fabric} variant="neutral" size="sm">
                            {formatFabricLabel(fabric)}
                          </Badge>
                        ))}
                        {comfortSummaryLabels.map((label) => (
                          <Badge key={label} variant="primary" size="sm">
                            {label}
                          </Badge>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              ) : (
                <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
                  No brand, fit, fabric, comfort, or INR budget preferences saved yet. Personalize your wardrobe comfort tolerances anytime.
                </p>
              )}
            </div>
          </Card>
        ) : (
          <div className="space-y-4">
            <EmptyState
              icon={<Fingerprint size={22} />}
              title="No Style DNA saved yet"
              description="Complete the short interactive questionnaire to record your wardrobe identity, colour palette, and styling direction, or browse our visual fashion aesthetics gallery."
              primaryAction={{
                label: 'Start questionnaire',
                onClick: () => handleOpenQuiz(0),
              }}
              secondaryAction={{
                label: 'Explore Fashion Aesthetics',
                icon: <Compass size={16} />,
                onClick: () => navigate(ROUTES.STYLE_DNA_AESTHETICS),
              }}
            />

            <Card surface="surface" padding="none" bordered className="p-4 sm:p-5 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="space-y-0.5">
                  <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-wider text-[var(--color-primary)]">
                    Brands &amp; Comfort Preferences
                  </p>
                  <h3 className="font-heading text-[length:var(--text-h4)] text-[var(--color-text-primary)]">
                    {hasSavedPreferences
                      ? 'Saved comfort & brand profile'
                      : 'Add your preferred brands, fits, fabrics, and INR budget'}
                  </h3>
                </div>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  leftIcon={<SlidersHorizontal size={14} />}
                  onClick={() => navigate(ROUTES.PREFERENCES)}
                >
                  {hasSavedPreferences ? 'Edit Preferences' : 'Manage Preferences'}
                </Button>
              </div>

              {hasSavedPreferences && (
                <div className="flex flex-wrap gap-1.5">
                  {preferences.brands.map((brand) => (
                    <Badge key={brand.id} variant="neutral" size="sm">
                      {brand.name}
                    </Badge>
                  ))}
                  {preferences.preferredFit && (
                    <Badge variant="neutral" size="sm">
                      {formatFitLabel(preferences.preferredFit)}
                    </Badge>
                  )}
                  {preferences.preferredFabrics.map((fabric) => (
                    <Badge key={fabric} variant="neutral" size="sm">
                      {formatFabricLabel(fabric)}
                    </Badge>
                  ))}
                  {comfortSummaryLabels.map((label) => (
                    <Badge key={label} variant="primary" size="sm">
                      {label}
                    </Badge>
                  ))}
                  {budgetSummaryLabel && (
                    <Badge variant="neutral" size="sm">
                      {budgetSummaryLabel}
                    </Badge>
                  )}
                </div>
              )}
            </Card>
          </div>
        )}
      </section>

      {/* B. Compact Editorial Personalization Overview */}
      <section aria-labelledby="personalization-overview-heading">
        <Card
          surface="surface"
          padding="none"
          bordered
          className="overflow-hidden p-5 sm:p-6 lg:p-8"
        >
          <div className="grid grid-cols-1 lg:grid-cols-[minmax(0,0.8fr)_minmax(0,1.2fr)] gap-6 lg:gap-8 items-start">
            <div className="space-y-4">
              <div className="space-y-1.5">
                <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.06em] text-[var(--color-primary)]">
                  How Style DNA Works
                </p>
                <h2
                  id="personalization-overview-heading"
                  className="font-heading text-[length:var(--text-h2)] leading-[var(--leading-heading)] text-[var(--color-text-primary)]"
                >
                  Built step by step around you.
                </h2>
                <p className="text-[length:var(--text-small)] leading-[var(--leading-body)] text-[var(--color-text-secondary)]">
                  Each layer adds sharper context to your wardrobe without overwhelming forms.
                </p>
              </div>

              <div className="hidden lg:block overflow-hidden rounded-[var(--radius-image)] border border-[var(--color-border)] bg-[var(--color-accent-subtle)] aspect-[4/3]">
                <img
                  src="/images/landing/hero-casual.jpg"
                  alt="Warm beige linen layers and refined casual wardrobe tailoring"
                  className="h-full w-full object-cover object-top"
                />
              </div>
            </div>

            <ol className="divide-y divide-[var(--color-border)] border-t border-b border-[var(--color-border)] list-none m-0 p-0">
              {PERSONALIZATION_PILLARS.map((pillar, index) => {
                const PillarIcon = pillar.icon;
                const isNow = pillar.status === 'Available';

                return (
                  <li
                    key={pillar.key}
                    className="flex items-start gap-3.5 py-3.5 first:pt-3.5 last:pb-3.5"
                  >
                    <span className="mt-0.5 font-heading text-[length:var(--text-h4)] leading-none text-[var(--color-primary)] shrink-0 w-6">
                      0{index + 1}
                    </span>

                    <span
                      aria-hidden="true"
                      className={[
                        'inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-[var(--radius-btn)]',
                        isNow
                          ? 'bg-[var(--color-accent)] text-[var(--color-text-on-accent)]'
                          : 'bg-[var(--color-bg)] text-[var(--color-text-secondary)]',
                      ].join(' ')}
                    >
                      <PillarIcon size={17} />
                    </span>

                    <div className="min-w-0 flex-1 space-y-0.5">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <h3 className="font-heading text-[length:var(--text-h4)] text-[var(--color-text-primary)] leading-snug">
                          {pillar.title}
                        </h3>
                        <Badge
                          variant={isNow ? 'primary' : 'neutral'}
                          size="sm"
                        >
                          {pillar.status}
                        </Badge>
                      </div>
                      <p className="text-[length:var(--text-small)] leading-[var(--leading-tight)] text-[var(--color-text-secondary)]">
                        {pillar.description}
                      </p>
                    </div>
                  </li>
                );
              })}
            </ol>
          </div>
        </Card>
      </section>
    </div>
  );
}

export default StyleDNA;
