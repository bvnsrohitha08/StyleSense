const PADDING_CLASSES = {
  none: 'p-0',
  sm: 'p-4',
  md: 'p-6',
  lg: 'p-8',
};

const SURFACE_CLASSES = {
  surface: 'bg-[var(--color-surface)]',
  elevated: 'bg-[var(--color-surface-elevated)]',
  canvas: 'bg-[var(--color-bg)]',
};

function Card({
  children,
  padding = 'md',
  bordered = true,
  elevated = false,
  surface,
  as: Component = 'div',
  className = '',
  ...rest
}) {
  const paddingClass = PADDING_CLASSES[padding] || PADDING_CLASSES.md;
  const resolvedSurface = surface || (elevated ? 'elevated' : 'surface');
  const surfaceClass =
    SURFACE_CLASSES[resolvedSurface] || SURFACE_CLASSES.surface;

  return (
    <Component
      className={[
        'rounded-[var(--radius-card)] text-[var(--color-text-primary)]',
        surfaceClass,
        paddingClass,
        bordered ? 'border border-[var(--color-border)]' : '',
        elevated ? 'shadow-[var(--shadow-md)]' : 'shadow-[var(--shadow-xs)]',
        className,
      ]
        .filter(Boolean)
        .join(' ')}
      {...rest}
    >
      {children}
    </Component>
  );
}

export default Card;
