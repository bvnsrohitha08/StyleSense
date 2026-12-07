import { Menu } from 'lucide-react';
import { NavLink, useLocation } from 'react-router-dom';
import { MOBILE_BOTTOM_NAV, MOBILE_MORE_PATHS } from '../../utils/constants.js';

function MobileNavbar({
  isMoreOpen = false,
  onToggleMore,
  moreTriggerRef,
}) {
  const location = useLocation();
  const isMoreRouteActive = MOBILE_MORE_PATHS.includes(location.pathname);

  return (
    <nav
      aria-label="Mobile bottom navigation"
      style={{ paddingBottom: 'env(safe-area-inset-bottom, 0px)' }}
      className="fixed inset-x-0 bottom-0 z-[var(--z-sticky)] border-t border-[var(--color-border)] bg-[var(--color-surface)]/95 backdrop-blur-[4px] md:hidden"
    >
      <div className="grid grid-cols-5">
        {MOBILE_BOTTOM_NAV.map((item) => {
          const ItemIcon = item.icon;
          const displayLabel = item.mobileLabel || item.label;
          return (
            <NavLink
              key={item.key}
              to={item.path}
              className={({ isActive }) =>
                [
                  'flex min-h-[56px] flex-col items-center justify-center gap-1 px-1 py-1.5',
                  'text-[11px] leading-tight no-underline transition-colors duration-[var(--duration-fast)]',
                  isActive
                    ? 'bg-[var(--color-accent)]/75 font-semibold text-[var(--color-text-on-accent)]'
                    : 'font-medium text-[var(--color-text-secondary)] hover:bg-[var(--color-bg)] hover:text-[var(--color-text-primary)]',
                ].join(' ')
              }
            >
              <ItemIcon size={18} aria-hidden="true" className="shrink-0" />
              <span className="truncate max-w-full">{displayLabel}</span>
            </NavLink>
          );
        })}

        <button
          ref={moreTriggerRef}
          type="button"
          aria-haspopup="dialog"
          aria-expanded={isMoreOpen}
          aria-controls="mobile-navigation-drawer"
          onClick={() => onToggleMore?.()}
          className={[
            'flex min-h-[56px] flex-col items-center justify-center gap-1 px-1 py-1.5',
            'text-[11px] leading-tight cursor-pointer transition-colors duration-[var(--duration-fast)]',
            isMoreRouteActive
              ? 'bg-[var(--color-accent)]/75 font-semibold text-[var(--color-text-on-accent)]'
              : isMoreOpen
                ? 'border-t-2 border-t-[var(--color-primary)] bg-[var(--color-surface-elevated)] font-semibold text-[var(--color-primary)]'
                : 'font-medium text-[var(--color-text-secondary)] hover:bg-[var(--color-bg)] hover:text-[var(--color-text-primary)]',
          ].join(' ')}
        >
          <Menu size={18} aria-hidden="true" className="shrink-0" />
          <span className="truncate max-w-full">More</span>
        </button>
      </div>
    </nav>
  );
}

export default MobileNavbar;
