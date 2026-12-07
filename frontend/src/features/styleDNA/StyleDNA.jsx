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
  ShieldCheck,
  Trash2,
} from 'lucide-react';
import Badge from '../../components/common/Badge.jsx';
import Button from '../../components/common/Button.jsx';
import Card from '../../components/common/Card.jsx';
import EmptyState from '../../components/common/EmptyState.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import Input from '../../components/common/Input.jsx';
import Loader from '../../components/common/Loader.jsx';
import Skeleton from '../../components/common/Skeleton.jsx';
import { ROUTES } from '../../utils/constants.js';
import {
  createBodyAnalysis,
  deleteBodyAnalysis,
  extractStyleDnaError,
  getStyleDnaRequest,
  listBodyAnalyses,
  supportsBodyAnalysis,
  updateBodyAnalysis,
} from './styleDNAApi.js';
import {
  COLOR_PALETTE_OPTIONS,
  PERSONALIZATION_PILLARS,
  formatColorDisplayLabel,
} from './styleDNAConfig.js';
import StyleQuiz from './StyleQuiz.jsx';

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
  const [isLoading, setIsLoading] = useState(
    () => !initialRouteState?.verifiedProfile
  );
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

  const bodySupported = supportsBodyAnalysis();
  const [bodyAnalyses, setBodyAnalyses] = useState([]);
  const [bodyLoading, setBodyLoading] = useState(bodySupported);
  const [savingBody, setSavingBody] = useState(false);
  const [bodyError, setBodyError] = useState('');
  const [bodySuccess, setBodySuccess] = useState('');
  const [bodyFitFocus, setBodyFitFocus] = useState('');
  const [bodyImageUrl, setBodyImageUrl] = useState('');
  const [bodySummaryText, setBodySummaryText] = useState('');
  const [bodyConsentChecked, setBodyConsentChecked] = useState(false);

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
    try {
      const data = await getStyleDnaRequest();
      setProfile(data);
    } catch (error) {
      setLoadError(
        extractStyleDnaError(
          error,
          'Unable to load your Style DNA profile right now.'
        )
      );
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const [dnaData, bodyResult] = await Promise.all([
          getStyleDnaRequest(),
          bodySupported
            ? listBodyAnalyses({ limit: 20 }).catch(() => ({ items: [] }))
            : Promise.resolve({ items: [] }),
        ]);
        if (active) {
          setProfile(dnaData);
          setBodyAnalyses(bodyResult.items || []);
        }
      } catch (error) {
        if (active) {
          setLoadError(
            extractStyleDnaError(
              error,
              'Unable to load your Style DNA profile right now.'
            )
          );
        }
      } finally {
        if (active) {
          setIsLoading(false);
          setBodyLoading(false);
        }
      }
    })();
    return () => {
      active = false;
    };
  }, [bodySupported]);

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

  const handleCreateBodyAnalysis = async (e) => {
    e.preventDefault();
    if (!bodySupported) return;
    setBodyError('');
    setBodySuccess('');

    const cleanUrl = bodyImageUrl.trim();
    const cleanSummary = bodySummaryText.trim();
    const cleanFit = bodyFitFocus.trim();

    if (!cleanSummary && !cleanUrl && !cleanFit) {
      setBodyError(
        'Provide proportion notes, fit guidance, or an authorized image URL.'
      );
      return;
    }
    if (cleanUrl && !bodyConsentChecked) {
      setBodyError(
        'Explicit consent confirmation is required when attaching a body analysis image URL.'
      );
      return;
    }

    setSavingBody(true);
    try {
      const created = await createBodyAnalysis({
        image_url: cleanUrl || null,
        proportion_summary: cleanFit ? { silhouette_focus: cleanFit } : null,
        analysis_description: cleanSummary || null,
        user_confirmed: bodyConsentChecked,
        consent_at: bodyConsentChecked ? new Date().toISOString() : null,
      });
      setBodyAnalyses((prev) => [created, ...prev]);
      setBodyImageUrl('');
      setBodySummaryText('');
      setBodyFitFocus('');
      setBodyConsentChecked(false);
      setBodySuccess('Consent-based body proportion record saved.');
    } catch (err) {
      setBodyError(err.message || 'Failed to save body analysis record.');
    } finally {
      setSavingBody(false);
    }
  };

  const handleToggleConfirmBody = async (record) => {
    setBodyError('');
    try {
      const updated = await updateBodyAnalysis(record.id, {
        user_confirmed: !record.user_confirmed,
      });
      setBodyAnalyses((prev) =>
        prev.map((item) => (item.id === record.id ? updated : item))
      );
    } catch (err) {
      setBodyError(err.message || 'Failed to update confirmation status.');
    }
  };

  const handleDeleteBody = async (analysisId) => {
    setBodyError('');
    try {
      await deleteBodyAnalysis(analysisId);
      setBodyAnalyses((prev) => prev.filter((item) => item.id !== analysisId));
      setBodySuccess('Body proportion record deleted.');
    } catch (err) {
      setBodyError(err.message || 'Failed to delete body analysis record.');
    }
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
  const isIncomplete = Boolean(profile?.isIncomplete);
  const formattedUpdated = formatUpdatedAt(profile?.updatedAt);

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
                      No fashion aesthetics selected yet. Explore curated styles to
                      discover looks that fit you.
                    </p>
                  )}
                </div>
              </div>
            </div>
          </Card>
        ) : (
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
                  Each layer adds sharper context to your wardrobe without
                  overwhelming forms.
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

      {/* D. Optional Consent-Based Proportion & Body Analysis (Production Backend) */}
      <section aria-labelledby="body-analysis-heading">
        <Card surface="surface" padding="md" bordered className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <ShieldCheck size={18} className="text-[var(--color-primary)]" />
              <h2
                id="body-analysis-heading"
                className="font-heading text-[length:var(--text-h3)] font-semibold"
              >
                Optional Proportion &amp; Body Analysis
              </h2>
            </div>
            <Badge variant={bodySupported ? 'info' : 'warning'}>
              {bodySupported ? 'Consent-Gated' : 'Production Backend Only'}
            </Badge>
          </div>

          {bodyError && (
            <ErrorMessage
              variant="error"
              title="Body proportion action failed"
              message={bodyError}
              dismissible
              onDismiss={() => setBodyError('')}
            />
          )}
          {bodySuccess && (
            <ErrorMessage
              variant="success"
              title="Saved"
              message={bodySuccess}
              dismissible
              onDismiss={() => setBodySuccess('')}
            />
          )}

          {!bodySupported ? (
            <ErrorMessage
              variant="info"
              title="Available on production backend"
              message="Standalone mock mode does not store body analysis records. Connect to the FastAPI production backend to manage consent-gated proportion profiles."
            />
          ) : bodyLoading ? (
            <Loader mode="inline" message="Loading proportion records..." />
          ) : (
            <div className="space-y-5">
              <form
                onSubmit={handleCreateBodyAnalysis}
                className="grid gap-4 md:grid-cols-2"
              >
                <Input
                  id="body-fit-focus"
                  label="Proportion / Silhouette Note"
                  placeholder="e.g., High-waisted trousers elongate legs"
                  value={bodyFitFocus}
                  onChange={(e) => setBodyFitFocus(e.target.value)}
                />
                <Input
                  id="body-image-url"
                  label="Authorized Image URL (Optional)"
                  placeholder="https://res.cloudinary.com/..."
                  value={bodyImageUrl}
                  onChange={(e) => setBodyImageUrl(e.target.value)}
                  helperText="Requires explicit consent confirmation below."
                />
                <div className="md:col-span-2">
                  <label
                    htmlFor="body-analysis-desc"
                    className="mb-1.5 block text-[length:var(--text-small)] font-medium"
                  >
                    Styling &amp; Proportion Notes
                  </label>
                  <textarea
                    id="body-analysis-desc"
                    rows={2}
                    value={bodySummaryText}
                    onChange={(e) => setBodySummaryText(e.target.value)}
                    placeholder="Optional fit guidance you approve for your personal stylist context."
                    className="w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface)] px-3 py-2 text-[length:var(--text-small)]"
                  />
                </div>
                <div className="flex items-center gap-2 md:col-span-2">
                  <input
                    id="body-consent-checkbox"
                    type="checkbox"
                    checked={bodyConsentChecked}
                    onChange={(e) => setBodyConsentChecked(e.target.checked)}
                    className="h-4 w-4 accent-[var(--color-primary)]"
                  />
                  <label
                    htmlFor="body-consent-checkbox"
                    className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]"
                  >
                    I explicitly consent to saving this proportion note for my
                    private styling context and confirm its accuracy.
                  </label>
                </div>
                <div className="md:col-span-2 flex justify-end">
                  <Button type="submit" variant="secondary" loading={savingBody}>
                    Add Proportion Record
                  </Button>
                </div>
              </form>

              {bodyAnalyses.length === 0 ? (
                <EmptyState
                  title="No body proportion records"
                  description="Proportion profiles are strictly optional and only created with your confirmation."
                />
              ) : (
                <div className="space-y-2.5">
                  {bodyAnalyses.map((record) => (
                    <div
                      key={record.id}
                      className="flex flex-col justify-between gap-3 rounded-[var(--radius-card)] border border-[var(--color-border)] p-3.5 sm:flex-row sm:items-center"
                    >
                      <div className="space-y-1">
                        <div className="flex items-center gap-2">
                          <Badge
                            variant={record.user_confirmed ? 'success' : 'warning'}
                          >
                            {record.user_confirmed
                              ? 'User Confirmed'
                              : 'Unconfirmed'}
                          </Badge>
                          {record.proportion_summary?.silhouette_focus && (
                            <span className="text-[length:var(--text-small)] font-medium">
                              {record.proportion_summary.silhouette_focus}
                            </span>
                          )}
                        </div>
                        {record.analysis_description && (
                          <p className="text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
                            {record.analysis_description}
                          </p>
                        )}
                      </div>
                      <div className="flex items-center gap-2">
                        <Button
                          type="button"
                          size="sm"
                          variant="outline"
                          onClick={() => handleToggleConfirmBody(record)}
                        >
                          {record.user_confirmed ? 'Mark Unconfirmed' : 'Confirm'}
                        </Button>
                        <Button
                          type="button"
                          size="sm"
                          variant="ghost"
                          onClick={() => handleDeleteBody(record.id)}
                          leftIcon={<Trash2 size={14} />}
                        >
                          Delete
                        </Button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </Card>
      </section>
    </div>
  );
}

export default StyleDNA;
