import { useMemo, useState } from 'react';
import { useForm } from 'react-hook-form';
import { Check, Lock } from 'lucide-react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import AuthLayout from '../../components/auth/AuthLayout.jsx';
import Button from '../../components/common/Button.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import Input from '../../components/common/Input.jsx';
import { ROUTES } from '../../utils/constants.js';
import {
  getPasswordRequirements,
  validateNewPassword,
} from '../../utils/validators.js';
import {
  PASSWORD_RECOVERY_SUPPORTED,
  extractAuthError,
  resetPasswordRequest,
} from './authApi.js';

function ResetPassword() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();

  // Keep reset token strictly in memory for the current view rather than persisting it.
  const resetToken = useMemo(
    () => (searchParams.get('token') || '').trim(),
    [searchParams]
  );

  const [submitError, setSubmitError] = useState('');
  const [resetComplete, setResetComplete] = useState(false);
  const [passwordInput, setPasswordInput] = useState('');

  const {
    register,
    handleSubmit,
    getValues,
    formState: { errors, isSubmitting },
  } = useForm({
    defaultValues: {
      password: '',
      confirmPassword: '',
    },
    mode: 'onBlur',
  });

  const passwordRequirements = getPasswordRequirements(passwordInput);

  const onSubmit = async (values) => {
    if (isSubmitting || !resetToken || !PASSWORD_RECOVERY_SUPPORTED) return;
    setSubmitError('');

    try {
      await resetPasswordRequest({
        token: resetToken,
        password: values.password,
      });
      setResetComplete(true);
    } catch (error) {
      setSubmitError(
        extractAuthError(
          error,
          'This reset link may be invalid or expired. Please request a new password reset link.'
        )
      );
    }
  };

  return (
    <AuthLayout
      eyebrow="Password Reset"
      title="Set a new password."
      subtitle="Choose a strong password of at least 8 characters to secure your StyleSense account."
      imageSrc="/images/landing/aesthetic-minimalist.jpg"
      imageAlt="Minimalist neutral capsule wardrobe flatlay"
      editorialTag="Security Update"
      editorialCaption="Keep your wardrobe curation private and ready whenever inspiration strikes."
      backLabel="Back to sign in"
      backTo={ROUTES.LOGIN}
    >
      {!PASSWORD_RECOVERY_SUPPORTED ? (
        <div className="space-y-5">
          <ErrorMessage
            variant="info"
            title="Password recovery unavailable"
            message="Automated password reset links are not yet supported on this server. Please return to sign in or create a new account if needed."
          />

          <Button
            type="button"
            variant="primary"
            size="lg"
            fullWidth
            onClick={() => navigate(ROUTES.LOGIN, { replace: true })}
          >
            Back to sign in
          </Button>
        </div>
      ) : !resetToken ? (
        <div className="space-y-5">
          <ErrorMessage
            variant="warning"
            title="Reset link is missing or invalid"
            message="No password reset token was found in this URL. Please open the full link from your email or request a fresh password reset link."
          />

          <div className="space-y-3">
            <Button
              variant="primary"
              size="lg"
              fullWidth
              onClick={() => navigate(ROUTES.FORGOT_PASSWORD)}
            >
              Request new reset link
            </Button>
            <div className="text-center">
              <Link
                to={ROUTES.LOGIN}
                className="text-[length:var(--text-small)] font-semibold text-[var(--color-primary)] hover:text-[var(--color-primary-hover)] underline-offset-4 hover:underline rounded-[var(--radius-sm)] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-primary)]"
              >
                Back to sign in
              </Link>
            </div>
          </div>
        </div>
      ) : resetComplete ? (
        <div className="space-y-5">
          <ErrorMessage
            variant="success"
            title="Password updated"
            message="Your password has been reset. You can now sign in with your new credentials."
          />

          <Button
            variant="primary"
            size="lg"
            fullWidth
            onClick={() => navigate(ROUTES.LOGIN, { replace: true })}
          >
            Continue to sign in
          </Button>
        </div>
      ) : (
        <form
          onSubmit={handleSubmit(onSubmit)}
          noValidate
          className="auth-form"
        >
          {submitError && (
            <ErrorMessage
              variant="error"
              title="Unable to reset password"
              message={submitError}
              dismissible
              onDismiss={() => setSubmitError('')}
            />
          )}

          <div className="space-y-2">
            <Input
              label="New password"
              type="password"
              placeholder="Minimum 8 characters"
              autoComplete="new-password"
              leftIcon={<Lock size={16} />}
              required
              error={errors.password?.message}
              {...register('password', {
                validate: validateNewPassword,
                onChange: (event) => setPasswordInput(event.target.value),
              })}
            />

            <ul
              aria-label="Password requirements"
              className="auth-requirements rounded-[var(--radius-input)] border border-[var(--color-border)] bg-[var(--color-bg)]"
            >
              {passwordRequirements.map((req) => (
                <li
                  key={req.id}
                  className={[
                    'flex items-center gap-1.5 text-[length:var(--text-caption)] leading-snug sm:whitespace-nowrap transition-colors duration-[var(--duration-fast)]',
                    req.met
                      ? 'text-[var(--color-success)] font-medium'
                      : 'text-[var(--color-text-secondary)]',
                  ].join(' ')}
                >
                  <span
                    aria-hidden="true"
                    className={[
                      'inline-flex h-3.5 w-3.5 shrink-0 items-center justify-center rounded-full border',
                      req.met
                        ? 'border-[var(--color-success)] bg-[var(--color-success-bg)] text-[var(--color-success)]'
                        : 'border-[var(--color-border-strong)] bg-[var(--color-surface)] text-transparent',
                    ].join(' ')}
                  >
                    <Check size={10} strokeWidth={2.5} />
                  </span>
                  <span>{req.label}</span>
                </li>
              ))}
            </ul>
          </div>

          <Input
            label="Confirm new password"
            type="password"
            placeholder="Re-enter your new password"
            autoComplete="new-password"
            leftIcon={<Lock size={16} />}
            required
            error={errors.confirmPassword?.message}
            {...register('confirmPassword', {
              required: 'Please confirm your new password.',
              validate: (value) =>
                value === getValues('password') || 'Passwords do not match.',
            })}
          />

          <Button
            type="submit"
            variant="primary"
            size="lg"
            fullWidth
            loading={isSubmitting}
            disabled={isSubmitting}
            className="mt-2"
          >
            {isSubmitting ? 'Updating password...' : 'Reset password'}
          </Button>

          <div className="auth-divider pt-4 border-t border-[var(--color-border)] text-center">
            <Link
              to={ROUTES.FORGOT_PASSWORD}
              className="text-[length:var(--text-small)] font-medium text-[var(--color-primary)] hover:text-[var(--color-primary-hover)] underline-offset-4 hover:underline rounded-[var(--radius-sm)] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-primary)]"
            >
              Need a new reset link?
            </Link>
          </div>
        </form>
      )}
    </AuthLayout>
  );
}

export default ResetPassword;
