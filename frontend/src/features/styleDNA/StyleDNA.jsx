import { useEffect, useState } from 'react';
import { Check, Palette, Plus, ShieldCheck, Sparkles, Trash2 } from 'lucide-react';
import Badge from '../../components/common/Badge.jsx';
import Button from '../../components/common/Button.jsx';
import Card from '../../components/common/Card.jsx';
import EmptyState from '../../components/common/EmptyState.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import Input from '../../components/common/Input.jsx';
import Loader from '../../components/common/Loader.jsx';
import {
  createBodyAnalysis,
  deleteBodyAnalysis,
  getSelectedAesthetics,
  getStyleDNA,
  listAesthetics,
  listBodyAnalyses,
  saveStyleDNA,
  supportsBodyAnalysis,
  updateBodyAnalysis,
} from './styleDNAApi.js';

const USER_TYPE_OPTIONS = [
  { value: 'student', label: 'Student' },
  { value: 'working_professional', label: 'Working Professional' },
  { value: 'creative', label: 'Creative / Designer' },
  { value: 'everyday_casual', label: 'Everyday Casual' },
  { value: 'frequent_traveler', label: 'Frequent Traveler' },
];

const SUGGESTED_COLORS = [
  'Ivory',
  'Navy',
  'Olive',
  'Charcoal',
  'Terracotta',
  'Beige',
  'Sage Green',
  'Espresso',
  'Midnight Black',
];

