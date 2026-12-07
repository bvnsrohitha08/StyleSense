import { ArrowLeft } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth.js';
import { ROUTES } from '../../utils/constants.js';
import Badge from '../common/Badge.jsx';

/**
 * Editorial split-screen layout for public authentication routes.
 *
 * - Desktop / laptop (>= 1024px): ~45% fashion visual column paired with ~55% form column,
 *   using height-aware CSS media rules (.auth-*) in global.css so full auth forms fit inside
 *   available laptop/desktop browser viewports without clipping or scaling hacks.
 * - Tablet (768px - 1023px): centered, compact form-focused surface.
 * - Mobile (< 768px): single-column layout without decorative split photography.
 */
function AuthLayout({
  children,
  title,
  subtitle,
  eyebrow = 'Personal Styling Studio',
  imageSrc = '/images/landing/hero-minimalist.jpg',
  imageAlt = 'Editorial minimalist beige trench coat and tailored silhouette',
  editorialCaption = 'Curated silhouettes, thoughtful proportions, and wardrobe clarity designed around your personal aesthetic.',
  editorialTag = 'Minimalist Edit',
  backLabel = 'Back to home',
  backTo = ROUTES.LANDING,
}) {
  const { isMockMode } = useAuth();

  return (
    <div className="auth-shell bg-[var(--color-bg)] text-[var(--color-text-primary)] flex flex-col lg:grid lg:grid-cols-[45fr_55fr]">
      {/* Left Visual Column — Desktop / Laptop (>= 1024px) */}
      <aside
        aria-label="StyleSense editorial photography"
        className="auth-visual hidden lg:flex relative overflow-hidden bg-[var(--color-accent-subtle)] border-r border-[var(--color-border)]"
      >
        <img
          src={imageSrc}
          alt={imageAlt}
          className="absolute inset-0 w-full h-full object-cover object-top"
        />

        {/* Subtle bottom editorial scrim so light text remains legible */}
        <div
          aria-hidden="true"
          className="absolute inset-0 bg-gradient-to-t from-[#30382D]/85 via-[#30382D]/20 to-transparent"
        />

        <div className="auth-visual-inner relative z-10 flex flex-col justify-between w-full p-10 xl:p-12">
          <Link
            to={ROUTES.LANDING}
            className="inline-flex items-center gap-2.5 self-start rounded-full bg-[#FFFDF8]/95 backdrop-blur-sm px-4 py-2 text-[var(--color-text-primary)] shadow-[var(--shadow-sm)] border border-[var(--color-border)] no-underline transition-colors duration-[var(--duration-fast)] hover:bg-[var(--color-surface-elevated)] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-primary)]"
          >
            <span
              aria-hidden="true"
              className="w-2 h-2 rounded-full bg-[var(--color-primary)]"
            />
            <span className="font-heading text-[length:var(--text-h4)] tracking-tight leading-none">
              StyleSense
            </span>
          </Link>

          <div className="max-w-md space-y-3 text-[#FFFDF8]">
            <span className="inline-flex items-center rounded-full bg-[var(--color-accent)] px-3 py-1 text-[length:var(--text-caption)] font-semibold tracking-wider uppercase text-[var(--color-text-on-accent)]">
              {editorialTag}
            </span>
            <p className="font-heading text-[length:var(--text-h3)] leading-[var(--leading-tight)] text-[#FFFDF8]">
              {editorialCaption}
            </p>
          </div>
        </div>
      </aside>

      {/* Right / Main Form Column */}
      <main className="auth-main flex-1 flex flex-col px-4 py-4 sm:px-8 sm:py-6 bg-[var(--color-surface)] lg:bg-[var(--color-bg)]">
        {/* Top bar: Brand mark (on < lg) + Return to home link */}
        <header className="auth-header w-full max-w-[440px] mx-auto flex items-center justify-between gap-4 pb-3 sm:pb-4">
          <Link
            to={ROUTES.LANDING}
            className="lg:hidden inline-flex items-center gap-2 text-[var(--color-text-primary)] hover:text-[var(--color-primary-hover)] transition-colors duration-[var(--duration-fast)] no-underline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-primary)] rounded-[var(--radius-sm)]"
          >
            <span
              aria-hidden="true"
              className="w-2 h-2 rounded-full bg-[var(--color-primary)]"
            />
            <span className="font-heading text-[length:var(--text-h3)] tracking-tight leading-none">
              StyleSense
            </span>
          </Link>

          <Link
            to={backTo}
            className="inline-flex items-center gap-1.5 text-[length:var(--text-small)] font-medium text-[var(--color-text-secondary)] hover:text-[var(--color-text-primary)] transition-colors duration-[var(--duration-fast)] no-underline rounded-[var(--radius-sm)] py-1.5 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-primary)] lg:ml-auto"
          >
            <ArrowLeft size={15} aria-hidden="true" />
            <span>{backLabel}</span>
          </Link>
        </header>

        {/* Centered Form Card / Surface */}
        <div className="auth-card-wrap w-full max-w-[440px] mx-auto my-2 sm:my-4 lg:my-auto">
          <div className="auth-card md:bg-[var(--color-surface)] md:border md:border-[var(--color-border)] md:rounded-[var(--radius-modal)] md:p-6 md:shadow-[var(--shadow-sm)] lg:shadow-[var(--shadow-md)]">
            <div className="auth-card-head flex flex-col gap-1.5 mb-4 sm:mb-5">
              {(eyebrow || (import.meta.env.DEV && isMockMode)) && (
                <div className="flex flex-wrap items-center justify-between gap-2">
                  {eyebrow && (
                    <p className="auth-eyebrow text-[length:var(--text-caption)] font-semibold uppercase tracking-wider text-[var(--color-primary)]">
                      {eyebrow}
                    </p>
                  )}
                  {import.meta.env.DEV && isMockMode && (
                    <Badge
                      variant="warning"
                      size="sm"
                      title="Development mock auth mode is enabled via VITE_ENABLE_DEV_AUTH_MOCK"
                    >
                      Dev Mock Mode
                    </Badge>
                  )}
                </div>
              )}
              <h1 className="auth-title font-heading text-[length:var(--text-h2)] text-[var(--color-text-primary)] leading-[var(--leading-heading)]">
                {title}
              </h1>
              {subtitle && (
                <p className="auth-subtitle text-[length:var(--text-small)] text-[var(--color-text-secondary)] leading-[var(--leading-body)]">
                  {subtitle}
                </p>
              )}
            </div>

            {children}
          </div>
        </div>

        {/* Minimal Footer */}
        <footer className="auth-footer w-full max-w-[440px] mx-auto mt-auto pt-4 sm:pt-5 text-center lg:text-left">
          <p className="text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
            StyleSense &mdash; Generative AI Personal Styling &amp; Wardrobe Curation
          </p>
        </footer>
      </main>
    </div>
  );
}

export default AuthLayout;
