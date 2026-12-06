import { useEffect, useRef, useState } from 'react';
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion';
import { Menu, X } from 'lucide-react';
import Button from '../common/Button.jsx';
import { LANDING_NAV_LINKS } from './landingContent.js';

function LandingNavbar({ onOpenAuthModal }) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const menuButtonRef = useRef(null);
  const shouldReduceMotion = useReducedMotion();

  useEffect(() => {
    if (!mobileMenuOpen) return undefined;

    const handleKeyDown = (event) => {
      if (event.key === 'Escape') {
        setMobileMenuOpen(false);
        menuButtonRef.current?.focus();
      }
    };

    document.addEventListener('keydown', handleKeyDown);
    return () => {
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [mobileMenuOpen]);

  const handleCloseMenu = () => {
    setMobileMenuOpen(false);
  };

  const handleNavClick = () => {
    setMobileMenuOpen(false);
  };

  const handleAuthAction = (mode) => {
    setMobileMenuOpen(false);
    onOpenAuthModal?.(mode);
  };

  return (
    <header className="sticky top-0 z-[var(--z-sticky)] border-b border-[var(--color-border)] bg-[var(--color-surface)]/95 backdrop-blur-[4px]">
      <div className="container-app flex h-[var(--nav-height-mobile)] items-center justify-between gap-3 md:h-[var(--nav-height)]">
        {/* Left: StyleSense Wordmark */}
        <a
          href="#top"
          className="inline-flex min-h-[44px] shrink-0 items-center gap-2.5 rounded-[var(--radius-btn)] pr-2 no-underline"
        >
          <span
            aria-hidden="true"
            className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-[var(--radius-btn)] bg-[var(--color-primary)] font-heading text-[1.25rem] leading-none text-[var(--color-text-on-primary)]"
          >
            S
          </span>
          <span className="font-heading text-[1.5rem] leading-none tracking-[-0.01em] text-[var(--color-text-primary)]">
            StyleSense
          </span>
        </a>

        {/* Center: Section Anchor Navigation (Desktop >= 1024px) */}
        <nav
          aria-label="Landing page sections"
          className="hidden lg:flex items-center gap-1"
        >
          {LANDING_NAV_LINKS.map((link) => (
            <a
              key={link.href}
              href={link.href}
              className="inline-flex min-h-[44px] items-center rounded-[var(--radius-btn)] px-3.5 py-2 text-[length:var(--text-small)] font-medium text-[var(--color-text-secondary)] no-underline transition-colors duration-[var(--duration-fast)] hover:bg-[var(--color-accent-subtle)] hover:text-[var(--color-text-primary)]"
            >
              {link.label}
            </a>
          ))}
        </nav>

        {/* Right: Auth CTAs (Desktop) & Compact Controls (Mobile/Tablet) */}
        <div className="flex items-center gap-2">
          <div className="hidden lg:flex items-center gap-2">
            <Button
              variant="ghost"
              size="md"
              onClick={() => handleAuthAction('signin')}
            >
              Sign in
            </Button>
            <Button
              variant="primary"
              size="md"
              onClick={() => handleAuthAction('get-started')}
            >
              Get started
            </Button>
          </div>

          <Button
            variant="primary"
            size="sm"
            onClick={() => handleAuthAction('get-started')}
            className="hidden sm:inline-flex lg:hidden"
          >
            Get started
          </Button>

          <button
            ref={menuButtonRef}
            type="button"
            onClick={() => setMobileMenuOpen((prev) => !prev)}
            aria-expanded={mobileMenuOpen}
            aria-controls="landing-mobile-menu"
            aria-label={
              mobileMenuOpen ? 'Close navigation menu' : 'Open navigation menu'
            }
            className="inline-flex min-h-[44px] min-w-[44px] items-center justify-center rounded-[var(--radius-btn)] border border-[var(--color-border)] bg-[var(--color-surface-elevated)] text-[var(--color-text-primary)] transition-colors duration-[var(--duration-fast)] hover:bg-[var(--color-accent-subtle)] lg:hidden"
          >
            {mobileMenuOpen ? (
              <X size={20} aria-hidden="true" />
            ) : (
              <Menu size={20} aria-hidden="true" />
            )}
          </button>
        </div>
      </div>

      {/* Expandable Mobile/Tablet Navigation Menu */}
      <AnimatePresence>
        {mobileMenuOpen && (
          <motion.div
            id="landing-mobile-menu"
            initial={
              shouldReduceMotion
                ? { opacity: 1 }
                : { opacity: 0, height: 0 }
            }
            animate={{ opacity: 1, height: 'auto' }}
            exit={
              shouldReduceMotion
                ? { opacity: 0 }
                : { opacity: 0, height: 0 }
            }
            transition={{ duration: shouldReduceMotion ? 0 : 0.2 }}
            className="overflow-hidden border-t border-[var(--color-border)] bg-[var(--color-surface)] lg:hidden"
          >
            <nav
              aria-label="Mobile landing navigation"
              className="container-app flex flex-col gap-1 py-4"
            >
              {LANDING_NAV_LINKS.map((link) => (
                <a
                  key={link.href}
                  href={link.href}
                  onClick={handleNavClick}
                  className="flex min-h-[44px] items-center rounded-[var(--radius-btn)] px-3 py-2 text-[length:var(--text-body)] font-medium text-[var(--color-text-primary)] no-underline transition-colors duration-[var(--duration-fast)] hover:bg-[var(--color-accent-subtle)]"
                >
                  {link.label}
                </a>
              ))}

              <div className="mt-3 flex flex-col gap-2 border-t border-[var(--color-border)] pt-3 sm:flex-row">
                <Button
                  variant="outline"
                  fullWidth
                  onClick={() => handleAuthAction('signin')}
                >
                  Sign in
                </Button>
                <Button
                  variant="primary"
                  fullWidth
                  onClick={() => handleAuthAction('get-started')}
                >
                  Get started
                </Button>
              </div>

              <button
                type="button"
                onClick={() => {
                  handleCloseMenu();
                  menuButtonRef.current?.focus();
                }}
                className="sr-only focus:not-sr-only focus:mt-2 focus:inline-flex focus:min-h-[44px] focus:items-center focus:justify-center focus:rounded-[var(--radius-btn)] focus:border focus:border-[var(--color-border-strong)] focus:px-3 focus:text-[length:var(--text-small)]"
              >
                Close menu
              </button>
            </nav>
          </motion.div>
        )}
      </AnimatePresence>
    </header>
  );
}

export default LandingNavbar;
