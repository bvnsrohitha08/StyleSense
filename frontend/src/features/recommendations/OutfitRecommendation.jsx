import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  ArrowRight,
  Compass,
  Fingerprint,
  RefreshCw,
  Shirt,
  Wand2,
} from 'lucide-react';
import Badge from '../../components/common/Badge.jsx';
import Button from '../../components/common/Button.jsx';
import Card from '../../components/common/Card.jsx';
import EmptyState from '../../components/common/EmptyState.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import Skeleton from '../../components/common/Skeleton.jsx';
import { useAuth } from '../../hooks/useAuth.js';
import { ROUTES } from '../../utils/constants.js';
import { createCalendarEvent } from '../calendar/calendarApi.js';
import { listClosetItemsRequest } from '../closet/closetApi.js';
import { getUserPreferencesBundleRequest } from '../preferences/preferencesApi.js';
import { getStyleDnaRequest } from '../styleDNA/styleDNAApi.js';
import OccasionSelector from './OccasionSelector.jsx';
import OutfitCard from './OutfitCard.jsx';
import OutfitFeedback from './OutfitFeedback.jsx';
import SavedOutfitsToolbar, {
  OutfitDetailModal,
  ScheduleOutfitModal,
} from './SavedOutfits.jsx';
import {
  ENGINE_MODES,
  deleteRecommendation,
  generateRecommendations,
  listRecommendations,
  resolveGenerationModeMeta,
  submitRecommendationFeedback,
  updateRecommendation,
} from './recommendationApi.js';

