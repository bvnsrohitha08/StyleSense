import { Link } from 'react-router-dom';
import { ROUTES } from '../../utils/constants.js';

function Footer() {
  const currentYear = new Date().getFullYear();

  return (
    <footer className="border-t border-[var(--color-border)] bg-[var(--color-surface)]">
      <div className="container-app flex flex-col gap-4 py-6 sm:flex-row sm:items-center sm:justify-between">
        <div className="space-y-1">
          <Link
            to={ROUTES.DASHBOARD}
            className="inline-block font-heading text-[1.25rem] leading-none text-[var(--color-text-primary)] no-underline"
          >
            StyleSense
          </Link>
          <p className="max-w-[48ch] text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
            Discover your style. Define your confidence. Personal styling and
            curated wardrobe discovery.
          </p>
        </div>

        <div className="flex flex-col items-start gap-2 sm:items-end">
          <nav aria-label="Footer navigation" className="flex flex-wrap gap-x-4 gap-y-1">
            <Link
              to={ROUTES.DASHBOARD}
              className="inline-flex min-h-[44px] items-center text-[length:var(--text-small)] text-[var(--color-text-secondary)] no-underline hover:text-[var(--color-text-primary)]"
            >
              Home
            </Link>
            <Link
              to={ROUTES.CLOSET}
              className="inline-flex min-h-[44px] items-center text-[length:var(--text-small)] text-[var(--color-text-secondary)] no-underline hover:text-[var(--color-text-primary)]"
            >
              Closet
            </Link>
            <Link
              to={ROUTES.RECOMMENDATIONS}
              className="inline-flex min-h-[44px] items-center text-[length:var(--text-small)] text-[var(--color-text-secondary)] no-underline hover:text-[var(--color-text-primary)]"
            >
              Outfits
            </Link>
            <Link
              to={ROUTES.ASSISTANT}
              className="inline-flex min-h-[44px] items-center text-[length:var(--text-small)] text-[var(--color-text-secondary)] no-underline hover:text-[var(--color-text-primary)]"
            >
              AI Stylist
            </Link>
          </nav>

          <p className="text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
            &copy; {currentYear} StyleSense. All rights reserved.
          </p>
        </div>
      </div>
    </footer>
  );
}

export default Footer;
