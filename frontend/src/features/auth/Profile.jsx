import { useMemo, useState } from 'react';
import { LogOut, Mail, Save, ShieldCheck, User } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import Badge from '../../components/common/Badge.jsx';
import Button from '../../components/common/Button.jsx';
import Card from '../../components/common/Card.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import Input from '../../components/common/Input.jsx';
import { useAuth } from '../../hooks/useAuth.js';
import { isMockApiMode } from '../../services/api.js';
import { ROUTES } from '../../utils/constants.js';
import { getInitials } from '../../utils/helpers.js';

function Profile() {
  const { user, isMockSession, logout, updateProfile } = useAuth();
  const navigate = useNavigate();
  const [isSigningOut, setIsSigningOut] = useState(false);
  const [fullName, setFullName] = useState(user?.fullName || '');
  const [email, setEmail] = useState(user?.email || '');
  const [isSaving, setIsSaving] = useState(false);
  const [saveMessage, setSaveMessage] = useState('');
  const [saveError, setSaveError] = useState('');

  const mockTransport = isMockApiMode();

  const initials = useMemo(
    () => getInitials(user?.fullName, user?.email),
    [user?.email, user?.fullName]
  );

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

  const handleProfileSave = async (event) => {
    event.preventDefault();
    if (isSaving || mockTransport) return;
    setSaveError('');
    setSaveMessage('');
    setIsSaving(true);
    try {
      await updateProfile({ fullName, email });
      setSaveMessage('Profile updated.');
    } catch (err) {
      setSaveError(err?.message || 'Unable to update profile.');
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <div className="mx-auto w-full max-w-[760px] space-y-5 sm:space-y-6">
      <header className="space-y-1.5">
        <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-wider text-[var(--color-primary)]">
          Account
        </p>
        <h1 className="font-heading text-[length:var(--text-h2)] text-[var(--color-text-primary)] leading-[var(--leading-heading)]">
          Your Profile
        </h1>
        <p className="text-[length:var(--text-small)] sm:text-[length:var(--text-body)] text-[var(--color-text-secondary)]">
          View your signed-in account details and manage your current session.
        </p>
      </header>

      <Card
        surface="surface"
        padding="none"
        bordered
        className="p-4 sm:p-6 lg:p-8"
      >
        <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4 pb-5 sm:pb-6 border-b border-[var(--color-border)]">
          <div className="flex min-w-0 flex-1 items-start sm:items-center gap-3.5 sm:gap-4">
            <div
              aria-hidden="true"
              className="flex h-12 w-12 sm:h-16 sm:w-16 shrink-0 items-center justify-center rounded-full bg-[var(--color-accent)] border border-[var(--color-border-strong)] font-heading text-[length:var(--text-h4)] sm:text-[length:var(--text-h3)] text-[var(--color-text-on-accent)]"
            >
              {initials}
            </div>

            <div className="min-w-0 flex-1 space-y-1.5">
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="font-heading text-[length:var(--text-h3)] text-[var(--color-text-primary)] leading-[var(--leading-tight)] break-words">
                  {user?.fullName || 'StyleSense Member'}
                </h2>
                <Badge
                  variant={import.meta.env.DEV && (isMockSession || mockTransport) ? 'warning' : 'success'}
                  size="sm"
                  icon={<ShieldCheck size={12} />}
                >
                  {import.meta.env.DEV && (isMockSession || mockTransport) ? 'Mock API Session' : 'Signed In'}
                </Badge>
              </div>
              <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)] break-words [overflow-wrap:anywhere]">
                {user?.email || 'No email available'}
              </p>
            </div>
          </div>

          <Button
            variant="outline"
            size="md"
            leftIcon={<LogOut size={16} />}
            loading={isSigningOut}
            disabled={isSigningOut}
            onClick={handleSignOut}
            className="w-full sm:w-auto shrink-0 whitespace-nowrap"
          >
            {isSigningOut ? 'Signing out...' : 'Sign out'}
          </Button>
        </div>

        <dl className="grid grid-cols-1 sm:grid-cols-2 gap-3 sm:gap-4 py-5 sm:py-6">
          <div className="min-w-0 rounded-[var(--radius-input)] border border-[var(--color-border)] bg-[var(--color-bg)] p-3.5 sm:p-4">
            <dt className="flex items-center gap-2 text-[length:var(--text-caption)] font-semibold uppercase tracking-wider text-[var(--color-text-secondary)]">
              <User size={14} aria-hidden="true" />
              <span>Full name</span>
            </dt>
            <dd className="mt-1.5 text-[length:var(--text-body)] font-medium text-[var(--color-text-primary)] break-words">
              {user?.fullName || 'Not provided'}
            </dd>
          </div>

          <div className="min-w-0 rounded-[var(--radius-input)] border border-[var(--color-border)] bg-[var(--color-bg)] p-3.5 sm:p-4">
            <dt className="flex items-center gap-2 text-[length:var(--text-caption)] font-semibold uppercase tracking-wider text-[var(--color-text-secondary)]">
              <Mail size={14} aria-hidden="true" />
              <span>Email address</span>
            </dt>
            <dd className="mt-1.5 text-[length:var(--text-body)] font-medium text-[var(--color-text-primary)] break-words [overflow-wrap:anywhere]">
              {user?.email || 'Not provided'}
            </dd>
          </div>
        </dl>

        {mockTransport || isMockSession ? (
          <ErrorMessage
            variant="info"
            title="Mock mode profile is read-only"
            message="Connect the frontend to the real FastAPI backend (/api/v1) to persist profile name and email updates."
            className="p-3.5 sm:p-4"
          />
        ) : (
          <form onSubmit={handleProfileSave} className="space-y-4 border-t border-[var(--color-border)] pt-5">
            {saveError && (
              <ErrorMessage variant="error" title="Update failed" message={saveError} dismissible onDismiss={() => setSaveError('')} />
            )}
            {saveMessage && (
              <ErrorMessage variant="info" title="Saved" message={saveMessage} dismissible onDismiss={() => setSaveMessage('')} />
            )}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <Input label="Full name" value={fullName} onChange={(e) => setFullName(e.target.value)} required />
              <Input label="Email address" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
            </div>
            <div className="flex justify-end">
              <Button type="submit" leftIcon={<Save size={16} />} loading={isSaving}>
                Save profile
              </Button>
            </div>
          </form>
        )}
      </Card>
    </div>
  );
}

export default Profile;
