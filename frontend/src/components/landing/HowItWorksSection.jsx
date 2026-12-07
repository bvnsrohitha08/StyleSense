import { HOW_IT_WORKS_STEPS } from './landingContent.js';

function HowItWorksSection() {
  return (
    <section
      id="how-it-works"
      aria-labelledby="how-it-works-heading"
      className="scroll-mt-[84px] border-y border-[var(--color-border)] bg-[var(--color-surface)] py-12 sm:py-16"
    >
      <div className="container-app space-y-10">
        <div className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
          <div className="max-w-[50ch] space-y-2">
            <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.08em] text-[var(--color-primary)]">
              How It Works
            </p>
            <h2
              id="how-it-works-heading"
              className="font-heading text-[length:var(--text-h1)] leading-[var(--leading-heading)] text-[var(--color-text-primary)]"
            >
              Your style journey starts here.
            </h2>
          </div>
          <p className="max-w-[42ch] text-[length:var(--text-small)] leading-[var(--leading-body)] text-[var(--color-text-secondary)]">
            Three calm, optional steps designed around your wardrobe and
            personal comfort.
          </p>
        </div>

        {/* Editorial Stepped Journey (no card boxes) */}
        <ol className="relative grid grid-cols-1 gap-8 lg:grid-cols-3 lg:gap-10 list-none m-0 p-0">
          {HOW_IT_WORKS_STEPS.map((item, idx) => {
            const StepIcon = item.icon;
            return (
              <li
                key={item.step}
                className="relative flex flex-col gap-4 border-l-2 border-[var(--color-border)] pl-5 lg:border-l-0 lg:border-t lg:pl-0 lg:pt-6"
              >
                <div className="flex items-center justify-between gap-3">
                  <div className="flex items-center gap-3">
                    <span className="font-heading text-[2.25rem] leading-none text-[var(--color-primary)]">
                      {item.step}
                    </span>
                    <span className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.08em] text-[var(--color-text-secondary)]">
                      Step {idx + 1}
                    </span>
                  </div>

                  <span
                    aria-hidden="true"
                    className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-[var(--radius-full)] border border-[var(--color-border-strong)] bg-[var(--color-accent)] text-[var(--color-text-on-accent)]"
                  >
                    <StepIcon size={18} />
                  </span>
                </div>

                <div className="space-y-1.5">
                  <h3 className="font-heading text-[length:var(--text-h3)] leading-[var(--leading-heading)] text-[var(--color-text-primary)]">
                    {item.title}
                  </h3>
                  <p className="text-[length:var(--text-small)] leading-[var(--leading-body)] text-[var(--color-text-secondary)]">
                    {item.description}
                  </p>
                </div>
              </li>
            );
          })}
        </ol>
      </div>
    </section>
  );
}

export default HowItWorksSection;
