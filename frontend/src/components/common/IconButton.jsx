const VARIANT_CLASSES = {
  ghost:
    'bg-transparent text-[var(--color-text-primary)] border-transparent hover:bg-[var(--color-accent-subtle)]',
  outline:
    'bg-[var(--color-surface-elevated)] text-[var(--color-text-primary)] border-[var(--color-border-strong)] hover:bg-[var(--color-accent-subtle)]',
  primary:
    'bg-[var(--color-primary)] text-[var(--color-text-on-primary)] border-transparent hover:bg-[var(--color-primary-hover)]',
  secondary:
    'bg-[var(--color-secondary)] text-[var(--color-text-on-secondary)] border-[var(--color-border-strong)] hover:bg-[var(--color-secondary-hover)]',
};

const SIZE_CLASSES = {
  sm: 'min-h-[44px] min-w-[44px] p-2',
  md: 'min-h-[44px] min-w-[44px] p-2.5',
  lg: 'min-h-[48px] min-w-[48px] p-3',
};

function IconButton({
  icon = null,
  children = null,
  label,
  variant = 'ghost',
  size = 'md',
  type = 'button',
  disabled = false,
  className = '',
  ...rest
}) {
  const accessibleName = rest['aria-label'] || label;
  const variantClass = VARIANT_CLASSES[variant] || VARIANT_CLASSES.ghost;
  const sizeClass = SIZE_CLASSES[size] || SIZE_CLASSES.md;

  return (
    <button
      type={type}
      disabled={disabled}
      aria-label={accessibleName}
      title={rest.title || accessibleName}
      className={[
        'inline-flex shrink-0 items-center justify-center rounded-[var(--radius-btn)] border',
        'transition-colors duration-[var(--duration-fast)] ease-[var(--ease-default)]',
        'disabled:cursor-not-allowed disabled:opacity-50',
        variantClass,
        sizeClass,
        className,
      ]
        .filter(Boolean)
        .join(' ')}
      {...rest}
    >
      <span className="inline-flex items-center justify-center" aria-hidden="true">
        {icon || children}
      </span>
    </button>
  );
}

export default IconButton;
