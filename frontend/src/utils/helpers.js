/**
 * Derive two-character avatar initials from a user's full name or email.
 */
export function getInitials(fullName, email) {
  const source = (fullName || '').trim();
  if (source) {
    const parts = source.split(/\s+/).filter(Boolean);
    if (parts.length >= 2) {
      return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
    }
    return parts[0].slice(0, 2).toUpperCase();
  }

  const emailPrefix = (email || '').split('@')[0];
  return (emailPrefix.slice(0, 2) || 'SS').toUpperCase();
}
