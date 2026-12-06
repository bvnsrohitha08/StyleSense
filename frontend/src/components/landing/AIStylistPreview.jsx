import { MessageCircle, Sparkles } from 'lucide-react';
import Badge from '../common/Badge.jsx';
import { STYLIST_PREVIEW_MESSAGES } from './landingContent.js';

const OUTFIT_BREAKDOWN_TAGS = [
  'Relaxed Cotton Shirt',
  'Straight-Leg Denim',
  'Minimalist Sneakers',
  'Lightweight Olive Layer',
];

function AIStylistPreview() {
  return (
    <section
      aria-labelledby="stylist-preview-heading"
      className="border-y border-[var(--color-border)] bg-[var(--color-surface)] py-12 sm:py-16"
    >
      <div className="container-app space-y-8">
        <div className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
          <div className="max-w-[54ch] space-y-2.5">
            <Badge variant="neutral" size="md" icon={<Sparkles size={14} />}>
              Illustrative styling preview
            </Badge>
            <h2
              id="stylist-preview-heading"
              className="font-heading text-[length:var(--text-h1)] leading-[var(--leading-heading)] text-[var(--color-text-primary)]"
            >
              Meet your personal AI stylist.
            </h2>
          </div>
          <p className="max-w-[44ch] text-[length:var(--text-small)] leading-[var(--leading-body)] text-[var(--color-text-secondary)]">
            Explore styling ideas, discover new outfit combinations and get
            guidance that reflects your personal preferences.
          </p>
        </div>

        {/* Unified Editorial Studio Showcase */}
        <div className="overflow-hidden rounded-[var(--radius-modal)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] shadow-[var(--shadow-md)]">
          <div className="grid grid-cols-1 lg:grid-cols-12">
            {/* Left: Sample Dialogue & Linked Garment Breakdown */}
            <div className="flex flex-col justify-center gap-6 p-6 sm:p-8 lg:col-span-7">
              <div className="space-y-5">
                <div className="flex items-center justify-between gap-2 border-b border-[var(--color-border)] pb-3">
                  <div className="flex items-center gap-2 text-[length:var(--text-small)] font-semibold text-[var(--color-text-primary)]">
                    <MessageCircle
                      size={17}
                      aria-hidden="true"
                      className="text-[var(--color-primary)]"
                    />
                    <span>AI Fashion Assistant</span>
                  </div>
                  <span className="text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
                    Illustrative conversation
                  </span>
                </div>

                <div className="space-y-4">
                  {STYLIST_PREVIEW_MESSAGES.map((msg) => {
                    const isUser = msg.role === 'user';
                    return (
                      <div
                        key={msg.role}
                        className={[
                          'flex flex-col gap-1',
                          isUser ? 'items-end' : 'items-start',
                        ].join(' ')}
                      >
                        <span className="text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
                          {msg.label}
                        </span>
                        <div
                          className={[
                            'max-w-[92%] sm:max-w-[84%] rounded-[var(--radius-card)] px-4 py-3 text-[length:var(--text-small)] leading-[var(--leading-body)]',
                            isUser
                              ? 'bg-[var(--color-primary)] text-[var(--color-text-on-primary)]'
                              : 'border border-[var(--color-border)] bg-[var(--color-bg)] text-[var(--color-text-primary)]',
                          ].join(' ')}
                        >
                          {msg.text}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* Linked Garment Tags */}
              <div className="space-y-2.5 border-t border-[var(--color-border)] pt-5">
                <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.06em] text-[var(--color-text-secondary)]">
                  Illustrative look pieces
                </p>
                <div className="flex flex-wrap gap-2">
                  {OUTFIT_BREAKDOWN_TAGS.map((tag) => (
                    <span
                      key={tag}
                      className="rounded-[var(--radius-sm)] border border-[var(--color-border)] bg-[var(--color-surface)] px-3 py-1.5 text-[length:var(--text-caption)] font-medium text-[var(--color-text-primary)]"
                    >
                      {tag}
                    </span>
                  ))}
                </div>
              </div>
            </div>

            {/* Right: Integrated Lookbook Image */}
            <div className="relative border-t border-[var(--color-border)] bg-[var(--color-bg)] lg:col-span-5 lg:border-l lg:border-t-0">
              <div className="aspect-[4/3] sm:aspect-[16/10] lg:aspect-auto lg:h-[440px] w-full overflow-hidden">
                <img
                  src="/images/landing/stylist-preview.jpg"
                  alt="Illustrative casual outfit featuring a relaxed ivory-sage cotton shirt, straight-leg denim jeans, clean sneakers, and olive overshirt"
                  width={720}
                  height={960}
                  loading="lazy"
                  decoding="async"
                  className="h-full w-full object-cover object-[center_14%]"
                />
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

export default AIStylistPreview;
