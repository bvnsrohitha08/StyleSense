import { apiClient, extractApiError, isMockApiMode } from '../../services/api.js';

export const ASSISTANT_LIMITS = {
  MESSAGE_MAX: 4000,
  TITLE_MAX: 200,
  IMAGE_MAX_BYTES: 3_500_000,
  ALLOWED_IMAGE_TYPES: ['image/jpeg', 'image/png', 'image/webp'],
};

export const SUGGESTED_PROMPTS = [
  'What should I wear to college today?',
  'Help me style an outfit for a party.',
  'Which colours complement my wardrobe?',
  'How can I style my existing clothes?',
  'Suggest an elegant casual look.',
  'Help me build a capsule wardrobe.',
];

export const UNAVAILABLE_FRIENDLY_MESSAGE =
  'Your AI stylist is temporarily unavailable. Please try again shortly.';

function normalizeCollection(data) {
  if (Array.isArray(data)) {
    return { items: data, count: data.length, limit: data.length, offset: 0 };
  }
  const items = Array.isArray(data?.items) ? data.items : [];
  return {
    items,
    count: typeof data?.count === 'number' ? data.count : items.length,
    limit: typeof data?.limit === 'number' ? data.limit : items.length,
    offset: typeof data?.offset === 'number' ? data.offset : 0,
  };
}

export function isAssistantServiceUnavailableError(error) {
  const status = error?.response?.status ?? error?.status ?? null;
  const code = error?.response?.data?.error_code || error?.code || '';
  if ([502, 503, 504].includes(status)) return true;
  if (
    typeof code === 'string' &&
    ['ai_service_not_configured', 'ai_service_unavailable', 'ai_service_timeout'].includes(code)
  ) {
    return true;
  }
  const message = String(error?.message || '').toLowerCase();
  return (
    message.includes('not configured') ||
    message.includes('temporarily unavailable') ||
    message.includes('timed out') ||
    message.includes('network error')
  );
}

export function buildAssistantError(error, fallbackMessage) {
  const rawMessage = extractApiError(error, fallbackMessage);
  const serviceUnavailable = isAssistantServiceUnavailableError(error);
  const friendlyMessage = serviceUnavailable
    ? UNAVAILABLE_FRIENDLY_MESSAGE
    : rawMessage;

  const wrapped = new Error(friendlyMessage, { cause: error });
  wrapped.isServiceUnavailable = serviceUnavailable;
  wrapped.technicalDetail = rawMessage;
  wrapped.status = error?.response?.status ?? null;
  wrapped.errorCode = error?.response?.data?.error_code ?? null;
  return wrapped;
}

export function formatConversationTimestamp(isoString) {
  if (!isoString) return '';
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return '';
  const now = new Date();
  const isSameDay =
    date.getFullYear() === now.getFullYear() &&
    date.getMonth() === now.getMonth() &&
    date.getDate() === now.getDate();

  if (isSameDay) {
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  }
  return date.toLocaleDateString([], { month: 'short', day: 'numeric' });
}

export function validateAssistantImageFile(file) {
  if (!file) {
    return { valid: false, error: 'No image file selected.' };
  }
  if (!ASSISTANT_LIMITS.ALLOWED_IMAGE_TYPES.includes(file.type)) {
    return {
      valid: false,
      error: 'Please select a JPEG, PNG, or WebP image.',
    };
  }
  if (file.size > ASSISTANT_LIMITS.IMAGE_MAX_BYTES) {
    return {
      valid: false,
      error: 'Image size must be 3.5 MB or smaller for assistant vision analysis.',
    };
  }
  return { valid: true, mimeType: file.type };
}

export function readImageFileAsDataUrl(file) {
  return new Promise((resolve, reject) => {
    const check = validateAssistantImageFile(file);
    if (!check.valid) {
      reject(new Error(check.error));
      return;
    }
    const reader = new FileReader();
    reader.onload = () => {
      const result = typeof reader.result === 'string' ? reader.result : '';
      if (!result.startsWith('data:image/')) {
        reject(new Error('Could not encode selected image file.'));
        return;
      }
      resolve(result);
    };
    reader.onerror = () => {
      reject(new Error('Failed to read selected image file.'));
    };
    reader.readAsDataURL(file);
  });
}

export async function listConversations(params = {}) {
  try {
    const path = isMockApiMode() ? '/conversations' : '/assistant/conversations';
    const response = await apiClient.get(path, { params });
    return normalizeCollection(response.data);
  } catch (error) {
    throw buildAssistantError(error, 'Failed to load conversations.');
  }
}

