import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  ArrowRight,
  Fingerprint,
  LogOut,
  RefreshCw,
  ShieldCheck,
  SlidersHorizontal,
  Sun,
  User,
} from 'lucide-react';
import Badge from '../components/common/Badge.jsx';
import Button from '../components/common/Button.jsx';
import Card from '../components/common/Card.jsx';
import ErrorMessage from '../components/common/ErrorMessage.jsx';
import { useAuth } from '../hooks/useAuth.js';
import { ROUTES } from '../utils/constants.js';

function SettingsContent() {
  const { user, isMockSession, logout, restoreSession } = useAuth();
  const navigate = useNavigate();

  const [refreshing, setRefreshing] = useState(false);
  const [signingOut, setSigningOut] = useState(false);
  const [statusMessage, setStatusMessage] = useState('');
  const [statusError, setStatusError] = useState('');

  const handleRefreshSession = async () => {
    if (refreshing) return;
    setRefreshing(true);
    setStatusMessage('');
    setStatusError('');
    try {
      await restoreSession();
      setStatusMessage('Account session verified with the StyleSense backend.');
    } catch (err) {
      setStatusError(err?.message || 'Unable to verify active session.');
    } finally {
      setRefreshing(false);
    }
  };

  const handleSignOut = async () => {
    if (signingOut) return;
    setSigningOut(true);
    try {
      await logout();
      navigate(ROUTES.LOGIN, { replace: true });
    } finally {
      setSigningOut(false);
    }
  };

  return (
    <div className="mx-auto w-full max-w-[960px] min-w-0 space-y-5 sm:space-y-6">
      <header className="space-y-1">
        <p className="text-[11px] sm:text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.08em] text-[var(--color-primary)]">
          ACCOUNT &amp; APPLICATION
        </p>
        <h1 className="font-heading text-[1.75rem] sm:text-[length:var(--text-h1)] leading-[1.12] text-[var(--color-text-primary)]">
          Account &amp; App Settings
        </h1>
        <p className="max-w-[60ch] text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
          Manage your active StyleSense session, review privacy protections, and jump directly to your personalization settings.
        </p>
      </header>

      {statusMessage && (
        <ErrorMessage
          variant="success"
          title="Session verified"
          message={statusMessage}
          dismissible
          onDismiss={() => setStatusMessage('')}
        />
      )}
      {statusError && (
        <ErrorMessage
          variant="error"
          title="Session check failed"
          message={statusError}
          dismissible
          onDismiss={() => setStatusError('')}
        />
      )}

      {/* Session & Security Controls */}
      <Card surface="surface" padding="md" bordered className="space-y-4">
        <div className="flex flex-col gap-3 border-b border-[var(--color-border)] pb-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <ShieldCheck size={17} className="text-[var(--color-primary)]" aria-hidden="true" />
              <h2 className="font-heading text-[length:var(--text-h3)] text-[var(--color-text-primary)]">
                Session &amp; Security
              </h2>
              <Badge variant={isMockSession ? 'warning' : 'success'} size="sm">
                {isMockSession ? 'Mock Session' : 'JWT Authenticated'}
              </Badge>
            </div>
            <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
              Signed in as{' '}
              <span className="font-medium text-[var(--color-text-primary)]">
                {user?.email || 'Authenticated member'}
              </span>
              . Your wardrobe items, outfits, and calendar events are isolated to your account via Bearer JWT authorization.
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <div className="rounded-[var(--radius-input)] border border-[var(--color-border)] bg-[var(--color-bg)] p-3.5 space-y-1">
            <p className="text-[11px] font-semibold uppercase tracking-[0.06em] text-[var(--color-text-secondary)]">
              Appearance Theme
            </p>
            <p className="flex items-center gap-1.5 text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
              <Sun size={14} className="text-[var(--color-primary)]" aria-hidden="true" />
              <span>Permanent Light Editorial Theme</span>
            </p>
          </div>

          <div className="rounded-[var(--radius-input)] border border-[var(--color-border)] bg-[var(--color-bg)] p-3.5 space-y-1">
            <p className="text-[11px] font-semibold uppercase tracking-[0.06em] text-[var(--color-text-secondary)]">
              Private Media Delivery
            </p>
            <p className="text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
              Authenticated Cloudinary garment image proxy
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
          <Button
            type="button"
            variant="outline"
            size="sm"
            loading={refreshing}
            disabled={refreshing}
            leftIcon={<RefreshCw size={14} />}
            onClick={handleRefreshSession}
          >
            Verify Active Session
          </Button>

          <Button
            type="button"
            variant="danger"
            size="sm"
            loading={signingOut}
            disabled={signingOut}
            leftIcon={<LogOut size={14} />}
            onClick={handleSignOut}
          >
            Sign Out
          </Button>
        </div>
      </Card>

      {/* Supported Configuration Links */}
      <section aria-label="Style and profile configuration shortcuts" className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        <Link
          to={ROUTES.PROFILE}
          className="flex flex-col justify-between gap-2 rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-surface-elevated)] p-4 no-underline shadow-[var(--shadow-xs)] hover:border-[var(--color-border-strong)]"
        >
          <User size={18} className="text-[var(--color-primary)]" aria-hidden="true" />
          <div className="space-y-0.5">
            <p className="font-heading text-[length:var(--text-h4)] text-[var(--color-text-primary)]">
              Personal Details
            </p>
            <p className="text-[12px] text-[var(--color-text-secondary)]">
              Edit your account name and email address.
            </p>
          </div>
          <span className="inline-flex items-center gap-1 text-[12px] font-semibold text-[var(--color-primary)]">
            Open Profile <ArrowRight size={13} aria-hidden="true" />
          </span>
        </Link>

        <Link
          to={ROUTES.STYLE_DNA}
          className="flex flex-col justify-between gap-2 rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-surface-elevated)] p-4 no-underline shadow-[var(--shadow-xs)] hover:border-[var(--color-border-strong)]"
        >
          <Fingerprint size={18} className="text-[var(--color-primary)]" aria-hidden="true" />
          <div className="space-y-0.5">
            <p className="font-heading text-[length:var(--text-h4)] text-[var(--color-text-primary)]">
              Style DNA
            </p>
            <p className="text-[12px] text-[var(--color-text-secondary)]">
              Update archetype, colours, and fashion aesthetics.
            </p>
          </div>
          <span className="inline-flex items-center gap-1 text-[12px] font-semibold text-[var(--color-primary)]">
            Edit Style DNA <ArrowRight size={13} aria-hidden="true" />
          </span>
        </Link>

        <Link
          to={ROUTES.PREFERENCES}
          className="flex flex-col justify-between gap-2 rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-surface-elevated)] p-4 no-underline shadow-[var(--shadow-xs)] hover:border-[var(--color-border-strong)]"
        >
          <SlidersHorizontal size={18} className="text-[var(--color-primary)]" aria-hidden="true" />
          <div className="space-y-0.5">
            <p className="font-heading text-[length:var(--text-h4)] text-[var(--color-text-primary)]">
              Comfort &amp; Brands
            </p>
            <p className="text-[12px] text-[var(--color-text-secondary)]">
              Adjust fit, fabrics, preferred labels, and INR budget.
            </p>
          </div>
          <span className="inline-flex items-center gap-1 text-[12px] font-semibold text-[var(--color-primary)]">
            Edit Preferences <ArrowRight size={13} aria-hidden="true" />
          </span>
        </Link>
      </section>
    </div>
  );
}

function Settings() {
  const { user } = useAuth();
  const userKey = user?.id ?? user?.email ?? 'anonymous';
  return <SettingsContent key={userKey} />;
}

export default Settings;
