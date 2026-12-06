import { useEffect, useRef, useState } from 'react';
import { Outlet } from 'react-router-dom';
import useMediaQuery from '../../hooks/useMediaQuery.js';
import MobileNavbar from './MobileNavbar.jsx';
import Navbar from './Navbar.jsx';
import Sidebar from './Sidebar.jsx';

function MainLayout() {
  const [isDrawerOpen, setIsDrawerOpen] = useState(false);
  const moreTriggerRef = useRef(null);
  const isTabletOrDesktop = useMediaQuery('(min-width: 768px)');

  useEffect(() => {
    if (isTabletOrDesktop && isDrawerOpen) {
      // Close mobile drawer automatically when resizing into tablet/desktop
      const timer = window.setTimeout(() => setIsDrawerOpen(false), 0);
      return () => window.clearTimeout(timer);
    }
    return undefined;
  }, [isTabletOrDesktop, isDrawerOpen]);

  const effectiveDrawerOpen = isDrawerOpen && !isTabletOrDesktop;

  return (
    <div className="flex min-h-screen min-h-[100dvh] flex-col bg-[var(--color-bg)] text-[var(--color-text-primary)]">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-[var(--z-toast)] focus:inline-flex focus:min-h-[44px] focus:items-center focus:rounded-[var(--radius-btn)] focus:bg-[var(--color-primary)] focus:px-4 focus:py-2 focus:text-[length:var(--text-small)] focus:font-medium focus:text-[var(--color-text-on-primary)] focus:shadow-[var(--shadow-md)]"
      >
        Skip to main content
      </a>

      <Navbar />

      <Sidebar
        isOpen={effectiveDrawerOpen}
        onClose={() => setIsDrawerOpen(false)}
        triggerRef={moreTriggerRef}
      />

      <main
        id="main-content"
        tabIndex={-1}
        className="container-app w-full flex-1 pt-5 pb-[calc(84px+env(safe-area-inset-bottom,0px))] sm:pt-7 md:py-8 lg:py-10 focus:outline-none"
      >
        <Outlet />
      </main>

      <MobileNavbar
        isMoreOpen={effectiveDrawerOpen}
        onToggleMore={() => setIsDrawerOpen((prev) => !prev)}
        moreTriggerRef={moreTriggerRef}
      />
    </div>
  );
}

export default MainLayout;
