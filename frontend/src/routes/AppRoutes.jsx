import { Suspense, lazy } from 'react';
import { Route, Routes } from 'react-router-dom';
import Loader from '../components/common/Loader.jsx';
import LandingPage from '../pages/LandingPage.jsx';
import NotFound from '../pages/NotFound.jsx';
import ProtectedRoute from './ProtectedRoute.jsx';
import { ROUTES } from '../utils/constants.js';

const MainLayout = lazy(() => import('../components/layout/MainLayout.jsx'));
const Login = lazy(() => import('../features/auth/Login.jsx'));
const Register = lazy(() => import('../features/auth/Register.jsx'));
const ForgotPassword = lazy(() => import('../features/auth/ForgotPassword.jsx'));
const ResetPassword = lazy(() => import('../features/auth/ResetPassword.jsx'));
const Profile = lazy(() => import('../features/auth/Profile.jsx'));

const Dashboard = lazy(() => import('../pages/Dashboard.jsx'));
const StyleDNA = lazy(() => import('../features/styleDNA/StyleDNA.jsx'));
const AestheticsGallery = lazy(() =>
  import('../features/styleDNA/AestheticsGallery.jsx')
);
const Preferences = lazy(() => import('../features/preferences/Preferences.jsx'));
const Closet = lazy(() => import('../features/closet/Closet.jsx'));
const OutfitRecommendation = lazy(() =>
  import('../features/recommendations/OutfitRecommendation.jsx')
);
const FashionAssistant = lazy(() =>
  import('../features/assistant/FashionAssistant.jsx')
);
const Shopping = lazy(() => import('../features/shopping/Shopping.jsx'));
const OutfitCalendar = lazy(() =>
  import('../features/calendar/OutfitCalendar.jsx')
);
const Settings = lazy(() => import('../pages/Settings.jsx'));

const ComponentShowcase = import.meta.env.DEV
  ? lazy(() => import('../pages/ComponentShowcase.jsx'))
  : null;

function AppRoutes() {
  return (
    <Suspense
      fallback={
        <div className="container-app py-12">
          <Loader mode="section" size="md" message="Loading StyleSense..." />
        </div>
      }
    >
      <Routes>
        {/* Public Routes */}
        <Route path={ROUTES.LANDING} element={<LandingPage />} />
        <Route path={ROUTES.LOGIN} element={<Login />} />
        <Route path={ROUTES.REGISTER} element={<Register />} />
        <Route path={ROUTES.FORGOT_PASSWORD} element={<ForgotPassword />} />
        <Route path={ROUTES.RESET_PASSWORD} element={<ResetPassword />} />

        {/* Protected Application Routes */}
        <Route
          element={
            <ProtectedRoute>
              <MainLayout />
            </ProtectedRoute>
          }
        >
          <Route path={ROUTES.DASHBOARD} element={<Dashboard />} />
          <Route path={ROUTES.STYLE_DNA} element={<StyleDNA />} />
          <Route
            path={ROUTES.STYLE_DNA_AESTHETICS}
            element={<AestheticsGallery />}
          />
          <Route path={ROUTES.PREFERENCES} element={<Preferences />} />
          <Route path={ROUTES.CLOSET} element={<Closet />} />
          <Route path={ROUTES.RECOMMENDATIONS} element={<OutfitRecommendation />} />
          <Route path={ROUTES.ASSISTANT} element={<FashionAssistant />} />
          <Route path={ROUTES.SHOPPING} element={<Shopping />} />
          <Route path={ROUTES.CALENDAR} element={<OutfitCalendar />} />
          <Route path={ROUTES.PROFILE} element={<Profile />} />
          <Route path={ROUTES.SETTINGS} element={<Settings />} />
        </Route>

        {/* Development Component Showcase (DEV only) */}
        {import.meta.env.DEV && ComponentShowcase && (
          <Route element={<MainLayout />}>
            <Route
              path={ROUTES.DEV_COMPONENTS}
              element={<ComponentShowcase />}
            />
          </Route>
        )}

        <Route path="*" element={<NotFound />} />
      </Routes>
    </Suspense>
  );
}

export default AppRoutes;
