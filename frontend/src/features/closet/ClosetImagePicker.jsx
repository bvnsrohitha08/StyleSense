import { useEffect, useId, useRef, useState } from 'react';
import { Camera, Image as ImageIcon, RefreshCw, Trash2, UploadCloud } from 'lucide-react';
import Button from '../../components/common/Button.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import {
  CLOSET_IMAGE_CONSTRAINTS,
  validateClosetImageFile,
} from './closetConfig.js';

function detectDeviceContext() {
  if (typeof window === 'undefined') return 'desktop';
  const width = window.innerWidth;
  const coarsePointer =
    typeof window.matchMedia === 'function' &&
    window.matchMedia('(pointer: coarse)').matches;

  if (width < 768) return 'mobile';
  if (width < 1024 || coarsePointer) return 'tablet';
  return 'desktop';
}

function formatBytes(bytes) {
  if (!Number.isFinite(bytes) || bytes <= 0) return '';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function ClosetImagePicker({
  selectedFile = null,
  existingImageUrl = null,
  onSelectFile,
  onRemoveImage,
  uploadProgress = 0,
  disabled = false,
}) {
  const cameraInputId = useId();
  const galleryInputId = useId();
  const desktopInputId = useId();
  const cameraInputRef = useRef(null);
  const galleryInputRef = useRef(null);
  const desktopInputRef = useRef(null);

  const [deviceType, setDeviceType] = useState(detectDeviceContext);
  const [previewEntry, setPreviewEntry] = useState({ file: null, url: '' });
  const [validationError, setValidationError] = useState('');
  const [isDragging, setIsDragging] = useState(false);

  useEffect(() => {
    const handleResize = () => setDeviceType(detectDeviceContext());
    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  useEffect(() => {
    if (!selectedFile) return undefined;

    let cancelled = false;
    const objectUrl = URL.createObjectURL(selectedFile);

    Promise.resolve().then(() => {
      if (!cancelled) {
        setPreviewEntry({ file: selectedFile, url: objectUrl });
      }
    });

    return () => {
      cancelled = true;
      URL.revokeObjectURL(objectUrl);
    };
  }, [selectedFile]);

  const handleIncomingFiles = (fileList) => {
    if (disabled || !fileList || fileList.length === 0) return;
    const file = fileList[0];
    const check = validateClosetImageFile(file);
    if (!check.valid) {
      setValidationError(check.error);
      return;
    }
    setValidationError('');
    onSelectFile?.(file);
  };

  const resetInputs = () => {
    if (cameraInputRef.current) cameraInputRef.current.value = '';
    if (galleryInputRef.current) galleryInputRef.current.value = '';
    if (desktopInputRef.current) desktopInputRef.current.value = '';
  };

  const handleRemove = () => {
    setValidationError('');
    setPreviewEntry({ file: null, url: '' });
    resetInputs();
    onRemoveImage?.();
  };

  const previewUrl =
    selectedFile && previewEntry.file === selectedFile ? previewEntry.url : '';
  const displayUrl = previewUrl || existingImageUrl || '';
  const hasPreview = Boolean(displayUrl);
  const isTouchDevice = deviceType === 'mobile' || deviceType === 'tablet';

  return (
    <div className="space-y-2.5">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <span className="text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
          Garment photo
        </span>
        <span className="text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
          JPEG, PNG, or WebP up to {CLOSET_IMAGE_CONSTRAINTS.MAX_SIZE_MB} MB
        </span>
      </div>

      {/* Hidden native inputs — never trigger camera permissions on load */}
      <input
        ref={cameraInputRef}
        id={cameraInputId}
        type="file"
        accept="image/*"
        capture="environment"
        disabled={disabled}
        className="sr-only"
        onChange={(event) => {
          handleIncomingFiles(event.target.files);
          event.target.value = '';
        }}
      />

      <input
        ref={galleryInputRef}
        id={galleryInputId}
        type="file"
        accept="image/*"
        disabled={disabled}
        className="sr-only"
        onChange={(event) => {
          handleIncomingFiles(event.target.files);
          event.target.value = '';
        }}
      />

      <input
        ref={desktopInputRef}
        id={desktopInputId}
        type="file"
        accept={CLOSET_IMAGE_CONSTRAINTS.ALLOWED_TYPES.join(',')}
        disabled={disabled}
        className="sr-only"
        onChange={(event) => {
          handleIncomingFiles(event.target.files);
          event.target.value = '';
        }}
      />

      {hasPreview ? (
        <div className="rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-surface)] p-3 space-y-3">
          <div className="relative flex h-[190px] w-full items-center justify-center overflow-hidden rounded-[var(--radius-image)] border border-[var(--color-border)] bg-[#F5F3EA] p-2">
            <img
              src={displayUrl}
              alt={selectedFile ? `Preview of ${selectedFile.name}` : 'Selected garment'}
              className="h-full w-full object-contain"
            />
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="min-w-0">
              {selectedFile ? (
                <p className="truncate text-[length:var(--text-caption)] font-medium text-[var(--color-text-secondary)]">
                  {selectedFile.name}
                  {selectedFile.size ? ` (${formatBytes(selectedFile.size)})` : ''}
                </p>
              ) : (
                <p className="text-[length:var(--text-caption)] font-medium text-[var(--color-text-secondary)]">
                  Current garment photo
                </p>
              )}
            </div>

            <div className="flex flex-wrap items-center gap-2">
              {isTouchDevice && (
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  disabled={disabled}
                  leftIcon={<Camera size={14} />}
                  onClick={() => cameraInputRef.current?.click()}
                >
                  Retake
                </Button>
              )}

              <Button
                type="button"
                variant="outline"
                size="sm"
                disabled={disabled}
                leftIcon={<RefreshCw size={14} />}
                onClick={() =>
                  isTouchDevice
                    ? galleryInputRef.current?.click()
                    : desktopInputRef.current?.click()
                }
              >
                Replace photo
              </Button>

              <Button
                type="button"
                variant="ghost"
                size="sm"
                disabled={disabled}
                leftIcon={<Trash2 size={14} />}
                onClick={handleRemove}
                className="text-[var(--color-error)] hover:bg-[var(--color-error-bg)]"
              >
                Remove
              </Button>
            </div>
          </div>

          {uploadProgress > 0 && uploadProgress < 100 && (
            <div className="space-y-1">
              <div
                role="progressbar"
                aria-label="Photo upload progress"
                aria-valuemin={0}
                aria-valuemax={100}
                aria-valuenow={uploadProgress}
                className="h-1.5 w-full overflow-hidden rounded-full bg-[var(--color-accent)]"
              >
                <div
                  style={{ width: `${uploadProgress}%` }}
                  className="h-full rounded-full bg-[var(--color-primary)] transition-[width] duration-150"
                />
              </div>
              <p className="text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
                Uploading photo ({uploadProgress}%)...
              </p>
            </div>
          )}
        </div>
      ) : isTouchDevice ? (
        <div className="rounded-[var(--radius-card)] border border-dashed border-[var(--color-border-strong)] bg-[#F5F3EA]/70 p-4 space-y-3">
          <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)] text-center">
            {deviceType === 'mobile'
              ? 'Snap a photo of your piece or pick one from your gallery.'
              : 'Use your tablet camera or pick an image from your photo library.'}
          </p>
          <div className="grid grid-cols-1 min-[420px]:grid-cols-2 gap-2.5">
            <Button
              type="button"
              variant="primary"
              size="md"
              fullWidth
              disabled={disabled}
              leftIcon={<Camera size={16} />}
              onClick={() => cameraInputRef.current?.click()}
            >
              Take a Photo
            </Button>
            <Button
              type="button"
              variant="outline"
              size="md"
              fullWidth
              disabled={disabled}
              leftIcon={<ImageIcon size={16} />}
              onClick={() => galleryInputRef.current?.click()}
            >
              Choose from Gallery
            </Button>
          </div>
          <p className="text-center text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
            Or{' '}
            <button
              type="button"
              disabled={disabled}
              onClick={() => desktopInputRef.current?.click()}
              className="font-semibold text-[var(--color-primary)] underline underline-offset-2 hover:text-[var(--color-primary-hover)] cursor-pointer disabled:opacity-50"
            >
              browse files
            </button>{' '}
            as a fallback if camera capture is unavailable.
          </p>
        </div>
      ) : (
        <div
          role="button"
          tabIndex={disabled ? -1 : 0}
          aria-disabled={disabled}
          aria-label="Choose garment photo or drag and drop image file"
          onClick={() => {
            if (!disabled) desktopInputRef.current?.click();
          }}
          onKeyDown={(event) => {
            if (disabled) return;
            if (event.key === 'Enter' || event.key === ' ') {
              event.preventDefault();
              desktopInputRef.current?.click();
            }
          }}
          onDragOver={(event) => {
            event.preventDefault();
            if (!disabled) setIsDragging(true);
          }}
          onDragLeave={(event) => {
            event.preventDefault();
            setIsDragging(false);
          }}
          onDrop={(event) => {
            event.preventDefault();
            setIsDragging(false);
            if (!disabled) {
              handleIncomingFiles(event.dataTransfer?.files);
            }
          }}
          className={[
            'flex flex-col items-center justify-center rounded-[var(--radius-card)] border-2 border-dashed px-5 py-6 text-center transition-colors cursor-pointer',
            'focus:outline-none focus-visible:ring-4 focus-visible:ring-[rgba(88,107,77,0.3)]',
            isDragging
              ? 'border-[var(--color-primary)] bg-[var(--color-accent)]/35'
              : 'border-[var(--color-border-strong)] bg-[#F5F3EA]/70 hover:bg-[var(--color-accent)]/20',
            disabled ? 'opacity-60 cursor-not-allowed' : '',
          ]
            .filter(Boolean)
            .join(' ')}
        >
          <span
            aria-hidden="true"
            className="mb-2.5 inline-flex h-11 w-11 items-center justify-center rounded-[var(--radius-btn)] bg-[var(--color-accent)] text-[var(--color-primary)]"
          >
            <UploadCloud size={20} />
          </span>
          <p className="text-[length:var(--text-small)] font-semibold text-[var(--color-text-primary)]">
            Click to choose a photo or drag and drop here
          </p>
          <p className="mt-1 text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
            Uses your computer file picker (JPEG, PNG, or WebP, max{' '}
            {CLOSET_IMAGE_CONSTRAINTS.MAX_SIZE_MB} MB)
          </p>
        </div>
      )}

      {validationError && (
        <ErrorMessage variant="error" message={validationError} />
      )}
    </div>
  );
}

export default ClosetImagePicker;
