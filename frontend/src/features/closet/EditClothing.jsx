import { useRef, useState } from 'react';
import { RefreshCw } from 'lucide-react';
import Button from '../../components/common/Button.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import Modal from '../../components/common/Modal.jsx';
import ClosetImagePicker from './ClosetImagePicker.jsx';
import ClothingFormFields from './ClothingFormFields.jsx';
import { partitionItemTags } from './closetConfig.js';
import { useAuthorizedClosetImage } from './useAuthorizedClosetImage.js';
import {
  clearClosetItemImageRequest,
  extractClosetError,
  updateClosetItemRequest,
  uploadClosetItemImageRequest,
} from './closetApi.js';

function createFormStateFromItem(item) {
  const { seasons, occasions, custom } = partitionItemTags(item?.tags || []);
  return {
    name: item?.name || '',
    category: item?.category || '',
    subcategory: item?.subcategory || '',
    color: item?.color || '',
    fabric: item?.fabric || '',
    brandId: item?.brandId ? String(item.brandId) : '',
    size: item?.size || '',
    seasons,
    occasions,
    customTags: custom,
  };
}

function EditClothingInner({ item, onClose, brands = [], onUpdated }) {
  const submitLockRef = useRef(false);

  const [formValues, setFormValues] = useState(() => createFormStateFromItem(item));
  const [selectedFile, setSelectedFile] = useState(null);
  const [removeExistingImage, setRemoveExistingImage] = useState(false);
  const [fieldErrors, setFieldErrors] = useState({});
  const [submitError, setSubmitError] = useState('');
  const [uploadError, setUploadError] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);

  const validateForm = () => {
    const errors = {};
    if (!formValues.name.trim()) {
      errors.name = 'Item name cannot be empty.';
    }
    if (!formValues.category.trim()) {
      errors.category = 'Please choose a category.';
    }
    setFieldErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleSubmit = async (event) => {
    event?.preventDefault?.();
    if (!item || submitLockRef.current || isSubmitting) return;

    setSubmitError('');
    setUploadError('');
    if (!validateForm()) return;

    submitLockRef.current = true;
    setIsSubmitting(true);
    setUploadProgress(0);

    try {
      const updatedItem = await updateClosetItemRequest(item.id, formValues);
      onUpdated?.({
        item: updatedItem,
        imagePending: Boolean(selectedFile) || (removeExistingImage && Boolean(item.imageUrl)),
      });

      if (selectedFile) {
        try {
          const withImage = await uploadClosetItemImageRequest(
            item.id,
            selectedFile,
            { onProgress: setUploadProgress }
          );
          onUpdated?.({ item: withImage, imageWarning: '' });
          onClose?.();
          return;
        } catch (imgError) {
          setUploadError(
            extractClosetError(
              imgError,
              'Garment details were updated, but the new photo could not be uploaded.'
            )
          );
          return;
        }
      }

      if (removeExistingImage && item.imageUrl) {
        try {
          const clearedItem = await clearClosetItemImageRequest(item.id);
          onUpdated?.({ item: clearedItem, imageWarning: '' });
          onClose?.();
          return;
        } catch (clearError) {
          setUploadError(
            extractClosetError(
              clearError,
              'Garment details were updated, but the existing photo could not be cleared.'
            )
          );
          return;
        }
      }

      onUpdated?.({ item: updatedItem, imageWarning: '' });
      onClose?.();
    } catch (error) {
      setSubmitError(
        extractClosetError(
          error,
          'Could not update this item. Please verify your entries and try again.'
        )
      );
    } finally {
      submitLockRef.current = false;
      setIsSubmitting(false);
      setUploadProgress(0);
    }
  };

  const handleRetryImageOnly = async () => {
    if (!item?.id || !selectedFile || submitLockRef.current || isSubmitting) {
      return;
    }

    submitLockRef.current = true;
    setIsSubmitting(true);
    setUploadError('');
    setUploadProgress(0);

    try {
      const withImage = await uploadClosetItemImageRequest(
        item.id,
        selectedFile,
        { onProgress: setUploadProgress }
      );
      onUpdated?.({ item: withImage, imageWarning: '' });
      onClose?.();
    } catch (imgError) {
      setUploadError(
        extractClosetError(
          imgError,
          'Photo upload failed. Please try again.'
        )
      );
    } finally {
      submitLockRef.current = false;
      setIsSubmitting(false);
      setUploadProgress(0);
    }
  };

  const handleDismiss = () => {
    if (isSubmitting) return;
    if (uploadError) {
      onUpdated?.({ item, imageWarning: uploadError });
    }
    onClose?.();
  };

  const visibleExistingUrl =
    !removeExistingImage && !selectedFile ? item?.imageUrl || null : null;
  const { resolvedUrl: authorizedExistingUrl } = useAuthorizedClosetImage(
    item?.id,
    visibleExistingUrl,
    item?.updatedAt
  );

  return (
    <Modal
      isOpen
      onClose={handleDismiss}
      title="Edit garment"
      description="Update wardrobe details or swap the garment photo."
      size="lg"
      closeOnOverlay={!isSubmitting}
      closeOnEscape={!isSubmitting}
      footer={
        <>
          <Button
            type="button"
            variant="outline"
            disabled={isSubmitting}
            onClick={handleDismiss}
          >
            {uploadError ? 'Close without photo' : 'Cancel'}
          </Button>
          {uploadError && selectedFile && (
            <Button
              type="button"
              variant="secondary"
              disabled={isSubmitting}
              leftIcon={<RefreshCw size={14} />}
              onClick={handleRetryImageOnly}
            >
              Retry photo upload
            </Button>
          )}
          <Button
            type="submit"
            form="edit-clothing-form"
            variant="primary"
            isLoading={isSubmitting}
            disabled={isSubmitting}
          >
            {isSubmitting
              ? selectedFile
                ? 'Saving & uploading...'
                : 'Saving changes...'
              : uploadError && selectedFile
                ? 'Save & retry upload'
                : 'Save changes'}
          </Button>
        </>
      }
    >
      <form
        id="edit-clothing-form"
        onSubmit={handleSubmit}
        noValidate
        className="space-y-5"
      >
        <ClosetImagePicker
          selectedFile={selectedFile}
          existingImageUrl={authorizedExistingUrl || null}
          onSelectFile={(file) => {
            setSelectedFile(file);
            setRemoveExistingImage(false);
            setUploadError('');
          }}
          onRemoveImage={() => {
            setUploadError('');
            if (selectedFile) {
              setSelectedFile(null);
            } else {
              setRemoveExistingImage(true);
            }
          }}
          uploadProgress={uploadProgress}
          disabled={isSubmitting}
        />

        {uploadError && (
          <ErrorMessage
            variant="warning"
            title="Garment details saved, but photo upload failed"
            message={`${uploadError} Your selected image is preserved below so you can retry without losing changes.`}
          />
        )}

        <ClothingFormFields
          values={formValues}
          onChange={setFormValues}
          brands={brands}
          fieldErrors={fieldErrors}
          disabled={isSubmitting}
        />

        {submitError && (
          <ErrorMessage
            variant="error"
            title="Could not update item"
            message={submitError}
          />
        )}
      </form>
    </Modal>
  );
}

function EditClothing({ isOpen, item, ...props }) {
  if (!isOpen || !item) return null;
  return (
    <EditClothingInner
      key={item.id}
      item={item}
      {...props}
    />
  );
}

export default EditClothing;
