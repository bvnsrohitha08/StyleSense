import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Bookmark, Heart, Sparkles, Star, ThumbsDown, Wand2 } from 'lucide-react';
import Badge from '../../components/common/Badge.jsx';
import Button from '../../components/common/Button.jsx';
import Card from '../../components/common/Card.jsx';
import EmptyState from '../../components/common/EmptyState.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import Loader from '../../components/common/Loader.jsx';
import Modal from '../../components/common/Modal.jsx';
import {
  generateRecommendations,
  listRecommendations,
  submitRecommendationFeedback,
  updateRecommendation,
} from './recommendationApi.js';

const OCCASION_OPTIONS = [
  '',
  'work',
  'casual',
  'dinner',
  'date night',
  'travel',
  'formal',
  'festive',
];

const SEASON_OPTIONS = ['', 'summer', 'winter', 'monsoon', 'spring', 'autumn'];

function OutfitRecommendation() {
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [outfits, setOutfits] = useState([]);
  const [savedOnly, setSavedOnly] = useState(false);
  const [error, setError] = useState('');
  const [infoMessage, setInfoMessage] = useState('');

  const [occasion, setOccasion] = useState('');
  const [season, setSeason] = useState('');
  const [count, setCount] = useState(3);
  const [generatedMetaById, setGeneratedMetaById] = useState({});
  const [generationSummary, setGenerationSummary] = useState(null);

  const [feedbackOutfit, setFeedbackOutfit] = useState(null);
  const [rating, setRating] = useState(5);
  const [feedbackType, setFeedbackType] = useState('like');
  const [comments, setComments] = useState('');
  const [submittingFeedback, setSubmittingFeedback] = useState(false);

  const loadOutfits = async (onlySaved = savedOnly) => {
    setLoading(true);
    setError('');
    try {
      const response = await listRecommendations({
        saved_only: onlySaved || undefined,
        limit: 50,
      });
      setOutfits(response.items);
    } catch (err) {
      setError(err.message || 'Unable to load outfit recommendations.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    let active = true;

    async function initOutfits() {
      try {
        const response = await listRecommendations({ limit: 50 });
        if (active) {
          setOutfits(response.items);
        }
      } catch (err) {
        if (active) {
          setError(err.message || 'Unable to load outfit recommendations.');
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    initOutfits();
    return () => {
      active = false;
    };
  }, []);

  const handleGenerate = async (e) => {
    e.preventDefault();
    setGenerating(true);
    setError('');
    setInfoMessage('');
    try {
      const result = await generateRecommendations({
        occasion: occasion || null,
        season: season || null,
        count: Number(count),
      });
      const nextMeta = {};
      for (const item of result.items) {
        nextMeta[item.id] = {
          compatibility_score: item.compatibility_score ?? null,
          caveats: Array.isArray(item.caveats) ? item.caveats : [],
          generation_mode: result.generation_mode,
          model: result.model,
        };
      }
      setGeneratedMetaById((prev) => ({ ...prev, ...nextMeta }));
      setGenerationSummary({
        generation_mode: result.generation_mode,
        model: result.model,
        fallback_reason: result.fallback_reason,
      });
      setInfoMessage(
        result.message ||
          `Generated ${result.items.length} outfit combination(s) (${result.generation_mode}).`
      );
      await loadOutfits(savedOnly);
    } catch (err) {
      setError(err.message || 'Could not generate outfit recommendations.');
    } finally {
      setGenerating(false);
    }
  };

  const handleToggleSave = async (outfit) => {
    setError('');
    try {
      const updated = await updateRecommendation(outfit.id, {
        is_saved: !outfit.is_saved,
      });
      setOutfits((prev) =>
        prev
          .map((item) => (item.id === outfit.id ? updated : item))
          .filter((item) => (!savedOnly ? true : item.is_saved))
      );
    } catch (err) {
      setError(err.message || 'Could not update saved outfit status.');
    }
  };

  const openFeedbackModal = (outfit) => {
    setFeedbackOutfit(outfit);
    setRating(outfit.feedback?.rating || 5);
    setFeedbackType(outfit.feedback?.feedback_type || 'like');
    setComments(outfit.feedback?.comments || '');
  };

  const handleSubmitFeedback = async (e) => {
    e.preventDefault();
    if (!feedbackOutfit) return;
    setSubmittingFeedback(true);
    setError('');
    try {
      const saved = await submitRecommendationFeedback(feedbackOutfit.id, {
        rating: Number(rating),
        feedback_type: feedbackType,
        comments: comments.trim() || null,
      });
      setOutfits((prev) =>
        prev.map((item) =>
          item.id === feedbackOutfit.id ? { ...item, feedback: saved } : item
        )
      );
      setFeedbackOutfit(null);
      setInfoMessage('Outfit feedback recorded.');
    } catch (err) {
      setError(err.message || 'Failed to save feedback.');
    } finally {
      setSubmittingFeedback(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.08em] text-[var(--color-primary)]">
            Outfit Curation
          </p>
          <h1 className="font-heading text-[length:var(--text-h2)] font-semibold">
            Outfit Recommendations
          </h1>
          <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
            Pair items from your own wardrobe using your Style DNA, color palette, and
            occasion preferences.
          </p>
        </div>

        <div className="flex gap-2">
          <Button
            type="button"
            variant={!savedOnly ? 'primary' : 'outline'}
            size="sm"
            onClick={() => {
              setSavedOnly(false);
              loadOutfits(false);
            }}
          >
            All Outfits
          </Button>
          <Button
            type="button"
            variant={savedOnly ? 'primary' : 'outline'}
            size="sm"
            onClick={() => {
              setSavedOnly(true);
              loadOutfits(true);
            }}
          >
            Saved Only
          </Button>
        </div>
      </div>

      {error && (
        <ErrorMessage
          variant="error"
          title="Recommendation notice"
          message={error}
          onDismiss={() => setError('')}
        />
      )}
      {infoMessage && (
        <ErrorMessage
          variant={
            generationSummary?.generation_mode === 'rule_based_fallback'
              ? 'warning'
              : 'info'
          }
          title={
            generationSummary?.generation_mode === 'ai' && generationSummary?.model
              ? `AI Curated (${generationSummary.model})`
              : generationSummary?.generation_mode === 'rule_based_fallback'
                ? 'Rule-Based Fallback Used'
                : 'Status'
          }
          message={infoMessage}
          onDismiss={() => setInfoMessage('')}
        />
      )}

      <Card>
        <form
          onSubmit={handleGenerate}
          className="grid gap-3 md:grid-cols-4 md:items-end"
        >
          <div>
            <label
              htmlFor="rec-occasion"
              className="mb-1.5 block text-[length:var(--text-small)] font-medium"
            >
              Occasion
            </label>
            <select
              id="rec-occasion"
              value={occasion}
              onChange={(e) => setOccasion(e.target.value)}
              className="h-10 w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface)] px-3 text-[length:var(--text-small)] capitalize"
            >
              {OCCASION_OPTIONS.map((opt) => (
                <option key={opt || 'any'} value={opt}>
                  {opt || 'Any occasion'}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label
              htmlFor="rec-season"
              className="mb-1.5 block text-[length:var(--text-small)] font-medium"
            >
              Season
            </label>
            <select
              id="rec-season"
              value={season}
              onChange={(e) => setSeason(e.target.value)}
              className="h-10 w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface)] px-3 text-[length:var(--text-small)] capitalize"
            >
              {SEASON_OPTIONS.map((opt) => (
                <option key={opt || 'any'} value={opt}>
                  {opt || 'Any season'}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label
              htmlFor="rec-count"
              className="mb-1.5 block text-[length:var(--text-small)] font-medium"
            >
              Count
            </label>
            <select
              id="rec-count"
              value={count}
              onChange={(e) => setCount(Number(e.target.value))}
              className="h-10 w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface)] px-3 text-[length:var(--text-small)]"
            >
              {[1, 2, 3, 4, 5].map((n) => (
                <option key={n} value={n}>
                  {n} {n === 1 ? 'outfit' : 'outfits'}
                </option>
              ))}
            </select>
          </div>

          <Button type="submit" loading={generating} leftIcon={<Wand2 size={15} />}>
            Generate Outfits
          </Button>
        </form>
      </Card>

      {loading ? (
        <Loader mode="section" message="Loading outfit recommendations..." />
      ) : outfits.length === 0 ? (
        <Card>
          <EmptyState
            icon={<Sparkles size={24} />}
            title={savedOnly ? 'No saved outfits yet' : 'No outfits generated yet'}
            description="Generate outfits using clothes from your Digital Closet, or add more wardrobe garments first."
            secondaryAction={
              <Link
                to="/closet"
                className="text-[length:var(--text-small)] font-semibold text-[var(--color-primary)] hover:underline"
              >
                Open Digital Closet
              </Link>
            }
          />
        </Card>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {outfits.map((outfit) => {
            const reasoning = outfit.explanation || outfit.ai_reasoning || outfit.description;
            const genMeta = generatedMetaById[outfit.id];
            return (
              <Card key={outfit.id} className="flex flex-col justify-between gap-4">
                <div className="space-y-3">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h2 className="font-heading text-[length:var(--text-h3)] font-semibold">
                        {outfit.name}
                      </h2>
                      <div className="mt-1 flex flex-wrap gap-1.5">
                        {genMeta?.generation_mode === 'ai' && (
                          <Badge variant="primary" size="sm">
                            AI Curated
                          </Badge>
                        )}
                        {genMeta?.generation_mode === 'rule_based_fallback' && (
                          <Badge variant="warning" size="sm">
                            Rule-Based Fallback
                          </Badge>
                        )}
                        {typeof genMeta?.compatibility_score === 'number' && (
                          <Badge variant="neutral" size="sm">
                            Heuristic Fit {Math.round(genMeta.compatibility_score * 100)}%
                          </Badge>
                        )}
                        {outfit.occasion && (
                          <Badge variant="neutral" size="sm">
                            {outfit.occasion}
                          </Badge>
                        )}
                        {outfit.season && (
                          <Badge variant="info" size="sm">
                            {outfit.season}
                          </Badge>
                        )}
                        {outfit.is_saved && (
                          <Badge variant="success" size="sm">
                            Saved
                          </Badge>
                        )}
                      </div>
                    </div>
                    <Button
                      type="button"
                      size="sm"
                      variant={outfit.is_saved ? 'secondary' : 'outline'}
                      onClick={() => handleToggleSave(outfit)}
                      leftIcon={<Bookmark size={14} />}
                    >
                      {outfit.is_saved ? 'Saved' : 'Save'}
                    </Button>
                  </div>

                  {reasoning && (
                    <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
                      {reasoning}
                    </p>
                  )}

                  {Array.isArray(genMeta?.caveats) && genMeta.caveats.length > 0 && (
                    <div className="rounded-[var(--radius-input)] border border-[var(--color-border)] bg-[var(--color-bg)] px-3 py-2 text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
                      <span className="font-semibold text-[var(--color-text-primary)]">
                        Caveats:{' '}
                      </span>
                      {genMeta.caveats.join(' • ')}
                    </div>
                  )}

                  {Array.isArray(outfit.items) && outfit.items.length > 0 && (
                    <div className="space-y-1.5 rounded-[var(--radius-input)] bg-[var(--color-bg)] p-3">
                      <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.04em] text-[var(--color-text-secondary)]">
                        Wardrobe Pieces ({outfit.items.length})
                      </p>
                      <ul className="space-y-1 text-[length:var(--text-small)]">
                        {outfit.items.map((item) => (
                          <li key={item.id} className="flex items-center justify-between gap-2">
                            <span className="font-medium text-[var(--color-text-primary)]">
                              {item.name}
                            </span>
                            <span className="text-[length:var(--text-caption)] capitalize text-[var(--color-text-secondary)]">
                              {item.category}
                              {item.color ? ` • ${item.color}` : ''}
                            </span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>

                <div className="flex items-center justify-between border-t border-[var(--color-border)] pt-3">
                  <div className="text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
                    {outfit.feedback ? (
                      <span>
                        Rated {outfit.feedback.rating}/5 ({outfit.feedback.feedback_type})
                      </span>
                    ) : (
                      <span>No feedback submitted yet</span>
                    )}
                  </div>
                  <Button
                    type="button"
                    size="sm"
                    variant="ghost"
                    onClick={() => openFeedbackModal(outfit)}
                    leftIcon={<Star size={14} />}
                  >
                    {outfit.feedback ? 'Update Feedback' : 'Rate Outfit'}
                  </Button>
                </div>
              </Card>
            );
          })}
        </div>
      )}

      <Modal
        isOpen={Boolean(feedbackOutfit)}
        onClose={() => setFeedbackOutfit(null)}
        title={`Rate "${feedbackOutfit?.name || ''}"`}
        description="Your feedback helps personalize future recommendations."
        size="sm"
      >
        <form onSubmit={handleSubmitFeedback} className="space-y-4">
          <div>
            <p className="mb-1.5 text-[length:var(--text-small)] font-medium">
              Feedback Sentiment
            </p>
            <div className="grid grid-cols-2 gap-2">
              {[
                { value: 'like', label: 'Like', Icon: Heart },
                { value: 'dislike', label: 'Dislike', Icon: ThumbsDown },
              ].map(({ value, label, Icon }) => (
                <button
                  key={value}
                  type="button"
                  onClick={() => setFeedbackType(value)}
                  className={[
                    'flex items-center justify-center gap-2 rounded-[var(--radius-input)] border py-2 text-[length:var(--text-small)] font-medium',
                    feedbackType === value
                      ? 'border-[var(--color-primary)] bg-[var(--color-primary)]/10 text-[var(--color-primary)]'
                      : 'border-[var(--color-border-strong)]',
                  ].join(' ')}
                >
                  <Icon size={15} />
                  <span>{label}</span>
                </button>
              ))}
            </div>
          </div>

          <div>
            <label
              htmlFor="feedback-rating"
              className="mb-1.5 block text-[length:var(--text-small)] font-medium"
            >
              Rating ({rating} / 5)
            </label>
            <input
              id="feedback-rating"
              type="range"
              min="1"
              max="5"
              value={rating}
              onChange={(e) => setRating(Number(e.target.value))}
              className="w-full accent-[var(--color-primary)]"
            />
          </div>

          <div>
            <label
              htmlFor="feedback-comments"
              className="mb-1.5 block text-[length:var(--text-small)] font-medium"
            >
              Comments (optional)
            </label>
            <textarea
              id="feedback-comments"
              rows={2}
              value={comments}
              onChange={(e) => setComments(e.target.value)}
              placeholder="What worked or didn't work for you?"
              className="w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface)] px-3 py-2 text-[length:var(--text-small)]"
            />
          </div>

          <div className="flex justify-end gap-2">
            <Button type="button" variant="ghost" onClick={() => setFeedbackOutfit(null)}>
              Cancel
            </Button>
            <Button type="submit" loading={submittingFeedback}>
              Submit Feedback
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}

export default OutfitRecommendation;
