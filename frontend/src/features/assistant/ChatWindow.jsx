import { useEffect, useRef } from 'react';
import { Link } from 'react-router-dom';
import {
  Bot,
  Fingerprint,
  History,
  MessageSquarePlus,
  Shirt,
  SlidersHorizontal,
  Sparkles,
} from 'lucide-react';
import Badge from '../../components/common/Badge.jsx';
import Button from '../../components/common/Button.jsx';
import Card from '../../components/common/Card.jsx';
import Skeleton from '../../components/common/Skeleton.jsx';
import { ROUTES } from '../../utils/constants.js';
import ChatInput from './ChatInput.jsx';
import ChatMessage from './ChatMessage.jsx';
import { SUGGESTED_PROMPTS } from './assistantApi.js';

function formatContextLabel(text) {
  if (typeof text !== 'string' || !text.trim()) return '';
  return text
    .trim()
    .replace(/[_-]+/g, ' ')
    .replace(/\b\w/g, (ch) => ch.toUpperCase());
}

function ChatWindow({
  activeConversation = null,
  messages = [],
  turnMetaByMsgId = {},
  loadingMessages = false,
  sending = false,
  messageInput = '',
  imageInput = '',
  onMessageInputChange,
  onImageInputChange,
  onSend,
  onSelectSuggestion,
  failedError = null,
  onRetry,
  onDismissError,
  onOpenMobileHistory,
  onStartNewChat,
  contextLoading = false,
  closetCount = null,
  styleDna = null,
  preferences = null,
  serviceStatus = 'ready',
}) {
  const scrollContainerRef = useRef(null);
  const wasNearBottomRef = useRef(true);
  const prevMessageCountRef = useRef(0);

  const handleScroll = () => {
    const el = scrollContainerRef.current;
    if (!el) return;
    const distanceFromBottom = el.scrollHeight - el.scrollTop - el.clientHeight;
    wasNearBottomRef.current = distanceFromBottom < 90;
  };

  useEffect(() => {
    const el = scrollContainerRef.current;
    if (!el) return;
    const countChanged = messages.length !== prevMessageCountRef.current;
    prevMessageCountRef.current = messages.length;
    if ((countChanged && wasNearBottomRef.current) || sending) {
      el.scrollTo({ top: el.scrollHeight, behavior: 'smooth' });
    }
  }, [messages.length, sending]);

  const aesthetics = Array.isArray(styleDna?.aesthetics) ? styleDna.aesthetics : [];
  const preferredColors = Array.isArray(styleDna?.preferredColors)
    ? styleDna.preferredColors
    : [];

  return (
    <Card
      surface="elevated"
      padding="none"
      bordered
      className="flex min-w-0 flex-col overflow-hidden"
    >
      {/* Consultation Studio Header + Personalization Strip */}
      <div className="border-b border-[var(--color-border)] bg-[#DCE4D3]/45 px-4 py-3 sm:px-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex min-w-0 items-center gap-2">
            <button
              type="button"
              onClick={onOpenMobileHistory}
              aria-label="Open consultation history"
              className="inline-flex h-9 items-center gap-1.5 rounded-[var(--radius-btn)] border border-[#B9C5AE] bg-[var(--color-surface-elevated)] px-2.5 text-[12px] font-semibold text-[var(--color-text-primary)] hover:bg-[var(--color-bg)] lg:hidden"
            >
              <History size={14} aria-hidden="true" />
              <span>History</span>
            </button>

            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="font-heading text-[length:var(--text-h4)] text-[var(--color-text-primary)] truncate">
                  {activeConversation
                    ? activeConversation.title || `Consultation #${activeConversation.id}`
                    : 'New Styling Consultation'}
                </h2>
                {serviceStatus === 'unavailable' ? (
                  <Badge variant="warning" size="sm">
                    AI Service Unavailable
                  </Badge>
                ) : serviceStatus === 'connected' ? (
                  <Badge variant="success" size="sm">
                    RAG + GroqCloud Connected
                  </Badge>
                ) : (
                  <Badge variant="neutral" size="sm">
                    Studio Ready
                  </Badge>
                )}
              </div>
            </div>
          </div>

          <Button
            type="button"
            variant="ghost"
            size="sm"
            onClick={onStartNewChat}
            leftIcon={<MessageSquarePlus size={14} />}
            className="hidden sm:inline-flex"
          >
            Reset Chat
          </Button>
        </div>

        {/* Compact Backend-Synced Personalization Summary */}
        <div className="mt-2 flex flex-wrap items-center gap-1.5 text-[11px]">
          <span className="inline-flex items-center gap-1 font-semibold uppercase tracking-[0.06em] text-[#55694C]">
            <Sparkles size={11} aria-hidden="true" />
            <span>Context:</span>
          </span>

          <Link
            to={ROUTES.CLOSET}
            className="inline-flex items-center gap-1 rounded-full border border-[#B9C5AE] bg-[var(--color-surface-elevated)] px-2.5 py-0.5 font-medium text-[var(--color-text-primary)] no-underline hover:bg-[var(--color-bg)]"
          >
            <Shirt size={11} className="text-[#55694C]" aria-hidden="true" />
            <span>
              {typeof closetCount === 'number'
                ? `${closetCount} closet ${closetCount === 1 ? 'item' : 'items'}`
                : contextLoading
                  ? 'Loading closet...'
                  : 'Closet'}
            </span>
          </Link>

          <Link
            to={ROUTES.STYLE_DNA}
            className="inline-flex items-center gap-1 rounded-full border border-[#B9C5AE] bg-[var(--color-surface-elevated)] px-2.5 py-0.5 font-medium text-[var(--color-text-primary)] no-underline hover:bg-[var(--color-bg)]"
          >
            <Fingerprint size={11} className="text-[#55694C]" aria-hidden="true" />
            <span className="max-w-[150px] truncate">
              {styleDna?.userType
                ? formatContextLabel(styleDna.userType)
                : 'Complete Style DNA'}
            </span>
          </Link>

          {aesthetics.length > 0 && (
            <Link
              to={ROUTES.STYLE_DNA_AESTHETICS}
              className="inline-flex items-center rounded-full border border-[#B9C5AE] bg-[var(--color-surface-elevated)] px-2.5 py-0.5 font-medium text-[var(--color-text-primary)] no-underline hover:bg-[var(--color-bg)]"
            >
              <span className="max-w-[160px] truncate">
                {aesthetics
                  .slice(0, 2)
                  .map((a) => a.name)
                  .join(' · ')}
              </span>
            </Link>
          )}

          {(preferences?.preferredFit ||
            (preferences?.preferredFabrics || []).length > 0) && (
            <Link
              to={ROUTES.PREFERENCES}
              className="inline-flex items-center gap-1 rounded-full border border-[#B9C5AE] bg-[var(--color-surface-elevated)] px-2.5 py-0.5 font-medium text-[var(--color-text-primary)] no-underline hover:bg-[var(--color-bg)]"
            >
              <SlidersHorizontal size={11} className="text-[#55694C]" aria-hidden="true" />
              <span className="max-w-[150px] truncate">
                {[
                  preferences?.preferredFit
                    ? formatContextLabel(preferences.preferredFit)
                    : '',
                  ...(preferences?.preferredFabrics || [])
                    .slice(0, 2)
                    .map(formatContextLabel),
                ]
                  .filter(Boolean)
                  .join(' · ')}
              </span>
            </Link>
          )}

          {preferredColors.length > 0 && (
            <span className="inline-flex items-center rounded-full border border-[#B9C5AE] bg-[var(--color-surface-elevated)] px-2.5 py-0.5 font-medium text-[var(--color-text-secondary)]">
              {preferredColors.slice(0, 3).join(', ')}
            </span>
          )}
        </div>
      </div>

      {/* Scrollable Message & Welcome Viewport */}
      <div
        ref={scrollContainerRef}
        onScroll={handleScroll}
        className="flex-1 space-y-3.5 overflow-y-auto bg-[var(--color-bg)]/55 p-4 sm:p-5 min-h-[340px] max-h-[52vh] lg:max-h-[440px]"
      >
        {loadingMessages ? (
          <div className="space-y-3" aria-busy="true" aria-label="Loading conversation messages">
            <Skeleton height="72px" />
            <Skeleton height="110px" />
          </div>
        ) : messages.length === 0 ? (
          <div className="mx-auto flex max-w-[600px] flex-col items-center justify-center py-4 text-center sm:py-6">
            <div
              aria-hidden="true"
              className="mb-3 inline-flex h-12 w-12 items-center justify-center rounded-full border border-[#C9CFC0] bg-[#DCE4D3] text-[#55694C]"
            >
              <Bot size={22} />
            </div>
            <h3 className="font-heading text-[length:var(--text-h2)] leading-tight text-[var(--color-text-primary)]">
              Your personal style companion.
            </h3>
            <p className="mt-2 max-w-[48ch] text-[length:var(--text-small)] text-[var(--color-text-secondary)]">
              Discover outfits, refine your personal style, and get fashion advice tailored to you.
            </p>

            {/* Suggested Fashion Consultation Prompts */}
            <div className="mt-5 w-full space-y-2 text-left">
              <p className="text-center text-[11px] font-semibold uppercase tracking-[0.08em] text-[#55694C]">
                Suggested styling questions
              </p>
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                {SUGGESTED_PROMPTS.map((promptText) => (
                  <button
                    key={promptText}
                    type="button"
                    disabled={sending}
                    onClick={() => onSelectSuggestion?.(promptText)}
                    className="flex min-h-[44px] items-center justify-between gap-2 rounded-[var(--radius-card)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-3.5 py-2.5 text-left text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)] shadow-[var(--shadow-xs)] transition-colors hover:border-[var(--color-primary)] hover:bg-[#DCE4D3]/45 focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)] disabled:opacity-60"
                  >
                    <span>{promptText}</span>
                    <Sparkles
                      size={13}
                      className="shrink-0 text-[var(--color-primary)]"
                      aria-hidden="true"
                    />
                  </button>
                ))}
              </div>
            </div>
          </div>
        ) : (
          <>
            {messages.map((msg) => (
              <ChatMessage
                key={msg.id}
                message={msg}
                turnMeta={turnMetaByMsgId[msg.id] || null}
              />
            ))}

            {sending && (
              <div
                aria-live="polite"
                className="flex items-center gap-3 rounded-[var(--radius-card)] border border-[#C9CFC0] bg-[var(--color-surface-elevated)] px-4 py-3 text-[length:var(--text-small)] text-[var(--color-text-secondary)]"
              >
                <span className="inline-flex h-7 w-7 items-center justify-center rounded-full bg-[#DCE4D3] text-[#55694C]">
                  <Bot size={14} aria-hidden="true" />
                </span>
                <span>Reviewing your wardrobe &amp; Style DNA...</span>
              </div>
            )}
          </>
        )}
      </div>

      {/* Message Composer */}
      <ChatInput
        value={messageInput}
        imageValue={imageInput}
        onChangeValue={onMessageInputChange}
        onChangeImageValue={onImageInputChange}
        onSubmit={onSend}
        sending={sending}
        failedError={failedError}
        onRetry={onRetry}
        onDismissError={onDismissError}
      />
    </Card>
  );
}

export default ChatWindow;
