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

function getEndpointBase() {
  return isMockApiMode() ? '/calendar/events' : '/calendar';
}

export async function listCalendarEvents(params = {}) {
  try {
    const cleanParams = Object.fromEntries(
      Object.entries(params).filter(
        ([, val]) => val !== '' && val !== null && val !== undefined
      )
    );
    const response = await apiClient.get(getEndpointBase(), { params: cleanParams });
    return normalizeCollection(response.data);
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to load calendar events.'), {
      cause: error,
    });
  }
}

export async function createCalendarEvent(payload) {
  try {
    const body = {
      title: payload.title,
      event_date: payload.event_date,
      occasion: payload.occasion || null,
      notes: payload.notes || null,
    };
    if (payload.outfit_id) {
      body.outfit_id = Number(payload.outfit_id);
    } else if (Array.isArray(payload.clothing_item_ids) && payload.clothing_item_ids.length > 0) {
      body.clothing_item_ids = payload.clothing_item_ids.map((id) => Number(id));
    }
    const response = await apiClient.post(getEndpointBase(), body);
    return response.data;
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to schedule outfit event.'), {
      cause: error,
    });
  }
}

export async function updateCalendarEvent(eventId, payload) {
  try {
    const response = await apiClient.patch(`${getEndpointBase()}/${eventId}`, payload);
    return response.data;
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to update calendar event.'), {
      cause: error,
    });
  }
}

export async function deleteCalendarEvent(eventId) {
  try {
    const response = await apiClient.delete(`${getEndpointBase()}/${eventId}`);
    return response.data;
  } catch (error) {
    throw new Error(extractApiError(error, 'Failed to delete calendar event.'), {
      cause: error,
    });
  }
}
