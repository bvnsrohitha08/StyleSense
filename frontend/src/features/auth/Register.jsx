import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { Check, Lock, Mail, User } from 'lucide-react';
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom';
import AuthLayout from '../../components/auth/AuthLayout.jsx';
import Button from '../../components/common/Button.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import Input from '../../components/common/Input.jsx';
import { useAuth } from '../../hooks/useAuth.js';
import { ROUTES } from '../../utils/constants.js';
import {
  getPasswordRequirements,
  sanitizeRedirectPath,
  validateEmail,
  validateFullName,
  validateNewPassword,
} from '../../utils/validators.js';

function Register() {
  const {
    isAuthenticated,
    isInitializing,
    register: registerAccount,
  } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  const [submitError, setSubmitError] = useState('');
  const [passwordInput, setPasswordInput] = useState('');

  const {
    register,
    handleSubmit,
    getValues,
    formState: { errors, isSubmitting },
  } = useForm({
    defaultValues: {
      fullName: '',
      email: '',
      password: '',
      confirmPassword: '',
    },
    mode: 'onBlur',
  });

  const passwordRequirements = getPasswordRequirements(passwordInput);

  const redirectTarget = sanitizeRedirectPath(
    location.state?.from,
    ROUTES.DASHBOARD
  );

  if (!isInitializing && isAuthenticated) {
    return <Navigate to={redirectTarget} replace />;
  }

  const onSubmit = async (values) => {
    if (isSubmitting) return;
    setSubmitError('');

    try {
      await registerAccount({
        fullName: values.fullName.trim(),
        email: values.email.trim(),
        password: values.password,
      });
      navigate(redirectTarget, { replace: true });
    } catch (error) {
      setSubmitError(
        error?.message || 'Unable to create your account right now. Please try again.'
      );
    }
  };

  return (
    <AuthLayout
      eyebrow="Create Account"
      title="Your style journey starts here."
      subtitle="Organize your wardrobe and explore AI-assisted outfit curations tailored to you."
      imageSrc="/images/landing/hero-casual.jpg"
      imageAlt="Refined casual editorial look in warm neutral linen and cotton tones"
      editorialTag="Capsule Curation"
      editorialCaption="Thoughtful dressing begins with knowing what fits your lifestyle, mood, and wardrobe."
    >
      <form
        onSubmit={handleSubmit(onSubmit)}
        noValidate
        className="auth-form"
      >
        {submitError && (
          <ErrorMessage
            variant="error"
            title="Could not create account"
            message={submitError}
            dismissible
            onDismiss={() => setSubmitError('')}
          />
        )}

        <Input
          label="Full name"
          type="text"
          placeholder="Aarav Mehta"
          autoComplete="name"
          leftIcon={<User size={16} />}
          required
          error={errors.fullName?.message}
          {...register('fullName', {
            validate: validateFullName,
          })}
        />

        <Input
          label="Email address"
          type="email"
          placeholder="you@example.com"
          autoComplete="email"
          leftIcon={<Mail size={16} />}
          required
          error={errors.email?.message}
          {...register('email', {
            validate: validateEmail,
          })}
        />

        <div className="space-y-1.5">
          <Input
            label="Password"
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
          label="Confirm password"
          type="password"
          placeholder="Re-enter your password"
          autoComplete="new-password"
          leftIcon={<Lock size={16} />}
          required
          error={errors.confirmPassword?.message}
          {...register('confirmPassword', {
            required: 'Please confirm your password.',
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
          className="mt-1"
        >
          {isSubmitting ? 'Creating account...' : 'Create account'}
        </Button>

        <div className="auth-divider pt-3 border-t border-[var(--color-border)] text-center">
          <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
            Already have an account?{' '}
            <Link
              to={ROUTES.LOGIN}
              state={location.state}
              className="font-semibold text-[var(--color-primary)] hover:text-[var(--color-primary-hover)] underline-offset-4 hover:underline rounded-[var(--radius-sm)] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-primary)]"
            >
              Sign in
            </Link>
          </p>
        </div>
      </form>
    </AuthLayout>
  );
}

export default Register;
