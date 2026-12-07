import { ArrowDown, ArrowRight } from 'lucide-react';
import Button from '../common/Button.jsx';
import { HERO_COLLAGE_IMAGES } from './landingContent.js';

function HeroSection({ onOpenAuthModal }) {
  const [primaryLook, casualLook, streetwearLook, accessoriesLook] =
    HERO_COLLAGE_IMAGES;

  return (
    <section
      aria-labelledby="hero-main-heading"
      className="py-6 sm:py-8 lg:py-10"
    >
      <div className="container-app grid grid-cols-1 items-center gap-8 lg:grid-cols-12 lg:gap-8 xl:gap-10">
        {/* Left (~42–45%): Editorial Copy & CTAs */}
        <div className="space-y-5 lg:col-span-5">
          <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.12em] text-[var(--color-primary)]">
            FASHION MEETS INTELLIGENCE
          </p>

          <h1
            id="hero-main-heading"
            className="font-heading text-[length:var(--text-display)] leading-[1.06] tracking-[-0.015em] text-[var(--color-text-primary)] max-w-[18ch] lg:max-w-[16.5ch]"
          >
            Great style begins with you.
          </h1>

          <p className="max-w-[44ch] text-[length:var(--text-body)] leading-[var(--leading-body)] text-[var(--color-text-secondary)] sm:text-[1.0625rem]">
            Discover outfits that reflect your personality, complement your
            wardrobe and make every day a little more stylish.
          </p>

          <div className="flex flex-wrap items-center gap-3 pt-1">
            <Button
              variant="primary"
              size="lg"
              rightIcon={<ArrowRight size={18} />}
              onClick={() => onOpenAuthModal?.('discover')}
            >
              Discover your style
            </Button>

            <a
              href="#features"
              className="inline-flex min-h-[48px] items-center justify-center gap-2 rounded-[var(--radius-btn)] border border-[var(--color-primary)] bg-transparent px-6 py-3 text-[length:var(--text-body)] font-medium text-[var(--color-primary)] no-underline transition-colors duration-[var(--duration-normal)] hover:bg-[var(--color-accent-subtle)]"
            >
              <span>Explore features</span>
              <ArrowDown size={17} aria-hidden="true" />
            </a>
          </div>
        </div>

        {/* Right (~55–58%): Asymmetric Editorial Mosaic Collage */}
        <div className="grid grid-cols-12 items-start gap-3 sm:gap-3.5 lg:col-span-7">
          {/* Tall Featured Look (Left 5/12 of collage) */}
          <figure className="group relative col-span-6 sm:col-span-5 m-0 overflow-hidden rounded-[var(--radius-card)] bg-[var(--color-surface)] shadow-[var(--shadow-sm)]">
            <div className="aspect-[3/4] w-full overflow-hidden">
              <img
                src={primaryLook.src}
                alt={primaryLook.alt}
                width={primaryLook.width}
                height={primaryLook.height}
                loading="eager"
                fetchPriority="high"
                decoding="async"
                className="h-full w-full object-cover object-[center_18%] transition-transform duration-[var(--duration-slow)] ease-[var(--ease-default)] group-hover:scale-[1.02] motion-reduce:transform-none"
              />
            </div>
            <figcaption className="pointer-events-none absolute bottom-2.5 left-2.5 right-2.5 hidden sm:inline-flex items-center justify-between gap-2 rounded-[var(--radius-btn)] bg-[var(--color-surface)]/92 px-3 py-1.5 text-[length:var(--text-caption)] backdrop-blur-[2px]">
              <span className="font-medium text-[var(--color-text-primary)]">
                {primaryLook.exampleLabel}
              </span>
              <span className="text-[var(--color-text-secondary)]">
                Example
              </span>
            </figcaption>
          </figure>

          {/* Right Staggered Mosaic (7/12 of collage): 2 Portraits + Wide Flat-Lay */}
          <div className="col-span-6 sm:col-span-7 grid grid-cols-2 items-start gap-3 sm:gap-3.5">
            <figure className="group relative self-start col-span-2 sm:col-span-1 m-0 overflow-hidden rounded-[var(--radius-card)] bg-[var(--color-surface)] shadow-[var(--shadow-sm)]">
              <div className="aspect-[4/5] w-full overflow-hidden">
                <img
                  src={casualLook.src}
                  alt={casualLook.alt}
                  width={casualLook.width}
                  height={casualLook.height}
                  loading="eager"
                  decoding="async"
                  className="h-full w-full object-cover object-[center_18%] transition-transform duration-[var(--duration-slow)] ease-[var(--ease-default)] group-hover:scale-[1.02] motion-reduce:transform-none"
                />
              </div>
            </figure>

            <figure className="group relative hidden sm:block sm:col-span-1 sm:mt-4 m-0 overflow-hidden rounded-[var(--radius-card)] bg-[var(--color-surface)] shadow-[var(--shadow-sm)]">
              <div className="aspect-[4/5] w-full overflow-hidden">
                <img
                  src={streetwearLook.src}
                  alt={streetwearLook.alt}
                  width={streetwearLook.width}
                  height={streetwearLook.height}
                  loading="lazy"
                  decoding="async"
                  className="h-full w-full object-cover object-[center_18%] transition-transform duration-[var(--duration-slow)] ease-[var(--ease-default)] group-hover:scale-[1.02] motion-reduce:transform-none"
                />
              </div>
            </figure>

            <figure className="group relative col-span-2 m-0 overflow-hidden rounded-[var(--radius-card)] bg-[var(--color-surface)] shadow-[var(--shadow-sm)]">
              <div className="aspect-[16/9] sm:aspect-[2/1] w-full overflow-hidden">
                <img
                  src={accessoriesLook.src}
                  alt={accessoriesLook.alt}
                  width={accessoriesLook.width}
                  height={accessoriesLook.height}
                  loading="lazy"
                  decoding="async"
                  className="h-full w-full object-cover object-center transition-transform duration-[var(--duration-slow)] ease-[var(--ease-default)] group-hover:scale-[1.02] motion-reduce:transform-none"
                />
              </div>
            </figure>
          </div>
        </div>
      </div>
    </section>
  );
}

export default HeroSection;
