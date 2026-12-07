import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion';
import {
  ArrowLeft,
  ArrowRight,
  Check,
  Edit3,
  Layers,
  RefreshCw,
  Save,
  Sparkles,
  X,
} from 'lucide-react';
import Badge from '../../components/common/Badge.jsx';
import Button from '../../components/common/Button.jsx';
import Card from '../../components/common/Card.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import Modal from '../../components/common/Modal.jsx';
import ColorPreferences from './ColorPreferences.jsx';
import {
  STYLE_DNA_LIMITS,
  extractStyleDnaError,
  saveStyleDnaRequest,
  validateStyleDnaDraft,
} from './styleDNAApi.js';
import {
  COLOR_PALETTE_OPTIONS,
  STYLE_DNA_STEPS,
  STYLE_PROMPT_CHIPS,
  USER_TYPE_OPTIONS,
  formatColorDisplayLabel,
} from './styleDNAConfig.js';
import UserTypeSelector from './UserTypeSelector.jsx';

function isPresetUserType(value) {
  if (!value) return false;
  const normalized = value.trim().toLowerCase();
  return USER_TYPE_OPTIONS.some(
    (option) => option.value.toLowerCase() === normalized
  );
}

function areArraysEqualIgnoreCase(a = [], b = []) {
  if (a.length !== b.length) return false;
  const left = a.map((item) => item.trim().toLowerCase());
  const right = b.map((item) => item.trim().toLowerCase());
  return left.every((val, idx) => val === right[idx]);
}

function getSwatchHex(colorName) {
  const found = COLOR_PALETTE_OPTIONS.find(
    (opt) => opt.name.toLowerCase() === colorName.trim().toLowerCase()
  );
  return found ? found.hex : null;
}