function OutfitRecommendationContent() {
  const navigate = useNavigate();

  const [loading, setLoading] = useState(true);
  const [contextLoading, setContextLoading] = useState(true);
  const [generating, setGenerating] = useState(false);

  const [outfits, setOutfits] = useState([]);
  const [closetCount, setClosetCount] = useState(null);
  const [styleDna, setStyleDna] = useState(null);
  const [preferences, setPreferences] = useState(null);

  const [savedOnly, setSavedOnly] = useState(false);
  const [occasionFilter, setOccasionFilter] = useState('');

  const [occasion, setOccasion] = useState('');
  const [season, setSeason] = useState('');
  const [count, setCount] = useState(3);
  const [engineMode, setEngineMode] = useState('ai_with_fallback');

  const [error, setError] = useState('');
  const [bannerNotice, setBannerNotice] = useState(null);
  const [generatedMetaById, setGeneratedMetaById] = useState({});
  const [generationSummary, setGenerationSummary] = useState(null);
  const [lastSources, setLastSources] = useState([]);

  const [savingIds, setSavingIds] = useState({});
  const [detailOutfit, setDetailOutfit] = useState(null);
  const [deletingId, setDeletingId] = useState(null);

  const [feedbackOutfit, setFeedbackOutfit] = useState(null);
  const [submittingFeedback, setSubmittingFeedback] = useState(false);
  const [feedbackError, setFeedbackError] = useState('');

  const [scheduleOutfit, setScheduleOutfit] = useState(null);
  const [submittingSchedule, setSubmittingSchedule] = useState(false);
  const [scheduleError, setScheduleError] = useState('');
  const [scheduledSuccess, setScheduledSuccess] = useState(null);

  const generatingLockRef = useRef(false);
  const fetchSeqRef = useRef(0);

  const loadOutfits = useCallback(
    async (nextSavedOnly = savedOnly, nextOccasionFilter = occasionFilter) => {
      const seq = ++fetchSeqRef.current;
      setLoading(true);
      setError('');
      try {
        const response = await listRecommendations({
          saved_only: nextSavedOnly || undefined,
          occasion: nextOccasionFilter || undefined,
          limit: 50,
        });
        if (seq === fetchSeqRef.current) {
          setOutfits(response.items);
        }
      } catch (err) {
        if (seq === fetchSeqRef.current) {
          setError(err.message || 'Unable to load outfit recommendations.');
        }
      } finally {
        if (seq === fetchSeqRef.current) {
          setLoading(false);
        }
      }
    },
    [occasionFilter, savedOnly]
  );

  useEffect(() => {
    let active = true;
    const seq = ++fetchSeqRef.current;

    Promise.allSettled([
      listRecommendations({ limit: 50 }),
      listClosetItemsRequest({ limit: 100 }),
      getStyleDnaRequest(),
      getUserPreferencesBundleRequest(),
    ]).then(([recRes, closetRes, dnaRes, prefsRes]) => {
      if (!active || seq !== fetchSeqRef.current) return;

      if (recRes.status === 'fulfilled') {
        setOutfits(recRes.value.items);
      } else {
        setError(
          recRes.reason?.message || 'Unable to load outfit recommendations.'
        );
      }
      setLoading(false);

      if (closetRes.status === 'fulfilled') {
        setClosetCount(
          closetRes.value?.count ?? closetRes.value?.items?.length ?? 0
        );
      }
      if (dnaRes.status === 'fulfilled') {
        setStyleDna(dnaRes.value);
      }
      if (prefsRes.status === 'fulfilled') {
        setPreferences(prefsRes.value);
      }
      setContextLoading(false);
    });

    return () => {
      active = false;
    };
  }, []);

  const handleToggleSavedTab = (nextSavedOnly) => {
    setSavedOnly(nextSavedOnly);
    loadOutfits(nextSavedOnly, occasionFilter);
  };

  const handleOccasionFilterChange = (nextOccasion) => {
    setOccasionFilter(nextOccasion);
    loadOutfits(savedOnly, nextOccasion);
  };

  const handleGenerate = async (event) => {
    event?.preventDefault?.();
    if (generatingLockRef.current) return;

    generatingLockRef.current = true;
    setGenerating(true);
    setError('');
    setBannerNotice(null);

    const selectedMode =
      ENGINE_MODES.find((item) => item.value === engineMode) || ENGINE_MODES[0];

    try {
      const result = await generateRecommendations({
        occasion: occasion || null,
        season: season || null,
        count: Number(count || 3),
        prefer_ai: selectedMode.prefer_ai,
        allow_fallback: selectedMode.allow_fallback,
      });

      const nextMeta = {};
      for (const item of result.items) {
        nextMeta[item.id] = {
          compatibility_score: item.compatibility_score ?? null,
          caveats: Array.isArray(item.caveats) ? item.caveats : [],
          generation_mode: result.generation_mode,
          model: result.model || null,
        };
      }

      setGeneratedMetaById((prev) => ({ ...prev, ...nextMeta }));
      setGenerationSummary({
        generation_mode: result.generation_mode,
        model: result.model || null,
        fallback_reason: result.fallback_reason || null,
      });
      setLastSources(Array.isArray(result.sources) ? result.sources : []);

      if (result.items.length === 0) {
        setBannerNotice({
          variant: 'warning',
          title: 'No matching outfit combinations found',
          message:
            result.message ||
            'Add complementary tops, bottoms, or dresses to your closet or broaden your occasion and season filters.',
        });
      } else if (result.generation_mode === 'rule_based_fallback') {
        setBannerNotice({
          variant: 'warning',
          title: 'Rule-Based Wardrobe Fallback Active',
          message: `${
            result.message || `Curated ${result.items.length} outfit(s).`
          }${
            result.fallback_reason
              ? ` (${result.fallback_reason})`
              : ' Live AI generation was unavailable, so StyleSense used color and category rules.'
          }`,
        });
      } else if (selectedMode.prefer_ai && result.generation_mode === 'rule_based') {
        setBannerNotice({
          variant: 'info',
          title: 'Rule-Based Wardrobe Engine Active',
          message: `${
            result.message ||
            `Curated ${result.items.length} outfit ${
              result.items.length === 1 ? 'look' : 'looks'
            } from your wardrobe.`
          } Live AI service is not configured in this environment, so StyleSense matched pieces using wardrobe colour and category rules.`,
        });
      } else {
        const modeInfo = resolveGenerationModeMeta(result.generation_mode);
        setBannerNotice({
          variant: 'success',
          title: `${modeInfo.label} Complete`,
          message:
            result.message ||
            `Curated ${result.items.length} outfit ${
              result.items.length === 1 ? 'look' : 'looks'
            } from your wardrobe.`,
        });
      }

      // Reset filters if user was filtering to savedOnly so new outfits are immediately visible
      const targetSavedOnly = result.items.length > 0 ? false : savedOnly;
      const targetOccasionFilter =
        result.items.length > 0 && occasionFilter ? '' : occasionFilter;
      if (targetSavedOnly !== savedOnly) setSavedOnly(targetSavedOnly);
      if (targetOccasionFilter !== occasionFilter) {
        setOccasionFilter(targetOccasionFilter);
      }
      await loadOutfits(targetSavedOnly, targetOccasionFilter);
    } catch (err) {
      setError(err.message || 'Could not generate outfit recommendations.');
    } finally {
      generatingLockRef.current = false;
      setGenerating(false);
    }
  };

  const handleToggleSave = async (outfit) => {
    if (!outfit?.id || savingIds[outfit.id]) return;
    setSavingIds((prev) => ({ ...prev, [outfit.id]: true }));
    setError('');
    try {
      const updated = await updateRecommendation(outfit.id, {
        is_saved: !outfit.is_saved,
      });
      setOutfits((prev) =>
        prev
          .map((item) => (item.id === outfit.id ? updated : item))
          .filter((item) => (!savedOnly ? true : item.is_saved))
      );
      setDetailOutfit((prev) => (prev?.id === outfit.id ? updated : prev));
    } catch (err) {
      setError(err.message || 'Could not update saved outfit status.');
    } finally {
      setSavingIds((prev) => {
        const next = { ...prev };
        delete next[outfit.id];
        return next;
      });
    }
  };

  const handleDeleteOutfit = async (outfit) => {
    if (!outfit?.id || deletingId) return;
    setDeletingId(outfit.id);
    setError('');
    try {
      await deleteRecommendation(outfit.id);
      setOutfits((prev) => prev.filter((item) => item.id !== outfit.id));
      setDetailOutfit(null);
      setBannerNotice({
        variant: 'info',
        title: 'Outfit removed',
        message: `"${outfit.name}" was removed from your outfit collection.`,
      });
    } catch (err) {
      setError(err.message || 'Could not delete outfit recommendation.');
    } finally {
      setDeletingId(null);
    }
  };

  const openFeedbackModal = (outfit) => {
    setFeedbackError('');
    setFeedbackOutfit(outfit);
  };

  const handleSubmitFeedback = async (payload) => {
    if (!feedbackOutfit || submittingFeedback) return;
    setSubmittingFeedback(true);
    setFeedbackError('');
    try {
      const savedFeedback = await submitRecommendationFeedback(
        feedbackOutfit.id,
        payload
      );
      const marksSaved = payload.feedback_type === 'save';
      setOutfits((prev) =>
        prev.map((item) =>
          item.id === feedbackOutfit.id
            ? {
                ...item,
                feedback: savedFeedback,
                is_saved: marksSaved ? true : item.is_saved,
              }
            : item
        )
      );
      setDetailOutfit((prev) =>
        prev?.id === feedbackOutfit.id
          ? {
              ...prev,
              feedback: savedFeedback,
              is_saved: marksSaved ? true : prev.is_saved,
            }
          : prev
      );
      setFeedbackOutfit(null);
      setBannerNotice({
        variant: 'success',
        title: 'Styling feedback recorded',
        message: `Saved your ${savedFeedback.rating || payload.rating}/5 rating for "${feedbackOutfit.name}".`,
      });
    } catch (err) {
      setFeedbackError(err.message || 'Could not save outfit feedback.');
    } finally {
      setSubmittingFeedback(false);
    }
  };

  const openScheduleModal = (outfit) => {
    setScheduleError('');
    setScheduledSuccess(null);
    setScheduleOutfit(outfit);
  };

  const handleScheduleSubmit = async (calendarPayload) => {
    if (!scheduleOutfit || submittingSchedule) return;
    setSubmittingSchedule(true);
    setScheduleError('');
    try {
      const createdEvent = await createCalendarEvent(calendarPayload);
      setScheduledSuccess(createdEvent);
    } catch (err) {
      setScheduleError(err.message || 'Could not schedule outfit on calendar.');
    } finally {
      setSubmittingSchedule(false);
    }
  };

  const hasDnaProfile = Boolean(
    styleDna?.userType || (Array.isArray(styleDna?.aesthetics) && styleDna.aesthetics.length > 0)
  );
  const showIncompleteDnaPrompt = !contextLoading && !hasDnaProfile;
  const isClosetEmpty = !contextLoading && closetCount === 0;

  const activeModeBadge = generationSummary?.generation_mode
    ? resolveGenerationModeMeta(generationSummary.generation_mode)
    : null;

  return (
    <div className="mx-auto w-full max-w-[1200px] min-w-0 space-y-5 sm:space-y-6">
      {/* Editorial Header */}
      <header className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div className="min-w-0 space-y-1.5">
          <div className="flex flex-wrap items-center gap-2">
            <p className="text-[11px] sm:text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.08em] text-[var(--color-primary)]">
              PERSONALIZED WARDROBE STYLING
            </p>
            {activeModeBadge && (
              <Badge variant={activeModeBadge.variant} size="sm">
                {activeModeBadge.label}
                {generationSummary?.model ? ` · ${generationSummary.model}` : ''}
              </Badge>
            )}
          </div>
          <h1 className="font-heading text-[1.75rem] sm:text-[length:var(--text-h1)] leading-[1.12] text-[var(--color-text-primary)]">
            AI Outfit Recommendations
          </h1>
          <p className="max-w-[64ch] text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
            Cohesive looks assembled directly from your digital closet, guided by your Style DNA, colour harmony, and occasion needs.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 shrink-0">
          <Link
            to={ROUTES.CLOSET}
            className="inline-flex min-h-[40px] items-center gap-1.5 rounded-[var(--radius-btn)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3.5 py-2 text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)] no-underline hover:bg-[var(--color-accent-subtle)] transition-colors"
          >
            <Shirt size={15} className="text-[var(--color-primary)]" aria-hidden="true" />
            <span>My Closet</span>
          </Link>
        </div>
      </header>

      {/* Non-blocking Incomplete Style DNA Notice */}
      {showIncompleteDnaPrompt && !isClosetEmpty && (
        <Card
          surface="surface"
          padding="none"
          bordered
          className="flex flex-col gap-3 border-[#C9CFC0] bg-[#F5F3EA] px-4 py-3.5 sm:flex-row sm:items-center sm:justify-between"
        >
          <div className="flex items-start gap-2.5">
            <Fingerprint
              size={18}
              className="mt-0.5 shrink-0 text-[#55694C]"
              aria-hidden="true"
            />
            <div className="space-y-0.5">
              <p className="text-[length:var(--text-small)] font-semibold text-[var(--color-text-primary)]">
                Sharpen your outfit personalization
              </p>
              <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
                You can generate outfits right away, or complete your Style DNA and aesthetics to tailor colour harmony and silhouette matching.
              </p>
            </div>
          </div>

          <Link
            to={ROUTES.STYLE_DNA}
            className="inline-flex min-h-[38px] shrink-0 items-center gap-1.5 rounded-[var(--radius-btn)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3.5 py-1.5 text-[length:var(--text-small)] font-semibold text-[var(--color-primary)] no-underline hover:bg-[var(--color-bg)]"
          >
            <span>Complete Style DNA</span>
            <ArrowRight size={14} aria-hidden="true" />
          </Link>
        </Card>
      )}

      {/* Occasion & Personalization Control Bar */}
      <OccasionSelector
        occasion={occasion}
        season={season}
        count={count}
        engineMode={engineMode}
        onOccasionChange={setOccasion}
        onSeasonChange={setSeason}
        onCountChange={setCount}
        onEngineModeChange={setEngineMode}
        onGenerate={handleGenerate}
        generating={generating}
        closetCount={closetCount}
        styleDna={styleDna}
        preferences={preferences}
        contextLoading={contextLoading}
      />

      {/* Status & Error Banners */}
      {error && (
        <div className="space-y-2">
          <ErrorMessage
            variant="error"
            title="Recommendation service error"
            message={error}
            onDismiss={() => setError('')}
          />
          <div className="flex justify-end">
            <Button
              type="button"
              size="sm"
              variant="outline"
              leftIcon={<RefreshCw size={14} />}
              onClick={() => loadOutfits(savedOnly, occasionFilter)}
            >
              Retry loading outfits
            </Button>
          </div>
        </div>
      )}

      {bannerNotice && (
        <ErrorMessage
          variant={bannerNotice.variant}
          title={bannerNotice.title}
          message={bannerNotice.message}
          onDismiss={() => setBannerNotice(null)}
        />
      )}

      {/* Filter Toolbar */}
      {(!isClosetEmpty || outfits.length > 0) && (
        <SavedOutfitsToolbar
          savedOnly={savedOnly}
          occasionFilter={occasionFilter}
          totalCount={!loading ? outfits.length : null}
          onToggleSavedOnly={handleToggleSavedTab}
          onOccasionFilterChange={handleOccasionFilterChange}
        />
      )}

      {/* Main Content States */}
      {loading ? (
        <div
          className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3"
          aria-busy="true"
          aria-label="Loading outfit recommendations"
        >
          {[1, 2, 3].map((placeholderId) => (
            <Skeleton key={placeholderId} variant="card" />
          ))}
        </div>
      ) : isClosetEmpty && outfits.length === 0 ? (
        <EmptyState
          icon={<Shirt size={24} />}
          title="Your digital closet is empty"
          description="StyleSense builds every outfit from real pieces you own—never generic stock clothing. Add tops, bottoms, dresses, or footwear to your closet to curate your first look."
          primaryAction={{
            label: 'Add Clothes to My Closet',
            icon: <Shirt size={16} />,
            onClick: () => navigate(ROUTES.CLOSET),
          }}
          secondaryAction={{
            label: 'Explore Style DNA',
            onClick: () => navigate(ROUTES.STYLE_DNA),
          }}
        />
      ) : outfits.length === 0 ? (
        <EmptyState
          icon={<Compass size={24} />}
          title={
            savedOnly
              ? 'No saved outfits in your lookbook yet'
              : occasionFilter
                ? 'No outfits match this occasion filter'
                : 'Ready to curate your first outfit'
          }
          description={
            savedOnly
              ? 'Tap the bookmark icon on any recommended look to keep it in your Saved Outfits lookbook.'
              : occasionFilter
                ? 'Clear the occasion filter or generate fresh looks tailored for this occasion above.'
                : 'Select an occasion and climate above, then click Generate Outfits to pair pieces from your closet.'
          }
          primaryAction={
            savedOnly
              ? {
                  label: 'View All Looks',
                  onClick: () => handleToggleSavedTab(false),
                }
              : occasionFilter
                ? {
                    label: 'Show All Occasions',
                    onClick: () => handleOccasionFilterChange(''),
                  }
                : {
                    label: 'Generate Outfits Now',
                    icon: <Wand2 size={16} />,
                    onClick: handleGenerate,
                  }
          }
        />
      ) : (
        <section aria-label="Recommended outfits">
          <div className="grid grid-cols-1 gap-4 sm:gap-5 md:grid-cols-2 xl:grid-cols-3">
            {outfits.map((outfit) => (
              <OutfitCard
                key={outfit.id}
                outfit={outfit}
                runtimeMeta={generatedMetaById[outfit.id] || null}
                isSaving={Boolean(savingIds[outfit.id])}
                onOpenDetail={setDetailOutfit}
                onToggleSave={handleToggleSave}
                onOpenFeedback={openFeedbackModal}
                onOpenSchedule={openScheduleModal}
              />
            ))}
          </div>
        </section>
      )}

      {/* Outfit Detail Modal */}
      <OutfitDetailModal
        outfit={detailOutfit}
        runtimeMeta={detailOutfit ? generatedMetaById[detailOutfit.id] : null}
        sources={lastSources}
        isOpen={Boolean(detailOutfit)}
        onClose={() => setDetailOutfit(null)}
        onToggleSave={handleToggleSave}
        onOpenFeedback={(target) => {
          openFeedbackModal(target);
        }}
        onOpenSchedule={(target) => {
          openScheduleModal(target);
        }}
        onDelete={handleDeleteOutfit}
        isSaving={Boolean(detailOutfit && savingIds[detailOutfit.id])}
        isDeleting={Boolean(detailOutfit && deletingId === detailOutfit.id)}
      />

      {/* Rating & Feedback Modal */}
      <OutfitFeedback
        outfit={feedbackOutfit}
        isOpen={Boolean(feedbackOutfit)}
        onClose={() => setFeedbackOutfit(null)}
        onSubmit={handleSubmitFeedback}
        submitting={submittingFeedback}
        errorMessage={feedbackError}
      />

      {/* Schedule to Calendar Modal */}
      <ScheduleOutfitModal
        outfit={scheduleOutfit}
        isOpen={Boolean(scheduleOutfit)}
        onClose={() => {
          setScheduleOutfit(null);
          setScheduledSuccess(null);
          setScheduleError('');
        }}
        onSubmit={handleScheduleSubmit}
        submitting={submittingSchedule}
        errorMessage={scheduleError}
        scheduledSuccess={scheduledSuccess}
      />
    </div>
  );
}

function OutfitRecommendation() {
  const { user } = useAuth();
  const userKey = user?.id ?? user?.email ?? 'anonymous';
  return <OutfitRecommendationContent key={userKey} />;
}

export default OutfitRecommendation;
