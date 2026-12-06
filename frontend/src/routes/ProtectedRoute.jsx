import { Navigate, Outlet, useLocation } from 'react-router-dom';
import Loader from '../components/common/Loader.jsx';
import useAuth from '../hooks/useAuth.js';
import { ROUTES } from '../utils/constants.js';
import { sanitizeRedirectPath } from '../utils/validators.js';

function ProtectedRoute({ children = null }) {
  const { isAuthenticated, isInitializing } = useAuth();
  const location = useLocation();

  if (isInitializing) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[var(--color-bg)] px-4">
        <Loader
          mode="section"
          size="md"
          message="Verifying your StyleSense session..."
          className="max-w-[360px]"
        />
      </div>
    );
  }

  if (!isAuthenticated) {
    const requestedTarget = sanitizeRedirectPath(
      `${location.pathname}${location.search}`,
      ROUTES.DASHBOARD
    );

    return (
      <Navigate
        to={ROUTES.LOGIN}
        replace
        state={{ from: requestedTarget }}
      />
    );
  }

  return children || <Outlet />;
}

export default ProtectedRoute;
