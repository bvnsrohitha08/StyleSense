import { useState } from 'react';
import {
  Bell,
  Heart,
  Mail,
  Plus,
  Search,
  Shirt,
  SlidersHorizontal,
  Sparkles,
  Trash2,
} from 'lucide-react';
import Badge from '../components/common/Badge.jsx';
import Button from '../components/common/Button.jsx';
import Card from '../components/common/Card.jsx';
import EmptyState from '../components/common/EmptyState.jsx';
import ErrorMessage from '../components/common/ErrorMessage.jsx';
import IconButton from '../components/common/IconButton.jsx';
import ImageUpload from '../components/common/ImageUpload.jsx';
import Input from '../components/common/Input.jsx';
import Loader from '../components/common/Loader.jsx';
import Modal from '../components/common/Modal.jsx';
import Skeleton from '../components/common/Skeleton.jsx';

function ComponentShowcase() {
  const [isLoadingBtn, setIsLoadingBtn] = useState(false);
  const [loadingClickCount, setLoadingClickCount] = useState(0);

  const [textVal, setTextVal] = useState('');
  const [emailVal, setEmailVal] = useState('');
  const [passwordVal, setPasswordVal] = useState('editorial-sage');
  const [errorInputVal, setErrorInputVal] = useState('');
  const [showFieldError, setShowFieldError] = useState(true);

  const [modalSize, setModalSize] = useState(null);
  const [closeOnOverlay, setCloseOnOverlay] = useState(true);
  const [closeOnEscape, setCloseOnEscape] = useState(true);
  const [showFullPageLoader, setShowFullPageLoader] = useState(false);
  const [isUploadDisabled, setIsUploadDisabled] = useState(false);

  const [singleFile, setSingleFile] = useState(null);
  const [multiFiles, setMultiFiles] = useState([]);

  const [alerts, setAlerts] = useState({
    error: true,
    warning: true,
    success: true,
    info: true,
  });

  const [emptyActionNote, setEmptyActionNote] = useState('');

  const handleToggleLoadingDemo = () => {
    setLoadingClickCount((c) => c + 1);
    setIsLoadingBtn(true);
  };

  const resetAlerts = () =>
    setAlerts({ error: true, warning: true, success: true, info: true });

  return (
    <div className="space-y-10">
      <header className="space-y-2">
        <div className="flex flex-wrap items-center gap-3">
          <Badge variant="primary" size="md" icon={<Sparkles size={14} />}>
            Development Only
          </Badge>
          <span className="text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
            Route: <code>/dev/components</code>
          </span>
        </div>
        <h1 className="font-heading text-[length:var(--text-h1)] leading-[var(--leading-heading)]">
          Reusable UI Component Showcase
        </h1>
        <p className="max-w-[64ch] text-[length:var(--text-body)] text-[var(--color-text-secondary)]">
          Interactive verification surface for Phase 02 common components,
          responsive states, focus management, and accessibility semantics.
        </p>
      </header>

      {/* Buttons & IconButtons */}
      <Card surface="elevated" className="space-y-6">
        <div>
          <h2 className="font-heading text-[length:var(--text-h2)]">
            Buttons &amp; Icon Buttons
          </h2>
          <p className="mt-1 text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
            Five variants, three sizes, loading-state click lock, and 44px touch
            targets.
          </p>
        </div>

        <div className="space-y-4">
          <div className="flex flex-wrap items-center gap-3">
            <Button variant="primary">Primary</Button>
            <Button variant="secondary">Secondary</Button>
            <Button variant="outline">Outline</Button>
            <Button variant="ghost">Ghost</Button>
            <Button variant="danger" leftIcon={<Trash2 size={16} />}>
              Danger
            </Button>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <Button size="sm">Small</Button>
            <Button size="md">Medium</Button>
            <Button size="lg" rightIcon={<Sparkles size={16} />}>
              Large
            </Button>
            <Button disabled>Disabled</Button>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <Button
              loading={isLoadingBtn}
              onClick={handleToggleLoadingDemo}
            >
              Trigger Loading State
            </Button>
            {isLoadingBtn && (
              <Button
                variant="outline"
                size="sm"
                onClick={() => setIsLoadingBtn(false)}
              >
                Reset Loading
              </Button>
            )}
            <span className="text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
              Activations counted: <strong>{loadingClickCount}</strong>
            </span>
          </div>

          <Button fullWidth variant="outline">
            Full-Width Editorial Action
          </Button>

          <div className="flex flex-wrap items-center gap-3 pt-2 border-t border-[var(--color-border)]">
            <IconButton
              label="Favorite item"
              variant="outline"
              icon={<Heart size={18} />}
            />
            <IconButton
              label="Filter options"
              variant="ghost"
              icon={<SlidersHorizontal size={18} />}
            />
            <IconButton
              label="Add item"
              variant="primary"
              icon={<Plus size={18} />}
            />
            <IconButton
              label="Notifications"
              variant="secondary"
              icon={<Bell size={18} />}
            />
          </div>
        </div>
      </Card>

      {/* Inputs */}
      <Card surface="elevated" className="space-y-6">
        <div>
          <h2 className="font-heading text-[length:var(--text-h2)]">
            Input Fields &amp; Validation States
          </h2>
          <p className="mt-1 text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
            Supports text, email, password toggle, search, number, tel, date,
            read-only, disabled, and error states.
          </p>
        </div>

        <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
          <Input
            label="Style Aesthetic"
            name="showcase-text"
            placeholder="e.g., Earthy Minimalist"
            value={textVal}
            onChange={(e) => setTextVal(e.target.value)}
            helperText="Describe your preferred aesthetic direction."
          />

          <Input
            label="Contact Email"
            name="showcase-email"
            type="email"
            required
            leftIcon={<Mail size={16} />}
            placeholder="name@example.com"
            value={emailVal}
            onChange={(e) => setEmailVal(e.target.value)}
          />

          <Input
            label="Password"
            name="showcase-password"
            type="password"
            value={passwordVal}
            onChange={(e) => setPasswordVal(e.target.value)}
            helperText="Use the eye icon to toggle password visibility."
          />

          <Input
            label="Search Wardrobe"
            name="showcase-search"
            type="search"
            leftIcon={<Search size={16} />}
            placeholder="Search linen shirts, olive trousers..."
          />

          <Input
            label="Preferred Budget Limit"
            name="showcase-number"
            type="number"
            min="0"
            placeholder="150"
          />

          <Input
            label="Phone Number"
            name="showcase-tel"
            type="tel"
            placeholder="+1 555 0100"
          />

          <Input
            label="Event Date"
            name="showcase-date"
            type="date"
          />

          <Input
            label="Validated Field Example"
            name="showcase-error"
            value={errorInputVal}
            onChange={(e) => {
              setErrorInputVal(e.target.value);
              setShowFieldError(e.target.value.trim().length < 3);
            }}
            placeholder="Type at least 3 characters"
            error={
              showFieldError
                ? 'Please enter at least 3 characters to clear this validation message.'
                : ''
            }
          />

          <Input
            label="Read-Only Token"
            name="showcase-readonly"
            defaultValue="Light-Only Palette Locked"
            readOnly
          />

          <Input
            label="Disabled Input"
            name="showcase-disabled"
            defaultValue="Unavailable in Phase 02"
            disabled
          />
        </div>
      </Card>

      {/* Modals & Loaders */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card surface="elevated" className="space-y-5">
          <div>
            <h2 className="font-heading text-[length:var(--text-h2)]">
              Modals
            </h2>
            <p className="mt-1 text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
              Portal dialog with focus trapping, Escape/overlay dismissal,
              scroll locking, and focus restoration.
            </p>
          </div>

          <div className="flex flex-wrap gap-3">
            <Button variant="primary" onClick={() => setModalSize('sm')}>
              Open Small Modal
            </Button>
            <Button variant="secondary" onClick={() => setModalSize('md')}>
              Open Medium Modal
            </Button>
            <Button variant="outline" onClick={() => setModalSize('lg')}>
              Open Large Modal
            </Button>
          </div>

          <div className="flex flex-wrap gap-4 pt-1 text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
            <label className="inline-flex min-h-[44px] items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={closeOnOverlay}
                onChange={(e) => setCloseOnOverlay(e.target.checked)}
                className="h-4 w-4 accent-[var(--color-primary)]"
              />
              <span>Close on overlay</span>
            </label>
            <label className="inline-flex min-h-[44px] items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={closeOnEscape}
                onChange={(e) => setCloseOnEscape(e.target.checked)}
                className="h-4 w-4 accent-[var(--color-primary)]"
              />
              <span>Close on Escape</span>
            </label>
          </div>

          <Modal
            isOpen={Boolean(modalSize)}
            onClose={() => setModalSize(null)}
            size={modalSize || 'md'}
            closeOnOverlay={closeOnOverlay}
            closeOnEscape={closeOnEscape}
            title={`StyleSense ${modalSize?.toUpperCase() || ''} Dialog`}
            description="Keyboard focus stays inside this dialog until dismissed."
            footer={
              <>
                <Button variant="ghost" onClick={() => setModalSize(null)}>
                  Cancel
                </Button>
                <Button variant="primary" onClick={() => setModalSize(null)}>
                  Confirm
                </Button>
              </>
            }
          >
            <div className="space-y-4 text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
              <p>
                This dialog demonstrates accessible focus trapping, mobile
                viewport height adaptation, and smooth scroll behavior for long
                editorial content.
              </p>
              <Input
                label="Quick Modal Input"
                placeholder="Tab here to test keyboard trap"
              />
              {modalSize === 'lg' && (
                <div className="space-y-3 pt-2">
                  {Array.from({ length: 8 }).map((_, idx) => (
                    <p key={idx}>
                      Editorial spacing block {idx + 1}: Natural fabrics and
                      thoughtful proportions adapt cleanly inside scrollable
                      dialog bodies on compact screens.
                    </p>
                  ))}
                </div>
              )}
            </div>
          </Modal>
        </Card>

        <Card surface="elevated" className="space-y-5">
          <div>
            <h2 className="font-heading text-[length:var(--text-h2)]">
              Loaders
            </h2>
            <p className="mt-1 text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
              Inline, section, and full-page status indicators in primary sage.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-6">
            <Loader mode="inline" size="sm" message="Small" />
            <Loader mode="inline" size="md" message="Medium" />
            <Loader mode="inline" size="lg" message="Large" />
          </div>

          <Loader mode="section" size="md" message="Preparing wardrobe layout..." />

          <div>
            <Button
              variant="outline"
              onClick={() => setShowFullPageLoader(true)}
            >
              Preview Full-Page Loader
            </Button>
          </div>

          {showFullPageLoader && (
            <div
              onClick={() => setShowFullPageLoader(false)}
              role="presentation"
            >
              <Loader
                mode="fullPage"
                size="lg"
                message="Click anywhere to close full-page preview"
              />
            </div>
          )}
        </Card>
      </div>

      {/* Image Upload */}
      <Card surface="elevated" className="space-y-6">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h2 className="font-heading text-[length:var(--text-h2)]">
              Frontend-Only Image Upload
            </h2>
            <p className="mt-1 text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
              Validates JPEG/PNG/WebP and 5 MB max size locally using object URLs
              with automatic cleanup.
            </p>
          </div>
          <Button
            variant="outline"
            size="sm"
            onClick={() => setIsUploadDisabled((prev) => !prev)}
          >
            {isUploadDisabled ? 'Enable Uploaders' : 'Disable Uploaders'}
          </Button>
        </div>

        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <div className="space-y-2">
            <ImageUpload
              label="Single Image Selection"
              helperText="Ideal for full-body proportion or single-garment upload."
              multiple={false}
              disabled={isUploadDisabled}
              onChange={(file) => setSingleFile(file)}
            />
            <p className="text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
              Selected: {singleFile ? singleFile.name : 'None'}
            </p>
          </div>

          <div className="space-y-2">
            <ImageUpload
              label="Multiple Image Selection"
              helperText="Select up to 5 garment images; duplicate files are prevented."
              multiple
              maxFiles={5}
              maxSizeMB={5}
              disabled={isUploadDisabled}
              onChange={(files) => setMultiFiles(files)}
            />
            <p className="text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
              Selected count: {multiFiles.length}
            </p>
          </div>
        </div>
      </Card>

      {/* Alerts & Badges */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card surface="elevated" className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="font-heading text-[length:var(--text-h2)]">
              ErrorMessage &amp; Status Alerts
            </h2>
            <Button variant="ghost" size="sm" onClick={resetAlerts}>
              Reset Alerts
            </Button>
          </div>

          <ErrorMessage
            variant="inline"
            message="Inline validation message with accessible icon."
          />

          {alerts.success && (
            <ErrorMessage
              variant="success"
              title="Success Alert"
              description="Design system tokens verified for contrast."
              onDismiss={() => setAlerts((a) => ({ ...a, success: false }))}
            />
          )}
          {alerts.warning && (
            <ErrorMessage
              variant="warning"
              title="Warning Alert"
              description="Image resolution is lower than recommended."
              onDismiss={() => setAlerts((a) => ({ ...a, warning: false }))}
            />
          )}
          {alerts.error && (
            <ErrorMessage
              variant="error"
              title="Error Alert"
              description="Unsupported file format selected."
              onDismiss={() => setAlerts((a) => ({ ...a, error: false }))}
            />
          )}
          {alerts.info && (
            <ErrorMessage
              variant="info"
              title="Information Alert"
              description="Frontend runs independently without backend connections."
              onDismiss={() => setAlerts((a) => ({ ...a, info: false }))}
            />
          )}
        </Card>

        <Card surface="elevated" className="space-y-6">
          <div className="space-y-3">
            <h2 className="font-heading text-[length:var(--text-h2)]">
              Badges &amp; Cards
            </h2>
            <div className="flex flex-wrap gap-2">
              <Badge variant="neutral">Neutral</Badge>
              <Badge variant="primary">Primary</Badge>
              <Badge variant="success">Success</Badge>
              <Badge variant="warning">Warning</Badge>
              <Badge variant="error">Error</Badge>
              <Badge variant="info">Information</Badge>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <Card surface="canvas" padding="sm">
              <p className="text-[length:var(--text-small)] font-semibold">Canvas</p>
              <p className="text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
                Warm ivory surface
              </p>
            </Card>
            <Card surface="surface" padding="sm">
              <p className="text-[length:var(--text-small)] font-semibold">Surface</p>
              <p className="text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
                Default card layer
              </p>
            </Card>
            <Card surface="elevated" elevated padding="sm">
              <p className="text-[length:var(--text-small)] font-semibold">Elevated</p>
              <p className="text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
                Raised white card
              </p>
            </Card>
          </div>
        </Card>
      </div>

      {/* EmptyState & Skeletons */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="space-y-3">
          <EmptyState
            icon={<Shirt size={22} />}
            title="Your Digital Closet Is Empty"
            description="Start curating your wardrobe pieces to unlock tailored outfit combinations in upcoming phases."
            primaryAction={{
              label: 'Primary Action Sample',
              onClick: () => setEmptyActionNote('Primary action triggered.'),
            }}
            secondaryAction={{
              label: 'Secondary Action',
              onClick: () => setEmptyActionNote('Secondary action triggered.'),
            }}
          />
          {emptyActionNote && (
            <p className="text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
              {emptyActionNote}
            </p>
          )}
        </div>

        <Card surface="elevated" className="space-y-5">
          <h2 className="font-heading text-[length:var(--text-h2)]">
            Skeleton Placeholders
          </h2>
          <div className="flex items-center gap-4">
            <Skeleton variant="circular" width="48px" height="48px" />
            <div className="flex-1">
              <Skeleton variant="text" lines={2} />
            </div>
          </div>
          <Skeleton variant="rectangular" height="44px" />
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <Skeleton variant="card" />
            <Skeleton variant="card" />
          </div>
        </Card>
      </div>
    </div>
  );
}

export default ComponentShowcase;
