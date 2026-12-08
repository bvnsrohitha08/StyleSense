import { useRef, useState } from 'react';
import {
  AlertTriangle,
  Image as ImageIcon,
  Link as LinkIcon,
  RefreshCw,
  Send,
  X,
} from 'lucide-react';
import Button from '../../components/common/Button.jsx';
import { isMockApiMode } from '../../services/api.js';
import {
  ASSISTANT_LIMITS,
  readImageFileAsDataUrl,
} from './assistantApi.js';

function ChatInput({
  value,
  imageValue,
  onChangeValue,
  onChangeImageValue,
  onSubmit,
  sending = false,
  failedError = null,
  onRetry,
  onDismissError,
}) {
  const fileInputRef = useRef(null);
  const [showUrlField, setShowUrlField] = useState(false);
  const [imageValidationError, setImageValidationError] = useState('');

  const isMock = isMockApiMode();
  const hasPreview =
    typeof imageValue === 'string' &&
    (imageValue.startsWith('data:image/') || imageValue.startsWith('https://'));

  const handleFileChange = async (event) => {
    const file = event.target.files?.[0];
    event.target.value = '';
    if (!file) return;

    setImageValidationError('');
    try {
      const dataUrl = await readImageFileAsDataUrl(file);
      onChangeImageValue?.(dataUrl);
      setShowUrlField(false);
    } catch (err) {
      setImageValidationError(err.message || 'Unable to attach selected image.');
    }
  };

  const handleRemoveImage = () => {
    onChangeImageValue?.('');
    setImageValidationError('');
    setShowUrlField(false);
  };

  const handleKeyDown = (event) => {
    if (
      event.key === 'Enter' &&
      !event.shiftKey &&
      !event.nativeEvent?.isComposing
    ) {
      event.preventDefault();
      if (!sending && value.trim()) {
        onSubmit?.();
      }
    }
  };

  const handleFormSubmit = (event) => {
    event.preventDefault();
    if (!sending) {
      onSubmit?.();
    }
  };

  return (
    <div className="space-y-2.5 border-t border-[var(--color-border)] bg-[var(--color-surface)] px-4 py-3 sm:px-5">
      {/* Honest Error / AI Unavailable Recovery Banner */}
      {failedError && (
        <div
          role="alert"
          className="flex flex-col gap-2 rounded-[var(--radius-sm)] border border-[var(--color-warning-border)] bg-[var(--color-warning-bg)] px-3.5 py-2.5 sm:flex-row sm:items-center sm:justify-between"
        >
          <div className="flex items-start gap-2 min-w-0">
            <AlertTriangle
              size={16}
              className="mt-0.5 shrink-0 text-[var(--color-warning)]"
              aria-hidden="true"
            />
            <div className="min-w-0 space-y-0.5">
              <p className="text-[length:var(--text-small)] font-semibold text-[var(--color-text-primary)]">
                {failedError.message}
              </p>
              {failedError.technicalDetail &&
                failedError.technicalDetail !== failedError.message && (
                  <p className="text-[11px] text-[var(--color-text-secondary)]">
                    {failedError.technicalDetail}
                  </p>
                )}
            </div>
          </div>

          <div className="flex shrink-0 items-center gap-1.5">
            {onRetry && (
              <Button
                type="button"
                size="sm"
                variant="outline"
                disabled={sending}
                onClick={onRetry}
                leftIcon={<RefreshCw size={13} />}
              >
                Retry
              </Button>
            )}
            <button
              type="button"
              onClick={onDismissError}
              aria-label="Dismiss assistant error"
              className="inline-flex h-9 w-9 items-center justify-center rounded-[var(--radius-sm)] text-[var(--color-text-secondary)] hover:bg-black/5"
            >
              <X size={15} aria-hidden="true" />
            </button>
          </div>
        </div>
      )}

      {imageValidationError && (
        <p role="alert" className="text-[12px] font-medium text-[var(--color-error)]">
          {imageValidationError}
        </p>
      )}

      {/* Attached Image Preview */}
      {hasPreview && (
        <div className="flex items-center justify-between gap-3 rounded-[var(--radius-sm)] border border-[#C9CFC0] bg-[#F5F3EA] p-2">
          <div className="flex min-w-0 items-center gap-2.5">
            <img
              src={imageValue}
              alt="Outfit attachment preview"
              className="h-12 w-12 shrink-0 rounded-[var(--radius-sm)] border border-[var(--color-border)] bg-white object-contain"
            />
            <div className="min-w-0">
              <p className="truncate text-[12px] font-semibold text-[var(--color-text-primary)]">
                Visual styling reference attached
              </p>
              <p className="truncate text-[11px] text-[var(--color-text-secondary)]">
                {imageValue.startsWith('data:image/')
                  ? 'Validated local photo ready for vision analysis'
                  : imageValue}
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={handleRemoveImage}
            disabled={sending}
            aria-label="Remove attached image"
            className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] text-[var(--color-text-primary)] hover:bg-[var(--color-error-bg)] hover:text-[var(--color-error)]"
          >
            <X size={14} aria-hidden="true" />
          </button>
        </div>
      )}

      {/* Optional HTTPS URL Field */}
      {showUrlField && !hasPreview && (
        <div className="flex flex-col gap-1.5 rounded-[var(--radius-sm)] border border-[var(--color-border)] bg-[var(--color-bg)] p-2.5 sm:flex-row sm:items-center">
          <input
            type="url"
            value={imageValue}
            disabled={sending}
            onChange={(e) => {
              setImageValidationError('');
              onChangeImageValue?.(e.target.value);
            }}
            placeholder="https://res.cloudinary.com/... (approved HTTPS host)"
            aria-label="Authorized HTTPS image URL"
            className="min-h-[38px] flex-1 rounded-[var(--radius-sm)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-2.5 py-1 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
          />
          <button
            type="button"
            onClick={() => setShowUrlField(false)}
            className="self-end sm:self-auto min-h-[36px] rounded-[var(--radius-sm)] px-2.5 text-[12px] font-medium text-[var(--color-text-secondary)] hover:bg-black/5"
          >
            Hide URL
          </button>
        </div>
      )}

      <form onSubmit={handleFormSubmit} className="space-y-2">
        <input
          ref={fileInputRef}
          type="file"
          accept="image/jpeg,image/png,image/webp"
          onChange={handleFileChange}
          className="hidden"
          aria-hidden="true"
        />

        <div className="flex flex-col gap-2 sm:flex-row sm:items-end">
          <div className="min-w-0 flex-1">
            <label htmlFor="assistant-message-input" className="sr-only">
              Ask your AI Fashion Assistant
            </label>
            <textarea
              id="assistant-message-input"
              rows={2}
              maxLength={ASSISTANT_LIMITS.MESSAGE_MAX}
              value={value}
              disabled={sending}
              onKeyDown={handleKeyDown}
              onChange={(e) => onChangeValue?.(e.target.value)}
              placeholder="Ask e.g., What should I wear for a summer client dinner?"
              className="min-h-[54px] w-full resize-y rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)] placeholder:text-[var(--color-text-muted)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)] disabled:opacity-60"
            />
          </div>

          <div className="flex flex-wrap items-center justify-between gap-1.5 sm:justify-end">
            {!isMock && (
              <div className="flex items-center gap-1.5">
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  disabled={sending}
                  onClick={() => fileInputRef.current?.click()}
                  leftIcon={<ImageIcon size={15} />}
                  title="Attach a JPEG, PNG, or WebP outfit photo (max 3.5 MB)"
                >
                  Photo
                </Button>
                <button
                  type="button"
                  disabled={sending}
                  onClick={() => setShowUrlField((prev) => !prev)}
                  title="Attach approved HTTPS image URL"
                  aria-label="Toggle HTTPS image URL field"
                  className="inline-flex h-[44px] w-[44px] items-center justify-center rounded-[var(--radius-btn)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] text-[var(--color-text-secondary)] hover:bg-[var(--color-accent-subtle)] hover:text-[var(--color-text-primary)]"
                >
                  <LinkIcon size={15} aria-hidden="true" />
                </button>
              </div>
            )}

            <Button
              type="submit"
              variant="primary"
              size="md"
              loading={sending}
              disabled={sending || !value.trim()}
              leftIcon={<Send size={15} />}
            >
              {sending ? 'Thinking...' : 'Send'}
            </Button>
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-[var(--color-text-muted)]">
          <span>
            Press <kbd className="font-semibold">Enter</kbd> to send ·{' '}
            <kbd className="font-semibold">Shift + Enter</kbd> for a new line
          </span>
          <span>
            {value.length} / {ASSISTANT_LIMITS.MESSAGE_MAX}
          </span>
        </div>
      </form>
    </div>
  );
}

export default ChatInput;
