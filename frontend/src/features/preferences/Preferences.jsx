import { useEffect, useState } from 'react';
import { Check, Coins, Plus, SlidersHorizontal, Tag } from 'lucide-react';
import Badge from '../../components/common/Badge.jsx';
import Button from '../../components/common/Button.jsx';
import Card from '../../components/common/Card.jsx';
import EmptyState from '../../components/common/EmptyState.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import Input from '../../components/common/Input.jsx';
import Loader from '../../components/common/Loader.jsx';
import { isMockApiMode } from '../../services/api.js';
import {
  formatCurrencyValue,
  fromMinorUnits,
  getPreferences,
  getPreferredBrands,
  listBrands,
  savePreferences,
  toMinorUnits,
} from './preferencesApi.js';

const SUGGESTED_FABRICS = [
  'Cotton',
  'Linen',
  'Merino Wool',
  'Silk',
  'Denim',
  'Tencel',
  'Cashmere',
  'Modal',
];

const FIT_OPTIONS = [
  { value: 'slim', label: 'Slim Fit' },
  { value: 'tailored', label: 'Tailored' },
  { value: 'regular', label: 'Regular Fit' },
  { value: 'relaxed', label: 'Relaxed Fit' },
  { value: 'oversized', label: 'Oversized' },
];

const COMFORT_FLAGS = [
  { key: 'breathable', label: 'Prioritize breathable weaves' },
  { key: 'stretch', label: 'Prefer slight stretch for movement' },
  { key: 'low_maintenance', label: 'Low-wrinkle / easy care' },
  { key: 'layer_friendly', label: 'Easy indoor-to-outdoor layering' },
];

