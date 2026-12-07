import { forwardRef, useId, useState } from 'react';
import { Eye, EyeOff } from 'lucide-react';
import ErrorMessage from './ErrorMessage.jsx';

const Input = forwardRef(function Input(
  {
    label,
    name,
    id,
    type = 'text',
    value,
    defaultValue,
    placeholder,
    error,
    helperText,
    required = false,
    disabled = false,
    readOnly = false,
    leftIcon = null,
    rightIcon = null,
    onChange,
    onBlur,
    className = '',
    inputClassName = '',
    ...rest
  },
  ref
) {
  const generatedId = useId();
  const inputId = id || name || generatedId;
  const errorId = `${inputId}-error`;
  const helperId = `${inputId}-helper`;

  const [showPassword, setShowPassword] = useState(false);
  const isPasswordType = type === 'password';
  const resolvedType = isPasswordType && showPassword ? 'text' : type;

  const describedBy = [
    error ? errorId : null,
    helperText ? helperId : null,
  ]
    .filter(Boolean)
    .join(' ');

  const hasRightAdornment = isPasswordType || Boolean(rightIcon);

  return (
    <div className={['w-full', className].filter(Boolean).join(' ')}>
      {label && (
        <label
          htmlFor={inputId}
          className="mb-1.5 block text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]"
        >
          {label}
          {required && (
            <span
              className="ml-1 text-[var(--color-error)]"
              aria-hidden="true"
            >
              *
            </span>
          )}
        </label>
      )}

      <div className="relative flex items-center">
        {leftIcon && (
          <span
            className="pointer-events-none absolute left-3.5 inline-flex items-center text-[var(--color-text-secondary)]"
            aria-hidden="true"
          >
            {leftIcon}
          </span>
        )}

        <input
          ref={ref}
          id={inputId}
          name={name}
          type={resolvedType}
          value={value}
          defaultValue={defaultValue}
          placeholder={placeholder}
          required={required}
          disabled={disabled}
          readOnly={readOnly}
          aria-invalid={Boolean(error) || undefined}
          aria-describedby={describedBy || undefined}
          onChange={onChange}
          onBlur={onBlur}
          className={[
            'w-full min-h-[44px] rounded-[var(--radius-input)] border px-3.5 py-2.5',
            'text-[length:var(--text-small)] text-[var(--color-text-primary)]',
            'placeholder:text-[var(--color-text-secondary)]',
            'transition-colors duration-[var(--duration-fast)] ease-[var(--ease-default)]',
            leftIcon ? 'pl-10' : '',
            hasRightAdornment ? 'pr-12' : '',
            error
              ? 'border-[var(--color-error)] bg-[var(--color-surface-elevated)]'
              : 'border-[var(--color-border-strong)] bg-[var(--color-surface)] focus:border-[var(--color-primary)]',
            readOnly && !disabled
              ? 'bg-[var(--color-bg)] text-[var(--color-text-primary)]'
              : '',
            disabled
              ? 'cursor-not-allowed border-[var(--color-disabled-border)] bg-[var(--color-disabled-bg)] text-[var(--color-disabled-text)]'
              : '',
            inputClassName,
          ]
            .filter(Boolean)
            .join(' ')}
          {...rest}
        />

        {isPasswordType ? (
          <button
            type="button"
            disabled={disabled}
            onClick={() => setShowPassword((prev) => !prev)}
            aria-label={showPassword ? 'Hide password' : 'Show password'}
            aria-pressed={showPassword}
            className={[
              'absolute right-0 inline-flex min-h-[44px] min-w-[44px] items-center justify-center',
              'rounded-[var(--radius-btn)] text-[var(--color-text-secondary)]',
              'hover:text-[var(--color-text-primary)]',
              'disabled:cursor-not-allowed disabled:opacity-50',
            ].join(' ')}
          >
            {showPassword ? (
              <EyeOff size={18} aria-hidden="true" />
            ) : (
              <Eye size={18} aria-hidden="true" />
            )}
          </button>
        ) : (
          rightIcon && (
            <span
              className="pointer-events-none absolute right-3.5 inline-flex items-center text-[var(--color-text-secondary)]"
              aria-hidden="true"
            >
              {rightIcon}
            </span>
          )
        )}
      </div>

      {helperText && (
        <p
          id={helperId}
          className="mt-1.5 text-[length:var(--text-caption)] text-[var(--color-text-secondary)]"
        >
          {helperText}
        </p>
      )}

      {error && (
        <ErrorMessage
          id={errorId}
          variant="inline"
          message={error}
          className="mt-1.5"
        />
      )}
    </div>
  );
});

export default Input;
