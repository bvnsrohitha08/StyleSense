import { Loader2 } from 'lucide-react';

const VARIANT_CLASSES = {
  primary:
    'bg-[var(--color-primary)] text-[var(--color-text-on-primary)] border-transparent hover:bg-[var(--color-primary-hover)]',
  secondary:
    'bg-[var(--color-secondary)] text-[var(--color-text-on-secondary)] border-[var(--color-border-strong)] hover:bg-[var(--color-secondary-hover)]',
  outline:
    'bg-transparent text-[var(--color-primary)] border-[var(--color-primary)] hover:bg-[var(--color-accent-subtle)]',
  ghost:
    'bg-transparent text-[var(--color-text-primary)] border-transparent hover:bg-[var(--color-accent-subtle)]',
  danger:
    'bg-[var(--color-error)] text-[var(--color-text-on-primary)] border-transparent hover:opacity-90',
};

const SIZE_CLASSES = {
  sm: 'min-h-[44px] px-3.5 py-2 text-[length:var(--text-small)] gap-1.5',
  md: 'min-h-[44px] px-5 py-2.5 text-[length:var(--text-small)] gap-2',
  lg: 'min-h-[48px] px-6 py-3 text-[length:var(--text-body)] gap-2.5',
};

function Button({
  children,
  variant = 'primary',
  size = 'md',
  type = 'button',
  disabled = false,
  loading = false,
  fullWidth = false,
  leftIcon = null,
  rightIcon = null,
  className = '',
  onClick,
  ...rest
}) {
  const isBlocked = disabled || loading;
  const variantClass = VARIANT_CLASSES[variant] || VARIANT_CLASSES.primary;
  const sizeClass = SIZE_CLASSES[size] || SIZE_CLASSES.md;

  const handleClick = (event) => {
    if (isBlocked) {
      event.preventDefault();
      return;
    }
    onClick?.(event);
  };

  return (
    <button
      type={type}
      disabled={isBlocked}
      aria-busy={loading || undefined}
      onClick={handleClick}
      className={[
        'relative inline-flex items-center justify-center font-medium border',
        'rounded-[var(--radius-btn)] select-none',
        'transition-colors duration-[var(--duration-normal)] ease-[var(--ease-default)]',
        'disabled:cursor-not-allowed disabled:opacity-60',
        fullWidth ? 'w-full' : '',
        variantClass,
        sizeClass,
        className,
      ]
        .filter(Boolean)
        .join(' ')}
      {...rest}
    >
      <span
        className={[
          'inline-flex items-center justify-center gap-2',
          loading ? 'opacity-0' : 'opacity-100',
        ].join(' ')}
      >
        {leftIcon && (
          <span className="inline-flex shrink-0 items-center" aria-hidden="true">
            {leftIcon}
          </span>
        )}
        <span>{children}</span>
        {rightIcon && (
          <span className="inline-flex shrink-0 items-center" aria-hidden="true">
            {rightIcon}
          </span>
        )}
      </span>

      {loading && (
        <span className="absolute inset-0 inline-flex items-center justify-center">
          <Loader2
            size={18}
            className="animate-spin motion-reduce:animate-none"
            aria-hidden="true"
          />
          <span className="sr-only">Loading</span>
        </span>
      )}
    </button>
  );
}

export default Button;
