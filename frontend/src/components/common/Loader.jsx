import { Loader2 } from 'lucide-react';

const SIZE_MAP = {
  sm: 18,
  md: 26,
  lg: 36,
};

function Loader({
  mode = 'inline',
  size = 'md',
  message = '',
  className = '',
}) {
  const iconSize = SIZE_MAP[size] || SIZE_MAP.md;

  const spinner = (
    <span className="inline-flex items-center gap-2.5 text-[var(--color-primary)]">
      <Loader2
        size={iconSize}
        className="shrink-0 animate-spin motion-reduce:animate-none"
        aria-hidden="true"
      />
      {message ? (
        <span className="text-[length:var(--text-small)] font-medium text-[var(--color-text-secondary)]">
          {message}
        </span>
      ) : (
        <span className="sr-only">Loading</span>
      )}
    </span>
  );

  if (mode === 'fullPage') {
    return (
      <div
        role="status"
        aria-live="polite"
        className={[
          'fixed inset-0 z-[var(--z-modal)] flex flex-col items-center justify-center',
          'bg-[var(--color-bg)]/90 backdrop-blur-[2px] p-6',
          className,
        ]
          .filter(Boolean)
          .join(' ')}
      >
        <div className="flex flex-col items-center gap-3 rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-surface-elevated)] px-8 py-6 shadow-[var(--shadow-md)]">
          {spinner}
        </div>
      </div>
    );
  }

  if (mode === 'section') {
    return (
      <div
        role="status"
        aria-live="polite"
        className={[
          'flex min-h-[160px] w-full flex-col items-center justify-center',
          'rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-surface)] p-6',
          className,
        ]
          .filter(Boolean)
          .join(' ')}
      >
        {spinner}
      </div>
    );
  }

  return (
    <span
      role="status"
      aria-live="polite"
      className={['inline-flex items-center', className].filter(Boolean).join(' ')}
    >
      {spinner}
    </span>
  );
}

export default Loader;
