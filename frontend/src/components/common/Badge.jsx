const VARIANT_CLASSES = {
  neutral:
    'bg-[var(--color-accent)] text-[var(--color-text-on-accent)] border-[var(--color-border-strong)]',
  primary:
    'bg-[var(--color-primary)] text-[var(--color-text-on-primary)] border-transparent',
  success:
    'bg-[var(--color-success-bg)] text-[var(--color-success)] border-[var(--color-success-border)]',
  warning:
    'bg-[var(--color-warning-bg)] text-[var(--color-warning)] border-[var(--color-warning-border)]',
  error:
    'bg-[var(--color-error-bg)] text-[var(--color-error)] border-[var(--color-error-border)]',
  info:
    'bg-[var(--color-info-bg)] text-[var(--color-info)] border-[var(--color-info-border)]',
};

const SIZE_CLASSES = {
  sm: 'px-2.5 py-0.5 text-[length:var(--text-caption)]',
  md: 'px-3 py-1 text-[length:var(--text-small)]',
};

function Badge({
  children,
  variant = 'neutral',
  size = 'sm',
  icon = null,
  className = '',
  ...rest
}) {
  const variantClass = VARIANT_CLASSES[variant] || VARIANT_CLASSES.neutral;
  const sizeClass = SIZE_CLASSES[size] || SIZE_CLASSES.sm;

  return (
    <span
      className={[
        'inline-flex items-center gap-1.5 rounded-[var(--radius-sm)] border font-semibold tracking-[0.02em]',
        variantClass,
        sizeClass,
        className,
      ]
        .filter(Boolean)
        .join(' ')}
      {...rest}
    >
      {icon && (
        <span className="inline-flex shrink-0 items-center" aria-hidden="true">
          {icon}
        </span>
      )}
      <span>{children}</span>
    </span>
  );
}

export default Badge;
