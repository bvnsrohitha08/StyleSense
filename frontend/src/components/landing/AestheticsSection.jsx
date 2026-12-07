import { AESTHETIC_CARDS } from './landingContent.js';

function AestheticsSection() {
  return (
    <section
      id="explore-styles"
      aria-labelledby="aesthetics-heading"
      className="scroll-mt-[84px] py-10 md:py-12 lg:py-14"
    >
      <div className="container-app">
        <div className="mx-auto max-w-[1100px] space-y-6 md:space-y-7">
          <div className="flex flex-col gap-2.5 md:flex-row md:items-end md:justify-between">
            <div className="max-w-[46ch] space-y-1.5">
              <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.08em] text-[var(--color-primary)]">
                Style Inspiration
              </p>
              <h2
                id="aesthetics-heading"
                className="font-heading text-[length:var(--text-h2)] md:text-[length:var(--text-h1)] leading-[var(--leading-heading)] text-[var(--color-text-primary)]"
              >
                Find your aesthetic.
              </h2>
            </div>
            <p className="max-w-[40ch] text-[length:var(--text-small)] leading-[var(--leading-body)] text-[var(--color-text-secondary)]">
              Style is personal. Explore different looks and discover what
              feels like you.
            </p>
          </div>

          {/* Bounded 3x2 Desktop/Laptop Grid (max-w 1100px) -> 2x3 Tablet -> 2-col/1-col Mobile */}
          <div className="grid grid-cols-1 gap-3 min-[360px]:grid-cols-2 md:grid-cols-2 md:gap-4 lg:grid-cols-3 lg:gap-[20px]">
            {AESTHETIC_CARDS.map((item) => (
              <article
                key={item.key}
                className="group flex flex-col overflow-hidden rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-surface)] shadow-[var(--shadow-xs)]"
              >
                <div className="h-[188px] min-[360px]:h-[172px] md:h-[240px] lg:h-[260px] w-full shrink-0 overflow-hidden bg-[var(--color-bg)]">
                  <img
                    src={item.image}
                    alt={item.alt}
                    width={item.width}
                    height={item.height}
                    loading="lazy"
                    decoding="async"
                    className={[
                      'h-full w-full object-cover transition-transform duration-[var(--duration-slow)] ease-[var(--ease-default)] group-hover:scale-[1.02] motion-reduce:transform-none',
                      item.objectPosition || 'object-center',
                    ].join(' ')}
                  />
                </div>
                <div className="flex flex-1 flex-col gap-1 p-3.5 md:p-4">
                  <h3 className="font-heading text-[16px] leading-[1.25] text-[var(--color-text-primary)] md:text-[20px] lg:text-[22px]">
                    {item.name}
                  </h3>
                  <p className="text-[12.5px] leading-[1.45] text-[var(--color-text-secondary)] md:text-[14px]">
                    {item.description}
                  </p>
                </div>
              </article>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}

export default AestheticsSection;
