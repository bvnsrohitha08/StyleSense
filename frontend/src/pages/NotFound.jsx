import { ArrowLeft } from 'lucide-react';
import { Link } from 'react-router-dom';
import Card from '../components/common/Card.jsx';
import Loader from '../components/common/Loader.jsx';
import { useAuth } from '../hooks/useAuth.js';
import { ROUTES } from '../utils/constants.js';

function NotFound() {
  const { isAuthenticated, isInitializing } = useAuth();

  if (isInitializing) {
    return (
      <main className="container-app flex min-h-screen min-h-[100dvh] items-center justify-center py-12 bg-[var(--color-bg)]">
        <Loader
          mode="section"
          size="md"
          message="Checking page availability..."
          className="max-w-[360px]"
        />
      </main>
    );
  }

  const targetRoute = isAuthenticated ? ROUTES.DASHBOARD : ROUTES.LANDING;
  const targetLabel = isAuthenticated ? 'Back to dashboard' : 'Back to home';

  return (
    <main className="container-app flex min-h-screen min-h-[100dvh] items-center justify-center py-10 sm:py-12 bg-[var(--color-bg)] text-[var(--color-text-primary)]">
      <Card
        as="section"
        aria-labelledby="not-found-heading"
        surface="surface"
        padding="none"
        bordered
        className="w-full max-w-[520px] p-6 sm:p-8 text-center shadow-[var(--shadow-sm)] space-y-5"
      >
        <div className="space-y-2.5">
          <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.08em] text-[var(--color-primary)]">
            STYLESENSE &middot; 404
          </p>

          <h1
            id="not-found-heading"
            className="font-heading text-[length:var(--text-h1)] leading-[var(--leading-heading)] text-[var(--color-text-primary)]"
          >
            Looks like you&apos;ve lost your way.
          </h1>

          <p className="mx-auto max-w-[42ch] text-[length:var(--text-body)] leading-[var(--leading-body)] text-[var(--color-text-secondary)]">
            The page you&apos;re looking for may have moved or no longer exists.
          </p>
        </div>

        <div className="pt-1">
          <Link
            to={targetRoute}
            className="inline-flex min-h-[44px] w-full sm:w-auto items-center justify-center gap-2 rounded-[var(--radius-btn)] bg-[var(--color-primary)] px-6 py-2.5 text-[length:var(--text-small)] font-medium text-[var(--color-text-on-primary)] no-underline transition-colors duration-[var(--duration-normal)] hover:bg-[var(--color-primary-hover)]"
          >
            <ArrowLeft size={16} aria-hidden="true" />
            <span>{targetLabel}</span>
          </Link>
        </div>
      </Card>
    </main>
  );
}

export default NotFound;
