import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useReducedMotion } from 'framer-motion';
import { ArrowDown, ArrowLeft, ArrowRight, RefreshCw, Sparkles } from 'lucide-react';
import Badge from '../../components/common/Badge.jsx';
import Button from '../../components/common/Button.jsx';
import Card from '../../components/common/Card.jsx';
import EmptyState from '../../components/common/EmptyState.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import Modal from '../../components/common/Modal.jsx';
import { ROUTES } from '../../utils/constants.js';
import AestheticCard from './AestheticCard.jsx';
import AestheticSelectionSummary from './AestheticSelectionSummary.jsx';
import AestheticsGallerySkeleton from './AestheticsGallerySkeleton.jsx';
import {
  STYLE_DNA_LIMITS,
  SUPPORTS_INDEPENDENT_AESTHETICS,
  extractStyleDnaError,
  getAestheticsCatalogRequest,
  getStyleDnaRequest,
  saveAestheticPreferencesRequest,
} from './styleDNAApi.js';

function areIdSetsEqual(left = [], right = []) {
  if (left.length !== right.length) return false;
  const rightSet = new Set(right);
  return left.every((id) => rightSet.has(id));
}

function buildSaveErrorState(error) {
  if (error?.code === 'CONFIRMATION_FAILED') {
    return {
      title: 'Aesthetics saved, refresh needed',
      message: error.message,
      canRetryWrite: false,
      canRefreshConfirmation: true,
    };
  }
  if (error?.code === 'STYLE_DNA_INCOMPLETE' || error?.code === 'VALIDATION_ERROR' || error?.code === 'UNEXPECTED_RESPONSE') {
    return {
      title: 'Could not save your fashion aesthetics',
      message: error.message,
      canRetryWrite: error?.code === 'UNEXPECTED_RESPONSE',
      canRefreshConfirmation: false,
    };
  }
  if (
    error?.code === 'ERR_NETWORK' ||
    error?.code === 'ECONNABORTED' ||
    !error?.response ||
    error?.response?.status >= 500
  ) {
    return {
      title: 'Could not save your fashion aesthetics',
      message: "Your selections haven't been lost. Please try again.",
      canRetryWrite: true,
      canRefreshConfirmation: false,
    };
  }
  return {
    title: 'Could not save your fashion aesthetics',
    message: extractStyleDnaError(
      error,
      "Your selections haven't been lost. Please try again."
    ),
    canRetryWrite: error?.response?.status !== 422 && error?.response?.status !== 404,
    canRefreshConfirmation: false,
  };
}

