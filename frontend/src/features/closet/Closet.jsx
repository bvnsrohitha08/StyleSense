import { useEffect, useState } from 'react';
import { Pencil, Plus, Search, Shirt, Sparkles, Trash2 } from 'lucide-react';
import Badge from '../../components/common/Badge.jsx';
import Button from '../../components/common/Button.jsx';
import Card from '../../components/common/Card.jsx';
import EmptyState from '../../components/common/EmptyState.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import Input from '../../components/common/Input.jsx';
import Loader from '../../components/common/Loader.jsx';
import Modal from '../../components/common/Modal.jsx';
import {
  analyzeClosetItemImage,
  createClosetItem,
  deleteClosetItem,
  listClosetItems,
  supportsGarmentVisionAnalysis,
  updateClosetItem,
} from './closetApi.js';

const CATEGORY_OPTIONS = ['top', 'bottom', 'outerwear', 'shoes', 'dress', 'accessory'];

const EMPTY_FORM = {
  name: '',
  category: 'top',
  subcategory: '',
  color: '',
  fabric: '',
  size: '',
  image_url: '',
  tagsInput: '',
  ai_description: '',
};

function Closet() {
  const [loading, setLoading] = useState(true);
  const [items, setItems] = useState([]);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const [searchFilter, setSearchFilter] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');
  const [colorFilter, setColorFilter] = useState('');

  const [isFormOpen, setIsFormOpen] = useState(false);
  const [editingItem, setEditingItem] = useState(null);
  const [formState, setFormState] = useState(EMPTY_FORM);
  const [savingItem, setSavingItem] = useState(false);

  const [visionItem, setVisionItem] = useState(null);
  const [visionPrompt, setVisionPrompt] = useState(
    'Describe garment category, colors, fabric texture, and styling versatility.'
  );
  const [visionImageOverride, setVisionImageOverride] = useState('');
  const [saveVisionDesc, setSaveVisionDesc] = useState(true);
  const [analyzingVision, setAnalyzingVision] = useState(false);
  const [visionResult, setVisionResult] = useState(null);

  const visionSupported = supportsGarmentVisionAnalysis();

  const fetchItems = async (overrides = {}) => {
    setLoading(true);
    setError('');
    try {
      const response = await listClosetItems({
        search: overrides.search ?? searchFilter,
        category: overrides.category ?? categoryFilter,
        color: overrides.color ?? colorFilter,
        limit: 100,
      });
      setItems(response.items);
    } catch (err) {
      setError(err.message || 'Unable to load your wardrobe.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    let active = true;

    async function initCloset() {
      try {
        const response = await listClosetItems({ limit: 100 });
        if (active) {
          setItems(response.items);
        }
      } catch (err) {
        if (active) {
          setError(err.message || 'Unable to load your wardrobe.');
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    initCloset();
    return () => {
      active = false;
    };
  }, []);

  const openCreateModal = () => {
    setEditingItem(null);
    setFormState(EMPTY_FORM);
    setIsFormOpen(true);
  };

  const openEditModal = (item) => {
    setEditingItem(item);
    setFormState({
      name: item.name || '',
      category: item.category || 'top',
      subcategory: item.subcategory || '',
      color: item.color || '',
      fabric: item.fabric || '',
      size: item.size || '',
      image_url: item.image_url || '',
      tagsInput: Array.isArray(item.tags) ? item.tags.join(', ') : '',
      ai_description: item.ai_description || '',
    });
    setIsFormOpen(true);
  };

  const openVisionModal = (item) => {
    setVisionItem(item);
    setVisionImageOverride(item.image_url || '');
    setVisionResult(null);
    setSaveVisionDesc(true);
  };

  const handleSaveItem = async (e) => {
    e.preventDefault();
    if (!formState.name.trim()) {
      setError('Garment name is required.');
      return;
    }

    const tags = formState.tagsInput
      .split(',')
      .map((tag) => tag.trim())
      .filter(Boolean);

    const payload = {
      name: formState.name.trim(),
      category: formState.category,
      subcategory: formState.subcategory.trim() || null,
      color: formState.color.trim() || null,
      fabric: formState.fabric.trim() || null,
      size: formState.size.trim() || null,
      image_url: formState.image_url.trim() || null,
      ai_description: formState.ai_description.trim() || null,
      tags,
    };

    setSavingItem(true);
    setError('');
    setSuccess('');
    try {
      if (editingItem) {
        const updated = await updateClosetItem(editingItem.id, payload);
        setItems((prev) =>
          prev.map((item) => (item.id === editingItem.id ? updated : item))
        );
        setSuccess(`Updated "${updated.name}".`);
      } else {
        const created = await createClosetItem(payload);
        setItems((prev) => [created, ...prev]);
        setSuccess(`Added "${created.name}" to your closet.`);
      }
      setIsFormOpen(false);
    } catch (err) {
      setError(err.message || 'Failed to save garment.');
    } finally {
      setSavingItem(false);
    }
  };

  const handleDeleteItem = async (item) => {
    setError('');
    setSuccess('');
    try {
      await deleteClosetItem(item.id);
      setItems((prev) => prev.filter((entry) => entry.id !== item.id));
      setSuccess(`Removed "${item.name}" from your closet.`);
    } catch (err) {
      setError(err.message || 'Failed to remove item.');
    }
  };

  const handleRunVisionAnalysis = async (e) => {
    e.preventDefault();
    if (!visionItem) return;
    setAnalyzingVision(true);
    setError('');
    try {
      const result = await analyzeClosetItemImage(visionItem.id, {
        prompt: visionPrompt.trim(),
        image_url: visionImageOverride.trim() || null,
        save_description: saveVisionDesc,
      });
      setVisionResult(result);
      if (result.saved_to_item) {
        setItems((prev) =>
          prev.map((entry) =>
            entry.id === visionItem.id
              ? { ...entry, ai_description: result.description }
              : entry
          )
        );
      }
    } catch (err) {
      setError(err.message || 'Vision analysis could not be completed.');
    } finally {
      setAnalyzingVision(false);
    }
  };

  const handleApplyFilters = (e) => {
    e.preventDefault();
    fetchItems();
  };

  const handleResetFilters = () => {
    setSearchFilter('');
    setCategoryFilter('');
    setColorFilter('');
    fetchItems({ search: '', category: '', color: '' });
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.08em] text-[var(--color-primary)]">
            Digital Wardrobe
          </p>
          <h1 className="font-heading text-[length:var(--text-h2)] font-semibold">
            My Closet
          </h1>
          <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
            Catalog garments you own so outfit recommendations stay grounded in your real
            wardrobe.
          </p>
        </div>
        <Button onClick={openCreateModal} leftIcon={<Plus size={16} />}>
          Add Garment
        </Button>
      </div>

      {error && (
        <ErrorMessage
          variant="error"
          title="Wardrobe action failed"
          message={error}
          onDismiss={() => setError('')}
        />
      )}
      {success && (
        <ErrorMessage
          variant="success"
          title="Wardrobe updated"
          message={success}
          onDismiss={() => setSuccess('')}
        />
      )}

      <Card padding="sm">
        <form
          onSubmit={handleApplyFilters}
          className="grid gap-3 md:grid-cols-4 md:items-end"
        >
          <Input
            id="closet-search"
            label="Search"
            placeholder="Search name, fabric..."
            value={searchFilter}
            onChange={(e) => setSearchFilter(e.target.value)}
            leftIcon={<Search size={15} />}
          />
          <div>
            <label
              htmlFor="closet-category-filter"
              className="mb-1.5 block text-[length:var(--text-small)] font-medium"
            >
              Category
            </label>
            <select
              id="closet-category-filter"
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              className="h-10 w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface)] px-3 text-[length:var(--text-small)]"
            >
              <option value="">All categories</option>
              {CATEGORY_OPTIONS.map((cat) => (
                <option key={cat} value={cat}>
                  {cat.charAt(0).toUpperCase() + cat.slice(1)}
                </option>
              ))}
            </select>
          </div>
          <Input
            id="closet-color-filter"
            label="Color"
            placeholder="e.g., Navy"
            value={colorFilter}
            onChange={(e) => setColorFilter(e.target.value)}
          />
          <div className="flex gap-2">
            <Button type="submit" variant="secondary">
              Filter
            </Button>
            <Button type="button" variant="ghost" onClick={handleResetFilters}>
              Reset
            </Button>
          </div>
        </form>
      </Card>

      {loading ? (
        <Loader mode="section" message="Loading your digital closet..." />
      ) : items.length === 0 ? (
        <Card>
          <EmptyState
            icon={<Shirt size={24} />}
            title="No garments in your closet yet"
            description="Add at least a top and bottom (or dress/outerwear) to unlock outfit generation."
            primaryAction={{
              label: 'Add First Garment',
              onClick: openCreateModal,
              icon: <Plus size={15} />,
            }}
          />
        </Card>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {items.map((item) => (
            <Card key={item.id} className="flex flex-col justify-between gap-4">
              <div className="space-y-3">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h2 className="font-semibold text-[var(--color-text-primary)]">
                      {item.name}
                    </h2>
                    <p className="text-[length:var(--text-caption)] capitalize text-[var(--color-text-secondary)]">
                      {item.category}
                      {item.subcategory ? ` / ${item.subcategory}` : ''}
                    </p>
                  </div>
                  {item.color && <Badge variant="neutral">{item.color}</Badge>}
                </div>

                {item.image_url && item.image_url.startsWith('https://') && (
                  <img
                    src={item.image_url}
                    alt={item.name}
                    className="h-40 w-full rounded-[var(--radius-input)] border border-[var(--color-border)] object-cover"
                  />
                )}

                <div className="flex flex-wrap gap-1.5 text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
                  {item.fabric && <span>Fabric: {item.fabric}</span>}
                  {item.fabric && item.size && <span>•</span>}
                  {item.size && <span>Size: {item.size}</span>}
                </div>

                {Array.isArray(item.tags) && item.tags.length > 0 && (
                  <div className="flex flex-wrap gap-1.5">
                    {item.tags.map((tag) => (
                      <Badge key={tag} variant="info" size="sm">
                        {tag}
                      </Badge>
                    ))}
                  </div>
                )}

                {item.ai_description && (
                  <p className="rounded-[var(--radius-input)] bg-[var(--color-bg)] p-2.5 text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
                    {item.ai_description}
                  </p>
                )}
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[var(--color-border)] pt-3">
                <div className="flex gap-1.5">
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    onClick={() => openEditModal(item)}
                    leftIcon={<Pencil size={13} />}
                  >
                    Edit
                  </Button>
                  {visionSupported && (
                    <Button
                      type="button"
                      size="sm"
                      variant="secondary"
                      onClick={() => openVisionModal(item)}
                      leftIcon={<Sparkles size={13} />}
                    >
                      Analyze Image
                    </Button>
                  )}
                </div>
                <Button
                  type="button"
                  size="sm"
                  variant="ghost"
                  onClick={() => handleDeleteItem(item)}
                  leftIcon={<Trash2 size={13} />}
                >
                  Remove
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}

      <Modal
        isOpen={isFormOpen}
        onClose={() => setIsFormOpen(false)}
        title={editingItem ? 'Edit Wardrobe Item' : 'Add Wardrobe Item'}
        description="Save details about your garment for accurate outfit pairing."
        size="md"
      >
        <form onSubmit={handleSaveItem} className="space-y-4">
          <Input
            id="garment-name"
            label="Garment Name"
            required
            placeholder="e.g., Ivory Linen Relaxed Shirt"
            value={formState.name}
            onChange={(e) => setFormState((prev) => ({ ...prev, name: e.target.value }))}
          />
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label
                htmlFor="garment-category"
                className="mb-1.5 block text-[length:var(--text-small)] font-medium"
              >
                Category
              </label>
              <select
                id="garment-category"
                value={formState.category}
                onChange={(e) =>
                  setFormState((prev) => ({ ...prev, category: e.target.value }))
                }
                className="h-10 w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface)] px-3 text-[length:var(--text-small)]"
              >
                {CATEGORY_OPTIONS.map((cat) => (
                  <option key={cat} value={cat}>
                    {cat.charAt(0).toUpperCase() + cat.slice(1)}
                  </option>
                ))}
              </select>
            </div>
            <Input
              id="garment-subcategory"
              label="Subcategory"
              placeholder="e.g., Oxford shirt"
              value={formState.subcategory}
              onChange={(e) =>
                setFormState((prev) => ({ ...prev, subcategory: e.target.value }))
              }
            />
            <Input
              id="garment-color"
              label="Color"
              placeholder="e.g., Ivory"
              value={formState.color}
              onChange={(e) =>
                setFormState((prev) => ({ ...prev, color: e.target.value }))
              }
            />
            <Input
              id="garment-fabric"
              label="Fabric"
              placeholder="e.g., Linen"
              value={formState.fabric}
              onChange={(e) =>
                setFormState((prev) => ({ ...prev, fabric: e.target.value }))
              }
            />
            <Input
              id="garment-size"
              label="Size"
              placeholder="e.g., M"
              value={formState.size}
              onChange={(e) => setFormState((prev) => ({ ...prev, size: e.target.value }))}
            />
            <Input
              id="garment-tags"
              label="Tags (comma-separated)"
              placeholder="casual, summer, office"
              value={formState.tagsInput}
              onChange={(e) =>
                setFormState((prev) => ({ ...prev, tagsInput: e.target.value }))
              }
            />
          </div>
          <Input
            id="garment-image-url"
            label="Authorized Image URL (HTTPS or Cloudinary)"
            placeholder="https://res.cloudinary.com/..."
            value={formState.image_url}
            onChange={(e) =>
              setFormState((prev) => ({ ...prev, image_url: e.target.value }))
            }
          />
          <div>
            <label
              htmlFor="garment-notes"
              className="mb-1.5 block text-[length:var(--text-small)] font-medium"
            >
              Styling / AI Description
            </label>
            <textarea
              id="garment-notes"
              rows={2}
              value={formState.ai_description}
              onChange={(e) =>
                setFormState((prev) => ({ ...prev, ai_description: e.target.value }))
              }
              className="w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface)] px-3 py-2 text-[length:var(--text-small)]"
            />
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="ghost" onClick={() => setIsFormOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" loading={savingItem}>
              {editingItem ? 'Save Changes' : 'Add Garment'}
            </Button>
          </div>
        </form>
      </Modal>

      <Modal
        isOpen={Boolean(visionItem)}
        onClose={() => setVisionItem(null)}
        title={`Analyze "${visionItem?.name || ''}" with Vision AI`}
        description="Uses the backend-authorized image URL and standalone AI vision service."
        size="md"
      >
        <form onSubmit={handleRunVisionAnalysis} className="space-y-4">
          <Input
            id="vision-image-override"
            label="Image URL (defaults to saved garment URL)"
            placeholder="https://res.cloudinary.com/..."
            value={visionImageOverride}
            onChange={(e) => setVisionImageOverride(e.target.value)}
            helperText="Only authorized HTTPS URLs or data URIs (max 5 MB) are accepted."
          />
          <div>
            <label
              htmlFor="vision-prompt"
              className="mb-1.5 block text-[length:var(--text-small)] font-medium"
            >
              Vision Prompt
            </label>
            <textarea
              id="vision-prompt"
              rows={2}
              value={visionPrompt}
              onChange={(e) => setVisionPrompt(e.target.value)}
              className="w-full rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface)] px-3 py-2 text-[length:var(--text-small)]"
            />
          </div>
          <label className="flex items-center gap-2 text-[length:var(--text-small)]">
            <input
              type="checkbox"
              checked={saveVisionDesc}
              onChange={(e) => setSaveVisionDesc(e.target.checked)}
              className="h-4 w-4 accent-[var(--color-primary)]"
            />
            <span>Save generated description onto this wardrobe item</span>
          </label>
          {visionResult && (
            <div className="space-y-3 rounded-[var(--radius-input)] border border-[var(--color-border)] bg-[var(--color-bg)] p-3.5">
              <ErrorMessage
                variant="success"
                title={`Vision output (${visionResult.model})`}
                message={visionResult.description}
              />
              {Array.isArray(visionResult.items) &&
                visionResult.items.length > 0 && (
                  <div className="space-y-1.5">
                    <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.04em] text-[var(--color-text-secondary)]">
                      Observed Items
                    </p>
                    <ul className="space-y-1 text-[length:var(--text-caption)] text-[var(--color-text-primary)]">
                      {visionResult.items.map((detected, idx) => (
                        <li key={`${detected.category}-${idx}`}>
                          <span className="font-semibold capitalize">
                            {detected.category}
                          </span>
                          {detected.visible_color
                            ? ` • ${detected.visible_color}`
                            : ''}
                          {detected.pattern ? ` • ${detected.pattern}` : ''}
                          {detected.visible_details
                            ? ` — ${detected.visible_details}`
                            : ''}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              {Array.isArray(visionResult.uncertainties) &&
                visionResult.uncertainties.length > 0 && (
                  <ErrorMessage
                    variant="info"
                    title="Visual Uncertainties"
                    message={visionResult.uncertainties.join(' • ')}
                  />
                )}
            </div>
          )}
          <div className="flex justify-end gap-2">
            <Button type="button" variant="ghost" onClick={() => setVisionItem(null)}>
              Close
            </Button>
            <Button type="submit" loading={analyzingVision}>
              Run Vision Analysis
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}

export default Closet;
