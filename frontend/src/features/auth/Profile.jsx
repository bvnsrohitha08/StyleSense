import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  ArrowRight,
  Calendar,
  Compass,
  Edit3,
  Fingerprint,
  Heart,
  LogOut,
  Mail,
  Palette,
  RefreshCw,
  Save,
  Settings as SettingsIcon,
  ShieldCheck,
  Shirt,
  SlidersHorizontal,
  User,
  X,
} from 'lucide-react';
import Badge from '../../components/common/Badge.jsx';
import Button from '../../components/common/Button.jsx';
import Card from '../../components/common/Card.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import Input from '../../components/common/Input.jsx';
import Skeleton from '../../components/common/Skeleton.jsx';
import { useAuth } from '../../hooks/useAuth.js';
import { isMockApiMode } from '../../services/api.js';
import { ROUTES } from '../../utils/constants.js';
import { getInitials } from '../../utils/helpers.js';
import { listCalendarEvents } from '../calendar/calendarApi.js';
import { addDaysIso, todayIso } from '../calendar/calendarUtils.js';
import { listClosetItemsRequest } from '../closet/closetApi.js';
import {
  getUserPreferencesBundleRequest,
} from '../preferences/preferencesApi.js';
import {
  formatBudgetRangeLabel,
  formatComfortLabels,
  formatFabricLabel,
  formatFitLabel,
} from '../preferences/preferencesConfig.js';
import { listRecommendations } from '../recommendations/recommendationApi.js';
import { listWishlistItems } from '../shopping/shoppingApi.js';
import {
  extractStyleDnaError,
  getStyleDnaRequest,
} from '../styleDNA/styleDNAApi.js';
import { COLOR_PALETTE_OPTIONS, formatColorDisplayLabel } from '../styleDNA/styleDNAConfig.js';

function getSwatchHex(colorName) {
  const clean = typeof colorName === 'string' ? colorName.trim().toLowerCase() : '';
  const match = COLOR_PALETTE_OPTIONS.find(
    (opt) => opt.name.toLowerCase() === clean
  );
  return match ? match.hex : null;
}

function formatMemberSince(iso) {
  if (!iso) return '';
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return '';
  return date.toLocaleDateString(undefined, { month: 'long', year: 'numeric' });
}

