import Button from './Button.jsx';

function EmptyState({
  icon = null,
  title,
  description = '',
  primaryAction = null,
  secondaryAction = null,
  className = '',
}) {
  const renderAction = (action, defaultVariant) => {
    if (!action) return null;
    if (typeof action === 'object' && 'label' in action) {
      return (
        <Button
          variant={action.variant || defaultVariant}
          size="md"
          leftIcon={action.icon || null}
          onClick={action.onClick}
        >
          {action.label}
        </Button>
      );
    }
    return action;
  };

  return (
    <div
      className={[
        'flex flex-col items-center justify-center rounded-[var(--radius-card)]',
        'border border-dashed border-[var(--color-border-strong)] bg-[var(--color-surface)]',
        'px-6 py-10 text-center',
        className,
      ]
        .filter(Boolean)
        .join(' ')}
    >
      {icon && (
        <div
          className="mb-4 inline-flex h-12 w-12 items-center justify-center rounded-[var(--radius-btn)] bg-[var(--color-accent)] text-[var(--color-text-on-accent)]"
          aria-hidden="true"
        >
          {icon}
        </div>
      )}

      {title && (
        <h3 className="font-heading text-[length:var(--text-h3)] leading-[var(--leading-heading)] text-[var(--color-text-primary)]">
          {title}
        </h3>
      )}

      {description && (
        <p className="mt-2 max-w-[46ch] text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
          {description}
        </p>
      )}

      {(primaryAction || secondaryAction) && (
        <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
          {renderAction(primaryAction, 'primary')}
          {renderAction(secondaryAction, 'outline')}
        </div>
      )}
    </div>
  );
}

export default EmptyState;
