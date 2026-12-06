import { VALUE_PROPOSITIONS } from './landingContent.js';

function ValueStrip() {
  return (
    <section
      aria-label="Core StyleSense benefits"
      className="border-y border-[var(--color-border)] bg-[var(--color-surface)]"
    >
      <div className="container-app py-5 sm:py-6">
        <div className="grid grid-cols-1 divide-y divide-[var(--color-border)] md:grid-cols-3 md:divide-y-0 md:divide-x">
          {VALUE_PROPOSITIONS.map((item, idx) => {
            const IconComponent = item.icon;
            return (
              <div
                key={item.key}
                className={[
                  'flex items-start gap-3.5 py-4 md:py-1',
                  idx === 0 ? 'md:pr-6' : '',
                  idx === 1 ? 'md:px-6' : '',
                  idx === 2 ? 'md:pl-6' : '',
                ]
                  .filter(Boolean)
                  .join(' ')}
              >
                <span
                  aria-hidden="true"
                  className="mt-0.5 inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-[var(--radius-btn)] bg-[var(--color-accent)] text-[var(--color-text-on-accent)]"
                >
                  <IconComponent size={18} />
                </span>
                <div className="min-w-0 space-y-0.5">
                  <h2 className="font-heading text-[length:var(--text-h4)] leading-[var(--leading-heading)] text-[var(--color-text-primary)]">
                    {item.title}
                  </h2>
                  <p className="text-[length:var(--text-small)] leading-[var(--leading-tight)] text-[var(--color-text-secondary)]">
                    {item.description}
                  </p>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}

export default ValueStrip;