function StyleQuiz({
  initialProfile,
  initialStep = 0,
  onSaved,
  onExit,
}) {
  const shouldReduceMotion = useReducedMotion();
  const quizTopRef = useRef(null);

  const [currentStep, setCurrentStep] = useState(
    Math.min(Math.max(initialStep, 0), STYLE_DNA_STEPS.length - 1)
  );
  const [userType, setUserType] = useState(initialProfile?.userType || '');
  const [customIdentityMode, setCustomIdentityMode] = useState(() =>
    Boolean(
      initialProfile?.userType && !isPresetUserType(initialProfile.userType)
    )
  );
  const [preferredColors, setPreferredColors] = useState(
    initialProfile?.preferredColors || []
  );
  const [styleDescription, setStyleDescription] = useState(
    initialProfile?.styleDescription || ''
  );

  const [stepErrors, setStepErrors] = useState({});
  const [saveError, setSaveError] = useState('');
  const [isSaving, setIsSaving] = useState(false);
  const [showExitModal, setShowExitModal] = useState(false);

  const isDirty = useMemo(() => {
    const baseType = (initialProfile?.userType || '').trim();
    const baseDesc = (initialProfile?.styleDescription || '').trim();
    const baseColors = initialProfile?.preferredColors || [];

    return (
      userType.trim() !== baseType ||
      styleDescription.trim() !== baseDesc ||
      !areArraysEqualIgnoreCase(preferredColors, baseColors)
    );
  }, [initialProfile, preferredColors, styleDescription, userType]);

  useEffect(() => {
    if (!isDirty) return undefined;
    const handleBeforeUnload = (event) => {
      event.preventDefault();
      event.returnValue = '';
    };
    window.addEventListener('beforeunload', handleBeforeUnload);
    return () => window.removeEventListener('beforeunload', handleBeforeUnload);
  }, [isDirty]);

  const activeStepMeta = STYLE_DNA_STEPS[currentStep];
  const progressPercent = Math.round(
    ((currentStep + 1) / STYLE_DNA_STEPS.length) * 100
  );

  const scrollToQuizTop = useCallback(() => {
    const el = quizTopRef.current;
    if (!el || typeof window === 'undefined') return;
    const navOffset = window.innerWidth >= 768 ? 88 : 76;
    const rect = el.getBoundingClientRect();
    if (rect.top >= navOffset - 4 && rect.top <= navOffset + 24) {
      return;
    }
    const targetY = Math.max(0, window.scrollY + rect.top - navOffset);
    window.scrollTo({
      top: targetY,
      behavior: shouldReduceMotion ? 'auto' : 'smooth',
    });
  }, [shouldReduceMotion]);

  useEffect(() => {
    const frame = window.requestAnimationFrame(() => {
      scrollToQuizTop();
    });
    return () => window.cancelAnimationFrame(frame);
  }, [currentStep, scrollToQuizTop]);

  const validateCurrentStep = (targetStepIndex = currentStep) => {
    const draft = { userType, preferredColors, styleDescription };
    const allErrors = validateStyleDnaDraft(draft);
    const stepId = STYLE_DNA_STEPS[targetStepIndex]?.id;

    if (stepId === 'identity' && allErrors.userType) {
      setStepErrors({ userType: allErrors.userType });
      return false;
    }
    if (stepId === 'palette' && allErrors.preferredColors) {
      setStepErrors({ preferredColors: allErrors.preferredColors });
      return false;
    }
    if (stepId === 'direction' && allErrors.styleDescription) {
      setStepErrors({ styleDescription: allErrors.styleDescription });
      return false;
    }

    setStepErrors({});
    return true;
  };

  const handleNext = () => {
    if (!validateCurrentStep(currentStep)) return;
    setSaveError('');
    setCurrentStep((prev) => Math.min(prev + 1, STYLE_DNA_STEPS.length - 1));
  };

  const handleBack = () => {
    setStepErrors({});
    setSaveError('');
    setCurrentStep((prev) => Math.max(prev - 1, 0));
  };

  const handleStepJump = (index) => {
    if (index === currentStep || isSaving) return;
    if (index > currentStep && !validateCurrentStep(currentStep)) return;
    if (index > 0) {
      const identityErrors = validateStyleDnaDraft({
        userType,
        preferredColors,
        styleDescription,
      });
      if (identityErrors.userType) {
        setCurrentStep(0);
        setStepErrors({ userType: identityErrors.userType });
        return;
      }
    }
    setStepErrors({});
    setSaveError('');
    setCurrentStep(index);
  };

  const handleAttemptExit = () => {
    if (isSaving) return;
    if (isDirty) {
      setShowExitModal(true);
      return;
    }
    onExit?.();
  };

  const handleTogglePromptChip = (phrase) => {
    if (isSaving) return;
    setStepErrors({});
    const current = styleDescription.trim();
    if (!current) {
      setStyleDescription(phrase);
      return;
    }
    if (current.toLowerCase().includes(phrase.toLowerCase())) {
      return;
    }
    const separator = /[.!?]$/.test(current) ? ' ' : '. ';
    const candidate = `${current}${separator}${phrase}`.slice(
      0,
      STYLE_DNA_LIMITS.DESCRIPTION_MAX
    );
    setStyleDescription(candidate);
  };

  const handleSave = async () => {
    if (isSaving) return;
    setSaveError('');

    const draft = { userType, preferredColors, styleDescription };
    const allErrors = validateStyleDnaDraft(draft);
    if (Object.keys(allErrors).length > 0) {
      setStepErrors(allErrors);
      if (allErrors.userType) setCurrentStep(0);
      else if (allErrors.preferredColors) setCurrentStep(1);
      else if (allErrors.styleDescription) setCurrentStep(2);
      return;
    }

    setIsSaving(true);
    try {
      const verified = await saveStyleDnaRequest(
        draft,
        initialProfile?.aestheticIds || []
      );
      onSaved?.(verified);
    } catch (error) {
      if (
        error?.code === 'ERR_NETWORK' ||
        error?.code === 'ECONNABORTED' ||
        !error?.response
      ) {
        setSaveError(
          "We're having trouble connecting to StyleSense. Your selections haven't been lost. Please try again."
        );
      } else {
        setSaveError(
          extractStyleDnaError(
            error,
            "We're having trouble saving your Style DNA right now. Your selections haven't been lost. Please try again."
          )
        );
      }
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <div
      ref={quizTopRef}
      className="mx-auto w-full max-w-[1120px] min-w-0 scroll-mt-[76px] md:scroll-mt-[88px] space-y-3.5 sm:space-y-5"
    >
      {/* Compact Header & Step Progress */}
      <div className="flex items-center justify-between gap-2.5 sm:gap-3">
        <div className="min-w-0 space-y-0.5 sm:space-y-1">
          <p className="text-[11px] sm:text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.08em] text-[var(--color-primary)]">
            Style DNA Questionnaire
          </p>
          <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
            Step {currentStep + 1} of {STYLE_DNA_STEPS.length} &mdash;{' '}
            <span className="font-medium text-[var(--color-text-primary)]">
              {activeStepMeta.shortLabel}
            </span>
          </p>
        </div>

        <div className="flex shrink-0 items-center gap-2">
          {isDirty && (
            <Badge variant="warning" size="sm" className="hidden sm:inline-flex">
              Unsaved changes
            </Badge>
          )}
          <Button
            type="button"
            variant="ghost"
            size="sm"
            leftIcon={<X size={16} />}
            disabled={isSaving}
            onClick={handleAttemptExit}
          >
            Exit
          </Button>
        </div>
      </div>

      {/* Step Indicator Bar + Responsive Step Navigation */}
      <div className="space-y-2 sm:space-y-2.5">
        <div
          role="progressbar"
          aria-valuenow={progressPercent}
          aria-valuemin={0}
          aria-valuemax={100}
          aria-label="Style DNA questionnaire progress"
          className="h-1.5 w-full overflow-hidden rounded-full bg-[var(--color-border)]"
        >
          <div
            style={{ width: `${progressPercent}%` }}
            className="h-full rounded-full bg-[var(--color-primary)] transition-[width] duration-[var(--duration-normal)] ease-[var(--ease-default)]"
          />
        </div>

        {/* Compact single-row mobile step switcher (< 640px) */}
        <nav
          aria-label="Questionnaire steps"
          className="flex sm:hidden items-center gap-1.5"
        >
          {STYLE_DNA_STEPS.map((step, index) => {
            const isCurrent = index === currentStep;
            const isVisited = index < currentStep;

            return (
              <button
                key={step.id}
                type="button"
                aria-current={isCurrent ? 'step' : undefined}
                aria-label={`Step ${index + 1}: ${step.shortLabel}`}
                disabled={isSaving}
                onClick={() => handleStepJump(index)}
                className={[
                  'flex min-h-[44px] items-center justify-center gap-1.5 rounded-[var(--radius-btn)] border px-2.5 py-2 text-[length:var(--text-caption)]',
                  'transition-colors duration-[var(--duration-fast)] cursor-pointer',
                  'disabled:cursor-not-allowed disabled:opacity-60',
                  isCurrent
                    ? 'flex-1 min-w-0 border-[var(--color-primary)] bg-[var(--color-accent)] font-semibold text-[var(--color-text-on-accent)]'
                    : isVisited
                      ? 'min-w-[44px] shrink-0 border-[var(--color-border-strong)] bg-[var(--color-surface)] font-medium text-[var(--color-text-primary)]'
                      : 'min-w-[44px] shrink-0 border-[var(--color-border)] bg-[var(--color-surface)] font-medium text-[var(--color-text-secondary)]',
                ].join(' ')}
              >
                <span
                  aria-hidden="true"
                  className={[
                    'inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-[11px] font-semibold',
                    isCurrent
                      ? 'bg-[var(--color-primary)] text-[var(--color-text-on-primary)]'
                      : isVisited
                        ? 'bg-[var(--color-success-bg)] text-[var(--color-success)]'
                        : 'bg-[var(--color-bg)] text-[var(--color-text-secondary)]',
                  ].join(' ')}
                >
                  {isVisited ? <Check size={12} strokeWidth={2.5} /> : index + 1}
                </span>
                {isCurrent && (
                  <span className="truncate text-[length:var(--text-small)]">
                    {step.shortLabel}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        {/* Full 4-pill breadcrumb bar (>= 640px) */}
        <nav
          aria-label="Questionnaire steps"
          className="hidden sm:grid sm:grid-cols-4 gap-2"
        >
          {STYLE_DNA_STEPS.map((step, index) => {
            const isCurrent = index === currentStep;
            const isVisited = index < currentStep;

            return (
              <button
                key={step.id}
                type="button"
                aria-current={isCurrent ? 'step' : undefined}
                disabled={isSaving}
                onClick={() => handleStepJump(index)}
                className={[
                  'flex min-h-[44px] min-w-0 items-center gap-2 rounded-[var(--radius-btn)] border px-3 py-2 text-left text-[length:var(--text-small)]',
                  'transition-colors duration-[var(--duration-fast)] cursor-pointer',
                  'disabled:cursor-not-allowed disabled:opacity-60',
                  isCurrent
                    ? 'border-[var(--color-primary)] bg-[var(--color-accent)] font-semibold text-[var(--color-text-on-accent)]'
                    : isVisited
                      ? 'border-[var(--color-border-strong)] bg-[var(--color-surface)] font-medium text-[var(--color-text-primary)] hover:bg-[var(--color-bg)]'
                      : 'border-[var(--color-border)] bg-[var(--color-surface)] font-medium text-[var(--color-text-secondary)] hover:bg-[var(--color-bg)]',
                ].join(' ')}
              >
                <span
                  aria-hidden="true"
                  className={[
                    'inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-[11px] font-semibold',
                    isCurrent
                      ? 'bg-[var(--color-primary)] text-[var(--color-text-on-primary)]'
                      : isVisited
                        ? 'bg-[var(--color-success-bg)] text-[var(--color-success)]'
                        : 'bg-[var(--color-bg)] text-[var(--color-text-secondary)]',
                  ].join(' ')}
                >
                  {isVisited ? <Check size={12} strokeWidth={2.5} /> : index + 1}
                </span>
                <span className="truncate">{step.shortLabel}</span>
              </button>
            );
          })}
        </nav>
      </div>

      {/* Main 2-Column Editorial Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-[minmax(0,1fr)_272px] xl:grid-cols-[minmax(0,1fr)_320px] lg:items-start gap-5 xl:gap-8">
        {/* Left: Focused Step Card */}
        <Card
          surface="surface"
          padding="none"
          bordered
          className="min-w-0 p-3.5 sm:p-5 lg:p-6 xl:p-8"
        >
          <AnimatePresence mode="wait">
            <motion.div
              key={activeStepMeta.id}
              initial={
                shouldReduceMotion ? { opacity: 1 } : { opacity: 0, y: 6 }
              }
              animate={{ opacity: 1, y: 0 }}
              exit={shouldReduceMotion ? { opacity: 0 } : { opacity: 0, y: -4 }}
              transition={{ duration: shouldReduceMotion ? 0 : 0.16 }}
              className="space-y-4 sm:space-y-6"
            >
              <header className="space-y-1 sm:space-y-1.5 border-b border-[var(--color-border)] pb-3 sm:pb-4">
                <h2 className="font-heading text-[1.35rem] sm:text-[length:var(--text-h2)] leading-[var(--leading-heading)] text-[var(--color-text-primary)]">
                  {activeStepMeta.title}
                </h2>
                <p className="text-[length:var(--text-small)] leading-[var(--leading-tight)] sm:leading-[var(--leading-body)] text-[var(--color-text-secondary)]">
                  {activeStepMeta.subtitle}
                </p>
              </header>

              {saveError && (
                <div className="space-y-2.5">
                  <ErrorMessage
                    variant="error"
                    title="Could not save your Style DNA"
                    message={saveError}
                    dismissible
                    onDismiss={() => setSaveError('')}
                  />
                  <div className="flex justify-end">
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      leftIcon={<RefreshCw size={14} />}
                      loading={isSaving}
                      disabled={isSaving}
                      onClick={handleSave}
                    >
                      Try again
                    </Button>
                  </div>
                </div>
              )}

              {/* Step 1: Personal Fashion Identity */}
              {activeStepMeta.id === 'identity' && (
                <UserTypeSelector
                  value={userType}
                  customMode={customIdentityMode}
                  disabled={isSaving}
                  error={stepErrors.userType}
                  onSelectPreset={(preset) => {
                    setCustomIdentityMode(false);
                    setUserType(preset);
                    if (stepErrors.userType) setStepErrors({});
                  }}
                  onSelectCustomMode={() => {
                    setCustomIdentityMode(true);
                    if (isPresetUserType(userType)) {
                      setUserType('');
                    }
                    if (stepErrors.userType) setStepErrors({});
                  }}
                  onCustomChange={(val) => {
                    setUserType(val);
                    if (stepErrors.userType && val.trim()) setStepErrors({});
                  }}
                />
              )}

              {/* Step 2: Colour Palette */}
              {activeStepMeta.id === 'palette' && (
                <ColorPreferences
                  selectedColors={preferredColors}
                  disabled={isSaving}
                  error={stepErrors.preferredColors}
                  onChange={(nextColors) => {
                    setPreferredColors(nextColors);
                    if (stepErrors.preferredColors) setStepErrors({});
                  }}
                />
              )}

              {/* Step 3: Styling Direction */}
              {activeStepMeta.id === 'direction' && (
                <div className="space-y-4">
                  <div>
                    <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2">
                      <label
                        htmlFor="style-description-input"
                        className="text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]"
                      >
                        Style description &amp; wardrobe goals
                      </label>
                      <span className="text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
                        Optional &middot; {styleDescription.length}/
                        {STYLE_DNA_LIMITS.DESCRIPTION_MAX}
                      </span>
                    </div>

                    <textarea
                      id="style-description-input"
                      rows={4}
                      maxLength={STYLE_DNA_LIMITS.DESCRIPTION_MAX}
                      disabled={isSaving}
                      value={styleDescription}
                      onChange={(event) => {
                        setStyleDescription(event.target.value);
                        if (stepErrors.styleDescription) setStepErrors({});
                      }}
                      placeholder="e.g., Relaxed minimalist layers with breathable natural textiles, structured blazers for client meetings, and warm earth tones."
                      className="w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface)] px-3.5 py-2.5 text-[length:var(--text-small)] sm:text-[length:var(--text-body)] leading-[var(--leading-body)] text-[var(--color-text-primary)] placeholder:text-[var(--color-text-secondary)] focus:border-[var(--color-primary)] focus:outline-none disabled:cursor-not-allowed disabled:bg-[var(--color-disabled-bg)]"
                    />
                    {stepErrors.styleDescription && (
                      <ErrorMessage
                        variant="inline"
                        message={stepErrors.styleDescription}
                        className="mt-1.5"
                      />
                    )}
                  </div>

                  <div className="space-y-2">
                    <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.06em] text-[var(--color-text-secondary)]">
                      Tap a styling cue to add it to your note
                    </p>
                    <div className="flex flex-wrap gap-2">
                      {STYLE_PROMPT_CHIPS.map((phrase) => {
                        const alreadyIncluded = styleDescription
                          .toLowerCase()
                          .includes(phrase.toLowerCase());

                        return (
                          <button
                            key={phrase}
                            type="button"
                            disabled={isSaving || alreadyIncluded}
                            onClick={() => handleTogglePromptChip(phrase)}
                            className={[
                              'inline-flex min-h-[40px] items-center gap-1.5 rounded-full border px-3 py-1.5 text-left text-[length:var(--text-caption)]',
                              'transition-colors duration-[var(--duration-fast)] cursor-pointer',
                              'disabled:cursor-default',
                              alreadyIncluded
                                ? 'border-[var(--color-primary)] bg-[var(--color-accent)] font-medium text-[var(--color-text-on-accent)]'
                                : 'border-[var(--color-border)] bg-[var(--color-bg)] font-medium text-[var(--color-text-primary)] hover:border-[var(--color-border-strong)] hover:bg-[var(--color-accent-subtle)]',
                            ].join(' ')}
                          >
                            {alreadyIncluded && (
                              <Check size={12} aria-hidden="true" />
                            )}
                            <span>{phrase}</span>
                          </button>
                        );
                      })}
                    </div>
                  </div>
                </div>
              )}

              {/* Step 4: Review & Save */}
              {activeStepMeta.id === 'review' && (
                <div className="space-y-4">
                  <div className="rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-bg)] p-4 space-y-2">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-[length:var(--text-caption)] font-semibold uppercase tracking-wider text-[var(--color-text-secondary)]">
                        Personal Fashion Identity
                      </span>
                      <button
                        type="button"
                        disabled={isSaving}
                        onClick={() => handleStepJump(0)}
                        className="inline-flex min-h-[36px] items-center gap-1 rounded-[var(--radius-sm)] px-2 text-[length:var(--text-caption)] font-semibold text-[var(--color-primary)] hover:bg-[var(--color-surface)] cursor-pointer"
                      >
                        <Edit3 size={13} aria-hidden="true" />
                        <span>Edit</span>
                      </button>
                    </div>
                    <p className="font-heading text-[length:var(--text-h3)] text-[var(--color-text-primary)] break-words">
                      {userType.trim() || 'Not specified'}
                    </p>
                  </div>

                  <div className="rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-bg)] p-4 space-y-2.5">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-[length:var(--text-caption)] font-semibold uppercase tracking-wider text-[var(--color-text-secondary)]">
                        Preferred Colours ({preferredColors.length})
                      </span>
                      <button
                        type="button"
                        disabled={isSaving}
                        onClick={() => handleStepJump(1)}
                        className="inline-flex min-h-[36px] items-center gap-1 rounded-[var(--radius-sm)] px-2 text-[length:var(--text-caption)] font-semibold text-[var(--color-primary)] hover:bg-[var(--color-surface)] cursor-pointer"
                      >
                        <Edit3 size={13} aria-hidden="true" />
                        <span>Edit</span>
                      </button>
                    </div>

                    {preferredColors.length > 0 ? (
                      <div className="flex flex-wrap gap-2">
                        {preferredColors.map((shade) => {
                          const hex = getSwatchHex(shade);
                          return (
                            <span
                              key={shade}
                              className="inline-flex items-center gap-2 rounded-full border border-[var(--color-border)] bg-[var(--color-surface)] px-3 py-1 text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]"
                            >
                              {hex && (
                                <span
                                  aria-hidden="true"
                                  style={{ backgroundColor: hex }}
                                  className="h-3.5 w-3.5 rounded-full border border-[var(--color-border-strong)]"
                                />
                              )}
                              <span>{formatColorDisplayLabel(shade)}</span>
                            </span>
                          );
                        })}
                      </div>
                    ) : (
                      <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
                        No preferred colours selected yet (optional).
                      </p>
                    )}
                  </div>

                  <div className="rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-bg)] p-4 space-y-2">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-[length:var(--text-caption)] font-semibold uppercase tracking-wider text-[var(--color-text-secondary)]">
                        Styling Direction
                      </span>
                      <button
                        type="button"
                        disabled={isSaving}
                        onClick={() => handleStepJump(2)}
                        className="inline-flex min-h-[36px] items-center gap-1 rounded-[var(--radius-sm)] px-2 text-[length:var(--text-caption)] font-semibold text-[var(--color-primary)] hover:bg-[var(--color-surface)] cursor-pointer"
                      >
                        <Edit3 size={13} aria-hidden="true" />
                        <span>Edit</span>
                      </button>
                    </div>
                    <p className="text-[length:var(--text-small)] sm:text-[length:var(--text-body)] leading-[var(--leading-body)] text-[var(--color-text-primary)] break-words">
                      {styleDescription.trim() ||
                        'No styling description added yet (optional).'}
                    </p>
                  </div>

                  {initialProfile?.aestheticIds?.length > 0 && (
                    <div className="rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-accent-subtle)]/60 p-4 space-y-2">
                      <div className="flex items-center gap-2 text-[length:var(--text-caption)] font-semibold uppercase tracking-wider text-[var(--color-primary)]">
                        <Layers size={14} aria-hidden="true" />
                        <span>Saved Fashion Aesthetics</span>
                      </div>
                      <div className="flex flex-wrap gap-2">
                        {initialProfile.aesthetics.map((aes) => (
                          <Badge key={aes.id} variant="primary" size="sm">
                            {aes.name}
                          </Badge>
                        ))}
                      </div>
                      <p className="text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
                        Your existing aesthetic selections are preserved when saving. You can explore looks in the Fashion Aesthetics gallery from your Style DNA overview.
                      </p>
                    </div>
                  )}
                </div>
              )}

              {/* Navigation & Save Action Bar */}
              <div className="grid grid-cols-[auto_minmax(0,1fr)] sm:flex sm:items-center sm:justify-between gap-2.5 border-t border-[var(--color-border)] pt-4 sm:pt-5">
                <div>
                  {currentStep > 0 ? (
                    <Button
                      type="button"
                      variant="outline"
                      size="md"
                      leftIcon={<ArrowLeft size={16} />}
                      disabled={isSaving}
                      onClick={handleBack}
                      className="w-auto px-3.5 sm:px-5"
                    >
                      Back
                    </Button>
                  ) : (
                    <Button
                      type="button"
                      variant="ghost"
                      size="md"
                      disabled={isSaving}
                      onClick={handleAttemptExit}
                      className="w-auto px-3.5 sm:px-5"
                    >
                      Cancel
                    </Button>
                  )}
                </div>

                <div className="min-w-0">
                  {currentStep < STYLE_DNA_STEPS.length - 1 ? (
                    <Button
                      type="button"
                      variant="primary"
                      size="md"
                      rightIcon={<ArrowRight size={16} />}
                      disabled={isSaving}
                      onClick={handleNext}
                      className="w-full sm:w-auto"
                    >
                      Continue
                    </Button>
                  ) : (
                    <Button
                      type="button"
                      variant="primary"
                      size="md"
                      leftIcon={<Save size={16} />}
                      loading={isSaving}
                      disabled={isSaving}
                      onClick={handleSave}
                      className="w-full sm:w-auto whitespace-nowrap"
                    >
                      {isSaving ? 'Saving Style DNA...' : 'Save Style DNA'}
                    </Button>
                  )}
                </div>
              </div>
            </motion.div>
          </AnimatePresence>
        </Card>

        {/* Right: Desktop Sticky Editorial Context Rail */}
        <aside
          aria-label="Questionnaire visual guide"
          className="hidden lg:block min-w-0 sticky top-24 space-y-4"
        >
          <Card surface="surface" padding="none" bordered className="overflow-hidden">
            <div className="relative aspect-[4/5] max-h-[300px] w-full overflow-hidden bg-[var(--color-accent-subtle)]">
              <img
                src={activeStepMeta.editorialImage}
                alt={activeStepMeta.editorialAlt}
                className="h-full w-full object-cover object-top"
              />
              <div
                aria-hidden="true"
                className="absolute inset-0 bg-gradient-to-t from-[#30382D]/70 via-transparent to-transparent"
              />
              <span className="absolute bottom-3 left-3 inline-flex items-center rounded-full bg-[var(--color-surface)]/95 px-3 py-1 text-[length:var(--text-caption)] font-semibold text-[var(--color-text-primary)] shadow-[var(--shadow-xs)]">
                {activeStepMeta.editorialTag}
              </span>
            </div>

            <div className="p-5 space-y-2.5">
              <div className="flex items-center gap-2 text-[length:var(--text-caption)] font-semibold uppercase tracking-wider text-[var(--color-primary)]">
                <Sparkles size={14} aria-hidden="true" />
                <span>Editorial Note</span>
              </div>
              <p className="text-[length:var(--text-small)] leading-[var(--leading-body)] text-[var(--color-text-secondary)]">
                {activeStepMeta.editorialTip}
              </p>
            </div>
          </Card>
        </aside>
      </div>

      {/* Unsaved Changes Confirmation Modal */}
      <Modal
        isOpen={showExitModal}
        onClose={() => setShowExitModal(false)}
        size="sm"
        title="Leave without saving?"
        description="You have unsaved Style DNA changes. Leaving now will discard your edits from this session."
        footer={
          <>
            <Button
              type="button"
              variant="outline"
              onClick={() => setShowExitModal(false)}
            >
              Keep editing
            </Button>
            <Button
              type="button"
              variant="danger"
              onClick={() => {
                setShowExitModal(false);
                onExit?.();
              }}
            >
              Discard changes
            </Button>
          </>
        }
      >
        <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
          Choose <strong>Keep editing</strong> to continue updating your profile, or discard your draft and return to your Style DNA overview.
        </p>
      </Modal>
    </div>
  );
}

export default StyleQuiz;
