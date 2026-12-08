import { useEffect, useState } from 'react';
import {
  CheckCircle2,
  ExternalLink,
  Heart,
  Search,
  ShoppingBag,
  Trash2,
} from 'lucide-react';
import Badge from '../../components/common/Badge.jsx';
import Button from '../../components/common/Button.jsx';
import Card from '../../components/common/Card.jsx';
import EmptyState from '../../components/common/EmptyState.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import Input from '../../components/common/Input.jsx';
import Loader from '../../components/common/Loader.jsx';
import { isMockApiMode } from '../../services/api.js';
import { formatCurrencyValue, toMinorUnits } from '../preferences/preferencesApi.js';
import {
  addToWishlist,
  listCatalogProducts,
  listWishlistItems,
  removeFromWishlist,
  updateWishlistItem,
  updateWishlistStatus,
} from './shoppingApi.js';

function Shopping() {
  const [activeTab, setActiveTab] = useState('catalog');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const [products, setProducts] = useState([]);
  const [wishlist, setWishlist] = useState([]);

  const [searchFilter, setSearchFilter] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');
  const [maxPriceMajor, setMaxPriceMajor] = useState('');

  const [noteDrafts, setNoteDrafts] = useState({});
  const mockMode = isMockApiMode();

  const loadData = async (overrides = {}) => {
    setLoading(true);
    setError('');
    try {
      const maxMinor =
        overrides.maxPriceMajor !== undefined
          ? toMinorUnits(overrides.maxPriceMajor)
          : toMinorUnits(maxPriceMajor);

      const [catalogRes, wishlistRes] = await Promise.all([
        listCatalogProducts({
          search: overrides.search ?? searchFilter,
          category: overrides.category ?? categoryFilter,
          max_price: maxMinor,
          limit: 50,
        }),
        listWishlistItems({ limit: 50 }),
      ]);

      setProducts(catalogRes.items);
      setWishlist(wishlistRes.items);
      const drafts = {};
      for (const entry of wishlistRes.items) {
        drafts[entry.product_id] = entry.notes || '';
      }
      setNoteDrafts(drafts);
    } catch (err) {
      setError(err.message || 'Unable to load shopping data.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    let active = true;

    async function initShopping() {
      try {
        const [catalogRes, wishlistRes] = await Promise.all([
          listCatalogProducts({ limit: 50 }),
          listWishlistItems({ limit: 50 }),
        ]);
        if (!active) return;
        setProducts(catalogRes.items);
        setWishlist(wishlistRes.items);
        const drafts = {};
        for (const entry of wishlistRes.items) {
          drafts[entry.product_id] = entry.notes || '';
        }
        setNoteDrafts(drafts);
      } catch (err) {
        if (active) {
          setError(err.message || 'Unable to load shopping data.');
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    initShopping();
    return () => {
      active = false;
    };
  }, []);

  const wishlistProductIds = new Set(wishlist.map((item) => item.product_id));

  const handleAddToWishlist = async (productId) => {
    setError('');
    setSuccess('');
    try {
      const added = await addToWishlist({ product_id: productId });
      setWishlist((prev) => [added, ...prev]);
      setNoteDrafts((prev) => ({ ...prev, [productId]: added.notes || '' }));
      setSuccess('Added product to your wishlist.');
    } catch (err) {
      setError(err.message || 'Could not add item to wishlist.');
    }
  };

  const handleToggleStatus = async (item) => {
    setError('');
    const nextStatus = item.status === 'purchased' ? 'pending' : 'purchased';
    try {
      const updated = await updateWishlistStatus(item.product_id, nextStatus);
      setWishlist((prev) =>
        prev.map((entry) =>
          entry.product_id === item.product_id ? updated : entry
        )
      );
      setSuccess(`Marked "${item.name}" as ${nextStatus}.`);
    } catch (err) {
      setError(err.message || 'Could not update purchase status.');
    }
  };

  const handleSaveNotes = async (productId) => {
    setError('');
    try {
      const updated = await updateWishlistItem(productId, {
        notes: noteDrafts[productId]?.trim() || null,
      });
      setWishlist((prev) =>
        prev.map((entry) => (entry.product_id === productId ? updated : entry))
      );
      setSuccess('Wishlist notes updated.');
    } catch (err) {
      setError(err.message || 'Could not update wishlist notes.');
    }
  };

  const handleRemoveWishlist = async (productId) => {
    setError('');
    try {
      await removeFromWishlist(productId);
      setWishlist((prev) => prev.filter((item) => item.product_id !== productId));
      setSuccess('Removed item from wishlist.');
    } catch (err) {
      setError(err.message || 'Could not remove item from wishlist.');
    }
  };

  const handleFilterSubmit = (e) => {
    e.preventDefault();
    loadData();
  };

  const handleResetFilters = () => {
    setSearchFilter('');
    setCategoryFilter('');
    setMaxPriceMajor('');
    loadData({ search: '', category: '', maxPriceMajor: '' });
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.08em] text-[var(--color-primary)]">
            Curated Sourcing
          </p>
          <h1 className="font-heading text-[length:var(--text-h2)] font-semibold">
            Shopping &amp; Wishlist
          </h1>
          <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
            Browse verified catalog entries and track planned wardrobe additions.
          </p>
        </div>

        <div className="flex gap-2">
          <Button
            type="button"
            variant={activeTab === 'catalog' ? 'primary' : 'outline'}
            size="sm"
            onClick={() => setActiveTab('catalog')}
            leftIcon={<ShoppingBag size={14} />}
          >
            Catalog ({products.length})
          </Button>
          <Button
            type="button"
            variant={activeTab === 'wishlist' ? 'primary' : 'outline'}
            size="sm"
            onClick={() => setActiveTab('wishlist')}
            leftIcon={<Heart size={14} />}
          >
            Wishlist ({wishlist.length})
          </Button>
        </div>
      </div>

      {error && (
        <ErrorMessage
          variant="error"
          title="Shopping action failed"
          message={error}
          onDismiss={() => setError('')}
        />
      )}
      {success && (
        <ErrorMessage
          variant="success"
          title="Updated"
          message={success}
          onDismiss={() => setSuccess('')}
        />
      )}

      {activeTab === 'catalog' && (
        <>
          <Card padding="sm">
            <form
              onSubmit={handleFilterSubmit}
              className="grid gap-3 md:grid-cols-4 md:items-end"
            >
              <Input
                id="shopping-search"
                label="Search Catalog"
                placeholder="Search products..."
                value={searchFilter}
                onChange={(e) => setSearchFilter(e.target.value)}
                leftIcon={<Search size={15} />}
              />
              <Input
                id="shopping-category"
                label="Category"
                placeholder="e.g., top, bottom"
                value={categoryFilter}
                onChange={(e) => setCategoryFilter(e.target.value)}
              />
              <Input
                id="shopping-max-price"
                type="number"
                min="0"
                label="Max Price (INR)"
                placeholder="e.g., 5000"
                value={maxPriceMajor}
                onChange={(e) => setMaxPriceMajor(e.target.value)}
              />
              <div className="flex gap-2">
                <Button type="submit" variant="secondary">
                  Apply
                </Button>
                <Button type="button" variant="ghost" onClick={handleResetFilters}>
                  Reset
                </Button>
              </div>
            </form>
          </Card>

          {loading ? (
            <Loader mode="section" message="Loading product catalog..." />
          ) : products.length === 0 ? (
            <Card>
              <EmptyState
                icon={<ShoppingBag size={24} />}
                title="No verified products in catalog"
                description="Real merchant product listings are not populated in the database yet. StyleSense never substitutes fabricated inventory in production mode."
              />
            </Card>
          ) : (
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {products.map((product) => {
                const inWishlist = wishlistProductIds.has(product.id);
                const isDemo = Boolean(product.is_demonstration || product.is_mock);
                return (
                  <Card key={product.id} className="flex flex-col justify-between gap-4">
                    <div className="space-y-2.5">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <h2 className="font-semibold text-[var(--color-text-primary)]">
                            {product.name}
                          </h2>
                          <p className="text-[length:var(--text-caption)] capitalize text-[var(--color-text-secondary)]">
                            {product.category}
                          </p>
                        </div>
                        <Badge variant={product.is_verified ? 'success' : 'warning'}>
                          {product.is_verified
                            ? 'Verified'
                            : isDemo
                              ? 'Demo / Unverified'
                              : 'Unverified'}
                        </Badge>
                      </div>

                      {product.description && (
                        <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
                          {product.description}
                        </p>
                      )}

                      <p className="text-[length:var(--text-h3)] font-semibold text-[var(--color-primary)]">
                        {formatCurrencyValue(product.price, product.currency)}
                      </p>
                    </div>

                    <div className="flex items-center justify-between gap-2 border-t border-[var(--color-border)] pt-3">
                      {product.product_url && (
                        <a
                          href={product.product_url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 text-[length:var(--text-caption)] font-semibold text-[var(--color-primary)] hover:underline"
                        >
                          <span>View Source</span>
                          <ExternalLink size={12} />
                        </a>
                      )}
                      <Button
                        type="button"
                        size="sm"
                        variant={inWishlist ? 'secondary' : 'primary'}
                        disabled={inWishlist}
                        onClick={() => handleAddToWishlist(product.id)}
                        leftIcon={<Heart size={13} />}
                      >
                        {inWishlist ? 'In Wishlist' : 'Add to Wishlist'}
                      </Button>
                    </div>
                  </Card>
                );
              })}
            </div>
          )}
        </>
      )}

      {activeTab === 'wishlist' && (
        <>
          {loading ? (
            <Loader mode="section" message="Loading wishlist..." />
          ) : wishlist.length === 0 ? (
            <Card>
              <EmptyState
                icon={<Heart size={24} />}
                title="Your wishlist is empty"
                description="Save verified catalog items here to track budget, notes, and purchase status."
              />
            </Card>
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
              {wishlist.map((item) => (
                <Card key={item.product_id} className="space-y-3">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h2 className="font-semibold text-[var(--color-text-primary)]">
                        {item.name}
                      </h2>
                      <p className="text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
                        {formatCurrencyValue(item.price, item.currency)} •{' '}
                        <span className="capitalize">{item.category}</span>
                      </p>
                    </div>
                    <Badge
                      variant={item.status === 'purchased' ? 'success' : 'neutral'}
                    >
                      {item.status || 'pending'}
                    </Badge>
                  </div>

                  {!mockMode && (
                    <div className="flex gap-2">
                      <Input
                        id={`wishlist-notes-${item.product_id}`}
                        placeholder="Add sizing or styling note..."
                        value={noteDrafts[item.product_id] ?? ''}
                        onChange={(e) =>
                          setNoteDrafts((prev) => ({
                            ...prev,
                            [item.product_id]: e.target.value,
                          }))
                        }
                      />
                      <Button
                        type="button"
                        size="sm"
                        variant="outline"
                        onClick={() => handleSaveNotes(item.product_id)}
                      >
                        Save Note
                      </Button>
                    </div>
                  )}

                  <div className="flex items-center justify-between gap-2 border-t border-[var(--color-border)] pt-3">
                    {!mockMode ? (
                      <Button
                        type="button"
                        size="sm"
                        variant="secondary"
                        onClick={() => handleToggleStatus(item)}
                        leftIcon={<CheckCircle2 size={14} />}
                      >
                        {item.status === 'purchased'
                          ? 'Mark Pending'
                          : 'Mark Purchased'}
                      </Button>
                    ) : (
                      <span className="text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
                        Mock wishlist item
                      </span>
                    )}
                    <Button
                      type="button"
                      size="sm"
                      variant="ghost"
                      onClick={() => handleRemoveWishlist(item.product_id)}
                      leftIcon={<Trash2 size={14} />}
                    >
                      Remove
                    </Button>
                  </div>
                </Card>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}

export default Shopping;