function StyleDNA() {
  const [loading, setLoading] = useState(true);
  const [savingDna, setSavingDna] = useState(false);
  const [savingBody, setSavingBody] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const [aestheticsCatalog, setAestheticsCatalog] = useState([]);
  const [userType, setUserType] = useState('');
  const [preferredColors, setPreferredColors] = useState([]);
  const [customColor, setCustomColor] = useState('');
  const [styleDescription, setStyleDescription] = useState('');
  const [selectedAestheticIds, setSelectedAestheticIds] = useState([]);

  const [bodyAnalyses, setBodyAnalyses] = useState([]);
  const [bodyImageUrl, setBodyImageUrl] = useState('');
  const [bodySummaryText, setBodySummaryText] = useState('');
  const [bodyFitFocus, setBodyFitFocus] = useState('');
  const [bodyConsentChecked, setBodyConsentChecked] = useState(false);

  const bodySupported = supportsBodyAnalysis();

  useEffect(() => {
    let active = true;

    async function initStyleDNA() {
      try {
        const [dna, catalog, selected, analyses] = await Promise.all([
          getStyleDNA(),
          listAesthetics({ limit: 100 }),
          getSelectedAesthetics(),
          bodySupported ? listBodyAnalyses({ limit: 20 }) : Promise.resolve({ items: [] }),
        ]);
        if (!active) return;
        setAestheticsCatalog(catalog.items);
        if (dna) {
          setUserType(dna.user_type || '');
          setPreferredColors(
            Array.isArray(dna.preferred_colors) ? dna.preferred_colors : []
          );
          setStyleDescription(dna.style_description || '');
        }
        setSelectedAestheticIds(selected.map((item) => item.id));
        setBodyAnalyses(analyses.items || []);
      } catch (err) {
        if (active) {
          setError(err.message || 'Unable to load your Style DNA profile.');
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    initStyleDNA();
    return () => {
      active = false;
    };
  }, [bodySupported]);

  const toggleColor = (color) => {
    setPreferredColors((prev) => {
      const exists = prev.some((c) => c.toLowerCase() === color.toLowerCase());
      if (exists) {
        return prev.filter((c) => c.toLowerCase() !== color.toLowerCase());
      }
      return [...prev, color];
    });
  };

  const handleAddCustomColor = (e) => {
    e.preventDefault();
    const cleaned = customColor.trim();
    if (!cleaned) return;
    if (!preferredColors.some((c) => c.toLowerCase() === cleaned.toLowerCase())) {
      setPreferredColors((prev) => [...prev, cleaned]);
    }
    setCustomColor('');
  };

  const toggleAesthetic = (id) => {
    setSelectedAestheticIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const handleSaveStyleDna = async (e) => {
    e.preventDefault();
    setSavingDna(true);
    setError('');
    setSuccess('');
    try {
      await saveStyleDNA({
        user_type: userType || null,
        preferred_colors: preferredColors,
        style_description: styleDescription.trim() || null,
        aesthetic_ids: selectedAestheticIds,
      });
      setSuccess('Style DNA and selected aesthetics saved.');
    } catch (err) {
      setError(err.message || 'Failed to save Style DNA.');
    } finally {
      setSavingDna(false);
    }
  };

  const handleCreateBodyAnalysis = async (e) => {
    e.preventDefault();
    if (!bodySupported) return;
    setError('');
    setSuccess('');

    const cleanUrl = bodyImageUrl.trim();
    const cleanSummary = bodySummaryText.trim();
    const cleanFit = bodyFitFocus.trim();

    if (!cleanSummary && !cleanUrl && !cleanFit) {
      setError('Provide proportion notes, fit guidance, or an authorized image URL.');
      return;
    }
    if (cleanUrl && !bodyConsentChecked) {
      setError(
        'Explicit consent confirmation is required when attaching a body analysis image URL.'
      );
      return;
    }

    setSavingBody(true);
    try {
      const created = await createBodyAnalysis({
        image_url: cleanUrl || null,
        proportion_summary: cleanFit ? { silhouette_focus: cleanFit } : null,
        analysis_description: cleanSummary || null,
        user_confirmed: bodyConsentChecked,
        consent_at: bodyConsentChecked ? new Date().toISOString() : null,
      });
      setBodyAnalyses((prev) => [created, ...prev]);
      setBodyImageUrl('');
      setBodySummaryText('');
      setBodyFitFocus('');
      setBodyConsentChecked(false);
      setSuccess('Consent-based body profile record saved.');
    } catch (err) {
      setError(err.message || 'Failed to save body analysis record.');
    } finally {
      setSavingBody(false);
    }
  };

  const handleToggleConfirmBody = async (record) => {
    setError('');
    try {
      const updated = await updateBodyAnalysis(record.id, {
        user_confirmed: !record.user_confirmed,
      });
      setBodyAnalyses((prev) =>
        prev.map((item) => (item.id === record.id ? updated : item))
      );
    } catch (err) {
      setError(err.message || 'Failed to update confirmation status.');
    }
  };

  const handleDeleteBody = async (analysisId) => {
    setError('');
    try {
      await deleteBodyAnalysis(analysisId);
      setBodyAnalyses((prev) => prev.filter((item) => item.id !== analysisId));
      setSuccess('Body analysis record deleted.');
    } catch (err) {
      setError(err.message || 'Failed to delete body analysis record.');
    }
  };

  if (loading) {
    return (
      <div className="space-y-4">
        <Loader mode="section" message="Loading your Style DNA profile..." />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.08em] text-[var(--color-primary)]">
            Personal Identity
          </p>
          <h1 className="font-heading text-[length:var(--text-h2)] font-semibold text-[var(--color-text-primary)]">
            Style DNA &amp; Aesthetics
          </h1>
          <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
            Define your everyday persona, color palette, fashion aesthetics, and optional
            consent-based proportion notes.
          </p>
        </div>
        <Badge variant="neutral" icon={<Sparkles size={13} />}>
          {selectedAestheticIds.length} aesthetics selected
        </Badge>
      </div>

      {error && (
        <ErrorMessage
          variant="error"
          title="Could not complete request"
          message={error}
          onDismiss={() => setError('')}
        />
      )}
      {success && (
        <ErrorMessage
          variant="success"
          title="Saved"
          message={success}
          onDismiss={() => setSuccess('')}
        />
      )}

      <form onSubmit={handleSaveStyleDna} className="space-y-6">
        <Card>
          <div className="mb-4 flex items-center gap-2">
            <Palette size={18} className="text-[var(--color-primary)]" />
            <h2 className="font-heading text-[length:var(--text-h3)] font-semibold">
              Persona &amp; Style Statement
            </h2>
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            <div>
              <label
                htmlFor="style-user-type"
                className="mb-1.5 block text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]"
              >
                Lifestyle / Style Persona
              </label>
              <select
                id="style-user-type"
                value={userType}
                onChange={(e) => setUserType(e.target.value)}
                className="h-10 w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface)] px-3 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:border-[var(--color-primary)] focus:outline-none"
              >
                <option value="">Select a lifestyle persona</option>
                {USER_TYPE_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label
                htmlFor="style-description"
                className="mb-1.5 block text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]"
              >
                Style Description
              </label>
              <textarea
                id="style-description"
                rows={3}
                value={styleDescription}
                onChange={(e) => setStyleDescription(e.target.value)}
                placeholder="e.g., Clean minimalist tailoring with breathable fabrics and neutral tones."
                className="w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface)] px-3 py-2 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:border-[var(--color-primary)] focus:outline-none"
              />
            </div>
          </div>

          <div className="mt-5">
            <p className="mb-2 text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
              Preferred Color Palette ({preferredColors.length})
            </p>
            <div className="flex flex-wrap gap-2">
              {Array.from(new Set([...SUGGESTED_COLORS, ...preferredColors])).map(
                (color) => {
                  const selected = preferredColors.some(
                    (c) => c.toLowerCase() === color.toLowerCase()
                  );
                  return (
                    <button
                      key={color}
                      type="button"
                      onClick={() => toggleColor(color)}
                      className={[
                        'inline-flex items-center gap-1.5 rounded-[var(--radius-btn)] border px-3 py-1.5 text-[length:var(--text-caption)] font-medium transition-colors',
                        selected
                          ? 'border-[var(--color-primary)] bg-[var(--color-primary)] text-[var(--color-text-on-primary)]'
                          : 'border-[var(--color-border-strong)] bg-[var(--color-surface)] text-[var(--color-text-primary)] hover:bg-[var(--color-accent)]',
                      ].join(' ')}
                    >
                      {selected && <Check size={12} />}
                      <span>{color}</span>
                    </button>
                  );
                }
              )}
            </div>

            <div className="mt-3 flex max-w-sm gap-2">
              <Input
                id="custom-color-input"
                placeholder="Add custom color (e.g., Camel)"
                value={customColor}
                onChange={(e) => setCustomColor(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') {
                    handleAddCustomColor(e);
                  }
                }}
              />
              <Button
                type="button"
                variant="outline"
                onClick={handleAddCustomColor}
                leftIcon={<Plus size={15} />}
              >
                Add
              </Button>
            </div>
          </div>
        </Card>

        <Card>
          <h2 className="font-heading text-[length:var(--text-h3)] font-semibold">
            Fashion Aesthetics
          </h2>
          <p className="mt-1 text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
            Choose the aesthetics that guide outfit recommendations and assistant advice.
          </p>

          {aestheticsCatalog.length === 0 ? (
            <div className="mt-4">
              <EmptyState
                title="No aesthetics catalog loaded"
                description="No aesthetic presets were returned by the backend catalog."
              />
            </div>
          ) : (
            <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {aestheticsCatalog.map((aesthetic) => {
                const active = selectedAestheticIds.includes(aesthetic.id);
                return (
                  <button
                    key={aesthetic.id}
                    type="button"
                    onClick={() => toggleAesthetic(aesthetic.id)}
                    className={[
                      'flex flex-col items-start rounded-[var(--radius-card)] border p-4 text-left transition-all',
                      active
                        ? 'border-[var(--color-primary)] bg-[var(--color-primary)]/8 ring-1 ring-[var(--color-primary)]'
                        : 'border-[var(--color-border)] bg-[var(--color-surface)] hover:border-[var(--color-border-strong)]',
                    ].join(' ')}
                  >
                    <div className="flex w-full items-center justify-between gap-2">
                      <span className="font-semibold text-[var(--color-text-primary)]">
                        {aesthetic.name}
                      </span>
                      {active && (
                        <Badge variant="primary" size="sm">
                          Selected
                        </Badge>
                      )}
                    </div>
                    {aesthetic.description && (
                      <p className="mt-1.5 text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
                        {aesthetic.description}
                      </p>
                    )}
                  </button>
                );
              })}
            </div>
          )}

          <div className="mt-5 flex justify-end">
            <Button type="submit" loading={savingDna}>
              Save Style DNA
            </Button>
          </div>
        </Card>
      </form>

      <Card>
        <div className="mb-3 flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <ShieldCheck size={18} className="text-[var(--color-primary)]" />
            <h2 className="font-heading text-[length:var(--text-h3)] font-semibold">
              Optional Proportion &amp; Body Analysis
            </h2>
          </div>
          <Badge variant={bodySupported ? 'info' : 'warning'}>
            {bodySupported ? 'Consent-Gated' : 'Production Backend Only'}
          </Badge>
        </div>

        {!bodySupported ? (
          <ErrorMessage
            variant="info"
            title="Available on production backend"
            message="Standalone mock mode does not store body analysis records. Switch to the FastAPI production backend to manage consent-gated proportion profiles."
          />
        ) : (
          <div className="space-y-5">
            <form onSubmit={handleCreateBodyAnalysis} className="grid gap-4 md:grid-cols-2">
              <Input
                id="body-fit-focus"
                label="Proportion / Silhouette Note"
                placeholder="e.g., High-waisted trousers elongate legs"
                value={bodyFitFocus}
                onChange={(e) => setBodyFitFocus(e.target.value)}
              />
              <Input
                id="body-image-url"
                label="Authorized Image URL (Optional)"
                placeholder="https://res.cloudinary.com/..."
                value={bodyImageUrl}
                onChange={(e) => setBodyImageUrl(e.target.value)}
                helperText="Requires explicit consent checkbox below."
              />
              <div className="md:col-span-2">
                <label
                  htmlFor="body-analysis-desc"
                  className="mb-1.5 block text-[length:var(--text-small)] font-medium"
                >
                  Styling &amp; Proportion Notes
                </label>
                <textarea
                  id="body-analysis-desc"
                  rows={2}
                  value={bodySummaryText}
                  onChange={(e) => setBodySummaryText(e.target.value)}
                  placeholder="Optional fit guidance you approve for your personal stylist context."
                  className="w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface)] px-3 py-2 text-[length:var(--text-small)]"
                />
              </div>
              <div className="flex items-center gap-2 md:col-span-2">
                <input
                  id="body-consent-checkbox"
                  type="checkbox"
                  checked={bodyConsentChecked}
                  onChange={(e) => setBodyConsentChecked(e.target.checked)}
                  className="h-4 w-4 accent-[var(--color-primary)]"
                />
                <label
                  htmlFor="body-consent-checkbox"
                  className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]"
                >
                  I explicitly consent to saving this proportion note for my private styling
                  context and confirm its accuracy.
                </label>
              </div>
              <div className="md:col-span-2 flex justify-end">
                <Button type="submit" variant="secondary" loading={savingBody}>
                  Add Proportion Record
                </Button>
              </div>
            </form>

            {bodyAnalyses.length === 0 ? (
              <EmptyState
                title="No body proportion records"
                description="Proportion profiles are strictly optional and only created with your confirmation."
              />
            ) : (
              <div className="space-y-2.5">
                {bodyAnalyses.map((record) => (
                  <div
                    key={record.id}
                    className="flex flex-col justify-between gap-3 rounded-[var(--radius-card)] border border-[var(--color-border)] p-3.5 sm:flex-row sm:items-center"
                  >
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <Badge variant={record.user_confirmed ? 'success' : 'warning'}>
                          {record.user_confirmed ? 'User Confirmed' : 'Unconfirmed'}
                        </Badge>
                        {record.proportion_summary?.silhouette_focus && (
                          <span className="text-[length:var(--text-small)] font-medium">
                            {record.proportion_summary.silhouette_focus}
                          </span>
                        )}
                      </div>
                      {record.analysis_description && (
                        <p className="text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
                          {record.analysis_description}
                        </p>
                      )}
                    </div>
                    <div className="flex items-center gap-2">
                      <Button
                        type="button"
                        size="sm"
                        variant="outline"
                        onClick={() => handleToggleConfirmBody(record)}
                      >
                        {record.user_confirmed ? 'Mark Unconfirmed' : 'Confirm'}
                      </Button>
                      <Button
                        type="button"
                        size="sm"
                        variant="ghost"
                        onClick={() => handleDeleteBody(record.id)}
                        leftIcon={<Trash2 size={14} />}
                      >
                        Delete
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </Card>
    </div>
  );
}

export default StyleDNA;
