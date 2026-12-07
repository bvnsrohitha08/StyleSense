import { useEffect, useRef, useState } from 'react';
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom';
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion';
import { ChevronDown, LogOut } from 'lucide-react';
import { useAuth } from '../../hooks/useAuth.js';
import {
  ACCOUNT_NAV,
  DESKTOP_EXPLORE_NAV,
  DESKTOP_PRIMARY_NAV,
  ROUTES,
  TABLET_MORE_NAV,
  TABLET_PRIMARY_NAV,
} from '../../utils/constants.js';
import { getInitials } from '../../utils/helpers.js';

function Navbar() {
  const location = useLocation();
  const navigate = useNavigate();
  const shouldReduceMotion = useReducedMotion();
  const { user, logout } = useAuth();

  const [menuState, setMenuState] = useState({ name: null, path: '' });
  const activeMenu =
    menuState.path === location.pathname ? menuState.name : null;

  const exploreContainerRef = useRef(null);
  const exploreButtonRef = useRef(null);
  const tabletMoreContainerRef = useRef(null);
  const tabletMoreButtonRef = useRef(null);
  const accountContainerRef = useRef(null);
  const accountButtonRef = useRef(null);

  const closeMenus = () => setMenuState({ name: null, path: '' });

  const toggleMenu = (name) => {
    setMenuState((prev) =>
      prev.name === name && prev.path === location.pathname
        ? { name: null, path: '' }
        : { name, path: location.pathname }
    );
  };

  useEffect(() => {
    if (!activeMenu) return undefined;

    const handlePointerDown = (event) => {
      const containers = [
        exploreContainerRef.current,
        tabletMoreContainerRef.current,
        accountContainerRef.current,
      ].filter(Boolean);

      const clickedInside = containers.some((el) => el.contains(event.target));
      if (!clickedInside) {
        closeMenus();
      }
    };

    const handleKeyDown = (event) => {
      if (event.key === 'Escape') {
        const current = activeMenu;
        closeMenus();
        if (current === 'desktop-explore') exploreButtonRef.current?.focus();
        if (current === 'tablet-more') tabletMoreButtonRef.current?.focus();
        if (current === 'account') accountButtonRef.current?.focus();
      }
    };

    document.addEventListener('mousedown', handlePointerDown);
    document.addEventListener('keydown', handleKeyDown);
    return () => {
      document.removeEventListener('mousedown', handlePointerDown);
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [activeMenu]);

  const dropdownTransition = { duration: shouldReduceMotion ? 0 : 0.15 };

  const navLinkClass = ({ isActive }) =>
    [
      'inline-flex min-h-[44px] items-center rounded-[var(--radius-btn)] px-2.5 xl:px-3 py-2',
      'text-[length:var(--text-small)] whitespace-nowrap no-underline',
      'transition-colors duration-[var(--duration-fast)] ease-[var(--ease-default)]',
      isActive
        ? 'bg-[var(--color-accent)] text-[var(--color-text-on-accent)] font-semibold'
        : 'font-medium text-[var(--color-text-secondary)] hover:bg-[var(--color-bg)] hover:text-[var(--color-text-primary)]',
    ].join(' ');

  const getDropdownTriggerClass = (hasActiveChild, isOpen, extraPad = 'px-2.5 xl:px-3') =>
    [
      'inline-flex min-h-[44px] items-center gap-1 rounded-[var(--radius-btn)] border py-2',
      extraPad,
      'text-[length:var(--text-small)] whitespace-nowrap cursor-pointer',
      'transition-colors duration-[var(--duration-fast)]',
      hasActiveChild
        ? 'border-transparent bg-[var(--color-accent)] font-semibold text-[var(--color-text-on-accent)]'
        : isOpen
          ? 'border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] font-medium text-[var(--color-text-primary)] shadow-[var(--shadow-xs)]'
          : 'border-transparent font-medium text-[var(--color-text-secondary)] hover:bg-[var(--color-bg)] hover:text-[var(--color-text-primary)]',
    ].join(' ');

  const dropdownItemClass = ({ isActive }) =>
    [
      'flex min-h-[44px] items-center gap-2.5 rounded-[var(--radius-btn)] px-3 py-2',
      'text-[length:var(--text-small)] no-underline transition-colors duration-[var(--duration-fast)]',
      isActive
        ? 'bg-[var(--color-accent)] font-semibold text-[var(--color-text-on-accent)]'
        : 'font-medium text-[var(--color-text-primary)] hover:bg-[var(--color-bg)]',
    ].join(' ');

  const userInitials = getInitials(user?.fullName, user?.email);

  const isDesktopExploreActive = DESKTOP_EXPLORE_NAV.some(
    (item) => item.path === location.pathname
  );
  const isTabletMoreActive = TABLET_MORE_NAV.some(
    (item) => item.path === location.pathname
  );
  const isAccountActive = ACCOUNT_NAV.some(
    (item) => item.path === location.pathname
  );

  return (
    <header className="sticky top-0 z-[var(--z-sticky)] border-b border-[var(--color-border)] bg-[var(--color-surface)]/95 backdrop-blur-[4px]">
      <div className="container-app flex h-[var(--nav-height-mobile)] items-center justify-between gap-3 md:h-[var(--nav-height)]">
        {/* Left: StyleSense Brand Identity */}
        <Link
          to={ROUTES.DASHBOARD}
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
        </Link>

        {/* Center (Desktop & Laptop >= 1024px): Primary Nav + Explore Dropdown */}
        <nav
          aria-label="Primary desktop navigation"
          className="hidden lg:flex items-center gap-0.5 xl:gap-1"
        >
          {DESKTOP_PRIMARY_NAV.map((item) => (
            <NavLink key={item.key} to={item.path} className={navLinkClass}>
              {item.label}
            </NavLink>
          ))}

          <div ref={exploreContainerRef} className="relative">
            <button
              ref={exploreButtonRef}
              type="button"
              aria-haspopup="menu"
              aria-expanded={activeMenu === 'desktop-explore'}
              onClick={() => toggleMenu('desktop-explore')}
              className={getDropdownTriggerClass(
                isDesktopExploreActive,
                activeMenu === 'desktop-explore'
              )}
            >
              <span>Explore</span>
              <ChevronDown
                size={15}
                aria-hidden="true"
                className={[
                  'transition-transform duration-[var(--duration-fast)]',
                  activeMenu === 'desktop-explore' ? 'rotate-180' : '',
                ].join(' ')}
              />
            </button>

            <AnimatePresence>
              {activeMenu === 'desktop-explore' && (
                <motion.div
                  role="menu"
                  aria-label="Explore modules"
                  initial={
                    shouldReduceMotion ? { opacity: 1 } : { opacity: 0, y: 6 }
                  }
                  animate={{ opacity: 1, y: 0 }}
                  exit={
                    shouldReduceMotion ? { opacity: 0 } : { opacity: 0, y: 4 }
                  }
                  transition={dropdownTransition}
                  className="absolute right-0 mt-2 w-52 max-w-[calc(100vw-2rem)] rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-surface-elevated)] p-2 shadow-[var(--shadow-md)]"
                >
                  {DESKTOP_EXPLORE_NAV.map((item) => {
                    const ItemIcon = item.icon;
                    return (
                      <NavLink
                        key={item.key}
                        to={item.path}
                        role="menuitem"
                        onClick={closeMenus}
                        className={dropdownItemClass}
                      >
                        <ItemIcon size={16} aria-hidden="true" />
                        <span>{item.label}</span>
                      </NavLink>
                    );
                  })}
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        </nav>

        {/* Center (Tablet 768px - 1023px): Compact Primary Links + More Dropdown */}
        <nav
          aria-label="Primary tablet navigation"
          className="hidden md:flex lg:hidden items-center gap-1"
        >
          {TABLET_PRIMARY_NAV.map((item) => (
            <NavLink key={item.key} to={item.path} className={navLinkClass}>
              {item.label}
            </NavLink>
          ))}

          <div ref={tabletMoreContainerRef} className="relative">
            <button
              ref={tabletMoreButtonRef}
              type="button"
              aria-haspopup="menu"
              aria-expanded={activeMenu === 'tablet-more'}
              onClick={() => toggleMenu('tablet-more')}
              className={getDropdownTriggerClass(
                isTabletMoreActive,
                activeMenu === 'tablet-more',
                'px-3'
              )}
            >
              <span>More</span>
              <ChevronDown
                size={15}
                aria-hidden="true"
                className={[
                  'transition-transform duration-[var(--duration-fast)]',
                  activeMenu === 'tablet-more' ? 'rotate-180' : '',
                ].join(' ')}
              />
            </button>

            <AnimatePresence>
              {activeMenu === 'tablet-more' && (
                <motion.div
                  role="menu"
                  aria-label="Additional StyleSense modules"
                  initial={
                    shouldReduceMotion ? { opacity: 1 } : { opacity: 0, y: 6 }
                  }
                  animate={{ opacity: 1, y: 0 }}
                  exit={
                    shouldReduceMotion ? { opacity: 0 } : { opacity: 0, y: 4 }
                  }
                  transition={dropdownTransition}
                  className="absolute right-0 mt-2 w-56 max-w-[calc(100vw-2rem)] rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-surface-elevated)] p-2 shadow-[var(--shadow-md)]"
                >
                  {TABLET_MORE_NAV.map((item) => {
                    const ItemIcon = item.icon;
                    return (
                      <NavLink
                        key={item.key}
                        to={item.path}
                        role="menuitem"
                        onClick={closeMenus}
                        className={dropdownItemClass}
                      >
                        <ItemIcon size={16} aria-hidden="true" />
                        <span>{item.label}</span>
                      </NavLink>
                    );
                  })}
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        </nav>

        {/* Right: User Initials Avatar & Profile Dropdown (Desktop, Tablet, Mobile) */}
        <div className="flex items-center">
          <div ref={accountContainerRef} className="relative">
            <button
              ref={accountButtonRef}
              type="button"
              aria-label="Profile menu"
              aria-haspopup="menu"
              aria-expanded={activeMenu === 'account'}
              onClick={() => toggleMenu('account')}
              className={[
                'inline-flex min-h-[44px] items-center justify-center gap-1.5',
                'rounded-[var(--radius-btn)] border px-2 py-1.5 cursor-pointer',
                'transition-colors duration-[var(--duration-fast)]',
                isAccountActive
                  ? 'border-transparent bg-[var(--color-accent)] text-[var(--color-text-on-accent)]'
                  : activeMenu === 'account'
                    ? 'border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] text-[var(--color-text-primary)] shadow-[var(--shadow-xs)]'
                    : 'border-[var(--color-border)] bg-[var(--color-surface-elevated)] text-[var(--color-text-primary)] hover:bg-[var(--color-bg)]',
              ].join(' ')}
            >
              <span
                aria-hidden="true"
                className="inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-[var(--color-primary)] text-[length:var(--text-caption)] font-semibold leading-none text-[var(--color-text-on-primary)]"
              >
                {userInitials}
              </span>
              <ChevronDown
                size={14}
                aria-hidden="true"
                className={[
                  'transition-transform duration-[var(--duration-fast)]',
                  activeMenu === 'account' ? 'rotate-180' : '',
                ].join(' ')}
              />
            </button>

            <AnimatePresence>
              {activeMenu === 'account' && (
                <motion.div
                  role="menu"
                  aria-label="Profile menu options"
                  initial={
                    shouldReduceMotion ? { opacity: 1 } : { opacity: 0, y: 6 }
                  }
                  animate={{ opacity: 1, y: 0 }}
                  exit={
                    shouldReduceMotion ? { opacity: 0 } : { opacity: 0, y: 4 }
                  }
                  transition={dropdownTransition}
                  className="absolute right-0 mt-2 w-56 max-w-[calc(100vw-2rem)] rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-surface-elevated)] p-2 shadow-[var(--shadow-md)]"
                >
                  {user && (
                    <div className="mb-1 border-b border-[var(--color-border)] px-3 py-2">
                      <p className="truncate text-[length:var(--text-small)] font-semibold text-[var(--color-text-primary)]">
                        {user.fullName || 'StyleSense Member'}
                      </p>
                      <p className="truncate text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
                        {user.email}
                      </p>
                    </div>
                  )}

                  {ACCOUNT_NAV.map((item) => {
                    const ItemIcon = item.icon;
                    return (
                      <NavLink
                        key={item.key}
                        to={item.path}
                        role="menuitem"
                        onClick={closeMenus}
                        className={dropdownItemClass}
                      >
                        <ItemIcon size={16} aria-hidden="true" />
                        <span>{item.label}</span>
                      </NavLink>
                    );
                  })}

                  <div className="mt-1 border-t border-[var(--color-border)] pt-1">
                    <button
                      type="button"
                      role="menuitem"
                      onClick={async () => {
                        closeMenus();
                        await logout();
                        navigate(ROUTES.LOGIN, { replace: true });
                      }}
                      className="flex w-full min-h-[44px] items-center gap-2.5 rounded-[var(--radius-btn)] px-3 py-2 text-left text-[length:var(--text-small)] font-medium text-[var(--color-error)] hover:bg-[var(--color-error-bg)] transition-colors duration-[var(--duration-fast)] cursor-pointer"
                    >
                      <LogOut size={16} aria-hidden="true" />
                      <span>Sign out</span>
                    </button>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        </div>
      </div>
    </header>
  );
}

export default Navbar;