export async function createConversation(title = null) {
  try {
    const path = isMockApiMode() ? '/conversations' : '/assistant/conversations';
    const cleanTitle =
      typeof title === 'string' && title.trim()
        ? title.trim().slice(0, ASSISTANT_LIMITS.TITLE_MAX)
        : null;
    const payload = cleanTitle ? { title: cleanTitle } : {};
    const response = await apiClient.post(path, payload);
    return response.data;
  } catch (error) {
    throw buildAssistantError(error, 'Failed to create conversation.');
  }
}

export async function getConversationDetail(conversationId) {
  try {
    if (isMockApiMode()) {
      const [convRes, msgRes] = await Promise.all([
        apiClient.get(`/conversations/${conversationId}`),
        apiClient.get(`/conversations/${conversationId}/messages`),
      ]);
      const msgData = normalizeCollection(msgRes.data);
      return {
        ...convRes.data,
        messages: msgData.items,
      };
    }
    const response = await apiClient.get(`/assistant/conversations/${conversationId}`);
    return response.data;
  } catch (error) {
    throw buildAssistantError(error, 'Failed to load conversation history.');
  }
}

export async function renameConversation(conversationId, title) {
  if (isMockApiMode()) {
    throw new Error('Renaming conversations is only available on the production backend.');
  }
  try {
    const cleanTitle =
      typeof title === 'string' && title.trim()
        ? title.trim().slice(0, ASSISTANT_LIMITS.TITLE_MAX)
        : null;
    const response = await apiClient.patch(
      `/assistant/conversations/${conversationId}`,
      { title: cleanTitle }
    );
    return response.data;
  } catch (error) {
    throw buildAssistantError(error, 'Failed to rename conversation.');
  }
}

export async function deleteConversation(conversationId) {
  try {
    const path = isMockApiMode()
      ? `/conversations/${conversationId}`
      : `/assistant/conversations/${conversationId}`;
    const response = await apiClient.delete(path);
    return response.data;
  } catch (error) {
    throw buildAssistantError(error, 'Failed to delete conversation.');
  }
}

export async function sendAssistantMessage({
  message,
  conversation_id = null,
  title = null,
  image_url = null,
}) {
  const cleanMessage =
    typeof message === 'string' ? message.trim().slice(0, ASSISTANT_LIMITS.MESSAGE_MAX) : '';
  const cleanImage =
    typeof image_url === 'string' && image_url.trim() ? image_url.trim() : null;
  const cleanTitle =
    typeof title === 'string' && title.trim()
      ? title.trim().slice(0, ASSISTANT_LIMITS.TITLE_MAX)
      : null;

  try {
    if (isMockApiMode()) {
      let targetConversationId = conversation_id;
      if (!targetConversationId) {
        const created = await createConversation(cleanTitle || cleanMessage.slice(0, 60));
        targetConversationId = created.id;
      }
      const response = await apiClient.post(
        `/conversations/${targetConversationId}/messages`,
        {
          content: cleanMessage,
          image_url: cleanImage,
        }
      );
      const data = response.data || {};
      return {
        conversation_id: targetConversationId,
        user_message: data.user_message || {
          id: Date.now(),
          conversation_id: targetConversationId,
          role: 'user',
          content: cleanMessage,
          image_url: cleanImage,
          created_at: new Date().toISOString(),
        },
        assistant_message: data.assistant_message || {
          id: Date.now() + 1,
          conversation_id: targetConversationId,
          role: 'assistant',
          content: data.reply || '',
          image_url: null,
          created_at: new Date().toISOString(),
        },
        response_source: data.source || 'mock-simulated-assistant',
        ai_provider_configured: false,
        provider: 'mock-api',
        model: null,
        provider_status: 'mock',
        configuration_note: null,
        sources: [],
        retrieved_context: null,
      };
    }

    if (conversation_id) {
      const response = await apiClient.post(
        `/assistant/conversations/${conversation_id}/messages`,
        {
          message: cleanMessage,
          image_url: cleanImage,
        },
        { timeout: 95000 }
      );
      return response.data;
    }

    const response = await apiClient.post(
      '/assistant/chat',
      {
        message: cleanMessage,
        conversation_id: null,
        title: cleanTitle,
        image_url: cleanImage,
      },
      { timeout: 95000 }
    );
    return response.data;
  } catch (error) {
    throw buildAssistantError(
      error,
      'Failed to get fashion assistant response.'
    );
  }
}
