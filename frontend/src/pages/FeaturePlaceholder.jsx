import { Link } from 'react-router-dom';
import { ArrowRight, Layers } from 'lucide-react';
import Badge from '../components/common/Badge.jsx';
import Card from '../components/common/Card.jsx';
import { ROUTES } from '../utils/constants.js';

function FeaturePlaceholder({
  title,
  description,
  icon: Icon,
  routePath,
  eyebrow = 'StyleSense Module',
  plannedNote = 'This module interface and connected workflows are planned for a later phase.',
}) {
  return (
    <section
      aria-labelledby="feature-placeholder-heading"
      className="mx-auto w-full max-w-[820px]"
    >
      <Card
        surface="surface"
        padding="none"
        bordered
        className="p-4 sm:p-6 lg:p-8 space-y-4 sm:space-y-5"
      >
        <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3">
          <div className="flex min-w-0 sm:flex-1 items-start sm:items-center gap-3 sm:gap-3.5">
            {Icon && (
              <span
                aria-hidden="true"
                className="inline-flex h-11 w-11 sm:h-12 sm:w-12 shrink-0 items-center justify-center rounded-[var(--radius-btn)] bg-[var(--color-accent)] border border-[var(--color-border-strong)] text-[var(--color-text-on-accent)]"
              >
                <Icon size={20} />
              </span>
            )}
            <div className="min-w-0 flex-1 space-y-1">
              <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.06em] text-[var(--color-primary)]">
                {eyebrow}
              </p>
              <h1
                id="feature-placeholder-heading"
                className="font-heading text-[length:var(--text-h2)] leading-[var(--leading-heading)] text-[var(--color-text-primary)] break-words"
              >
                {title}
              </h1>
            </div>
          </div>

          <Badge
            variant="neutral"
            size="md"
            icon={<Layers size={14} />}
            className="self-start shrink-0"
          >
            Planned Module
          </Badge>
        </div>

        <p className="max-w-[62ch] text-[length:var(--text-small)] sm:text-[length:var(--text-body)] leading-[var(--leading-body)] text-[var(--color-text-secondary)] break-words">
          {description}
        </p>

        <div className="rounded-[var(--radius-input)] border border-[var(--color-border)] bg-[var(--color-bg)] px-3.5 py-2.5 sm:px-4 sm:py-3 text-[length:var(--text-small)] leading-[var(--leading-body)] text-[var(--color-text-secondary)]">
          {plannedNote}
        </div>

        {import.meta.env.DEV && (
          <div className="flex flex-wrap items-center gap-3 pt-3 border-t border-[var(--color-border)]">
            <span className="text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
              Active route:{' '}
              <code className="font-medium text-[var(--color-text-primary)]">
                {routePath}
              </code>
            </span>

            <Link
              to={ROUTES.DEV_COMPONENTS}
              className="inline-flex w-full sm:w-auto sm:ml-auto min-h-[44px] items-center justify-center gap-1.5 rounded-[var(--radius-btn)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3.5 py-2 text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)] no-underline transition-colors duration-[var(--duration-fast)] hover:bg-[var(--color-bg)]"
            >
              <span>Open Component Showcase</span>
              <ArrowRight size={15} aria-hidden="true" />
            </Link>
          </div>
        )}
      </Card>
    </section>
  );
}

export default FeaturePlaceholder;
