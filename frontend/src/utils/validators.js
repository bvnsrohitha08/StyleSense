export const PASSWORD_MIN_LENGTH = 8;

export const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export function validateFullName(value) {
  const trimmed = (value || '').trim();
  if (!trimmed) return 'Full name is required.';
  if (trimmed.length < 2) return 'Full name must be at least 2 characters.';
  if (trimmed.length > 100) return 'Full name must be 100 characters or fewer.';
  return true;
}

export function validateEmail(value) {
  const trimmed = (value || '').trim();
  if (!trimmed) return 'Email address is required.';
  if (trimmed.length > 254) return 'Email address is too long.';
  if (!EMAIL_REGEX.test(trimmed)) return 'Enter a valid email address.';
  return true;
}

export function validateNewPassword(value) {
  const pwd = value || '';
  if (!pwd) return 'Password is required.';
  if (pwd.length < PASSWORD_MIN_LENGTH) {
    return `Password must be at least ${PASSWORD_MIN_LENGTH} characters.`;
  }
  if (typeof TextEncoder !== 'undefined' && new TextEncoder().encode(pwd).length > 72) {
    return 'Password must be 72 bytes or fewer.';
  }
  return true;
}

export function getPasswordRequirements(password = '') {
  return [
    {
      id: 'length',
      label: `At least ${PASSWORD_MIN_LENGTH} characters`,
      met: password.length >= PASSWORD_MIN_LENGTH,
      required: true,
    },
    {
      id: 'letter',
      label: 'Includes a letter (recommended)',
      met: /[a-zA-Z]/.test(password),
      required: false,
    },
    {
      id: 'detail',
      label: 'Includes a number or symbol (recommended)',
      met: /[\d\W_]/.test(password),
      required: false,
    },
  ];
}

const DISALLOWED_REDIRECT_PREFIXES = [
  '/login',
  '/register',
  '/forgot-password',
  '/reset-password',
];

/**
 * Validates that a redirect target is an internal relative route without
 * external origins, protocol-relative paths, or auth-route redirect loops.
 */
export function sanitizeRedirectPath(rawPath, fallback = '/dashboard') {
  if (typeof rawPath !== 'string') return fallback;
  const trimmed = rawPath.trim();

  if (!trimmed.startsWith('/')) return fallback;
  if (trimmed.startsWith('//') || trimmed.includes('\\')) return fallback;

  const lower = trimmed.toLowerCase();
  if (
    lower.startsWith('http:') ||
    lower.startsWith('https:') ||
    lower.startsWith('javascript:') ||
    lower.startsWith('data:')
  ) {
    return fallback;
  }

  const pathnameOnly = trimmed.split('?')[0].split('#')[0];
  if (
    DISALLOWED_REDIRECT_PREFIXES.some(
      (prefix) => pathnameOnly === prefix || pathnameOnly.startsWith(`${prefix}/`)
    )
  ) {
    return fallback;
  }

  return trimmed;
}
