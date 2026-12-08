import { useState } from 'react';
import { Bookmark, Heart, Star, ThumbsDown, XCircle } from 'lucide-react';
import Button from '../../components/common/Button.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import Modal from '../../components/common/Modal.jsx';

const FEEDBACK_CHOICES = [
  { value: 'like', label: 'Love this look', Icon: Heart },
  { value: 'save', label: 'Save & wear', Icon: Bookmark },
  { value: 'dislike', label: 'Needs adjustment', Icon: ThumbsDown },
  { value: 'not_interested', label: 'Not my style', Icon: XCircle },
];

function OutfitFeedbackForm({ outfit, onSubmit, onCancel, submitting, errorMessage }) {
  const [rating, setRating] = useState(outfit?.feedback?.rating || 5);
  const [feedbackType, setFeedbackType] = useState(
    outfit?.feedback?.feedback_type || 'like'
  );
  const [comments, setComments] = useState(outfit?.feedback?.comments || '');

  const handleFormSubmit = (event) => {
    event.preventDefault();
    if (submitting) return;
    onSubmit({
      rating: Number(rating),
      feedback_type: feedbackType || null,
      comments: comments.trim() || null,
    });
  };

  return (
    <form onSubmit={handleFormSubmit} className="space-y-4">
      {errorMessage && (
        <ErrorMessage
          variant="error"
          title="Could not save feedback"
          message={errorMessage}
        />
      )}

      {/* Star Rating Selector */}
      <div className="space-y-2">
        <span className="block text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
          Overall outfit rating ({rating} / 5)
        </span>
        <div
          role="radiogroup"
          aria-label="Outfit star rating"
          className="flex items-center gap-1.5"
        >
          {[1, 2, 3, 4, 5].map((starValue) => {
            const active = starValue <= rating;
            return (
              <button
                key={starValue}
                type="button"
                role="radio"
                aria-checked={rating === starValue}
                aria-label={`${starValue} out of 5 stars`}
                disabled={submitting}
                onClick={() => setRating(starValue)}
                className={[
                  'inline-flex h-11 w-11 items-center justify-center rounded-[var(--radius-btn)] border transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]',
                  active
                    ? 'border-[var(--color-primary)] bg-[#DCE4D3]/70 text-[var(--color-primary)]'
                    : 'border-[var(--color-border-strong)] bg-[var(--color-surface)] text-[var(--color-text-muted)] hover:bg-[var(--color-accent-subtle)]',
                ].join(' ')}
              >
                <Star
                  size={18}
                  className={active ? 'fill-current' : ''}
                  aria-hidden="true"
                />
              </button>
            );
          })}
        </div>
      </div>

      {/* Feedback Sentiment */}
      <div className="space-y-2">
        <span className="block text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
          Styling response
        </span>
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
          {FEEDBACK_CHOICES.map((choice) => {
            const ChoiceIcon = choice.Icon;
            const selected = feedbackType === choice.value;
            return (
              <button
                key={choice.value}
                type="button"
                disabled={submitting}
                aria-pressed={selected}
                onClick={() => setFeedbackType(choice.value)}
                className={[
                  'flex min-h-[44px] items-center gap-2.5 rounded-[var(--radius-btn)] border px-3.5 py-2 text-left text-[length:var(--text-small)] font-medium transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]',
                  selected
                    ? 'border-[var(--color-primary)] bg-[var(--color-primary)] text-[var(--color-text-on-primary)]'
                    : 'border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] text-[var(--color-text-primary)] hover:bg-[var(--color-accent-subtle)]',
                ].join(' ')}
              >
                <ChoiceIcon size={15} aria-hidden="true" />
                <span>{choice.label}</span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Optional Styling Notes */}
      <label className="block space-y-1.5">
        <span className="text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
          Personal styling notes (optional)
        </span>
        <textarea
          rows={3}
          maxLength={2000}
          value={comments}
          disabled={submitting}
          onChange={(e) => setComments(e.target.value)}
          placeholder="What felt right about the colors, proportions, or comfort?"
          className="w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
        />
      </label>

      <div className="flex flex-wrap justify-end gap-2 pt-2">
        <Button
          type="button"
          variant="ghost"
          onClick={onCancel}
          disabled={submitting}
        >
          Cancel
        </Button>
        <Button type="submit" variant="primary" loading={submitting}>
          Save Feedback
        </Button>
      </div>
    </form>
  );
}

function OutfitFeedback({
  outfit,
  isOpen,
  onClose,
  onSubmit,
  submitting = false,
  errorMessage = '',
}) {
  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={outfit ? `Rate "${outfit.name}"` : 'Rate Outfit'}
      description="Your feedback trains future outfit pairings to better match your silhouette and color preferences."
      size="md"
    >
      {outfit && (
        <OutfitFeedbackForm
          key={`${outfit.id}-${outfit.feedback?.updated_at || 'initial'}`}
          outfit={outfit}
          onSubmit={onSubmit}
          onCancel={onClose}
          submitting={submitting}
          errorMessage={errorMessage}
        />
      )}
    </Modal>
  );
}

export default OutfitFeedback;