function ProfileContent({ user }) {
  const { isMockSession, logout, updateProfile } = useAuth();
  const navigate = useNavigate();
  const mockTransport = isMockApiMode();

  const [isEditing, setIsEditing] = useState(false);
  const [fullName, setFullName] = useState(user?.fullName || '');
  const [email, setEmail] = useState(user?.email || '');
  const [isSaving, setIsSaving] = useState(false);
  const [isSigningOut, setIsSigningOut] = useState(false);
  const [saveMessage, setSaveMessage] = useState('');
  const [saveError, setSaveError] = useState('');

  const [identityLoading, setIdentityLoading] = useState(true);
  const [identityError, setIdentityError] = useState('');
  const [styleDna, setStyleDna] = useState(null);
  const [preferences, setPreferences] = useState(null);

  const [overviewLoading, setOverviewLoading] = useState(true);
  const [overviewCounts, setOverviewCounts] = useState({
    closet: null,
    savedOutfits: null,
    wishlist: null,
    upcomingEvents: null,
  });

  const savingLockRef = useRef(false);

  const isDirty =
    fullName.trim() !== (user?.fullName || '').trim() ||
    email.trim().toLowerCase() !== (user?.email || '').trim().toLowerCase();

  useEffect(() => {
    if (!isEditing || !isDirty) return undefined;
    const handleBeforeUnload = (event) => {
      event.preventDefault();
      event.returnValue = '';
    };
    window.addEventListener('beforeunload', handleBeforeUnload);
    return () => window.removeEventListener('beforeunload', handleBeforeUnload);
  }, [isDirty, isEditing]);

  const fetchProfileBundle = useCallback((isCancelled = () => false) => {
    const today = todayIso();

    return Promise.allSettled([
      getStyleDnaRequest(),
      getUserPreferencesBundleRequest(),
      listClosetItemsRequest({ limit: 100 }),
      listRecommendations({ saved_only: true, limit: 100 }),
      listWishlistItems({ limit: 100 }),
      listCalendarEvents({
        start_date: today,
        end_date: addDaysIso(today, 30),
        limit: 100,
      }),
    ]).then(([dnaRes, prefsRes, closetRes, outfitsRes, wishRes, calRes]) => {
      if (isCancelled()) return;

      if (dnaRes.status === 'fulfilled') {
        setStyleDna(dnaRes.value);
      } else {
        setIdentityError(
          extractStyleDnaError(dnaRes.reason, 'Unable to load Style DNA summary.')
        );
      }

      if (prefsRes.status === 'fulfilled') {
        setPreferences(prefsRes.value);
      }
      setIdentityLoading(false);

      setOverviewCounts({
        closet:
          closetRes.status === 'fulfilled'
            ? closetRes.value?.count ?? closetRes.value?.items?.length ?? 0
            : null,
        savedOutfits:
          outfitsRes.status === 'fulfilled'
            ? outfitsRes.value?.count ?? outfitsRes.value?.items?.length ?? 0
            : null,
        wishlist:
          wishRes.status === 'fulfilled'
            ? wishRes.value?.count ?? wishRes.value?.items?.length ?? 0
            : null,
        upcomingEvents:
          calRes.status === 'fulfilled'
            ? calRes.value?.count ?? calRes.value?.items?.length ?? 0
            : null,
      });
      setOverviewLoading(false);
    });
  }, []);

  useEffect(() => {
    let active = true;
    fetchProfileBundle(() => !active);
    return () => {
      active = false;
    };
  }, [fetchProfileBundle]);

  const handleRetryIdentity = () => {
    setIdentityLoading(true);
    setIdentityError('');
    setOverviewLoading(true);
    fetchProfileBundle();
  };

  const initials = useMemo(
    () => getInitials(user?.fullName, user?.email),
    [user?.email, user?.fullName]
  );

  const memberSince = formatMemberSince(user?.createdAt);

  const startEditing = () => {
    setFullName(user?.fullName || '');
    setEmail(user?.email || '');
    setSaveError('');
    setSaveMessage('');
    setIsEditing(true);
  };

  const cancelEditing = () => {
    setFullName(user?.fullName || '');
    setEmail(user?.email || '');
    setSaveError('');
    setIsEditing(false);
  };

  const handleProfileSave = async (event) => {
    event.preventDefault();
    if (savingLockRef.current || mockTransport || isMockSession) return;

    const trimmedName = fullName.trim();
    const trimmedEmail = email.trim().toLowerCase();

    if (!trimmedName) {
      setSaveError('Full name is required.');
      return;
    }
    if (trimmedName.length > 100) {
      setSaveError('Full name must be 100 characters or fewer.');
      return;
    }
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(trimmedEmail)) {
      setSaveError('Please enter a valid email address.');
      return;
    }

    savingLockRef.current = true;
    setIsSaving(true);
    setSaveError('');
    setSaveMessage('');
    try {
      const updated = await updateProfile({
        fullName: trimmedName,
        email: trimmedEmail,
      });
      setFullName(updated?.fullName || trimmedName);
      setEmail(updated?.email || trimmedEmail);
      setIsEditing(false);
      setSaveMessage('Your personal profile details have been updated.');
    } catch (err) {
      setSaveError(err?.message || 'Unable to update profile.');
    } finally {
      savingLockRef.current = false;
      setIsSaving(false);
    }
  };

  const handleSignOut = async () => {
    if (isSigningOut) return;
    setIsSigningOut(true);
    try {
      await logout();
      navigate(ROUTES.LOGIN, { replace: true });
    } finally {
      setIsSigningOut(false);
    }
  };

  const savedAesthetics = styleDna?.aesthetics || [];
  const preferredColors = styleDna?.preferredColors || [];
  const hasStyleDna = Boolean(styleDna?.userType || savedAesthetics.length > 0);
  const budgetLabel = formatBudgetRangeLabel(
    preferences?.budgetMinRupees,
    preferences?.budgetMaxRupees
  );
  const comfortLabels = formatComfortLabels(preferences?.comfortKeys || []);

  const wardrobeCards = [
    {
      key: 'closet',
      label: 'Closet Pieces',
      count: overviewCounts.closet,
      to: ROUTES.CLOSET,
      Icon: Shirt,
    },
    {
      key: 'outfits',
      label: 'Saved Outfits',
      count: overviewCounts.savedOutfits,
      to: ROUTES.RECOMMENDATIONS,
      Icon: Compass,
    },
    {
      key: 'wishlist',
      label: 'Wishlist Items',
      count: overviewCounts.wishlist,
      to: ROUTES.SHOPPING,
      Icon: Heart,
    },
    {
      key: 'calendar',
      label: 'Upcoming Looks',
      count: overviewCounts.upcomingEvents,
      to: ROUTES.CALENDAR,
      Icon: Calendar,
    },
  ];

  return (
    <div className="mx-auto w-full max-w-[1100px] min-w-0 space-y-5 sm:space-y-6">
      {/* Editorial Header */}
      <header className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div className="min-w-0 space-y-1">
          <p className="text-[11px] sm:text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.08em] text-[var(--color-primary)]">
            PERSONAL FASHION IDENTITY
          </p>
          <h1 className="font-heading text-[1.75rem] sm:text-[length:var(--text-h1)] leading-[1.12] text-[var(--color-text-primary)]">
            Your Profile
          </h1>
          <p className="max-w-[60ch] text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
            Review your account identity, personal style profile, wardrobe highlights, and active session controls.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 shrink-0">
          <Link
            to={ROUTES.SETTINGS}
            className="inline-flex min-h-[40px] items-center gap-1.5 rounded-[var(--radius-btn)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3.5 py-2 text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)] no-underline hover:bg-[var(--color-accent-subtle)]"
          >
            <SettingsIcon size={15} className="text-[var(--color-primary)]" aria-hidden="true" />
            <span>Settings</span>
          </Link>
          <Button
            type="button"
            variant="outline"
            size="sm"
            leftIcon={<LogOut size={15} />}
            loading={isSigningOut}
            disabled={isSigningOut}
            onClick={handleSignOut}
          >
            {isSigningOut ? 'Signing out...' : 'Sign out'}
          </Button>
        </div>
      </header>

      {saveMessage && (
        <ErrorMessage
          variant="success"
          title="Profile updated"
          message={saveMessage}
          dismissible
          onDismiss={() => setSaveMessage('')}
        />
      )}

      {/* Personal Profile Card */}
      <Card surface="surface" padding="none" bordered className="p-4 sm:p-6">
        <div className="flex flex-col gap-4 border-b border-[var(--color-border)] pb-5 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex min-w-0 items-center gap-3.5 sm:gap-4">
            <div
              aria-label={`Avatar initials ${initials}`}
              className="flex h-14 w-14 sm:h-16 sm:w-16 shrink-0 items-center justify-center rounded-full border border-[#B9C5AE] bg-[#DCE4D3] font-heading text-[length:var(--text-h3)] text-[#30392B]"
            >
              {initials}
            </div>
            <div className="min-w-0 space-y-1">
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="font-heading text-[length:var(--text-h3)] text-[var(--color-text-primary)] truncate">
                  {user?.fullName || 'StyleSense Member'}
                </h2>
                <Badge
                  variant={import.meta.env.DEV && (isMockSession || mockTransport) ? 'warning' : 'success'}
                  size="sm"
                  icon={<ShieldCheck size={12} />}
                >
                  {import.meta.env.DEV && (isMockSession || mockTransport) ? 'Mock Session' : 'Verified Session'}
                </Badge>
              </div>
              <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)] break-words [overflow-wrap:anywhere]">
                {user?.email || 'No email available'}
                {memberSince ? ` · Member since ${memberSince}` : ''}
              </p>
            </div>
          </div>

          {!mockTransport && !isMockSession && !isEditing && (
            <Button
              type="button"
              variant="secondary"
              size="sm"
              leftIcon={<Edit3 size={14} />}
              onClick={startEditing}
              className="shrink-0 self-start sm:self-auto"
            >
              Edit Profile
            </Button>
          )}
        </div>

        {isEditing ? (
          <form onSubmit={handleProfileSave} className="mt-5 space-y-4">
            {saveError && (
              <ErrorMessage
                variant="error"
                title="Could not save profile"
                message={saveError}
                dismissible
                onDismiss={() => setSaveError('')}
              />
            )}
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <Input
                id="profile-full-name"
                name="fullName"
                label="Full name"
                maxLength={100}
                value={fullName}
                disabled={isSaving}
                onChange={(e) => setFullName(e.target.value)}
                required
              />
              <Input
                id="profile-email"
                name="email"
                label="Email address"
                type="email"
                maxLength={255}
                value={email}
                disabled={isSaving}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>

            <div className="flex flex-wrap items-center justify-end gap-2">
              <Button
                type="button"
                variant="ghost"
                size="sm"
                disabled={isSaving}
                leftIcon={<X size={14} />}
                onClick={cancelEditing}
              >
                Cancel
              </Button>
              <Button
                type="submit"
                variant="primary"
                size="sm"
                loading={isSaving}
                disabled={isSaving || !isDirty}
                leftIcon={<Save size={14} />}
              >
                Save Changes
              </Button>
            </div>
          </form>
        ) : (
          <dl className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div className="min-w-0 rounded-[var(--radius-input)] border border-[var(--color-border)] bg-[var(--color-bg)] p-3.5">
              <dt className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-[0.06em] text-[var(--color-text-secondary)]">
                <User size={13} aria-hidden="true" />
                <span>Full name</span>
              </dt>
              <dd className="mt-1 text-[length:var(--text-body)] font-medium text-[var(--color-text-primary)] break-words">
                {user?.fullName || 'Not provided'}
              </dd>
            </div>

            <div className="min-w-0 rounded-[var(--radius-input)] border border-[var(--color-border)] bg-[var(--color-bg)] p-3.5">
              <dt className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-[0.06em] text-[var(--color-text-secondary)]">
                <Mail size={13} aria-hidden="true" />
                <span>Email address</span>
              </dt>
              <dd className="mt-1 text-[length:var(--text-body)] font-medium text-[var(--color-text-primary)] break-words [overflow-wrap:anywhere]">
                {user?.email || 'Not provided'}
              </dd>
            </div>
          </dl>
        )}
      </Card>

      {/* Personal Wardrobe Overview */}
      <section aria-labelledby="profile-wardrobe-heading" className="space-y-3">
        <h2
          id="profile-wardrobe-heading"
          className="font-heading text-[length:var(--text-h3)] text-[var(--color-text-primary)]"
        >
          Wardrobe at a glance
        </h2>

        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 sm:gap-4">
          {wardrobeCards.map(({ key, label, count, to, Icon }) => (
            <Link
              key={key}
              to={to}
              className="group flex min-w-0 flex-col justify-between gap-2 rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-surface-elevated)] p-3.5 shadow-[var(--shadow-xs)] no-underline transition-[border-color,box-shadow] hover:border-[var(--color-border-strong)] hover:shadow-[var(--shadow-sm)]"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="inline-flex h-8 w-8 items-center justify-center rounded-[var(--radius-sm)] bg-[#DCE4D3]/75 text-[#55694C]">
                  <Icon size={16} aria-hidden="true" />
                </span>
                <ArrowRight
                  size={14}
                  className="text-[var(--color-text-muted)] transition-transform group-hover:translate-x-0.5"
                  aria-hidden="true"
                />
              </div>
              <div>
                <p className="font-heading text-[length:var(--text-h3)] text-[var(--color-text-primary)]">
                  {overviewLoading ? '—' : count === null ? 'Unavailable' : count}
                </p>
                <p className="truncate text-[12px] font-medium text-[var(--color-text-secondary)]">
                  {label}
                </p>
              </div>
            </Link>
          ))}
        </div>
      </section>

      {/* My Style Identity & Fashion Preferences */}
      <section aria-labelledby="profile-style-heading" className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2
            id="profile-style-heading"
            className="font-heading text-[length:var(--text-h3)] text-[var(--color-text-primary)]"
          >
            My Style Identity
          </h2>
          <div className="flex flex-wrap gap-2 text-[12px] font-semibold">
            <Link
              to={ROUTES.STYLE_DNA}
              className="text-[var(--color-primary)] no-underline hover:underline"
            >
              Edit Style DNA
            </Link>
            <span className="text-[var(--color-text-muted)]">·</span>
            <Link
              to={ROUTES.STYLE_DNA_AESTHETICS}
              className="text-[var(--color-primary)] no-underline hover:underline"
            >
              Edit Aesthetics
            </Link>
            <span className="text-[var(--color-text-muted)]">·</span>
            <Link
              to={ROUTES.PREFERENCES}
              className="text-[var(--color-primary)] no-underline hover:underline"
            >
              Edit Preferences
            </Link>
          </div>
        </div>

        {identityLoading ? (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2" aria-busy="true">
            <Skeleton variant="card" />
            <Skeleton variant="card" />
          </div>
        ) : identityError ? (
          <div className="space-y-2">
            <ErrorMessage variant="error" title="Style identity unavailable" message={identityError} />
            <div className="flex justify-end">
              <Button
                type="button"
                size="sm"
                variant="outline"
                leftIcon={<RefreshCw size={14} />}
                onClick={handleRetryIdentity}
              >
                Retry
              </Button>
            </div>
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {/* Style DNA & Colour Palette Card */}
            <Card
              surface="surface"
              padding="md"
              bordered
              className="flex flex-col justify-between gap-4 bg-[#DCE4D3]/45 border-[#C9CFC0]"
            >
              <div className="space-y-3">
                <div className="flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.08em] text-[#55694C]">
                  <Fingerprint size={14} aria-hidden="true" />
                  <span>Style DNA &amp; Aesthetics</span>
                </div>

                {hasStyleDna ? (
                  <>
                    {styleDna?.userType && (
                      <h3 className="font-heading text-[length:var(--text-h3)] text-[#30392B]">
                        {styleDna.userType}
                      </h3>
                    )}
                    {styleDna?.styleDescription && (
                      <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
                        {styleDna.styleDescription}
                      </p>
                    )}

                    {savedAesthetics.length > 0 && (
                      <div className="flex flex-wrap gap-1.5">
                        {savedAesthetics.map((aes) => (
                          <Badge key={aes.id} variant="neutral" size="sm">
                            {aes.name}
                          </Badge>
                        ))}
                      </div>
                    )}

                    {preferredColors.length > 0 && (
                      <div className="space-y-1.5 pt-1">
                        <p className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-[0.06em] text-[#55694C]">
                          <Palette size={12} aria-hidden="true" />
                          <span>Preferred colour harmony</span>
                        </p>
                        <div className="flex flex-wrap gap-1.5">
                          {preferredColors.map((colorName) => {
                            const hex = getSwatchHex(colorName);
                            return (
                              <span
                                key={colorName}
                                className="inline-flex items-center gap-1.5 rounded-full border border-[#B9C5AE] bg-[var(--color-surface-elevated)] px-2.5 py-0.5 text-[12px] font-medium text-[var(--color-text-primary)]"
                              >
                                {hex && (
                                  <span
                                    style={{ backgroundColor: hex }}
                                    className="inline-block h-3 w-3 rounded-full border border-black/15"
                                  />
                                )}
                                <span>{formatColorDisplayLabel(colorName)}</span>
                              </span>
                            );
                          })}
                        </div>
                      </div>
                    )}
                  </>
                ) : (
                  <div className="space-y-2.5">
                    <h3 className="font-heading text-[length:var(--text-h4)] text-[var(--color-text-primary)]">
                      Complete your Style DNA
                    </h3>
                    <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
                      Define your style archetype, colour harmony, and fashion aesthetics to personalize your recommendations.
                    </p>
                    <Link
                      to={ROUTES.STYLE_DNA}
                      className="inline-flex min-h-[40px] items-center gap-1.5 rounded-[var(--radius-btn)] bg-[var(--color-primary)] px-4 py-2 text-[length:var(--text-small)] font-semibold text-[var(--color-text-on-primary)] no-underline hover:bg-[var(--color-primary-hover)]"
                    >
                      <span>Complete Your Style DNA</span>
                      <ArrowRight size={14} aria-hidden="true" />
                    </Link>
                  </div>
                )}
              </div>
            </Card>

            {/* Brands, Fit & Comfort Card */}
            <Card
              surface="elevated"
              padding="md"
              bordered
              className="flex flex-col justify-between gap-4"
            >
              <div className="space-y-3">
                <div className="flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.08em] text-[#55694C]">
                  <SlidersHorizontal size={14} aria-hidden="true" />
                  <span>Brands, Comfort &amp; Budget</span>
                </div>

                {preferences?.hasSavedPreferences ? (
                  <dl className="grid grid-cols-1 gap-2.5 text-[length:var(--text-small)] sm:grid-cols-2">
                    <div>
                      <dt className="text-[11px] font-semibold uppercase tracking-[0.05em] text-[var(--color-text-secondary)]">
                        Fit
                      </dt>
                      <dd className="font-medium text-[var(--color-text-primary)]">
                        {preferences.preferredFit
                          ? formatFitLabel(preferences.preferredFit)
                          : 'Not specified'}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-[11px] font-semibold uppercase tracking-[0.05em] text-[var(--color-text-secondary)]">
                        INR Budget
                      </dt>
                      <dd className="font-medium text-[var(--color-text-primary)]">
                        {budgetLabel || 'Not specified'}
                      </dd>
                    </div>
                    <div className="sm:col-span-2">
                      <dt className="text-[11px] font-semibold uppercase tracking-[0.05em] text-[var(--color-text-secondary)]">
                        Fabrics &amp; Comfort
                      </dt>
                      <dd className="mt-1 flex flex-wrap gap-1.5">
                        {[
                          ...(preferences.preferredFabrics || []).map(formatFabricLabel),
                          ...comfortLabels,
                        ].length > 0 ? (
                          [
                            ...(preferences.preferredFabrics || []).map(formatFabricLabel),
                            ...comfortLabels,
                          ].map((label) => (
                            <Badge key={label} variant="neutral" size="sm">
                              {label}
                            </Badge>
                          ))
                        ) : (
                          <span className="text-[var(--color-text-muted)]">Not specified</span>
                        )}
                      </dd>
                    </div>
                    <div className="sm:col-span-2">
                      <dt className="text-[11px] font-semibold uppercase tracking-[0.05em] text-[var(--color-text-secondary)]">
                        Preferred Brands
                      </dt>
                      <dd className="mt-1 flex flex-wrap gap-1.5">
                        {(preferences.brands || []).length > 0 ? (
                          preferences.brands.map((brand) => (
                            <Badge key={brand.id} variant="success" size="sm">
                              {brand.name}
                            </Badge>
                          ))
                        ) : (
                          <span className="text-[var(--color-text-muted)]">None selected</span>
                        )}
                      </dd>
                    </div>
                  </dl>
                ) : (
                  <div className="space-y-2">
                    <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
                      No brand, fabric, fit, or budget preferences saved yet.
                    </p>
                    <Link
                      to={ROUTES.PREFERENCES}
                      className="inline-flex min-h-[40px] items-center gap-1.5 rounded-[var(--radius-btn)] border border-[var(--color-border-strong)] bg-[var(--color-surface)] px-3.5 py-2 text-[length:var(--text-small)] font-semibold text-[var(--color-primary)] no-underline hover:bg-[var(--color-accent-subtle)]"
                    >
                      <span>Set Preferences</span>
                      <ArrowRight size={14} aria-hidden="true" />
                    </Link>
                  </div>
                )}
              </div>
            </Card>
          </div>
        )}
      </section>
    </div>
  );
}

function Profile() {
  const { user } = useAuth();
  const userKey = user?.id ?? user?.email ?? 'anonymous';
  return <ProfileContent key={userKey} user={user} />;
}

export default Profile;
