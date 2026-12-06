import {
  CalendarDays,
  Fingerprint,
  Heart,
  MessageCircle,
  Shirt,
  ShoppingBag,
  Sparkles,
} from 'lucide-react';
import Badge from '../common/Badge.jsx';

const STYLE_DNA_SWATCHES = ['#586B4D', '#F5F2E9', '#A3B18A', '#30382D'];
const STYLE_DNA_TAGS = ['Minimalist', 'Tailored', 'Relaxed'];
const PREFERENCE_CHIPS = ['Breathable Linen', 'Mid-Range', 'Soft Fit'];
const CALENDAR_DAYS = [
  { day: 'Mon', active: true },
  { day: 'Tue', active: false },
  { day: 'Wed', active: true },
  { day: 'Thu', active: false },
  { day: 'Fri', active: true },
];

function FeaturesSection() {
  return (
    <section
      id="features"
      aria-labelledby="features-heading"
      className="scroll-mt-[84px] py-12 sm:py-16"
    >
      <div className="container-app space-y-8 sm:space-y-10">
        <div className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
          <div className="max-w-[54ch] space-y-2">
            <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.08em] text-[var(--color-primary)]">
              Platform Modules
            </p>
            <h2
              id="features-heading"
              className="font-heading text-[length:var(--text-h1)] leading-[var(--leading-heading)] text-[var(--color-text-primary)]"
            >
              Everything your style needs.
            </h2>
          </div>
          <p className="max-w-[46ch] text-[length:var(--text-small)] leading-[var(--leading-body)] text-[var(--color-text-secondary)]">
            From discovering your fashion identity to planning your next outfit,
            StyleSense brings your personal styling journey together.
          </p>
        </div>

        {/* Editorial Bento Grid:
            lg+ (12 cols): Row 1 = 6 + 3 + 3 | Row 2 = 3 + 3 + 3 + 3
            md (6 cols): Row 1 = 6 | Row 2 = 3 + 3 | Row 3 = 3 + 3 | Row 4 = 3 + 3 */}
        <div className="grid grid-cols-1 gap-4 sm:gap-5 md:grid-cols-6 lg:grid-cols-12">
          {/* 1. AI Outfit Recommendations — Featured Bento Card */}
          <article className="md:col-span-6 lg:col-span-6 flex flex-col justify-between gap-5 rounded-[var(--radius-card)] border border-[var(--color-primary)]/35 bg-[var(--color-surface-elevated)] p-5 xl:p-6 shadow-[var(--shadow-sm)] sm:flex-row sm:items-center">
            <div className="min-w-0 flex-1 space-y-3">
              <div className="flex flex-wrap items-center gap-2.5">
                <span
                  aria-hidden="true"
                  className="inline-flex h-10 w-10 items-center justify-center rounded-[var(--radius-btn)] bg-[var(--color-primary)] text-[var(--color-text-on-primary)]"
                >
                  <Sparkles size={19} />
                </span>
                <Badge variant="neutral" size="sm">
                  Illustrative Preview
                </Badge>
              </div>
              <h3 className="font-heading text-[length:var(--text-h2)] leading-[var(--leading-heading)] text-[var(--color-text-primary)]">
                AI Outfit Recommendations
              </h3>
              <p className="text-[length:var(--text-small)] leading-[var(--leading-body)] text-[var(--color-text-secondary)]">
                Receive personalized outfit suggestions shaped by your style
                identity, existing wardrobe, and occasion.
              </p>
              <div className="flex flex-wrap gap-1.5 pt-1">
                {['Smart Casual', 'Warm Ivory', 'Linen Layer'].map((chip) => (
                  <span
                    key={chip}
                    className="rounded-[var(--radius-sm)] border border-[var(--color-border)] bg-[var(--color-bg)] px-2.5 py-1 text-[length:var(--text-caption)] font-medium text-[var(--color-text-primary)]"
                  >
                    {chip}
                  </span>
                ))}
              </div>
            </div>

            {/* Coordinated Outfit Composition Preview */}
            <div className="grid w-full shrink-0 grid-cols-2 gap-2 rounded-[var(--radius-input)] border border-[var(--color-border)] bg-[var(--color-surface)] p-2 sm:w-[190px] xl:w-[210px]">
              <img
                src="/images/landing/hero-minimalist.jpg"
                alt="Illustrative coordinated minimalist blazer and trousers pairing"
                width={720}
                height={960}
                loading="lazy"
                decoding="async"
                className="aspect-[3/4] w-full rounded-[var(--radius-sm)] object-cover object-[center_20%]"
              />
              <div className="flex flex-col gap-2">
                <img
                  src="/images/landing/hero-accessories.jpg"
                  alt="Illustrative coordinated tote and sunglasses detail"
                  width={840}
                  height={627}
                  loading="lazy"
                  decoding="async"
                  className="aspect-square w-full rounded-[var(--radius-sm)] object-cover"
                />
                <div className="flex flex-1 flex-col justify-center rounded-[var(--radius-sm)] border border-[var(--color-border)] bg-[var(--color-bg)] px-2 py-1.5">
                  <span className="text-[11px] font-semibold text-[var(--color-text-primary)]">
                    Daylight Edit
                  </span>
                  <span className="text-[10px] text-[var(--color-text-secondary)]">
                    Sample pairing
                  </span>
                </div>
              </div>
            </div>
          </article>

          {/* 2. Style DNA — Swatches & Style Tags */}
          <article className="md:col-span-3 lg:col-span-3 flex flex-col justify-between gap-4 rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-surface)] p-4 xl:p-5 shadow-[var(--shadow-xs)]">
            <div className="space-y-3">
              <span
                aria-hidden="true"
                className="inline-flex h-10 w-10 items-center justify-center rounded-[var(--radius-btn)] bg-[var(--color-accent)] text-[var(--color-text-on-accent)]"
              >
                <Fingerprint size={19} />
              </span>
              <h3 className="font-heading text-[length:var(--text-h3)] leading-[var(--leading-heading)] text-[var(--color-text-primary)]">
                Style DNA
              </h3>
              <p className="text-[length:var(--text-small)] leading-[var(--leading-body)] text-[var(--color-text-secondary)]">
                Discover fashion aesthetics, personal style and individual
                preferences.
              </p>
            </div>

            <div className="space-y-2.5 rounded-[var(--radius-input)] border border-[var(--color-border)] bg-[var(--color-bg)]/65 p-3">
              <div className="flex items-center gap-2" aria-hidden="true">
                {STYLE_DNA_SWATCHES.map((hex) => (
                  <span
                    key={hex}
                    className="h-5 w-5 rounded-[var(--radius-full)] border border-[var(--color-border-strong)]"
                    style={{ backgroundColor: hex }}
                  />
                ))}
                <span className="ml-auto text-[11px] text-[var(--color-text-secondary)]">
                  Sample palette
                </span>
              </div>
              <div className="flex flex-wrap gap-1.5">
                {STYLE_DNA_TAGS.map((tag) => (
                  <span
                    key={tag}
                    className="rounded-[var(--radius-sm)] bg-[var(--color-surface-elevated)] px-2 py-0.5 text-[11px] font-medium text-[var(--color-text-primary)] border border-[var(--color-border)]"
                  >
                    {tag}
                  </span>
                ))}
              </div>
            </div>
          </article>

          {/* 3. Digital Closet — Miniature Garment Gallery */}
          <article className="md:col-span-3 lg:col-span-3 flex flex-col justify-between gap-4 rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-surface)] p-4 xl:p-5 shadow-[var(--shadow-xs)]">
            <div className="space-y-3">
              <span
                aria-hidden="true"
                className="inline-flex h-10 w-10 items-center justify-center rounded-[var(--radius-btn)] bg-[var(--color-accent)] text-[var(--color-text-on-accent)]"
              >
                <Shirt size={19} />
              </span>
              <h3 className="font-heading text-[length:var(--text-h3)] leading-[var(--leading-heading)] text-[var(--color-text-primary)]">
                Digital Closet
              </h3>
              <p className="text-[length:var(--text-small)] leading-[var(--leading-body)] text-[var(--color-text-secondary)]">
                Organize clothing and discover new combinations from an existing
                wardrobe.
              </p>
            </div>

            <div className="grid grid-cols-3 gap-2 rounded-[var(--radius-input)] border border-[var(--color-border)] bg-[var(--color-bg)]/65 p-2.5">
              <img
                src="/images/landing/hero-casual.jpg"
                alt="Illustrative shirt piece in digital closet"
                width={720}
                height={960}
                loading="lazy"
                decoding="async"
                className="aspect-square w-full rounded-[var(--radius-sm)] object-cover object-[center_22%]"
              />
              <img
                src="/images/landing/hero-streetwear.jpg"
                alt="Illustrative outerwear piece in digital closet"
                width={720}
                height={960}
                loading="lazy"
                decoding="async"
                className="aspect-square w-full rounded-[var(--radius-sm)] object-cover object-[center_22%]"
              />
              <img
                src="/images/landing/hero-accessories.jpg"
                alt="Illustrative accessories piece in digital closet"
                width={840}
                height={627}
                loading="lazy"
                decoding="async"
                className="aspect-square w-full rounded-[var(--radius-sm)] object-cover"
              />
            </div>
          </article>

          {/* 4. Brands & Comfort Preferences — Preference Chips */}
          <article className="md:col-span-3 lg:col-span-3 flex flex-col justify-between gap-4 rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-surface)] p-4 xl:p-5 shadow-[var(--shadow-xs)]">
            <div className="space-y-3">
              <span
                aria-hidden="true"
                className="inline-flex h-10 w-10 items-center justify-center rounded-[var(--radius-btn)] bg-[var(--color-accent)] text-[var(--color-text-on-accent)]"
              >
                <Heart size={19} />
              </span>
              <h3 className="font-heading text-[length:var(--text-h3)] leading-[var(--leading-heading)] text-[var(--color-text-primary)]">
                Brands &amp; Comfort Preferences
              </h3>
              <p className="text-[length:var(--text-small)] leading-[var(--leading-body)] text-[var(--color-text-secondary)]">
                Personalize recommendations around preferred brands, fabrics,
                comfort and budget.
              </p>
            </div>

            <div className="flex flex-wrap gap-1.5 rounded-[var(--radius-input)] border border-[var(--color-border)] bg-[var(--color-bg)]/65 p-3">
              {PREFERENCE_CHIPS.map((chip) => (
                <span
                  key={chip}
                  className="rounded-[var(--radius-sm)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-2.5 py-1 text-[11px] font-medium text-[var(--color-text-primary)]"
                >
                  {chip}
                </span>
              ))}
            </div>
          </article>

          {/* 5. AI Fashion Assistant — Compact Sample Conversation */}
          <article className="md:col-span-3 lg:col-span-3 flex flex-col justify-between gap-4 rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-surface)] p-4 xl:p-5 shadow-[var(--shadow-xs)]">
            <div className="space-y-3">
              <span
                aria-hidden="true"
                className="inline-flex h-10 w-10 items-center justify-center rounded-[var(--radius-btn)] bg-[var(--color-accent)] text-[var(--color-text-on-accent)]"
              >
                <MessageCircle size={19} />
              </span>
              <h3 className="font-heading text-[length:var(--text-h3)] leading-[var(--leading-heading)] text-[var(--color-text-primary)]">
                AI Fashion Assistant
              </h3>
              <p className="text-[length:var(--text-small)] leading-[var(--leading-body)] text-[var(--color-text-secondary)]">
                Explore styling guidance through a personal AI-powered fashion
                companion.
              </p>
            </div>

            <div className="space-y-2 rounded-[var(--radius-input)] border border-[var(--color-border)] bg-[var(--color-bg)]/65 p-3 text-[11px]">
              <p className="ml-auto w-fit rounded-[var(--radius-sm)] bg-[var(--color-primary)] px-2.5 py-1 text-[var(--color-text-on-primary)]">
                Pair olive trousers?
              </p>
              <p className="rounded-[var(--radius-sm)] border border-[var(--color-border)] bg-[var(--color-surface-elevated)] px-2.5 py-1.5 text-[var(--color-text-primary)]">
                Ivory shirt + tan loafers.
              </p>
            </div>
          </article>

          {/* 6. Smart Shopping — Illustrative Product Previews */}
          <article className="md:col-span-3 lg:col-span-3 flex flex-col justify-between gap-4 rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-surface)] p-4 xl:p-5 shadow-[var(--shadow-xs)]">
            <div className="space-y-3">
              <span
                aria-hidden="true"
                className="inline-flex h-10 w-10 items-center justify-center rounded-[var(--radius-btn)] bg-[var(--color-accent)] text-[var(--color-text-on-accent)]"
              >
                <ShoppingBag size={19} />
              </span>
              <h3 className="font-heading text-[length:var(--text-h3)] leading-[var(--leading-heading)] text-[var(--color-text-primary)]">
                Smart Shopping
              </h3>
              <p className="text-[length:var(--text-small)] leading-[var(--leading-body)] text-[var(--color-text-secondary)]">
                Discover complementary clothing and accessories aligned with
                personal preferences.
              </p>
            </div>

            <div className="grid grid-cols-2 gap-2 rounded-[var(--radius-input)] border border-[var(--color-border)] bg-[var(--color-bg)]/65 p-2.5 text-[11px]">
              <div className="rounded-[var(--radius-sm)] border border-[var(--color-border)] bg-[var(--color-surface-elevated)] p-2">
                <span className="block font-semibold text-[var(--color-text-primary)]">
                  Linen Shirt
                </span>
                <span className="text-[var(--color-text-secondary)]">
                  Wardrobe match
                </span>
              </div>
              <div className="rounded-[var(--radius-sm)] border border-[var(--color-border)] bg-[var(--color-surface-elevated)] p-2">
                <span className="block font-semibold text-[var(--color-text-primary)]">
                  Taupe Tote
                </span>
                <span className="text-[var(--color-text-secondary)]">
                  Neutral accent
                </span>
              </div>
            </div>
          </article>

          {/* 7. Outfit Calendar — Miniature Calendar Strip */}
          <article className="md:col-span-3 lg:col-span-3 flex flex-col justify-between gap-4 rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-surface)] p-4 xl:p-5 shadow-[var(--shadow-xs)]">
            <div className="space-y-3">
              <span
                aria-hidden="true"
                className="inline-flex h-10 w-10 items-center justify-center rounded-[var(--radius-btn)] bg-[var(--color-accent)] text-[var(--color-text-on-accent)]"
              >
                <CalendarDays size={19} />
              </span>
              <h3 className="font-heading text-[length:var(--text-h3)] leading-[var(--leading-heading)] text-[var(--color-text-primary)]">
                Outfit Calendar
              </h3>
              <p className="text-[length:var(--text-small)] leading-[var(--leading-body)] text-[var(--color-text-secondary)]">
                Plan outfits for everyday activities, events and special
                occasions.
              </p>
            </div>

            <div
              className="grid grid-cols-5 gap-1.5 rounded-[var(--radius-input)] border border-[var(--color-border)] bg-[var(--color-bg)]/65 p-2.5 text-center text-[11px]"
              aria-hidden="true"
            >
              {CALENDAR_DAYS.map((slot) => (
                <div
                  key={slot.day}
                  className={[
                    'flex flex-col items-center gap-1 rounded-[var(--radius-sm)] py-1.5 border',
                    slot.active
                      ? 'border-[var(--color-primary)]/40 bg-[var(--color-surface-elevated)] font-semibold text-[var(--color-text-primary)]'
                      : 'border-[var(--color-border)] bg-[var(--color-surface)] text-[var(--color-text-secondary)]',
                  ].join(' ')}
                >
                  <span>{slot.day}</span>
                  <span
                    className={[
                      'h-1.5 w-1.5 rounded-[var(--radius-full)]',
                      slot.active
                        ? 'bg-[var(--color-primary)]'
                        : 'bg-[var(--color-border-strong)]',
                    ].join(' ')}
                  />
                </div>
              ))}
            </div>
          </article>
        </div>
      </div>
    </section>
  );
}

export default FeaturesSection;
