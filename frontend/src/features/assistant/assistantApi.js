import { apiClient, extractApiError, isMockApiMode } from '../../services/api.js';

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

export async function listConversations(params = {}) {
  try {
    const path = isMockApiMode() ? '/conversations' : '/assistant/conversations';
    const response = await apiClient.get(path, { params });
    return normalizeCollection(response.data);
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to load conversations.'), {
      cause: error,
    });
  }
}

export async function createConversation(title = null) {
  try {
    const path = isMockApiMode() ? '/conversations' : '/assistant/conversations';
    const payload = title ? { title } : {};
    const response = await apiClient.post(path, payload);
    return response.data;
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to create conversation.'), {
      cause: error,
    });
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
    throw new Error(extractApiError(error, 'Failed to load conversation history.'), {
      cause: error,
    });
  }
}

export async function renameConversation(conversationId, title) {
  if (isMockApiMode()) {
    throw new Error('Renaming conversations is only available on the production backend.');
  }
  try {
    const response = await apiClient.patch(
      `/assistant/conversations/${conversationId}`,
      { title }
    );
    return response.data;
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to rename conversation.'), {
      cause: error,
    });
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
    throw new Error(extractApiError(error, 'Failed to delete conversation.'), {
      cause: error,
    });
  }
}

export async function sendAssistantMessage({
  message,
  conversation_id = null,
  title = null,
  image_url = null,
}) {
  try {
    if (isMockApiMode()) {
      let targetConversationId = conversation_id;
      if (!targetConversationId) {
        const created = await createConversation(title || message.slice(0, 60));
        targetConversationId = created.id;
      }
      const response = await apiClient.post(
        `/conversations/${targetConversationId}/messages`,
        {
          content: message,
          image_url: image_url || null,
        }
      );
      const data = response.data || {};
      return {
        conversation_id: targetConversationId,
        user_message: data.user_message || {
          id: Date.now(),
          conversation_id: targetConversationId,
          role: 'user',
          content: message,
          image_url: image_url || null,
        },
        assistant_message: data.assistant_message || {
          id: Date.now() + 1,
          conversation_id: targetConversationId,
          role: 'assistant',
          content: data.reply || '',
          image_url: null,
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

    const payload = {
      message,
      conversation_id: conversation_id || null,
      title: title || null,
      image_url: image_url || null,
    };
    const response = await apiClient.post('/assistant/chat', payload);
    return response.data;
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to get fashion assistant response.'), {
      cause: error,
    });
  }
}
