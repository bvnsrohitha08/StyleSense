import { ShieldCheck } from 'lucide-react';
import { PRIVACY_PRINCIPLES } from './landingContent.js';

function PrivacySection() {
  return (
    <section
      aria-labelledby="privacy-heading"
      className="py-12 sm:py-16"
    >
      <div className="container-app grid grid-cols-1 gap-10 lg:grid-cols-12 lg:gap-12">
        {/* Left: Editorial Manifesto Header */}
        <div className="space-y-4 lg:col-span-5">
          <div className="inline-flex items-center gap-2 text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.08em] text-[var(--color-primary)]">
            <ShieldCheck size={16} aria-hidden="true" />
            <span>Thoughtful Personalization</span>
          </div>
          <h2
            id="privacy-heading"
            className="font-heading text-[length:var(--text-h1)] leading-[var(--leading-heading)] text-[var(--color-text-primary)]"
          >
            Personal style, on your terms.
          </h2>
          <p className="max-w-[44ch] text-[length:var(--text-body)] leading-[var(--leading-body)] text-[var(--color-text-secondary)]">
            Designed around transparent, preference-first guidance as platform
            capabilities are built across upcoming phases.
          </p>
        </div>

        {/* Right: Clean Top-Bordered Principles (No Nested Cards) */}
        <div className="grid grid-cols-1 gap-x-8 gap-y-6 sm:grid-cols-2 lg:col-span-7">
          {PRIVACY_PRINCIPLES.map((principle) => (
            <div
              key={principle.title}
              className="border-t border-[var(--color-border-strong)] pt-4 space-y-1.5"
            >
              <h3 className="font-heading text-[length:var(--text-h4)] leading-[var(--leading-heading)] text-[var(--color-text-primary)]">
                {principle.title}
              </h3>
              <p className="text-[length:var(--text-small)] leading-[var(--leading-body)] text-[var(--color-text-secondary)]">
                {principle.description}
              </p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

export default PrivacySection;
