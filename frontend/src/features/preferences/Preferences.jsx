import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowDown, ArrowLeft, RefreshCw } from 'lucide-react';
import Badge from '../../components/common/Badge.jsx';
import Button from '../../components/common/Button.jsx';
import Card from '../../components/common/Card.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import Modal from '../../components/common/Modal.jsx';
import Skeleton from '../../components/common/Skeleton.jsx';
import { ROUTES } from '../../utils/constants.js';
import BrandSelector from './BrandSelector.jsx';
import BudgetSelector from './BudgetSelector.jsx';
import ComfortSelector from './ComfortSelector.jsx';
import FabricSelector from './FabricSelector.jsx';
import PreferencesSummary from './PreferencesSummary.jsx';
import {
  PREFERENCES_LIMITS,
  extractPreferencesError,
  getBrandsCatalogRequest,
  getUserPreferencesBundleRequest,
  saveUserPreferencesBundleRequest,
} from './preferencesApi.js';

function areSetsEqual(left = [], right = []) {
  if (left.length !== right.length) return false;
  const rightSet = new Set(right);
  return left.every((val) => rightSet.has(val));
}

function normalizeBudgetFieldString(num) {
  return num === null || num === undefined ? '' : String(num);
}

function createDraftFromBundle(bundle) {
  return {
    brandIds: [...(bundle?.brandIds || [])],
    preferredFit: bundle?.preferredFit || null,
    preferredFabrics: [...(bundle?.preferredFabrics || [])],
    comfortKeys: [...(bundle?.comfortKeys || [])],
    comfortExtraFields: { ...(bundle?.comfortExtraFields || {}) },
    budgetMinInput: normalizeBudgetFieldString(bundle?.budgetMinRupees),
    budgetMaxInput: normalizeBudgetFieldString(bundle?.budgetMaxRupees),
  };
}

function areDraftsEqual(persistedBundle, draft) {
  if (!persistedBundle) return true;
  const pMin = normalizeBudgetFieldString(persistedBundle.budgetMinRupees);
  const pMax = normalizeBudgetFieldString(persistedBundle.budgetMaxRupees);
  return (
    areSetsEqual(persistedBundle.brandIds, draft.brandIds) &&
    (persistedBundle.preferredFit || null) === (draft.preferredFit || null) &&
    areSetsEqual(persistedBundle.preferredFabrics, draft.preferredFabrics) &&
    areSetsEqual(persistedBundle.comfortKeys, draft.comfortKeys) &&
    pMin === String(draft.budgetMinInput ?? '').trim() &&
    pMax === String(draft.budgetMaxInput ?? '').trim()
  );
}

