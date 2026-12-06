import { ArrowRight } from 'lucide-react';

function CTASection({ onOpenAuthModal }) {
  return (
    <section
      aria-labelledby="final-cta-heading"
      className="py-10 sm:py-14"
    >
      <div className="container-app">
        <div className="rounded-[var(--radius-modal)] bg-[var(--color-primary)] px-6 py-12 text-center text-[var(--color-text-on-primary)] shadow-[var(--shadow-md)] sm:px-12 sm:py-16">
          <div className="mx-auto max-w-[46ch] space-y-4">
            <h2
              id="final-cta-heading"
              className="font-heading text-[length:var(--text-h1)] leading-[var(--leading-heading)] text-[var(--color-text-on-primary)]"
            >
              Your style. Your rules.
            </h2>
            <p className="text-[length:var(--text-body)] leading-[var(--leading-body)] text-[#F5F2E9]">
              Start discovering a more personal approach to fashion.
            </p>
            <div className="pt-2">
              <button
                type="button"
                onClick={() => onOpenAuthModal?.('get-started')}
                className="inline-flex min-h-[48px] items-center justify-center gap-2 rounded-[var(--radius-btn)] bg-[var(--color-surface)] px-7 py-3 text-[length:var(--text-body)] font-semibold text-[var(--color-text-primary)] shadow-[var(--shadow-sm)] transition-colors duration-[var(--duration-normal)] hover:bg-[var(--color-accent)] cursor-pointer"
              >
                <span>Get started</span>
                <ArrowRight size={18} aria-hidden="true" />
              </button>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

export default CTASection;
