import { useEffect, useRef } from 'react';
import { createPortal } from 'react-dom';
import { NavLink } from 'react-router-dom';
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion';
import { X } from 'lucide-react';
import { DRAWER_NAV_GROUPS } from '../../utils/constants.js';

const FOCUSABLE_SELECTOR = [
  'a[href]',
  'button:not([disabled])',
  '[tabindex]:not([tabindex="-1"])',
].join(', ');

function Sidebar({ isOpen, onClose, triggerRef }) {
  const drawerRef = useRef(null);
  const closeButtonRef = useRef(null);
  const shouldReduceMotion = useReducedMotion();

  useEffect(() => {
    if (!isOpen) return undefined;

    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';

    const rootElement = document.getElementById('root');
    const prevAriaHidden = rootElement?.getAttribute('aria-hidden') ?? null;
    if (rootElement) {
      rootElement.setAttribute('aria-hidden', 'true');
      rootElement.inert = true;
    }

    const focusTimer = window.requestAnimationFrame(() => {
      closeButtonRef.current?.focus();
    });

    const handleKeyDown = (event) => {
      if (event.key === 'Escape') {
        event.stopPropagation();
        onClose?.();
        return;
      }

      if (event.key === 'Tab') {
        const drawer = drawerRef.current;
        if (!drawer) return;
        const focusable = Array.from(drawer.querySelectorAll(FOCUSABLE_SELECTOR));

        if (focusable.length === 0) {
          event.preventDefault();
          drawer.focus();
          return;
        }

        const first = focusable[0];
        const last = focusable[focusable.length - 1];

        if (event.shiftKey && document.activeElement === first) {
          event.preventDefault();
          last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
          event.preventDefault();
          first.focus();
        }
      }
    };

    document.addEventListener('keydown', handleKeyDown);
    const triggerToRestore = triggerRef?.current;

    return () => {
      window.cancelAnimationFrame(focusTimer);
      document.removeEventListener('keydown', handleKeyDown);
      document.body.style.overflow = prevOverflow;

      if (rootElement) {
        if (prevAriaHidden === null) {
          rootElement.removeAttribute('aria-hidden');
        } else {
          rootElement.setAttribute('aria-hidden', prevAriaHidden);
        }
        rootElement.inert = false;
      }

      if (triggerToRestore && typeof triggerToRestore.focus === 'function') {
        window.requestAnimationFrame(() => {
          triggerToRestore.focus();
        });
      }
    };
  }, [isOpen, onClose, triggerRef]);

  if (typeof document === 'undefined') return null;

  const duration = shouldReduceMotion ? 0 : 0.25;

  return createPortal(
    <AnimatePresence>
      {isOpen && (
        <div className="fixed inset-0 z-[var(--z-overlay)] flex justify-end md:hidden">
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: shouldReduceMotion ? 0 : 0.2 }}
            onClick={onClose}
            className="fixed inset-0 bg-[#30382D]/35 backdrop-blur-[2px]"
            aria-hidden="true"
          />

          <motion.aside
            id="mobile-navigation-drawer"
            ref={drawerRef}
            role="dialog"
            aria-modal="true"
            aria-label="More navigation options"
            tabIndex={-1}
            initial={shouldReduceMotion ? { x: 0 } : { x: '100%' }}
            animate={{ x: 0 }}
            exit={shouldReduceMotion ? { opacity: 0 } : { x: '100%' }}
            transition={{ duration, ease: [0.22, 1, 0.36, 1] }}
            className="relative z-10 flex h-full w-full max-w-[300px] flex-col border-l border-[var(--color-border)] bg-[var(--color-surface)] text-[var(--color-text-primary)] shadow-[var(--shadow-lg)] focus:outline-none"
          >
            <div className="flex h-[var(--nav-height-mobile)] shrink-0 items-center justify-between border-b border-[var(--color-border)] px-4">
              <span className="font-heading text-[1.35rem] leading-none text-[var(--color-text-primary)]">
                StyleSense
              </span>
              <button
                ref={closeButtonRef}
                type="button"
                onClick={onClose}
                aria-label="Close navigation menu"
                className="inline-flex min-h-[44px] min-w-[44px] items-center justify-center rounded-[var(--radius-btn)] border border-[var(--color-border)] bg-[var(--color-surface-elevated)] text-[var(--color-text-primary)] transition-colors duration-[var(--duration-fast)] hover:bg-[var(--color-accent-subtle)] cursor-pointer"
              >
                <X size={20} aria-hidden="true" />
              </button>
            </div>

            <nav
              aria-label="More destinations"
              className="min-h-0 flex-1 overflow-y-auto px-4 py-5 pb-8 space-y-5"
            >
              {DRAWER_NAV_GROUPS.map((group) => (
                <div key={group.title}>
                  <h2 className="mb-2 px-3 text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.06em] text-[var(--color-text-secondary)]">
                    {group.title}
                  </h2>
                  <ul className="space-y-1 list-none m-0 p-0">
                    {group.items.map((item) => {
                      const ItemIcon = item.icon;
                      return (
                        <li key={item.key}>
                          <NavLink
                            to={item.path}
                            onClick={onClose}
                            className={({ isActive }) =>
                              [
                                'flex min-h-[44px] items-center gap-3 rounded-[var(--radius-btn)] px-3 py-2.5',
                                'text-[length:var(--text-small)] no-underline transition-colors duration-[var(--duration-fast)]',
                                isActive
                                  ? 'bg-[var(--color-accent)] font-semibold text-[var(--color-text-on-accent)]'
                                  : 'font-medium text-[var(--color-text-primary)] hover:bg-[var(--color-bg)]',
                              ].join(' ')
                            }
                          >
                            <ItemIcon size={18} aria-hidden="true" />
                            <span>{item.drawerLabel || item.label}</span>
                          </NavLink>
                        </li>
                      );
                    })}
                  </ul>
                </div>
              ))}
            </nav>
          </motion.aside>
        </div>
      )}
    </AnimatePresence>,
    document.body
  );
}

export default Sidebar;
