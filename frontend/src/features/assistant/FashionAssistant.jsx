import { useEffect, useState } from 'react';
import { Bot, Image as ImageIcon, MessageSquarePlus, Send, Trash2, User } from 'lucide-react';
import Badge from '../../components/common/Badge.jsx';
import Button from '../../components/common/Button.jsx';
import Card from '../../components/common/Card.jsx';
import EmptyState from '../../components/common/EmptyState.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import Input from '../../components/common/Input.jsx';
import Loader from '../../components/common/Loader.jsx';
import {
  deleteConversation,
  getConversationDetail,
  listConversations,
  sendAssistantMessage,
} from './assistantApi.js';

function FashionAssistant() {
  const [loadingList, setLoadingList] = useState(true);
  const [loadingMessages, setLoadingMessages] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState('');

  const [conversations, setConversations] = useState([]);
  const [activeConversationId, setActiveConversationId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [lastTurnMeta, setLastTurnMeta] = useState(null);

  const [messageInput, setMessageInput] = useState('');
  const [imageUrlInput, setImageUrlInput] = useState('');
  const [showImageField, setShowImageField] = useState(false);

  useEffect(() => {
    let active = true;

    async function initConversations() {
      try {
        const response = await listConversations({ limit: 50 });
        if (!active) return;
        setConversations(response.items);
        if (response.items.length > 0) {
          const firstId = response.items[0].id;
          setActiveConversationId(firstId);
          setLoadingMessages(true);
          const detail = await getConversationDetail(firstId);
          if (active) {
            setMessages(Array.isArray(detail.messages) ? detail.messages : []);
            setLoadingMessages(false);
          }
        }
      } catch (err) {
        if (active) {
          setError(err.message || 'Unable to load assistant conversations.');
          setLoadingMessages(false);
        }
      } finally {
        if (active) {
          setLoadingList(false);
        }
      }
    }

    initConversations();
    return () => {
      active = false;
    };
  }, []);

  const selectConversation = async (conversationId) => {
    setActiveConversationId(conversationId);
    setLoadingMessages(true);
    setError('');
    try {
      const detail = await getConversationDetail(conversationId);
      setMessages(Array.isArray(detail.messages) ? detail.messages : []);
    } catch (err) {
      setError(err.message || 'Unable to load messages for this conversation.');
    } finally {
      setLoadingMessages(false);
    }
  };

  const handleStartNewChat = () => {
    setActiveConversationId(null);
    setMessages([]);
    setLastTurnMeta(null);
    setError('');
  };

  const handleDeleteConversation = async (convId) => {
    setError('');
    try {
      await deleteConversation(convId);
      const remaining = conversations.filter((c) => c.id !== convId);
      setConversations(remaining);
      if (activeConversationId === convId) {
        setLastTurnMeta(null);
        if (remaining.length > 0) {
          await selectConversation(remaining[0].id);
        } else {
          setActiveConversationId(null);
          setMessages([]);
        }
      }
    } catch (err) {
      setError(err.message || 'Failed to delete conversation.');
    }
  };

  const handleSendMessage = async (e) => {
    e.preventDefault();
    const trimmed = messageInput.trim();
    if (!trimmed) {
      setError('Enter a styling question or request before sending.');
      return;
    }

    setSending(true);
    setError('');
    try {
      const turn = await sendAssistantMessage({
        message: trimmed,
        conversation_id: activeConversationId,
        image_url: imageUrlInput.trim() || null,
      });

      setActiveConversationId(turn.conversation_id);
      setMessages((prev) => [...prev, turn.user_message, turn.assistant_message]);
      setLastTurnMeta({
        conversation_id: turn.conversation_id,
        model: turn.model,
        provider: turn.provider,
        sources: Array.isArray(turn.sources) ? turn.sources : [],
        retrieved_context: turn.retrieved_context || null,
      });
      setMessageInput('');
      setImageUrlInput('');

      const refreshed = await listConversations({ limit: 50 });
      setConversations(refreshed.items);
    } catch (err) {
      setError(
        err.message ||
          'Assistant request failed. Verify backend and standalone AI service connectivity.'
      );
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.08em] text-[var(--color-primary)]">
            Personalized Styling AI
          </p>
          <h1 className="font-heading text-[length:var(--text-h2)] font-semibold">
            AI Fashion Assistant
          </h1>
          <p className="text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
            Ask styling questions grounded in your Style DNA, digital closet, and shared
            fashion knowledge base via the backend AI orchestrator.
          </p>
        </div>
        <Button
          type="button"
          variant="secondary"
          onClick={handleStartNewChat}
          leftIcon={<MessageSquarePlus size={16} />}
        >
          New Conversation
        </Button>
      </div>

      {error && (
        <ErrorMessage
          variant="error"
          title="Assistant request error"
          message={error}
          onDismiss={() => setError('')}
        />
      )}

      <div className="grid gap-5 lg:grid-cols-12">
        <Card className="lg:col-span-4 space-y-3" padding="sm">
          <div className="flex items-center justify-between border-b border-[var(--color-border)] pb-2.5">
            <h2 className="font-heading text-[length:var(--text-h3)] font-semibold">
              Conversations
            </h2>
            <Badge variant="neutral">{conversations.length}</Badge>
          </div>

          {loadingList ? (
            <Loader mode="inline" message="Loading history..." />
          ) : conversations.length === 0 ? (
            <p className="py-6 text-center text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
              No saved conversations yet. Send a message to begin.
            </p>
          ) : (
            <div className="space-y-1.5 max-h-[460px] overflow-y-auto pr-1">
              {conversations.map((conv) => {
                const active = conv.id === activeConversationId;
                return (
                  <div
                    key={conv.id}
                    className={[
                      'flex items-center justify-between gap-2 rounded-[var(--radius-input)] border px-3 py-2 transition-colors',
                      active
                        ? 'border-[var(--color-primary)] bg-[var(--color-primary)]/10'
                        : 'border-[var(--color-border)] hover:bg-[var(--color-accent)]',
                    ].join(' ')}
                  >
                    <button
                      type="button"
                      onClick={() => selectConversation(conv.id)}
                      className="min-w-0 flex-1 text-left"
                    >
                      <p className="truncate text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
                        {conv.title || `Conversation #${conv.id}`}
                      </p>
                    </button>
                    <button
                      type="button"
                      aria-label={`Delete ${conv.title || 'conversation'}`}
                      onClick={() => handleDeleteConversation(conv.id)}
                      className="rounded p-1 text-[var(--color-text-secondary)] hover:text-[var(--color-error)]"
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>
                );
              })}
            </div>
          )}
        </Card>

        <Card className="lg:col-span-8 flex flex-col justify-between gap-4 min-h-[520px]">
          <div className="space-y-4 overflow-y-auto max-h-[420px] pr-1">
            {loadingMessages ? (
              <Loader mode="section" message="Loading messages..." />
            ) : messages.length === 0 ? (
              <EmptyState
                icon={<Bot size={24} />}
                title="Start a styling session"
                description="Ask about outfit pairings for an upcoming event, fabric combinations, or attach an authorized garment image URL."
              />
            ) : (
              messages.map((msg) => {
                const isUser = msg.role === 'user';
                return (
                  <div
                    key={msg.id}
                    className={[
                      'flex gap-3 rounded-[var(--radius-card)] border p-3.5',
                      isUser
                        ? 'border-[var(--color-border)] bg-[var(--color-bg)]'
                        : 'border-[var(--color-primary)]/25 bg-[var(--color-surface-elevated)]',
                    ].join(' ')}
                  >
                    <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[var(--color-accent)] text-[var(--color-primary)]">
                      {isUser ? <User size={15} /> : <Bot size={15} />}
                    </div>
                    <div className="min-w-0 flex-1 space-y-2">
                      <div className="flex items-center gap-2">
                        <span className="text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.04em]">
                          {isUser ? 'You' : 'StyleSense AI'}
                        </span>
                      </div>
                      <p className="whitespace-pre-wrap text-[length:var(--text-small)] text-[var(--color-text-primary)]">
                        {msg.content}
                      </p>
                      {msg.image_url &&
                        (msg.image_url.startsWith('https://') ||
                          msg.image_url.startsWith('data:image/')) && (
                          <img
                            src={msg.image_url}
                            alt="Attached styling reference"
                            className="max-h-40 rounded-[var(--radius-input)] border border-[var(--color-border)] object-contain"
                          />
                        )}
                    </div>
                  </div>
                );
              })
            )}
          </div>

          {lastTurnMeta &&
            lastTurnMeta.conversation_id === activeConversationId && (
              <div className="rounded-[var(--radius-input)] border border-[var(--color-border)] bg-[var(--color-bg)] p-3 text-[length:var(--text-caption)] text-[var(--color-text-secondary)] space-y-1.5">
                <div className="flex flex-wrap items-center gap-2">
                  {lastTurnMeta.model && (
                    <Badge variant="neutral">Model: {lastTurnMeta.model}</Badge>
                  )}
                  {lastTurnMeta.retrieved_context && (
                    <span>
                      Matched {lastTurnMeta.retrieved_context.matched_wardrobe_items}{' '}
                      wardrobe items • {lastTurnMeta.retrieved_context.history_messages_used}{' '}
                      history turns
                    </span>
                  )}
                </div>
                {lastTurnMeta.sources.length > 0 && (
                  <div>
                    <span className="font-semibold text-[var(--color-text-primary)]">
                      Retrieved Sources:{' '}
                    </span>
                    {lastTurnMeta.sources
                      .map((src) => {
                        const label = src.source_title || src.title || src.source;
                        return src.publisher ? `${label} (${src.publisher})` : label;
                      })
                      .join(', ')}
                  </div>
                )}
              </div>
            )}

          <form
            onSubmit={handleSendMessage}
            className="space-y-3 border-t border-[var(--color-border)] pt-3"
          >
            {showImageField && (
              <Input
                id="assistant-image-url"
                label="Authorized Image URL (Optional)"
                placeholder="https://res.cloudinary.com/... or data:image/..."
                value={imageUrlInput}
                onChange={(e) => setImageUrlInput(e.target.value)}
                helperText="Validated by backend ownership & URL checks before forwarding to AI vision."
              />
            )}

            <div className="flex flex-col gap-2 sm:flex-row">
              <textarea
                id="assistant-message-input"
                rows={2}
                value={messageInput}
                onChange={(e) => setMessageInput(e.target.value)}
                placeholder="Ask e.g., What should I wear for a summer client dinner?"
                className="min-h-[44px] flex-1 rounded-[var(--radius-input)] border border-[var(--color-border-strong)] bg-[var(--color-surface)] px-3 py-2 text-[length:var(--text-small)]"
              />
              <div className="flex items-end gap-2">
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => setShowImageField((prev) => !prev)}
                  leftIcon={<ImageIcon size={15} />}
                >
                  {showImageField ? 'Hide Image' : 'Image'}
                </Button>
                <Button
                  type="submit"
                  loading={sending}
                  leftIcon={<Send size={15} />}
                >
                  Send
                </Button>
              </div>
            </div>
          </form>
        </Card>
      </div>
    </div>
  );
}

export default FashionAssistant;
