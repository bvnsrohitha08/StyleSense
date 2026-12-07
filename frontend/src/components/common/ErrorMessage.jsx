import {
  AlertCircle,
  AlertTriangle,
  CheckCircle2,
  Info,
  X,
} from 'lucide-react';

const STATUS_STYLES = {
  error: {
    Icon: AlertCircle,
    role: 'alert',
    container:
      'bg-[var(--color-error-bg)] border-[var(--color-error-border)] text-[var(--color-text-primary)]',
    iconColor: 'text-[var(--color-error)]',
  },
  warning: {
    Icon: AlertTriangle,
    role: 'alert',
    container:
      'bg-[var(--color-warning-bg)] border-[var(--color-warning-border)] text-[var(--color-text-primary)]',
    iconColor: 'text-[var(--color-warning)]',
  },
  success: {
    Icon: CheckCircle2,
    role: 'status',
    container:
      'bg-[var(--color-success-bg)] border-[var(--color-success-border)] text-[var(--color-text-primary)]',
    iconColor: 'text-[var(--color-success)]',
  },
  info: {
    Icon: Info,
    role: 'status',
    container:
      'bg-[var(--color-info-bg)] border-[var(--color-info-border)] text-[var(--color-text-primary)]',
    iconColor: 'text-[var(--color-info)]',
  },
};

function ErrorMessage({
  variant = 'error',
  title,
  description,
  message,
  children,
  onDismiss,
  dismissible = false,
  id,
  role,
  className = '',
}) {
  const content = message || description || children;
  if (!title && !content) return null;

  if (variant === 'inline') {
    return (
      <p
        id={id}
        role={role || 'alert'}
        className={[
          'flex items-start gap-1.5 text-[length:var(--text-caption)] font-medium text-[var(--color-error)]',
          className,
        ]
          .filter(Boolean)
          .join(' ')}
      >
        <AlertCircle size={14} className="mt-0.5 shrink-0" aria-hidden="true" />
        <span>{content}</span>
      </p>
    );
  }

  const config = STATUS_STYLES[variant] || STATUS_STYLES.error;
  const StatusIcon = config.Icon;
  const showDismiss = Boolean(onDismiss) || dismissible;

  return (
    <div
      id={id}
      role={role || config.role}
      className={[
        'flex items-start gap-3 rounded-[var(--radius-card)] border p-4',
        config.container,
        className,
      ]
        .filter(Boolean)
        .join(' ')}
    >
      <StatusIcon
        size={18}
        className={['mt-0.5 shrink-0', config.iconColor].join(' ')}
        aria-hidden="true"
      />

      <div className="min-w-0 flex-1">
        {title && (
          <p className="text-[length:var(--text-small)] font-semibold text-[var(--color-text-primary)]">
            {title}
          </p>
        )}
        {content && (
          <p
            className={[
              'text-[length:var(--text-small)] text-[var(--color-text-primary)]',
              title ? 'mt-0.5' : '',
            ]
              .filter(Boolean)
              .join(' ')}
          >
            {content}
          </p>
        )}
      </div>

      {showDismiss && onDismiss && (
        <button
          type="button"
          onClick={onDismiss}
          aria-label="Dismiss message"
          className="inline-flex min-h-[44px] min-w-[44px] -my-2 -mr-2 shrink-0 items-center justify-center rounded-[var(--radius-btn)] text-[var(--color-text-secondary)] transition-colors duration-[var(--duration-fast)] hover:bg-[var(--color-surface)] hover:text-[var(--color-text-primary)]"
        >
          <X size={16} aria-hidden="true" />
        </button>
      )}
    </div>
  );
}

export default ErrorMessage;
