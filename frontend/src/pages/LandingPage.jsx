import { useNavigate } from 'react-router-dom';
import AestheticsSection from '../components/landing/AestheticsSection.jsx';
import AIStylistPreview from '../components/landing/AIStylistPreview.jsx';
import CTASection from '../components/landing/CTASection.jsx';
import FAQSection from '../components/landing/FAQSection.jsx';
import FeaturesSection from '../components/landing/FeaturesSection.jsx';
import HeroSection from '../components/landing/HeroSection.jsx';
import HowItWorksSection from '../components/landing/HowItWorksSection.jsx';
import LandingFooter from '../components/landing/LandingFooter.jsx';
import LandingNavbar from '../components/landing/LandingNavbar.jsx';
import PrivacySection from '../components/landing/PrivacySection.jsx';
import ValueStrip from '../components/landing/ValueStrip.jsx';
import { ROUTES } from '../utils/constants.js';

function LandingPage() {
  const navigate = useNavigate();

  const handleAuthAction = (mode = 'get-started') => {
    navigate(mode === 'signin' ? ROUTES.LOGIN : ROUTES.REGISTER);
  };

  return (
    <div
      id="top"
      className="flex min-h-screen flex-col bg-[var(--color-bg)] text-[var(--color-text-primary)]"
    >
      <a
        href="#landing-main"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-[var(--z-toast)] focus:inline-flex focus:min-h-[44px] focus:items-center focus:rounded-[var(--radius-btn)] focus:bg-[var(--color-primary)] focus:px-4 focus:py-2 focus:text-[length:var(--text-small)] focus:font-medium focus:text-[var(--color-text-on-primary)] focus:shadow-[var(--shadow-md)]"
      >
        Skip to main content
      </a>

      <LandingNavbar onOpenAuthModal={handleAuthAction} />

      <main id="landing-main" tabIndex={-1} className="flex-1 focus:outline-none">
        <HeroSection onOpenAuthModal={handleAuthAction} />
        <ValueStrip />
        <FeaturesSection />
        <HowItWorksSection />
        <AestheticsSection />
        <AIStylistPreview />
        <PrivacySection />
        <FAQSection />
        <CTASection onOpenAuthModal={handleAuthAction} />
      </main>

      <LandingFooter />
    </div>
  );
}

export default LandingPage;
