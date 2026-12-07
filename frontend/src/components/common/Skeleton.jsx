function Skeleton({
  variant = 'rectangular',
  width,
  height,
  lines = 3,
  className = '',
  style = {},
}) {
  const baseClass =
    'skeleton-pulse bg-[var(--color-accent-subtle)] border border-[var(--color-border)]';

  if (variant === 'text') {
    return (
      <div
        aria-hidden="true"
        className={['flex flex-col gap-2.5 w-full', className]
          .filter(Boolean)
          .join(' ')}
      >
        {Array.from({ length: lines }).map((_, index) => (
          <div
            key={index}
            className={[baseClass, 'h-3.5 rounded-[var(--radius-sm)]'].join(' ')}
            style={{
              width:
                index === lines - 1 && lines > 1 ? '72%' : width || '100%',
              ...style,
            }}
          />
        ))}
      </div>
    );
  }

  if (variant === 'circular') {
    const dimension = width || height || '48px';
    return (
      <div
        aria-hidden="true"
        className={[baseClass, 'rounded-[var(--radius-full)] shrink-0', className]
          .filter(Boolean)
          .join(' ')}
        style={{ width: dimension, height: dimension, ...style }}
      />
    );
  }

  if (variant === 'card') {
    return (
      <div
        aria-hidden="true"
        className={[
          'rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-surface)] p-4',
          className,
        ]
          .filter(Boolean)
          .join(' ')}
      >
        <div
          className={[baseClass, 'mb-4 h-36 w-full rounded-[var(--radius-image)]'].join(
            ' '
          )}
        />
        <div className={[baseClass, 'mb-2.5 h-4 w-3/4 rounded-[var(--radius-sm)]'].join(' ')} />
        <div className={[baseClass, 'h-3.5 w-1/2 rounded-[var(--radius-sm)]'].join(' ')} />
      </div>
    );
  }

  return (
    <div
      aria-hidden="true"
      className={[baseClass, 'rounded-[var(--radius-input)]', className]
        .filter(Boolean)
        .join(' ')}
      style={{
        width: width || '100%',
        height: height || '44px',
        ...style,
      }}
    />
  );
}

export default Skeleton;