function Preferences() {
  const navigate = useNavigate();
  const summaryRef = useRef(null);
  const saveInFlightRef = useRef(false);
  const searchSeqRef = useRef(0);

  const [allBrandsCatalog, setAllBrandsCatalog] = useState([]);
  const [visibleBrands, setVisibleBrands] = useState([]);
  const [brandMap, setBrandMap] = useState(() => new Map());
  const [searchQuery, setSearchQuery] = useState('');

  const [persistedBundle, setPersistedBundle] = useState(null);
  const [draft, setDraft] = useState(() => createDraftFromBundle(null));

  const [isLoading, setIsLoading] = useState(true);
  const [isSearchingBrands, setIsSearchingBrands] = useState(false);
  const [loadError, setLoadError] = useState('');
  const [brandError, setBrandError] = useState('');

  const [isSaving, setIsSaving] = useState(false);
  const [saveSuccess, setSaveSuccess] = useState('');
  const [saveError, setSaveError] = useState(null);

  const [showLeaveModal, setShowLeaveModal] = useState(false);
  const [pendingNavPath, setPendingNavPath] = useState(null);

  const mergeBrandsIntoMap = useCallback((brands = []) => {
    if (!Array.isArray(brands) || brands.length === 0) return;
    setBrandMap((prev) => {
      const next = new Map(prev);
      for (const brand of brands) {
        if (brand?.id) next.set(brand.id, brand);
      }
      return next;
    });
  }, []);

  const loadInitialData = useCallback(async () => {
    setIsLoading(true);
    setLoadError('');
    setBrandError('');
    setSaveError(null);

    const [brandsResult, prefsResult] = await Promise.allSettled([
      getBrandsCatalogRequest({ limit: 100 }),
      getUserPreferencesBundleRequest(),
    ]);

    if (prefsResult.status === 'rejected') {
      setLoadError(
        extractPreferencesError(
          prefsResult.reason,
          "We're having trouble loading your preferences right now. Please try again."
        )
      );
      setIsLoading(false);
      return;
    }

    const bundle = prefsResult.value;
    setPersistedBundle(bundle);
    setDraft(createDraftFromBundle(bundle));
    mergeBrandsIntoMap(bundle.brands);

    if (brandsResult.status === 'fulfilled') {
      const catalogItems = brandsResult.value?.items || [];
      setAllBrandsCatalog(catalogItems);
      setVisibleBrands(catalogItems);
      mergeBrandsIntoMap(catalogItems);
    } else {
      setBrandError(
        extractPreferencesError(
          brandsResult.reason,
          'Could not load the brand catalogue right now.'
        )
      );
    }

    setIsLoading(false);
  }, [mergeBrandsIntoMap]);

  useEffect(() => {
    let active = true;
    (async () => {
      const [brandsResult, prefsResult] = await Promise.allSettled([
        getBrandsCatalogRequest({ limit: 100 }),
        getUserPreferencesBundleRequest(),
      ]);

      if (!active) return;

      if (prefsResult.status === 'rejected') {
        setLoadError(
          extractPreferencesError(
            prefsResult.reason,
            "We're having trouble loading your preferences right now. Please try again."
          )
        );
        setIsLoading(false);
        return;
      }

      const bundle = prefsResult.value;
      setPersistedBundle(bundle);
      setDraft(createDraftFromBundle(bundle));
      mergeBrandsIntoMap(bundle.brands);

      if (brandsResult.status === 'fulfilled') {
        const catalogItems = brandsResult.value?.items || [];
        setAllBrandsCatalog(catalogItems);
        setVisibleBrands(catalogItems);
        mergeBrandsIntoMap(catalogItems);
      } else {
        setBrandError(
          extractPreferencesError(
            brandsResult.reason,
            'Could not load the brand catalogue right now.'
          )
        );
      }

      setIsLoading(false);
    })();

    return () => {
      active = false;
    };
  }, [mergeBrandsIntoMap]);

  const handleSearchChange = useCallback(
    (rawValue) => {
      setSearchQuery(rawValue);
      setBrandError('');
      const trimmed = rawValue.trim();

      const reqId = ++searchSeqRef.current;
      if (!trimmed && allBrandsCatalog.length > 0) {
        setIsSearchingBrands(false);
        setVisibleBrands(allBrandsCatalog);
        return;
      }

      setIsSearchingBrands(true);
      window.setTimeout(async () => {
        if (reqId !== searchSeqRef.current) return;
        try {
          const data = await getBrandsCatalogRequest({
            search: trimmed,
            limit: 100,
          });
          if (reqId !== searchSeqRef.current) return;
          const items = data?.items || [];
          setVisibleBrands(items);
          mergeBrandsIntoMap(items);
        } catch (error) {
          if (reqId !== searchSeqRef.current) return;
          setBrandError(
            extractPreferencesError(
              error,
              'Could not search brands right now. Please try again.'
            )
          );
        } finally {
          if (reqId === searchSeqRef.current) {
            setIsSearchingBrands(false);
          }
        }
      }, 180);
    },
    [allBrandsCatalog, mergeBrandsIntoMap]
  );

  const isDirty = useMemo(
    () => !areDraftsEqual(persistedBundle, draft),
    [draft, persistedBundle]
  );

  useEffect(() => {
    if (!isDirty) return undefined;
    const handleBeforeUnload = (event) => {
      event.preventDefault();
      event.returnValue = '';
    };
    window.addEventListener('beforeunload', handleBeforeUnload);
    return () => window.removeEventListener('beforeunload', handleBeforeUnload);
  }, [isDirty]);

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
      if (href === ROUTES.PREFERENCES) return;

      event.preventDefault();
      event.stopPropagation();
      setPendingNavPath(href);
      setShowLeaveModal(true);
    };

    document.addEventListener('click', handleNavigationClick, true);
    return () => document.removeEventListener('click', handleNavigationClick, true);
  }, [isDirty, isSaving]);

  const selectedBrands = useMemo(
    () =>
      draft.brandIds.map((id) => brandMap.get(id) || { id, name: `Brand #${id}` }),
    [brandMap, draft.brandIds]
  );

  const handleToggleBrand = useCallback(
    (brand) => {
      if (saveInFlightRef.current || !brand?.id) return;
      setSaveSuccess('');
      setSaveError(null);
      mergeBrandsIntoMap([brand]);
      setDraft((prev) => {
        const exists = prev.brandIds.includes(brand.id);
        if (exists) {
          return {
            ...prev,
            brandIds: prev.brandIds.filter((id) => id !== brand.id),
          };
        }
        if (prev.brandIds.length >= PREFERENCES_LIMITS.BRANDS_MAX) {
          return prev;
        }
        return {
          ...prev,
          brandIds: [...prev.brandIds, brand.id],
        };
      });
    },
    [mergeBrandsIntoMap]
  );

  const handleSelectFit = useCallback((nextFit) => {
    if (saveInFlightRef.current) return;
    setSaveSuccess('');
    setSaveError(null);
    setDraft((prev) => ({ ...prev, preferredFit: nextFit }));
  }, []);

  const handleToggleFabric = useCallback((fabricVal) => {
    if (saveInFlightRef.current) return;
    setSaveSuccess('');
    setSaveError(null);
    setDraft((prev) => {
      const exists = prev.preferredFabrics.includes(fabricVal);
      return {
        ...prev,
        preferredFabrics: exists
          ? prev.preferredFabrics.filter((item) => item !== fabricVal)
          : [...prev.preferredFabrics, fabricVal],
      };
    });
  }, []);

  const handleToggleComfort = useCallback((comfortKey) => {
    if (saveInFlightRef.current) return;
    setSaveSuccess('');
    setSaveError(null);
    setDraft((prev) => {
      const exists = prev.comfortKeys.includes(comfortKey);
      return {
        ...prev,
        comfortKeys: exists
          ? prev.comfortKeys.filter((item) => item !== comfortKey)
          : [...prev.comfortKeys, comfortKey],
      };
    });
  }, []);

  const handleChangeBudget = useCallback((nextMin, nextMax) => {
    if (saveInFlightRef.current) return;
    setSaveSuccess('');
    setSaveError(null);
    setDraft((prev) => ({
      ...prev,
      budgetMinInput: nextMin,
      budgetMaxInput: nextMax,
    }));
  }, []);

  const handleClearAll = useCallback(() => {
    if (saveInFlightRef.current) return;
    setSaveSuccess('');
    setSaveError(null);
    setDraft((prev) => ({
      ...prev,
      brandIds: [],
      preferredFit: null,
      preferredFabrics: [],
      comfortKeys: [],
      budgetMinInput: '',
      budgetMaxInput: '',
    }));
  }, []);

  const handleAttemptBackOrCancel = useCallback(() => {
    if (saveInFlightRef.current) return;
    if (isDirty) {
      setPendingNavPath(ROUTES.STYLE_DNA);
      setShowLeaveModal(true);
      return;
    }
    navigate(ROUTES.STYLE_DNA);
  }, [isDirty, navigate]);

  const handleSave = useCallback(async () => {
    if (saveInFlightRef.current || !isDirty) return;

    saveInFlightRef.current = true;
    setIsSaving(true);
    setSaveError(null);
    setSaveSuccess('');

    try {
      const verifiedBundle = await saveUserPreferencesBundleRequest(draft);
      setPersistedBundle(verifiedBundle);
      setDraft(createDraftFromBundle(verifiedBundle));
      mergeBrandsIntoMap(verifiedBundle.brands);
      setSaveSuccess(
        'Your brand, fit, fabric, comfort, and budget preferences have been saved.'
      );
    } catch (error) {
      setSaveError({
        title: 'Could not save your preferences',
        message:
          error?.code === 'VALIDATION_ERROR'
            ? error.message
            : extractPreferencesError(
                error,
                "Your selections haven't been lost. Please try again."
              ),
        canRetry: error?.code !== 'VALIDATION_ERROR',
      });
    } finally {
      saveInFlightRef.current = false;
      setIsSaving(false);
    }
  }, [draft, isDirty, mergeBrandsIntoMap]);

  const handleScrollToSummary = useCallback(() => {
    const el = summaryRef.current;
    if (!el) return;
    const navOffset = window.innerWidth >= 768 ? 88 : 76;
    const rect = el.getBoundingClientRect();
    window.scrollTo({
      top: Math.max(0, window.scrollY + rect.top - navOffset),
      behavior: 'smooth',
    });
  }, []);

  if (isLoading) {
    return (
      <div
        aria-busy="true"
        aria-label="Loading brands and comfort preferences"
        className="mx-auto w-full max-w-[1240px] space-y-5"
      >
        <Card surface="surface" padding="md" bordered className="space-y-3">
          <Skeleton width="180px" height="18px" />
          <Skeleton width="300px" height="36px" className="max-w-full" />
          <Skeleton variant="text" lines={2} className="max-w-[54ch]" />
        </Card>
        <Skeleton variant="card" className="h-[220px]" />
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          <Skeleton variant="card" className="h-[240px]" />
          <Skeleton variant="card" className="h-[240px]" />
        </div>
      </div>
    );
  }

  if (loadError) {
    return (
      <div className="mx-auto w-full max-w-[820px]">
        <Card surface="surface" padding="lg" bordered className="space-y-5">
          <ErrorMessage
            variant="error"
            title="Could not load preferences"
            message={loadError}
          />
          <div className="flex flex-wrap gap-3">
            <Button
              type="button"
              variant="primary"
              size="md"
              leftIcon={<RefreshCw size={16} />}
              onClick={loadInitialData}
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

  return (
    <div className="mx-auto w-full max-w-[1240px] min-w-0 space-y-4 sm:space-y-5">
      {/* Compact Editorial Introduction */}
      <section aria-labelledby="preferences-heading">
        <Card surface="surface" padding="none" bordered className="p-3.5 sm:p-5 space-y-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <Button
              type="button"
              variant="ghost"
              size="sm"
              leftIcon={<ArrowLeft size={16} />}
              disabled={isSaving}
              onClick={handleAttemptBackOrCancel}
            >
              Back to Style DNA
            </Button>

            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={handleScrollToSummary}
                className="inline-flex min-h-[36px] items-center gap-1.5 rounded-full border border-[var(--color-primary)] bg-[var(--color-primary)] px-3 py-1 text-[length:var(--text-caption)] font-semibold text-[var(--color-text-on-primary)] transition-colors duration-[var(--duration-fast)] hover:bg-[var(--color-primary-hover)] cursor-pointer focus:outline-none focus-visible:ring-4 focus-visible:ring-[rgba(88,107,77,0.34)]"
              >
                <span>Summary &amp; Save</span>
                <ArrowDown size={13} aria-hidden="true" />
              </button>
              {isDirty && (
                <Badge variant="warning" size="sm">
                  Unsaved changes
                </Badge>
              )}
            </div>
          </div>

          <div className="space-y-1">
            <p className="text-[11px] sm:text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.08em] text-[var(--color-primary)]">
              YOUR PERSONAL STYLE JOURNEY
            </p>
            <h1
              id="preferences-heading"
              className="font-heading text-[1.45rem] sm:text-[length:var(--text-h1)] leading-[1.15] text-[var(--color-text-primary)]"
            >
              Style meets comfort.
            </h1>
            <p className="max-w-[62ch] text-[length:var(--text-small)] sm:text-[length:var(--text-body)] leading-[1.45] sm:leading-[var(--leading-body)] text-[var(--color-text-secondary)]">
              Personalize your wardrobe around the brands, fabrics and fits you love.
            </p>
          </div>
        </Card>
      </section>

      {/* A. Preferred Brands */}
      <BrandSelector
        brands={visibleBrands}
        selectedIds={draft.brandIds}
        searchQuery={searchQuery}
        isSearching={isSearchingBrands}
        error={brandError}
        disabled={isSaving}
        maxSelection={PREFERENCES_LIMITS.BRANDS_MAX}
        onSearchChange={handleSearchChange}
        onClearSearch={() => handleSearchChange('')}
        onToggleBrand={handleToggleBrand}
        onRetryLoad={() => handleSearchChange(searchQuery)}
      />

      {/* B & D. Clothing Fit + Comfort Priorities */}
      <ComfortSelector
        preferredFit={draft.preferredFit}
        comfortKeys={draft.comfortKeys}
        disabled={isSaving}
        onSelectFit={handleSelectFit}
        onToggleComfort={handleToggleComfort}
      />

      {/* C & E. Fabrics + Shopping Budget (INR) */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 sm:gap-5">
        <FabricSelector
          preferredFabrics={draft.preferredFabrics}
          disabled={isSaving}
          onToggleFabric={handleToggleFabric}
        />

        <BudgetSelector
          budgetMinInput={draft.budgetMinInput}
          budgetMaxInput={draft.budgetMaxInput}
          disabled={isSaving}
          onChangeBudget={handleChangeBudget}
          onClearBudget={() => handleChangeBudget('', '')}
        />
      </div>

      {/* G. Preferences Summary & Save Controls */}
      <section
        ref={summaryRef}
        id="preferences-summary"
        aria-label="Preferences summary and save controls"
        className="scroll-mt-[84px] md:scroll-mt-[96px]"
      >
        <PreferencesSummary
          selectedBrands={selectedBrands}
          preferredFit={draft.preferredFit}
          preferredFabrics={draft.preferredFabrics}
          comfortKeys={draft.comfortKeys}
          budgetMinInput={draft.budgetMinInput}
          budgetMaxInput={draft.budgetMaxInput}
          isDirty={isDirty}
          isSaving={isSaving}
          hasPersistedData={Boolean(persistedBundle?.hasSavedPreferences)}
          saveSuccess={saveSuccess}
          saveError={saveError}
          onDismissSuccess={() => setSaveSuccess('')}
          onDismissError={() => setSaveError(null)}
          onRemoveBrand={(id) => handleToggleBrand({ id })}
          onClearFit={() => handleSelectFit(null)}
          onRemoveFabric={handleToggleFabric}
          onRemoveComfort={handleToggleComfort}
          onClearBudget={() => handleChangeBudget('', '')}
          onClearAll={handleClearAll}
          onCancel={handleAttemptBackOrCancel}
          onSave={handleSave}
        />
      </section>

      {/* Unsaved Changes Confirmation Modal */}
      <Modal
        isOpen={showLeaveModal}
        onClose={() => {
          setShowLeaveModal(false);
          setPendingNavPath(null);
        }}
        size="sm"
        title="Leave without saving?"
        description="You have unsaved brand or comfort preference changes. Leaving now will discard your draft and keep your previously saved preferences."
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
          Choose <strong>Keep editing</strong> to save your preferences, or discard your draft changes.
        </p>
      </Modal>
    </div>
  );
}

export default Preferences;
