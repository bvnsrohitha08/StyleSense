import { useEffect, useState } from 'react';
import apiClient from '../../services/api.js';
import { CLOSET_ENDPOINTS } from './closetApi.js';

function isDirectWebUrl(url) {
  return (
    typeof url === 'string' &&
    (url.startsWith('http://') || url.startsWith('https://'))
  );
}

function isPrivateManagedUrl(url) {
  return typeof url === 'string' && url.startsWith('private://');
}

export function useAuthorizedClosetImage(itemId, imageUrl, cacheKey = '') {
  const requestKey =
    itemId && isPrivateManagedUrl(imageUrl)
      ? `${itemId}::${imageUrl}::${cacheKey || ''}`
      : '';

  const [entry, setEntry] = useState({
    key: '',
    url: '',
    failed: false,
  });

  useEffect(() => {
    if (!requestKey) return undefined;

    let cancelled = false;
    let createdObjectUrl = '';
    const controller = new AbortController();

    apiClient
      .get(CLOSET_ENDPOINTS.IMAGE(itemId), {
        responseType: 'blob',
        signal: controller.signal,
      })
      .then((response) => {
        if (cancelled) return;
        const blob = response?.data;
        if (!blob || blob.size === 0) {
          setEntry({ key: requestKey, url: '', failed: true });
          return;
        }
        createdObjectUrl = URL.createObjectURL(blob);
        setEntry({ key: requestKey, url: createdObjectUrl, failed: false });
      })
      .catch((error) => {
        if (cancelled || error?.code === 'ERR_CANCELED') return;
        setEntry({ key: requestKey, url: '', failed: true });
      });

    return () => {
      cancelled = true;
      controller.abort();
      if (createdObjectUrl) {
        URL.revokeObjectURL(createdObjectUrl);
      }
    };
  }, [itemId, requestKey]);

  if (!imageUrl) {
    return { resolvedUrl: '', isLoading: false, hasError: false };
  }

  if (isDirectWebUrl(imageUrl)) {
    return { resolvedUrl: imageUrl, isLoading: false, hasError: false };
  }

  if (!requestKey) {
    return { resolvedUrl: '', isLoading: false, hasError: true };
  }

  if (entry.key !== requestKey) {
    return { resolvedUrl: '', isLoading: true, hasError: false };
  }

  return {
    resolvedUrl: entry.url,
    isLoading: false,
    hasError: entry.failed || !entry.url,
  };
}

export default useAuthorizedClosetImage;
