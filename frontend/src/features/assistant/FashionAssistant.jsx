import { useCallback, useEffect, useRef, useState } from 'react';
import { MessageSquarePlus } from 'lucide-react';
import Button from '../../components/common/Button.jsx';
import ErrorMessage from '../../components/common/ErrorMessage.jsx';
import { useAuth } from '../../hooks/useAuth.js';
import { listClosetItemsRequest } from '../closet/closetApi.js';
import { getUserPreferencesBundleRequest } from '../preferences/preferencesApi.js';
import { getStyleDnaRequest } from '../styleDNA/styleDNAApi.js';
import ChatHistory from './ChatHistory.jsx';
import ChatWindow from './ChatWindow.jsx';
import {
  deleteConversation,
  getConversationDetail,
  listConversations,
  renameConversation,
  sendAssistantMessage,
} from './assistantApi.js';

function FashionAssistantContent() {
  const [loadingList, setLoadingList] = useState(true);
  const [loadingMessages, setLoadingMessages] = useState(false);
  const [contextLoading, setContextLoading] = useState(true);
  const [sending, setSending] = useState(false);

  const [conversations, setConversations] = useState([]);
  const [activeConversationId, setActiveConversationId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [turnMetaByMsgId, setTurnMetaByMsgId] = useState({});

  const [closetCount, setClosetCount] = useState(null);
  const [styleDna, setStyleDna] = useState(null);
  const [preferences, setPreferences] = useState(null);

  const [messageInput, setMessageInput] = useState('');
  const [imageInput, setImageInput] = useState('');
  const [lastFailedSubmission, setLastFailedSubmission] = useState(null);

  const [pageError, setPageError] = useState('');
  const [composerError, setComposerError] = useState(null);
  const [serviceStatus, setServiceStatus] = useState('ready');
  const [mobileHistoryOpen, setMobileHistoryOpen] = useState(false);

  const sendingLockRef = useRef(false);
  const convFetchSeqRef = useRef(0);

  const refreshConversations = useCallback(async () => {
    try {
      const response = await listConversations({ limit: 50 });
      setConversations(response.items);
      return response.items;
    } catch {
      return null;
    }
  }, []);

  useEffect(() => {
    let active = true;
    const seq = ++convFetchSeqRef.current;

    Promise.allSettled([
      listConversations({ limit: 50 }),
      listClosetItemsRequest({ limit: 100 }),
      getStyleDnaRequest(),
      getUserPreferencesBundleRequest(),
    ]).then(async ([convRes, closetRes, dnaRes, prefsRes]) => {
      if (!active || seq !== convFetchSeqRef.current) return;

      if (convRes.status === 'fulfilled') {
        const items = convRes.value.items || [];
        setConversations(items);
        if (items.length > 0) {
          const firstId = items[0].id;
          setActiveConversationId(firstId);
          setLoadingMessages(true);
          try {
            const detail = await getConversationDetail(firstId);
            if (active && seq === convFetchSeqRef.current) {
              setMessages(Array.isArray(detail.messages) ? detail.messages : []);
            }
          } catch (err) {
            if (active) {
              setPageError(err.message || 'Unable to load conversation messages.');
            }
          } finally {
            if (active) {
              setLoadingMessages(false);
            }
          }
        }
      } else {
        setPageError(
          convRes.reason?.message || 'Unable to load assistant conversations.'
        );
      }
      setLoadingList(false);

      if (closetRes.status === 'fulfilled') {
        setClosetCount(
          closetRes.value?.count ?? closetRes.value?.items?.length ?? 0
        );
      }
      if (dnaRes.status === 'fulfilled') {
        setStyleDna(dnaRes.value);
      }
      if (prefsRes.status === 'fulfilled') {
        setPreferences(prefsRes.value);
      }
      setContextLoading(false);
    });

    return () => {
      active = false;
    };
  }, []);

  const selectConversation = async (conversationId) => {
    if (!conversationId || conversationId === activeConversationId) return;
    const seq = ++convFetchSeqRef.current;
    setActiveConversationId(conversationId);
    setLoadingMessages(true);
    setPageError('');
    setComposerError(null);
    try {
      const detail = await getConversationDetail(conversationId);
      if (seq === convFetchSeqRef.current) {
        setMessages(Array.isArray(detail.messages) ? detail.messages : []);
      }
    } catch (err) {
      if (seq === convFetchSeqRef.current) {
        setPageError(err.message || 'Unable to load messages for this conversation.');
      }
    } finally {
      if (seq === convFetchSeqRef.current) {
        setLoadingMessages(false);
      }
    }
  };

  const handleStartNewChat = () => {
    convFetchSeqRef.current += 1;
    setActiveConversationId(null);
    setMessages([]);
    setPageError('');
    setComposerError(null);
    setLastFailedSubmission(null);
  };

  const handleRenameConversation = async (conversationId, newTitle) => {
    setPageError('');
    try {
      const updated = await renameConversation(conversationId, newTitle);
      setConversations((prev) =>
        prev.map((conv) => (conv.id === conversationId ? updated : conv))
      );
    } catch (err) {
      setPageError(err.message || 'Failed to rename conversation.');
    }
  };

  const handleDeleteConversation = async (conversationId) => {
    setPageError('');
    try {
      await deleteConversation(conversationId);
      const remaining = conversations.filter((c) => c.id !== conversationId);
      setConversations(remaining);
      if (activeConversationId === conversationId) {
        if (remaining.length > 0) {
          const nextId = remaining[0].id;
          setActiveConversationId(nextId);
          setLoadingMessages(true);
          try {
            const detail = await getConversationDetail(nextId);
            setMessages(Array.isArray(detail.messages) ? detail.messages : []);
          } finally {
            setLoadingMessages(false);
          }
        } else {
          setActiveConversationId(null);
          setMessages([]);
        }
      }
    } catch (err) {
      setPageError(err.message || 'Failed to delete conversation.');
    }
  };

  const submitPrompt = async (promptOverride = null, imageOverride = null) => {
    if (sendingLockRef.current) return;

    const rawText = promptOverride !== null ? promptOverride : messageInput;
    const rawImage = imageOverride !== null ? imageOverride : imageInput;
    const trimmed = String(rawText || '').trim();
    if (!trimmed) {
      setComposerError({
        message: 'Enter a styling question or select a prompt before sending.',
        technicalDetail: '',
      });
      return;
    }

    const cleanImage = String(rawImage || '').trim() || null;

    sendingLockRef.current = true;
    setSending(true);
    setPageError('');
    setComposerError(null);

    try {
      const turn = await sendAssistantMessage({
        message: trimmed,
        conversation_id: activeConversationId,
        image_url: cleanImage,
      });

      setActiveConversationId(turn.conversation_id);
      setMessages((prev) => [...prev, turn.user_message, turn.assistant_message]);

      if (turn.assistant_message?.id) {
        setTurnMetaByMsgId((prev) => ({
          ...prev,
          [turn.assistant_message.id]: {
            model: turn.model || null,
            provider: turn.provider || null,
            sources: Array.isArray(turn.sources) ? turn.sources : [],
            retrieved_context: turn.retrieved_context || null,
          },
        }));
      }

      setServiceStatus(
        turn.ai_provider_configured ? 'connected' : 'ready'
      );
      setMessageInput('');
      setImageInput('');
      setLastFailedSubmission(null);

      await refreshConversations();
    } catch (err) {
      if (err?.isServiceUnavailable) {
        setServiceStatus('unavailable');
      }
      setComposerError({
        message:
          err?.message ||
          'Your AI stylist is temporarily unavailable. Please try again shortly.',
        technicalDetail: err?.technicalDetail || '',
      });
      setMessageInput(trimmed);
      setImageInput(cleanImage || '');
      setLastFailedSubmission({
        message: trimmed,
        image_url: cleanImage,
      });

      // Refresh sidebar in case the backend persisted a new conversation thread before the AI step failed
      const latest = await refreshConversations();
      if (!activeConversationId && Array.isArray(latest) && latest.length > 0) {
        const newest = latest[0];
        if (newest?.title && trimmed.startsWith(newest.title.slice(0, 20))) {
          setActiveConversationId(newest.id);
          try {
            const detail = await getConversationDetail(newest.id);
            setMessages(Array.isArray(detail.messages) ? detail.messages : []);
          } catch {
            // Non-blocking
          }
        }
      }
    } finally {
      sendingLockRef.current = false;
      setSending(false);
    }
  };

  const handleSelectSuggestion = (promptText) => {
    setMessageInput(promptText);
    submitPrompt(promptText, imageInput);
  };

  const handleRetryFailed = () => {
    if (lastFailedSubmission) {
      submitPrompt(lastFailedSubmission.message, lastFailedSubmission.image_url);
      return;
    }
    submitPrompt(messageInput, imageInput);
  };

  useEffect(() => {
    if (!mobileHistoryOpen) return undefined;
    const handleKeyDown = (event) => {
      if (event.key === 'Escape') {
        setMobileHistoryOpen(false);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [mobileHistoryOpen]);

  const activeConversation =
    conversations.find((c) => c.id === activeConversationId) || null;

  return (
    <div className="mx-auto w-full max-w-[1200px] min-w-0 space-y-5">
      {/* Studio Header */}
      <header className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div className="min-w-0 space-y-1">
          <p className="text-[11px] sm:text-[length:var(--text-caption)] font-semibold uppercase tracking-[0.08em] text-[var(--color-primary)]">
            PERSONALIZED CONSULTATION STUDIO
          </p>
          <h1 className="font-heading text-[1.75rem] sm:text-[length:var(--text-h1)] leading-[1.12] text-[var(--color-text-primary)]">
            AI Fashion Assistant
          </h1>
          <p className="max-w-[62ch] text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
            Discuss outfit pairings, colour harmony, and wardrobe styling grounded in your Style DNA and personal digital closet.
          </p>
        </div>

        <Button
          type="button"
          variant="secondary"
          size="md"
          disabled={sending}
          onClick={handleStartNewChat}
          leftIcon={<MessageSquarePlus size={16} />}
          className="shrink-0 self-start sm:self-auto"
        >
          New Conversation
        </Button>
      </header>

      {pageError && (
        <ErrorMessage
          variant="error"
          title="Could not load consultation data"
          message={pageError}
          onDismiss={() => setPageError('')}
        />
      )}

      {/* Mobile Collapsible History Drawer */}
      {mobileHistoryOpen && (
        <div
          className="fixed inset-0 z-[var(--z-modal)] flex lg:hidden"
          role="dialog"
          aria-modal="true"
          aria-label="Consultation history"
        >
          <div
            className="fixed inset-0 bg-black/35"
            onClick={() => setMobileHistoryOpen(false)}
          />
          <div className="relative z-10 h-full w-[min(86vw,300px)] bg-[var(--color-bg)] p-3 shadow-[var(--shadow-lg)]">
            <ChatHistory
              conversations={conversations}
              activeConversationId={activeConversationId}
              loading={loadingList}
              busy={sending}
              onSelectConversation={selectConversation}
              onStartNewChat={handleStartNewChat}
              onRenameConversation={handleRenameConversation}
              onDeleteConversation={handleDeleteConversation}
              showCloseButton
              onCloseMobile={() => setMobileHistoryOpen(false)}
            />
          </div>
        </div>
      )}

      {/* Balanced Desktop Two-Panel Layout (264px Sidebar + Remaining Workspace) */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-[264px_minmax(0,1fr)] lg:items-start">
        <div className="hidden lg:block min-w-0">
          <ChatHistory
            conversations={conversations}
            activeConversationId={activeConversationId}
            loading={loadingList}
            busy={sending}
            onSelectConversation={selectConversation}
            onStartNewChat={handleStartNewChat}
            onRenameConversation={handleRenameConversation}
            onDeleteConversation={handleDeleteConversation}
          />
        </div>

        <div className="min-w-0">
          <ChatWindow
            activeConversation={activeConversation}
            messages={messages}
            turnMetaByMsgId={turnMetaByMsgId}
            loadingMessages={loadingMessages}
            sending={sending}
            messageInput={messageInput}
            imageInput={imageInput}
            onMessageInputChange={setMessageInput}
            onImageInputChange={setImageInput}
            onSend={() => submitPrompt()}
            onSelectSuggestion={handleSelectSuggestion}
            failedError={composerError}
            onRetry={handleRetryFailed}
            onDismissError={() => setComposerError(null)}
            onOpenMobileHistory={() => setMobileHistoryOpen(true)}
            onStartNewChat={handleStartNewChat}
            contextLoading={contextLoading}
            closetCount={closetCount}
            styleDna={styleDna}
            preferences={preferences}
            serviceStatus={serviceStatus}
          />
        </div>
      </div>
    </div>
  );
}

function FashionAssistant() {
  const { user } = useAuth();
  const userKey = user?.id ?? user?.email ?? 'anonymous';
  return <FashionAssistantContent key={userKey} />;
}

export default FashionAssistant;
