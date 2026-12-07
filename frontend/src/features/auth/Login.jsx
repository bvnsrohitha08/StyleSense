import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { Lock, Mail } from 'lucide-react';
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom';
import AuthLayout from '../../components/auth/AuthLayout.jsx';
import Button from '../../components/common/Button.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import Input from '../../components/common/Input.jsx';
import { useAuth } from '../../hooks/useAuth.js';
import { ROUTES } from '../../utils/constants.js';
import {
  sanitizeRedirectPath,
  validateEmail,
} from '../../utils/validators.js';

function Login() {
  const {
    isAuthenticated,
    isInitializing,
    sessionNotice,
    clearSessionNotice,
    login,
  } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  const [submitError, setSubmitError] = useState('');
  const displayedError = submitError || sessionNotice;
  const errorTitle = submitError ? 'Could not sign in' : 'Session expired';

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm({
    defaultValues: {
      email: '',
      password: '',
    },
    mode: 'onBlur',
  });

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
    clearSessionNotice();

    try {
      await login({
        email: values.email.trim(),
        password: values.password,
      });
      navigate(redirectTarget, { replace: true });
    } catch (error) {
      setSubmitError(
        error?.message || 'Unable to sign in right now. Please try again.'
      );
    }
  };

  return (
    <AuthLayout
      eyebrow="Sign In"
      title="Welcome back."
      subtitle="Sign in to access your StyleSense wardrobe, outfit curations, and styling guidance."
      imageSrc="/images/landing/hero-minimalist.jpg"
      imageAlt="Editorial tailored beige coat paired with minimalist ivory knitwear"
      editorialTag="Editorial Wardrobe"
      editorialCaption="Step back into your curated closet and personalized daily outfit edits."
    >
      <form
        onSubmit={handleSubmit(onSubmit)}
        noValidate
        className="auth-form"
      >
        {displayedError && (
          <ErrorMessage
            variant={submitError ? 'error' : 'warning'}
            title={errorTitle}
            message={displayedError}
            dismissible
            onDismiss={() => {
              setSubmitError('');
              clearSessionNotice();
            }}
          />
        )}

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
            placeholder="Enter your password"
            autoComplete="current-password"
            leftIcon={<Lock size={16} />}
            required
            error={errors.password?.message}
            {...register('password', {
              required: 'Password is required.',
            })}
          />
          <div className="flex justify-end">
            <Link
              to={ROUTES.FORGOT_PASSWORD}
              className="text-[length:var(--text-small)] font-medium text-[var(--color-primary)] hover:text-[var(--color-primary-hover)] underline-offset-4 hover:underline rounded-[var(--radius-sm)] py-1 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-primary)]"
            >
              Forgot password?
            </Link>
          </div>
        </div>

        <Button
          type="submit"
          variant="primary"
          size="lg"
          fullWidth
          loading={isSubmitting}
          disabled={isSubmitting}
          className="mt-2"
        >
          {isSubmitting ? 'Signing in...' : 'Sign in'}
        </Button>

        <div className="auth-divider pt-4 border-t border-[var(--color-border)] text-center">
          <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
            New to StyleSense?{' '}
            <Link
              to={ROUTES.REGISTER}
              state={location.state}
              className="font-semibold text-[var(--color-primary)] hover:text-[var(--color-primary-hover)] underline-offset-4 hover:underline rounded-[var(--radius-sm)] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-primary)]"
            >
              Create an account
            </Link>
          </p>
        </div>
      </form>
    </AuthLayout>
  );
}

export default Login;