function Preferences() {
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const [brandsCatalog, setBrandsCatalog] = useState([]);
  const [brandSearch, setBrandSearch] = useState('');
  const [selectedBrandIds, setSelectedBrandIds] = useState([]);

  const [preferredFabrics, setPreferredFabrics] = useState([]);
  const [customFabric, setCustomFabric] = useState('');
  const [preferredFit, setPreferredFit] = useState('');
  const [comfortPrefs, setComfortPrefs] = useState({});
  const [comfortNotes, setComfortNotes] = useState('');
  const [budgetMinMajor, setBudgetMinMajor] = useState('');
  const [budgetMaxMajor, setBudgetMaxMajor] = useState('');
  const [currency, setCurrency] = useState('INR');

  useEffect(() => {
    let active = true;

    async function initPreferences() {
      try {
        const [prefs, catalog, preferredBrands] = await Promise.all([
          getPreferences(),
          listBrands({ limit: 100 }),
          getPreferredBrands(),
        ]);
        if (!active) return;

        setBrandsCatalog(catalog.items);
        if (prefs) {
          setPreferredFabrics(
            Array.isArray(prefs.preferred_fabrics) ? prefs.preferred_fabrics : []
          );
          setPreferredFit(prefs.preferred_fit || '');
          const rawComfort =
            prefs.comfort_preferences && typeof prefs.comfort_preferences === 'object'
              ? prefs.comfort_preferences
              : {};
          setComfortPrefs(rawComfort);
          setComfortNotes(typeof rawComfort.notes === 'string' ? rawComfort.notes : '');
          setBudgetMinMajor(fromMinorUnits(prefs.budget_min));
          setBudgetMaxMajor(fromMinorUnits(prefs.budget_max));
          setCurrency((prefs.currency || 'INR').toUpperCase());
        }
        setSelectedBrandIds(preferredBrands.map((brand) => brand.id));
      } catch (err) {
        if (active) {
          setError(err.message || 'Unable to load your fashion preferences.');
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    initPreferences();
    return () => {
      active = false;
    };
  }, []);

  const toggleFabric = (fabric) => {
    setPreferredFabrics((prev) => {
      const exists = prev.some((f) => f.toLowerCase() === fabric.toLowerCase());
      if (exists) {
        return prev.filter((f) => f.toLowerCase() !== fabric.toLowerCase());
      }
      return [...prev, fabric];
    });
  };

  const handleAddFabric = (e) => {
    e.preventDefault();
    const cleaned = customFabric.trim();
    if (!cleaned) return;
    if (!preferredFabrics.some((f) => f.toLowerCase() === cleaned.toLowerCase())) {
      setPreferredFabrics((prev) => [...prev, cleaned]);
    }
    setCustomFabric('');
  };

  const toggleBrand = (brandId) => {
    setSelectedBrandIds((prev) =>
      prev.includes(brandId)
        ? prev.filter((id) => id !== brandId)
        : [...prev, brandId]
    );
  };

  const toggleComfortFlag = (key) => {
    setComfortPrefs((prev) => ({
      ...prev,
      [key]: !prev[key],
    }));
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setError('');
    setSuccess('');

    const minMinor = toMinorUnits(budgetMinMajor);
    const maxMinor = toMinorUnits(budgetMaxMajor);
    if (
      budgetMinMajor !== '' &&
      (minMinor === null || Number.isNaN(Number(budgetMinMajor)))
    ) {
      setError('Minimum budget must be a non-negative number.');
      return;
    }
    if (
      budgetMaxMajor !== '' &&
      (maxMinor === null || Number.isNaN(Number(budgetMaxMajor)))
    ) {
      setError('Maximum budget must be a non-negative number.');
      return;
    }
    if (minMinor !== null && maxMinor !== null && maxMinor < minMinor) {
      setError('Maximum budget must be greater than or equal to minimum budget.');
      return;
    }

    const cleanComfort = { ...comfortPrefs };
    if (comfortNotes.trim()) {
      cleanComfort.notes = comfortNotes.trim();
    } else {
      delete cleanComfort.notes;
    }

    setSaving(true);
    try {
      await savePreferences({
        preferred_fabrics: preferredFabrics,
        preferred_fit: preferredFit || null,
        comfort_preferences: cleanComfort,
        budget_min: minMinor,
        budget_max: maxMinor,
        currency,
        brand_ids: selectedBrandIds,
      });
      setSuccess('Preferences and favorite brands saved.');
    } catch (err) {
      setError(err.message || 'Failed to save preferences.');
    } finally {
      setSaving(false);
    }
  };

  const filteredBrands = brandsCatalog.filter((brand) =>
    brand.name.toLowerCase().includes(brandSearch.trim().toLowerCase())
  );

  if (loading) {
    return <Loader mode="section" message="Loading wardrobe preferences..." />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.08em] text-[var(--color-primary)]">
            Wardrobe Calibration
          </p>
          <h1 className="font-heading text-[length:var(--text-h2)] font-semibold text-[var(--color-text-primary)]">
            Brands, Fabrics &amp; Budget
          </h1>
          <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
            Customize materials, fit silhouette, comfort priorities, and spending range.
          </p>
        </div>
        <Badge variant="neutral">
          {selectedBrandIds.length} favorite brands
        </Badge>
      </div>

      {error && (
        <ErrorMessage
          variant="error"
          title="Could not save preferences"
          message={error}
          onDismiss={() => setError('')}
        />
      )}
      {success && (
        <ErrorMessage
          variant="success"
          title="Preferences updated"
          message={success}
          onDismiss={() => setSuccess('')}
        />
      )}

      <form onSubmit={handleSave} className="space-y-6">
        <Card>
          <div className="mb-4 flex items-center gap-2">
            <SlidersHorizontal size={18} className="text-[var(--color-primary)]" />
            <h2 className="font-heading text-[length:var(--text-h3)] font-semibold">
              Fabrics, Fit &amp; Comfort
            </h2>
          </div>

          <div className="space-y-5">
            <div>
              <p className="mb-2 text-[length:var(--text-small)] font-medium">
                Preferred Fabrics ({preferredFabrics.length})
              </p>
              <div className="flex flex-wrap gap-2">
                {Array.from(
                  new Set([...SUGGESTED_FABRICS, ...preferredFabrics])
                ).map((fabric) => {
                  const selected = preferredFabrics.some(
                    (item) => item.toLowerCase() === fabric.toLowerCase()
                  );
                  return (
                    <button
                      key={fabric}
                      type="button"
                      onClick={() => toggleFabric(fabric)}
                      className={[
                        'inline-flex items-center gap-1.5 rounded-[var(--radius-btn)] border px-3 py-1.5 text-[length:var(--text-caption)] font-medium transition-colors',
                        selected
                          ? 'border-[var(--color-primary)] bg-[var(--color-primary)] text-[var(--color-text-on-primary)]'
                          : 'border-[var(--color-border-strong)] bg-[var(--color-surface)] hover:bg-[var(--color-accent)]',
                      ].join(' ')}
                    >
                      {selected && <Check size={12} />}
                      <span>{fabric}</span>
                    </button>
                  );
                })}
              </div>

              <div className="mt-3 flex max-w-sm gap-2">
                <Input
                  id="custom-fabric-input"
                  placeholder="Add fabric (e.g., Khadi)"
                  value={customFabric}
                  onChange={(e) => setCustomFabric(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') {
                      handleAddFabric(e);
                    }
                  }}
                />
                <Button
                  type="button"
                  variant="outline"
                  onClick={handleAddFabric}
                  leftIcon={<Plus size={15} />}
                >
                  Add
                </Button>
              </div>
            </div>

            <div className="grid gap-4 md:grid-cols-2">
              <div>
                <label
                  htmlFor="preferred-fit"
                  className="mb-1.5 block text-[length:var(--text-small)] font-medium"
                >
                  Preferred Fit
                </label>
                <select
                  id="preferred-fit"
                  value={preferredFit}
                  onChange={(e) => setPreferredFit(e.target.value)}
                  className="h-10 w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface)] px-3 text-[length:var(--text-small)]"
                >
                  <option value="">No specific preference</option>
                  {FIT_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>

              <Input
                id="comfort-notes"
                label="Additional Comfort Notes"
                placeholder="e.g., Avoid itchy wool collars"
                value={comfortNotes}
                onChange={(e) => setComfortNotes(e.target.value)}
              />
            </div>

            <div className="grid gap-2 sm:grid-cols-2">
              {COMFORT_FLAGS.map((flag) => (
                <label
                  key={flag.key}
                  className="flex cursor-pointer items-center gap-2.5 rounded-[var(--radius-input)] border border-[var(--color-border)] px-3 py-2.5 text-[length:var(--text-small)] hover:bg-[var(--color-accent)]"
                >
                  <input
                    type="checkbox"
                    checked={Boolean(comfortPrefs[flag.key])}
                    onChange={() => toggleComfortFlag(flag.key)}
                    className="h-4 w-4 accent-[var(--color-primary)]"
                  />
                  <span>{flag.label}</span>
                </label>
              ))}
            </div>
          </div>
        </Card>

        <Card>
          <div className="mb-4 flex items-center gap-2">
            <Coins size={18} className="text-[var(--color-primary)]" />
            <h2 className="font-heading text-[length:var(--text-h3)] font-semibold">
              Budget Range
            </h2>
          </div>

          <div className="grid gap-4 sm:grid-cols-3">
            <div>
              <label
                htmlFor="budget-currency"
                className="mb-1.5 block text-[length:var(--text-small)] font-medium"
              >
                Currency
              </label>
              <select
                id="budget-currency"
                value={currency}
                onChange={(e) => setCurrency(e.target.value)}
                className="h-10 w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface)] px-3 text-[length:var(--text-small)]"
              >
                <option value="INR">INR (Indian Rupee)</option>
                <option value="USD">USD (US Dollar)</option>
                <option value="EUR">EUR (Euro)</option>
                <option value="GBP">GBP (British Pound)</option>
              </select>
            </div>

            <Input
              id="budget-min"
              type="number"
              min="0"
              step="1"
              label={`Minimum (${currency})`}
              placeholder="e.g., 1000"
              value={budgetMinMajor}
              onChange={(e) => setBudgetMinMajor(e.target.value)}
              helperText={
                !isMockApiMode() && budgetMinMajor !== ''
                  ? `Stored as ${toMinorUnits(budgetMinMajor)} minor units`
                  : ''
              }
            />

            <Input
              id="budget-max"
              type="number"
              min="0"
              step="1"
              label={`Maximum (${currency})`}
              placeholder="e.g., 6000"
              value={budgetMaxMajor}
              onChange={(e) => setBudgetMaxMajor(e.target.value)}
              helperText={
                budgetMaxMajor !== ''
                  ? formatCurrencyValue(toMinorUnits(budgetMaxMajor), currency)
                  : ''
              }
            />
          </div>
        </Card>

        <Card>
          <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-center gap-2">
              <Tag size={18} className="text-[var(--color-primary)]" />
              <h2 className="font-heading text-[length:var(--text-h3)] font-semibold">
                Preferred Brands
              </h2>
            </div>
            <div className="w-full sm:w-64">
              <Input
                id="brand-search"
                placeholder="Filter brands..."
                value={brandSearch}
                onChange={(e) => setBrandSearch(e.target.value)}
              />
            </div>
          </div>

          {filteredBrands.length === 0 ? (
            <EmptyState
              title="No matching brands"
              description="Try clearing your search filter or check the backend brand catalog."
            />
          ) : (
            <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
              {filteredBrands.map((brand) => {
                const selected = selectedBrandIds.includes(brand.id);
                return (
                  <button
                    key={brand.id}
                    type="button"
                    onClick={() => toggleBrand(brand.id)}
                    className={[
                      'flex items-center justify-between rounded-[var(--radius-input)] border px-3.5 py-2.5 text-left text-[length:var(--text-small)] transition-colors',
                      selected
                        ? 'border-[var(--color-primary)] bg-[var(--color-primary)]/10 font-medium text-[var(--color-text-primary)]'
                        : 'border-[var(--color-border)] bg-[var(--color-surface)] hover:border-[var(--color-border-strong)]',
                    ].join(' ')}
                  >
                    <span>{brand.name}</span>
                    {selected && <Check size={15} className="text-[var(--color-primary)]" />}
                  </button>
                );
              })}
            </div>
          )}

          <div className="mt-5 flex justify-end">
            <Button type="submit" loading={saving}>
              Save Preferences
            </Button>
          </div>
        </Card>
      </form>
    </div>
  );
}

export default Preferences;
