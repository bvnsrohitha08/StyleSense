import { useRef, useState } from 'react';
import { RefreshCw } from 'lucide-react';
import Button from '../../components/common/Button.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import Modal from '../../components/common/Modal.jsx';
import ClosetImagePicker from './ClosetImagePicker.jsx';
import ClothingFormFields from './ClothingFormFields.jsx';
import {
  createClosetItemRequest,
  extractClosetError,
  updateClosetItemRequest,
  uploadClosetItemImageRequest,
} from './closetApi.js';

function createInitialFormState() {
  return {
    name: '',
    category: '',
    subcategory: '',
    color: '',
    fabric: '',
    brandId: '',
    size: '',
    seasons: [],
    occasions: [],
    customTags: [],
  };
}

function AddClothingInner({ onClose, brands = [], onCreated }) {
  const submitLockRef = useRef(false);

  const [formValues, setFormValues] = useState(createInitialFormState);
  const [selectedFile, setSelectedFile] = useState(null);
  const [savedItem, setSavedItem] = useState(null);
  const [fieldErrors, setFieldErrors] = useState({});
  const [submitError, setSubmitError] = useState('');
  const [uploadError, setUploadError] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);

  const validateForm = () => {
    const errors = {};
    if (!formValues.name.trim()) {
      errors.name = 'Please enter a name for this clothing item.';
    }
    if (!formValues.category.trim()) {
      errors.category = 'Please choose a category.';
    }
    setFieldErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const attemptImageUpload = async (targetItem) => {
    const uploaded = await uploadClosetItemImageRequest(
      targetItem.id,
      selectedFile,
      { onProgress: setUploadProgress }
    );
    return uploaded;
  };

  const handleSubmit = async (event) => {
    event?.preventDefault?.();
    if (submitLockRef.current || isSubmitting) return;

    setSubmitError('');
    setUploadError('');
    if (!validateForm()) return;

    submitLockRef.current = true;
    setIsSubmitting(true);
    setUploadProgress(0);

    try {
      // Reuse existing savedItem ID on retry so duplicate clothing records are never created
      const persistedItem = savedItem
        ? await updateClosetItemRequest(savedItem.id, formValues)
        : await createClosetItemRequest(formValues);

      setSavedItem(persistedItem);

      if (!selectedFile) {
        onCreated?.({ item: persistedItem, imageWarning: '', isRetryUpdate: Boolean(savedItem) });
        onClose?.();
        return;
      }

      onCreated?.({ item: persistedItem, imagePending: true, isRetryUpdate: Boolean(savedItem) });

      try {
        const withImage = await attemptImageUpload(persistedItem);
        setSavedItem(withImage);
        onCreated?.({ item: withImage, imageWarning: '', isRetryUpdate: true });
        onClose?.();
      } catch (imgError) {
        setUploadError(
          extractClosetError(
            imgError,
            'Image upload failed. Please try again.'
          )
        );
      }
    } catch (error) {
      setSubmitError(
        extractClosetError(
          error,
          'Could not save this clothing item. Please check your entries and try again.'
        )
      );
    } finally {
      submitLockRef.current = false;
      setIsSubmitting(false);
      setUploadProgress(0);
    }
  };

  const handleRetryImageOnly = async () => {
    if (!savedItem?.id || !selectedFile || submitLockRef.current || isSubmitting) {
      return;
    }

    submitLockRef.current = true;
    setIsSubmitting(true);
    setUploadError('');
    setUploadProgress(0);

    try {
      const withImage = await attemptImageUpload(savedItem);
      setSavedItem(withImage);
      onCreated?.({ item: withImage, imageWarning: '', isRetryUpdate: true });
      onClose?.();
    } catch (imgError) {
      setUploadError(
        extractClosetError(
          imgError,
          'Image upload failed. Please try again.'
        )
      );
    } finally {
      submitLockRef.current = false;
      setIsSubmitting(false);
      setUploadProgress(0);
    }
  };

  const handleDismissAfterPartialSave = () => {
    if (isSubmitting) return;
    if (savedItem && uploadError) {
      onCreated?.({
        item: savedItem,
        imageWarning: uploadError,
        isRetryUpdate: true,
      });
    }
    onClose?.();
  };

  const hasSavedMetadataPendingImage = Boolean(savedItem && uploadError);

  return (
    <Modal
      isOpen
      onClose={handleDismissAfterPartialSave}
      title={savedItem ? 'Finish adding garment photo' : 'Add to your closet'}
      description={
        savedItem
          ? `"${savedItem.name}" is saved in your closet. Retry the photo upload or close to keep it without a photo.`
          : 'Upload a photo of a piece you own and record its wardrobe details.'
      }
      size="lg"
      closeOnOverlay={!isSubmitting}
      closeOnEscape={!isSubmitting}
      footer={
        <>
          <Button
            type="button"
            variant="outline"
            disabled={isSubmitting}
            onClick={handleDismissAfterPartialSave}
          >
            {hasSavedMetadataPendingImage ? 'Close without photo' : 'Cancel'}
          </Button>
          {hasSavedMetadataPendingImage && selectedFile && (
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
            form="add-clothing-form"
            variant="primary"
            isLoading={isSubmitting}
            disabled={isSubmitting}
          >
            {isSubmitting
              ? selectedFile
                ? 'Saving & uploading...'
                : 'Saving item...'
              : savedItem
                ? selectedFile
                  ? 'Save & retry upload'
                  : 'Save changes'
                : 'Save piece'}
          </Button>
        </>
      }
    >
      <form
        id="add-clothing-form"
        onSubmit={handleSubmit}
        noValidate
        className="space-y-5"
      >
        <ClosetImagePicker
          selectedFile={selectedFile}
          existingImageUrl={savedItem?.imageUrl || null}
          onSelectFile={(file) => {
            setSelectedFile(file);
            setUploadError('');
          }}
          onRemoveImage={() => {
            setSelectedFile(null);
            setUploadError('');
          }}
          uploadProgress={uploadProgress}
          disabled={isSubmitting}
        />

        {uploadError && (
          <ErrorMessage
            variant="warning"
            title={
              savedItem
                ? `Item "${savedItem.name}" saved (#${savedItem.id}), but photo upload failed`
                : 'Photo upload failed'
            }
            message={`${uploadError} Your selected image and details are preserved below — you can retry the upload without creating a duplicate item.`}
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
            title="Could not save item"
            message={submitError}
          />
        )}
      </form>
    </Modal>
  );
}

function AddClothing({ isOpen, ...props }) {
  if (!isOpen) return null;
  return <AddClothingInner {...props} />;
}

export default AddClothing;
