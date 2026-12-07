import { useState } from 'react';
import { ChevronDown } from 'lucide-react';
import { FAQ_ITEMS } from './landingContent.js';

function FAQSection() {
  const [openId, setOpenId] = useState(FAQ_ITEMS[0].id);

  const handleToggle = (id) => {
    setOpenId((prev) => (prev === id ? null : id));
  };

  return (
    <section
      id="faq"
      aria-labelledby="faq-heading"
      className="scroll-mt-[84px] border-t border-[var(--color-border)] bg-[var(--color-surface)] py-12 sm:py-14 lg:py-16"
    >
      <div className="container-app">
        <div className="grid grid-cols-1 gap-10 lg:grid-cols-12 lg:gap-12">
          <div className="space-y-3 lg:col-span-4">
            <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.08em] text-[var(--color-primary)]">
              Questions &amp; Answers
            </p>
            <h2
              id="faq-heading"
              className="font-heading text-[length:var(--text-h1)] leading-[var(--leading-heading)] text-[var(--color-text-primary)]"
            >
              Frequently asked questions.
            </h2>
            <p className="text-[length:var(--text-small)] leading-[var(--leading-body)] text-[var(--color-text-secondary)]">
              Clear answers about how StyleSense is evolving and what each
              upcoming styling module is designed to offer.
            </p>
          </div>

          <div className="space-y-3 lg:col-span-8">
            {FAQ_ITEMS.map((item) => {
              const isOpen = openId === item.id;
              const buttonId = `faq-trigger-${item.id}`;
              const panelId = `faq-panel-${item.id}`;

              return (
                <div
                  key={item.id}
                  className="rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-surface-elevated)]"
                >
                  <h3 className="m-0 font-body">
                    <button
                      id={buttonId}
                      type="button"
                      aria-expanded={isOpen}
                      aria-controls={panelId}
                      onClick={() => handleToggle(item.id)}
                      className="flex min-h-[52px] w-full items-center justify-between gap-4 rounded-[var(--radius-card)] px-5 py-4 text-left text-[length:var(--text-body)] font-medium text-[var(--color-text-primary)] transition-colors duration-[var(--duration-fast)] hover:bg-[var(--color-accent-subtle)]/45"
                    >
                      <span>{item.question}</span>
                      <ChevronDown
                        size={18}
                        aria-hidden="true"
                        className={[
                          'shrink-0 text-[var(--color-text-secondary)] transition-transform duration-[var(--duration-normal)] motion-reduce:transition-none',
                          isOpen ? 'rotate-180 text-[var(--color-primary)]' : '',
                        ].join(' ')}
                      />
                    </button>
                  </h3>

                  <div
                    id={panelId}
                    role="region"
                    aria-labelledby={buttonId}
                    hidden={!isOpen}
                    className="border-t border-[var(--color-border)] px-5 py-4 text-[length:var(--text-small)] leading-[var(--leading-body)] text-[var(--color-text-secondary)]"
                  >
                    {item.answer}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </section>
  );
}

export default FAQSection;
