import { useEffect, useId, useRef, useState } from 'react';
import { ImagePlus, Trash2, UploadCloud, X } from 'lucide-react';
import Button from './Button.jsx';
import ErrorMessage from './ErrorMessage.jsx';

const DEFAULT_ACCEPTED_TYPES = ['image/jpeg', 'image/png', 'image/webp'];

function formatFileSize(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function getFileSignature(file) {
  return `${file.name}::${file.size}::${file.lastModified}`;
}

function ImageUpload({
  label = 'Upload image',
  helperText = '',
  multiple = false,
  maxFiles = 5,
  maxSizeMB = 5,
  accept = DEFAULT_ACCEPTED_TYPES,
  disabled = false,
  onChange,
  className = '',
}) {
  const inputId = useId();
  const inputRef = useRef(null);
  const objectUrlsRef = useRef(new Set());

  const [items, setItems] = useState([]);
  const [isDragging, setIsDragging] = useState(false);
  const [validationError, setValidationError] = useState('');

  useEffect(() => {
    const urls = objectUrlsRef.current;
    return () => {
      urls.forEach((url) => URL.revokeObjectURL(url));
      urls.clear();
    };
  }, []);

  const acceptedTypes = Array.isArray(accept)
    ? accept
    : accept.split(',').map((t) => t.trim());
  const maxBytes = maxSizeMB * 1024 * 1024;

  const notifyChange = (nextItems) => {
    const files = nextItems.map((item) => item.file);
    onChange?.(multiple ? files : files[0] || null);
  };

  const processFiles = (fileList) => {
    if (disabled || !fileList || fileList.length === 0) return;

    const incoming = Array.from(fileList);
    const errors = [];
    const existingSignatures = new Set(
      items.map((item) => getFileSignature(item.file))
    );

    const effectiveLimit = multiple ? maxFiles : 1;
    const validNewItems = [];

    for (const file of incoming) {
      if (!acceptedTypes.includes(file.type)) {
        errors.push(
          `"${file.name}" has an unsupported format. Allowed: ${acceptedTypes
            .map((t) => t.replace('image/', '').toUpperCase())
            .join(', ')}.`
        );
        continue;
      }

      if (file.size > maxBytes) {
        errors.push(
          `"${file.name}" exceeds the ${maxSizeMB} MB limit (${formatFileSize(
            file.size
          )}).`
        );
        continue;
      }

      const signature = getFileSignature(file);
      if (multiple && existingSignatures.has(signature)) {
        errors.push(`"${file.name}" is already selected.`);
        continue;
      }

      if (
        multiple &&
        items.length + validNewItems.length >= effectiveLimit
      ) {
        errors.push(
          `Maximum of ${effectiveLimit} ${
            effectiveLimit === 1 ? 'image' : 'images'
          } allowed.`
        );
        break;
      }

      existingSignatures.add(signature);
      const previewUrl = URL.createObjectURL(file);
      objectUrlsRef.current.add(previewUrl);
      validNewItems.push({
        id: `${signature}-${Math.random().toString(36).slice(2, 8)}`,
        file,
        previewUrl,
      });

      if (!multiple) break;
    }

    if (!multiple && validNewItems.length > 0) {
      items.forEach((old) => {
        URL.revokeObjectURL(old.previewUrl);
        objectUrlsRef.current.delete(old.previewUrl);
      });
      const nextItems = [validNewItems[0]];
      setItems(nextItems);
      notifyChange(nextItems);
    } else if (validNewItems.length > 0) {
      const nextItems = [...items, ...validNewItems];
      setItems(nextItems);
      notifyChange(nextItems);
    }

    setValidationError(errors[0] || '');
  };

  const handleInputChange = (event) => {
    processFiles(event.target.files);
    // Reset value so the same file can be re-selected after removal
    event.target.value = '';
  };

  const handleDrop = (event) => {
    event.preventDefault();
    event.stopPropagation();
    setIsDragging(false);
    if (disabled) return;
    processFiles(event.dataTransfer?.files);
  };

  const handleRemoveItem = (idToRemove) => {
    const target = items.find((item) => item.id === idToRemove);
    if (target) {
      URL.revokeObjectURL(target.previewUrl);
      objectUrlsRef.current.delete(target.previewUrl);
    }
    const nextItems = items.filter((item) => item.id !== idToRemove);
    setItems(nextItems);
    setValidationError('');
    notifyChange(nextItems);
  };

  const handleClearAll = () => {
    items.forEach((item) => {
      URL.revokeObjectURL(item.previewUrl);
      objectUrlsRef.current.delete(item.previewUrl);
    });
    setItems([]);
    setValidationError('');
    notifyChange([]);
  };

  const openFilePicker = () => {
    if (!disabled) {
      inputRef.current?.click();
    }
  };

  const readableFormats = acceptedTypes
    .map((t) => t.replace('image/', '').toUpperCase())
    .join(', ');

  return (
    <div className={['w-full', className].filter(Boolean).join(' ')}>
      {label && (
        <label
          htmlFor={inputId}
          className="mb-2 block text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]"
        >
          {label}
        </label>
      )}

      <input
        ref={inputRef}
        id={inputId}
        type="file"
        accept={acceptedTypes.join(',')}
        multiple={multiple}
        disabled={disabled}
        onChange={handleInputChange}
        className="sr-only"
      />

      <div
        role="button"
        tabIndex={disabled ? -1 : 0}
        aria-disabled={disabled || undefined}
        aria-label={
          multiple
            ? `${label}. Select up to ${maxFiles} images (${readableFormats}, max ${maxSizeMB} MB each)`
            : `${label}. Select an image (${readableFormats}, max ${maxSizeMB} MB)`
        }
        onClick={openFilePicker}
        onKeyDown={(event) => {
          if (event.key === 'Enter' || event.key === ' ') {
            event.preventDefault();
            openFilePicker();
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
        onDrop={handleDrop}
        className={[
          'flex min-h-[140px] flex-col items-center justify-center gap-2',
          'rounded-[var(--radius-card)] border border-dashed p-5 text-center',
          'transition-colors duration-[var(--duration-normal)] ease-[var(--ease-default)]',
          disabled
            ? 'cursor-not-allowed border-[var(--color-disabled-border)] bg-[var(--color-disabled-bg)] text-[var(--color-disabled-text)]'
            : isDragging
              ? 'cursor-pointer border-[var(--color-primary)] bg-[var(--color-accent-subtle)]'
              : 'cursor-pointer border-[var(--color-border-strong)] bg-[var(--color-surface)] hover:border-[var(--color-primary)] hover:bg-[var(--color-accent-subtle)]/50',
        ].join(' ')}
      >
        <span
          className="inline-flex h-11 w-11 items-center justify-center rounded-[var(--radius-btn)] bg-[var(--color-accent)] text-[var(--color-text-on-accent)]"
          aria-hidden="true"
        >
          {isDragging ? <UploadCloud size={20} /> : <ImagePlus size={20} />}
        </span>

        <div className="space-y-1">
          <p className="text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
            {isDragging
              ? 'Drop image files here'
              : 'Click to select or drag and drop'}
          </p>
          <p className="text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
            {readableFormats} · Max {maxSizeMB} MB
            {multiple ? ` · Up to ${maxFiles} images` : ''}
          </p>
        </div>
      </div>

      {helperText && (
        <p className="mt-2 text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
          {helperText}
        </p>
      )}

      {validationError && (
        <ErrorMessage
          variant="error"
          message={validationError}
          onDismiss={() => setValidationError('')}
          className="mt-3"
        />
      )}

      {items.length > 0 && (
        <div className="mt-4 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-[length:var(--text-caption)] font-medium text-[var(--color-text-secondary)]">
              {items.length} {items.length === 1 ? 'image' : 'images'} selected
            </span>
            <Button
              variant="ghost"
              size="sm"
              disabled={disabled}
              leftIcon={<Trash2 size={15} />}
              onClick={handleClearAll}
            >
              Clear all
            </Button>
          </div>

          <div
            className={
              multiple
                ? 'grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3'
                : 'grid grid-cols-1 gap-3 max-w-[320px]'
            }
          >
            {items.map((item) => (
              <div
                key={item.id}
                className="group relative flex items-center gap-3 rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-surface-elevated)] p-2.5 shadow-[var(--shadow-xs)]"
              >
                <img
                  src={item.previewUrl}
                  alt={item.file.name}
                  className="h-16 w-16 shrink-0 rounded-[var(--radius-image)] border border-[var(--color-border)] object-cover"
                />
                <div className="min-w-0 flex-1">
                  <p className="truncate text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
                    {item.file.name}
                  </p>
                  <p className="text-[length:var(--text-caption)] text-[var(--color-text-secondary)]">
                    {formatFileSize(item.file.size)}
                  </p>
                </div>
                <button
                  type="button"
                  disabled={disabled}
                  onClick={() => handleRemoveItem(item.id)}
                  aria-label={`Remove ${item.file.name}`}
                  className="inline-flex min-h-[44px] min-w-[44px] shrink-0 items-center justify-center rounded-[var(--radius-btn)] text-[var(--color-text-secondary)] transition-colors duration-[var(--duration-fast)] hover:bg-[var(--color-error-bg)] hover:text-[var(--color-error)] disabled:cursor-not-allowed disabled:opacity-50"
                >
                  <X size={16} aria-hidden="true" />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

export default ImageUpload;