function AestheticsGallery() {
  const navigate = useNavigate();
  const shouldReduceMotion = useReducedMotion();
  const summaryRef = useRef(null);
  const saveInFlightRef = useRef(false);

  const [catalog, setCatalog] = useState([]);
  const [persistedProfile, setPersistedProfile] = useState(null);
  const [persistedIds, setPersistedIds] = useState([]);
  const [draftIds, setDraftIds] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [loadError, setLoadError] = useState('');
  const [profileNotice, setProfileNotice] = useState('');
  const [profileUnavailable, setProfileUnavailable] = useState(false);
  const [limitNotice, setLimitNotice] = useState('');
  const [saveError, setSaveError] = useState(null);
  const [showLeaveModal, setShowLeaveModal] = useState(false);
  const [pendingNavPath, setPendingNavPath] = useState(null);
  const [isSummaryVisible, setIsSummaryVisible] = useState(false);

  const applyLoadedData = useCallback((catalogData, profileResult) => {
    const items = catalogData?.items || [];
    setCatalog(items);
    const catalogIdSet = new Set(items.map((item) => item.id));

    if (profileResult.status === 'fulfilled') {
      const normalized = profileResult.value;
      const savedIds = (normalized?.aestheticIds || []).filter((id) =>
        catalogIdSet.has(id)
      );
      setPersistedProfile(normalized);
      setPersistedIds(savedIds);
      setDraftIds(savedIds);
      setProfileUnavailable(false);
      setProfileNotice('');
    } else {
      setPersistedProfile(null);
      setPersistedIds([]);
      setDraftIds([]);
      setProfileUnavailable(true);
      setProfileNotice(
        'Saved Style DNA details could not be loaded right now. Refresh before saving to protect your profile.'
      );
    }
  }, []);

  const loadGalleryData = useCallback(async () => {
    setIsLoading(true);
    setLoadError('');
    setProfileNotice('');
    setLimitNotice('');
    setSaveError(null);

    const [catalogResult, profileResult] = await Promise.allSettled([
      getAestheticsCatalogRequest(),
      getStyleDnaRequest(),
    ]);

    if (catalogResult.status === 'rejected') {
      setLoadError(
        extractStyleDnaError(
          catalogResult.reason,
          "We're having trouble loading fashion aesthetics right now. Please try again."
        )
      );
      setIsLoading(false);
      return;
    }

    applyLoadedData(catalogResult.value, profileResult);
    setIsLoading(false);
  }, [applyLoadedData]);

  const refreshProfileOnly = useCallback(async () => {
    setSaveError(null);
    try {
      const refreshed = await getStyleDnaRequest();
      const catalogIdSet = new Set(catalog.map((item) => item.id));
      const savedIds = (refreshed?.aestheticIds || []).filter((id) =>
        catalogIdSet.has(id)
      );
      setPersistedProfile(refreshed);
      setPersistedIds(savedIds);
      setDraftIds(savedIds);
      setProfileUnavailable(false);
      setProfileNotice('');
    } catch (error) {
      setProfileUnavailable(true);
      setSaveError({
        title: 'Could not refresh Style DNA',
        message: extractStyleDnaError(
          error,
          "We're having trouble connecting to StyleSense right now. Please try again."
        ),
        canRetryWrite: false,
        canRefreshConfirmation: true,
      });
    }
  }, [catalog]);

  useEffect(() => {
    let active = true;
    (async () => {
      const [catalogResult, profileResult] = await Promise.allSettled([
        getAestheticsCatalogRequest(),
        getStyleDnaRequest(),
      ]);

      if (!active) return;

      if (catalogResult.status === 'rejected') {
        setLoadError(
          extractStyleDnaError(
            catalogResult.reason,
            "We're having trouble loading fashion aesthetics right now. Please try again."
          )
        );
        setIsLoading(false);
        return;
      }

      applyLoadedData(catalogResult.value, profileResult);
      setIsLoading(false);
    })();

    return () => {
      active = false;
    };
  }, [applyLoadedData]);

  const isDirty = useMemo(
    () => !areIdSetsEqual(persistedIds, draftIds),
    [draftIds, persistedIds]
  );

  const requiresQuestionnaire =
    !SUPPORTS_INDEPENDENT_AESTHETICS &&
    Boolean(persistedProfile && !persistedProfile.userType);

  useEffect(() => {
    if (!isDirty) return undefined;
    const handleBeforeUnload = (event) => {
      event.preventDefault();
      event.returnValue = '';
    };
    window.addEventListener('beforeunload', handleBeforeUnload);
    return () => window.removeEventListener('beforeunload', handleBeforeUnload);
  }, [isDirty]);

  // Guard top/mobile router links cleanly while draft selections have unsaved changes
  useEffect(() => {
    if (!isDirty || isSaving) return undefined;

    const handleNavigationClick = (event) => {
      if (
        event.defaultPrevented ||
        event.button !== 0 ||
        event.metaKey ||
        event.ctrlKey ||
        event.shiftKey ||
        event.altKey
      ) {
        return;
      }
      const anchor = event.target?.closest?.('a[href]');
      if (!anchor) return;
      const href = anchor.getAttribute('href');
      if (!href || href.startsWith('#') || href.startsWith('http')) return;
      if (href === ROUTES.STYLE_DNA_AESTHETICS) return;

      event.preventDefault();
      event.stopPropagation();
      setPendingNavPath(href);
      setShowLeaveModal(true);
    };

    document.addEventListener('click', handleNavigationClick, true);
    return () => document.removeEventListener('click', handleNavigationClick, true);
  }, [isDirty, isSaving]);

  const draftIdSet = useMemo(() => new Set(draftIds), [draftIds]);

  const selectedItems = useMemo(() => {
    const byId = new Map(catalog.map((item) => [item.id, item]));
    return draftIds.map((id) => byId.get(id)).filter(Boolean);
  }, [catalog, draftIds]);

  const handleToggleAesthetic = useCallback((aestheticId) => {
    if (saveInFlightRef.current) return;
    setLimitNotice('');
    setSaveError(null);
    setDraftIds((prev) => {
      if (prev.includes(aestheticId)) {
        return prev.filter((id) => id !== aestheticId);
      }
      if (prev.length >= STYLE_DNA_LIMITS.AESTHETICS_MAX) {
        setLimitNotice(
          `You can select up to ${STYLE_DNA_LIMITS.AESTHETICS_MAX} aesthetics.`
        );
        return prev;
      }
      return [...prev, aestheticId];
    });
  }, []);

  const handleRemoveChip = useCallback((aestheticId) => {
    if (saveInFlightRef.current) return;
    setLimitNotice('');
    setSaveError(null);
    setDraftIds((prev) => prev.filter((id) => id !== aestheticId));
  }, []);

  const handleClearAll = useCallback(() => {
    if (saveInFlightRef.current) return;
    setLimitNotice('');
    setSaveError(null);
    setDraftIds([]);
  }, []);

  const handleAttemptBack = useCallback(() => {
    if (saveInFlightRef.current) return;
    if (isDirty) {
      setPendingNavPath(ROUTES.STYLE_DNA);
      setShowLeaveModal(true);
      return;
    }
    navigate(ROUTES.STYLE_DNA);
  }, [isDirty, navigate]);

  const handleSave = useCallback(async () => {
    if (
      saveInFlightRef.current ||
      !isDirty ||
      requiresQuestionnaire ||
      profileUnavailable
    ) {
      return;
    }

    saveInFlightRef.current = true;
    setIsSaving(true);
    setSaveError(null);

    try {
      const verifiedProfile = await saveAestheticPreferencesRequest(draftIds);
      const savedIds = verifiedProfile?.aestheticIds || [];

      setPersistedProfile(verifiedProfile);
      setPersistedIds(savedIds);
      setDraftIds(savedIds);
      saveInFlightRef.current = false;
      setIsSaving(false);

      navigate(ROUTES.STYLE_DNA, {
        state: {
          verifiedProfile,
          aestheticsSuccess: {
            title: 'Fashion aesthetics saved',
            message: 'Your style preferences have been updated.',
          },
          scrollToActiveProfile: true,
        },
      });
    } catch (error) {
      if (error?.code === 'CONFIRMATION_FAILED' && error.savedProfile) {
        const savedIds = error.savedProfile.aestheticIds || [];
        setPersistedProfile(error.savedProfile);
        setPersistedIds(savedIds);
        setDraftIds(savedIds);
      }
      setSaveError(buildSaveErrorState(error));
      saveInFlightRef.current = false;
      setIsSaving(false);
    }
  }, [draftIds, isDirty, navigate, profileUnavailable, requiresQuestionnaire]);

  const handleScrollToSummary = useCallback(() => {
    const el = summaryRef.current;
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
    const el = summaryRef.current;
    if (!el || typeof IntersectionObserver === 'undefined') return undefined;
    const observer = new IntersectionObserver(
      ([entry]) => {
        setIsSummaryVisible(entry.isIntersecting);
      },
      {
        threshold: 0.15,
        rootMargin: '0px 0px -64px 0px',
      }
    );
    observer.observe(el);
    return () => observer.disconnect();
  }, [catalog.length]);

  if (isLoading) {
    return <AestheticsGallerySkeleton />;
  }

  if (loadError) {
    return (
      <div className="mx-auto w-full max-w-[820px] space-y-5">
        <Card surface="surface" padding="lg" bordered className="space-y-5">
          <ErrorMessage
            variant="error"
            title="Could not load fashion aesthetics"
            message={loadError}
          />
          <div className="flex flex-wrap gap-3">
            <Button
              type="button"
              variant="primary"
              size="md"
              leftIcon={<RefreshCw size={16} />}
              onClick={loadGalleryData}
            >
              Try again
            </Button>
            <Button
              type="button"
              variant="outline"
              size="md"
              leftIcon={<ArrowLeft size={16} />}
              onClick={() => navigate(ROUTES.STYLE_DNA)}
            >
              Back to Style DNA
            </Button>
          </div>
        </Card>
      </div>
    );
  }

  if (catalog.length === 0) {
    return (
      <div className="mx-auto w-full max-w-[820px]">
        <EmptyState
          icon={<Sparkles size={22} />}
          title="No fashion aesthetics available right now"
          description="We could not find any style inspiration looks at the moment. Please return to Style DNA and check back shortly."
          primaryAction={{
            label: 'Back to Style DNA',
            onClick: () => navigate(ROUTES.STYLE_DNA),
          }}
        />
      </div>
    );
  }

  const showMobileBar = catalog.length > 0 && !isSummaryVisible;
  const showLimitHint = draftIds.length >= 15;

  return (
    <div
      className={[
        'mx-auto w-full max-w-[1240px] min-w-0 space-y-2.5 min-[360px]:space-y-4 sm:space-y-5',
        showMobileBar ? 'pb-16 min-[360px]:pb-20 md:pb-0' : '',
      ]
        .filter(Boolean)
        .join(' ')}
    >
      {/* Compact Editorial Introduction */}
      <section aria-labelledby="aesthetics-gallery-heading">
        <Card
          surface="surface"
          padding="none"
          bordered
          className="p-2.5 min-[360px]:p-3 sm:p-5 space-y-1 min-[360px]:space-y-1.5 sm:space-y-2"
        >
          <div className="flex flex-wrap items-center justify-between gap-1.5 min-[360px]:gap-2">
            <Button
              type="button"
              variant="ghost"
              size="sm"
              leftIcon={<ArrowLeft size={16} />}
              disabled={isSaving}
              onClick={handleAttemptBack}
            >
              Back to Style DNA
            </Button>

            <div className="flex flex-wrap items-center gap-1.5 min-[360px]:gap-2">
              <button
                type="button"
                onClick={handleScrollToSummary}
                aria-label={`View your selected fashion aesthetics (${draftIds.length} selected)`}
                className={[
                  showMobileBar ? 'hidden min-[360px]:inline-flex' : 'inline-flex',
                  'min-h-[36px] items-center gap-1.5 rounded-full border border-[var(--color-primary)] bg-[var(--color-primary)] px-3 py-1 text-[length:var(--text-caption)] font-semibold text-[var(--color-text-on-primary)] transition-colors duration-[var(--duration-fast)] hover:bg-[var(--color-primary-hover)] cursor-pointer focus:outline-none focus-visible:ring-4 focus-visible:ring-[rgba(88,107,77,0.34)]',
                ].join(' ')}
              >
                <span>{draftIds.length} selected</span>
                <ArrowDown size={13} aria-hidden="true" />
              </button>
              {isDirty && (
                <Badge variant="warning" size="sm">
                  Unsaved changes
                </Badge>
              )}
            </div>
          </div>

          <div className="space-y-0.5 min-[360px]:space-y-1">
            <p className="text-[11px] sm:text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.08em] text-[var(--color-primary)]">
              Your personal style journey
            </p>
            <h1
              id="aesthetics-gallery-heading"
              className="font-heading text-[1.35rem] min-[360px]:text-[1.45rem] sm:text-[length:var(--text-h1)] leading-[1.15] text-[var(--color-text-primary)]"
            >
              Find your fashion aesthetic.
            </h1>
            <p className="max-w-[60ch] text-[0.8125rem] min-[360px]:text-[length:var(--text-small)] sm:text-[length:var(--text-body)] leading-[1.35] min-[360px]:leading-[1.4] sm:leading-[var(--leading-body)] text-[var(--color-text-secondary)]">
              Explore different looks below and choose the aesthetics that best reflect your personal style.
              {showLimitHint
                ? ` You can select up to ${STYLE_DNA_LIMITS.AESTHETICS_MAX} aesthetics.`
                : ''}
            </p>
          </div>
        </Card>
      </section>

      {profileNotice && (
        <ErrorMessage
          variant="warning"
          title="Profile refresh needed"
          message={profileNotice}
          dismissible
          onDismiss={() => setProfileNotice('')}
        />
      )}

      {/* Responsive Pinterest-Inspired Aesthetics Grid */}
      <section aria-label="Fashion aesthetics gallery">
        <div
          role="group"
          aria-label="Selectable fashion aesthetics"
          aria-busy={isSaving}
          className="grid grid-cols-1 min-[360px]:grid-cols-2 lg:grid-cols-3 gap-3 sm:gap-4 lg:gap-5 xl:gap-6"
        >
          {catalog.map((aesthetic, index) => (
            <AestheticCard
              key={aesthetic.id}
              aesthetic={aesthetic}
              isSelected={draftIdSet.has(aesthetic.id)}
              disabled={isSaving}
              prioritizeImage={index < 3}
              onToggle={handleToggleAesthetic}
            />
          ))}
        </div>
      </section>

      {/* Compact Draft Selection Summary */}
      <section
        ref={summaryRef}
        id="aesthetic-selection-summary"
        aria-label="Selected aesthetics summary"
        className="scroll-mt-[84px] md:scroll-mt-[96px]"
      >
        <AestheticSelectionSummary
          selectedItems={selectedItems}
          persistedCount={persistedIds.length}
          isDirty={isDirty}
          isSaving={isSaving}
          requiresQuestionnaire={requiresQuestionnaire}
          profileUnavailable={profileUnavailable}
          limitNotice={limitNotice}
          saveError={saveError}
          onDismissSaveError={() => setSaveError(null)}
          onRemove={handleRemoveChip}
          onClearAll={handleClearAll}
          onBack={handleAttemptBack}
          onSave={handleSave}
          onRefreshProfile={refreshProfileOnly}
          onCompleteQuestionnaire={() => navigate(ROUTES.STYLE_DNA)}
        />
      </section>

      {/* Compact Sticky Mobile Selection Bar (above fixed bottom navigation) */}
      {showMobileBar && (
        <div
          style={{
            bottom: 'calc(57px + env(safe-area-inset-bottom, 0px))',
          }}
          className="fixed inset-x-0 z-[150] px-2 min-[360px]:px-3 pb-1.5 min-[360px]:pb-2 md:hidden pointer-events-none"
        >
          <div className="pointer-events-auto mx-auto flex max-w-[540px] items-center justify-between gap-2 rounded-[var(--radius-card)] border border-[var(--color-border-strong)] bg-[var(--color-surface)]/95 px-2.5 min-[360px]:px-3 py-1 min-[360px]:py-1.5 shadow-[var(--shadow-md)] backdrop-blur-[4px]">
            <div className="min-w-0 flex items-center gap-1.5 text-[0.8125rem] min-[360px]:text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
              <span className="truncate">{draftIds.length} selected</span>
              {isDirty && (
                <span className="shrink-0 text-[11px] min-[360px]:text-[length:var(--text-caption)] font-semibold text-[var(--color-warning)]">
                  &middot; Unsaved
                </span>
              )}
            </div>

            <button
              type="button"
              onClick={handleScrollToSummary}
              aria-label={`View your selected fashion aesthetics (${draftIds.length} selected)`}
              className="inline-flex min-h-[44px] shrink-0 items-center gap-1.5 rounded-[var(--radius-btn)] bg-[var(--color-primary)] px-2.5 min-[360px]:px-3 py-1.5 text-[length:var(--text-caption)] font-semibold text-[var(--color-text-on-primary)] whitespace-nowrap transition-colors duration-[var(--duration-fast)] hover:bg-[var(--color-primary-hover)] cursor-pointer focus:outline-none focus-visible:ring-4 focus-visible:ring-[rgba(88,107,77,0.34)]"
            >
              <span>View selection</span>
              <ArrowRight size={13} aria-hidden="true" />
            </button>
          </div>
        </div>
      )}

      {/* Unsaved Changes Confirmation Dialog */}
      <Modal
        isOpen={showLeaveModal}
        onClose={() => {
          setShowLeaveModal(false);
          setPendingNavPath(null);
        }}
        size="sm"
        title="Leave without saving?"
        description="You have unsaved fashion aesthetic changes. Leaving now will discard your draft selection and keep your previously saved Style DNA."
        footer={
          <>
            <Button
              type="button"
              variant="outline"
              onClick={() => {
                setShowLeaveModal(false);
                setPendingNavPath(null);
              }}
            >
              Keep editing
            </Button>
            <Button
              type="button"
              variant="danger"
              onClick={() => {
                const target = pendingNavPath || ROUTES.STYLE_DNA;
                setShowLeaveModal(false);
                setPendingNavPath(null);
                navigate(target);
              }}
            >
              Discard changes
            </Button>
          </>
        }
      >
        <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
          Choose <strong>Keep editing</strong> to save your aesthetic preferences, or discard your draft changes.
        </p>
      </Modal>
    </div>
  );
}

export default AestheticsGallery;
