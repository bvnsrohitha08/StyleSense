import { LANDING_NAV_LINKS } from './landingContent.js';

function LandingFooter() {
  const currentYear = new Date().getFullYear();

  return (
    <footer className="border-t border-[var(--color-border)] bg-[var(--color-surface)]">
      <div className="container-app flex flex-col gap-6 py-10 md:flex-row md:items-start md:justify-between">
        <div className="space-y-2 max-w-[44ch]">
          <a
            href="#top"
            className="inline-block font-heading text-[1.5rem] leading-none text-[var(--color-text-primary)] no-underline"
          >
            StyleSense
          </a>
          <p className="text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
            Fashion, made personal.
          </p>
          <p className="text-[length:var(--text-small)] leading-[var(--leading-body)] text-[var(--color-text-secondary)]">
            A generative AI-powered fashion recommendation and personal styling
            platform currently in active development.
          </p>
        </div>

        <div className="flex flex-col items-start gap-3 md:items-end">
          <nav
            aria-label="Landing footer navigation"
            className="flex flex-wrap gap-x-4 gap-y-1"
          >
            {LANDING_NAV_LINKS.map((link) => (
              <a
                key={link.href}
                href={link.href}
                className="inline-flex min-h-[44px] items-center text-[length:var(--text-small)] text-[var(--color-text-secondary)] no-underline transition-colors duration-[var(--duration-fast)] hover:text-[var(--color-text-primary)]"
              >
                {link.label}
              </a>
            ))}
          </nav>

          <p className="text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
            &copy; {currentYear} StyleSense · Development preview platform.
          </p>
        </div>
      </div>
    </footer>
  );
}

export default LandingFooter;
