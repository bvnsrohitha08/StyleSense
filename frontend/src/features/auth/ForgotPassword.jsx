import { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { Mail } from 'lucide-react';
import { Link } from 'react-router-dom';
import AuthLayout from '../../components/auth/AuthLayout.jsx';
import Button from '../../components/common/Button.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import Input from '../../components/common/Input.jsx';
import { ROUTES } from '../../utils/constants.js';
import { validateEmail } from '../../utils/validators.js';
import {
  extractAuthError,
  forgotPasswordRequest,
} from './authApi.js';

const RESEND_COOLDOWN_SECONDS = 30;

function ForgotPassword() {
  const [submitError, setSubmitError] = useState('');
  const [successMessage, setSuccessMessage] = useState('');
  const [cooldownSeconds, setCooldownSeconds] = useState(0);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm({
    defaultValues: {
      email: '',
    },
    mode: 'onBlur',
  });

  useEffect(() => {
    if (cooldownSeconds <= 0) return undefined;
    const timer = setInterval(() => {
      setCooldownSeconds((prev) => (prev > 1 ? prev - 1 : 0));
    }, 1000);
    return () => clearInterval(timer);
  }, [cooldownSeconds]);

  const onSubmit = async (values) => {
    if (isSubmitting || cooldownSeconds > 0) return;
    setSubmitError('');
    setSuccessMessage('');

    try {
      const response = await forgotPasswordRequest({
        email: values.email.trim(),
      });
      setSuccessMessage(
        response?.message ||
          'If an account exists for this email address, you will receive password reset instructions.'
      );
      setCooldownSeconds(RESEND_COOLDOWN_SECONDS);
      reset({ email: '' });
    } catch (error) {
      setSubmitError(
        extractAuthError(
          error,
          'Unable to process your reset request right now. Please try again.'
        )
      );
    }
  };

  return (
    <AuthLayout
      eyebrow="Account Recovery"
      title="Forgot your password?"
      subtitle="Enter your account email address and we will send instructions to set a new password."
      imageSrc="/images/landing/aesthetic-classic.jpg"
      imageAlt="Classic tailored blazer and structured neutral wardrobe pieces"
      editorialTag="Account Recovery"
      editorialCaption="Regain seamless access to your wardrobe archive and saved style inspirations."
      backLabel="Back to sign in"
      backTo={ROUTES.LOGIN}
    >
      <form
        onSubmit={handleSubmit(onSubmit)}
        noValidate
        className="auth-form"
      >
        {submitError && (
          <ErrorMessage
            variant="error"
            title="Unable to send reset email"
            message={submitError}
            dismissible
            onDismiss={() => setSubmitError('')}
          />
        )}

        {successMessage && (
          <ErrorMessage
            variant="success"
            title="Check your email"
            message={`${successMessage} If you do not see the email within a couple of minutes, please check your spam or junk folder.`}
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

        <Button
          type="submit"
          variant="primary"
          size="lg"
          fullWidth
          loading={isSubmitting}
          disabled={isSubmitting || cooldownSeconds > 0}
        >
          {isSubmitting
            ? 'Sending instructions...'
            : cooldownSeconds > 0
              ? `Resend available in ${cooldownSeconds}s`
              : 'Send Reset Link'}
        </Button>

        <div className="auth-divider pt-4 border-t border-[var(--color-border)] text-center">
          <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
            Remembered your password?{' '}
            <Link
              to={ROUTES.LOGIN}
              className="font-semibold text-[var(--color-primary)] hover:text-[var(--color-primary-hover)] underline-offset-4 hover:underline rounded-[var(--radius-sm)] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-primary)]"
            >
              Back to sign in
            </Link>
          </p>
        </div>
      </form>
    </AuthLayout>
  );
}

export default ForgotPassword;
