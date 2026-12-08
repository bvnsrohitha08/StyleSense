import { useState } from 'react';
import {
  Check,
  MessageSquare,
  MessageSquarePlus,
  Pencil,
  Trash2,
  X,
} from 'lucide-react';
import Badge from '../../components/common/Badge.jsx';
import Button from '../../components/common/Button.jsx';
import Skeleton from '../../components/common/Skeleton.jsx';
import { formatConversationTimestamp } from './assistantApi.js';

function ChatHistory({
  conversations = [],
  activeConversationId = null,
  loading = false,
  busy = false,
  onSelectConversation,
  onStartNewChat,
  onRenameConversation,
  onDeleteConversation,
  showCloseButton = false,
  onCloseMobile,
}) {
  const [editingId, setEditingId] = useState(null);
  const [draftTitle, setDraftTitle] = useState('');
  const [confirmDeleteId, setConfirmDeleteId] = useState(null);
  const [actionBusyId, setActionBusyId] = useState(null);

  const beginRename = (conv) => {
    setConfirmDeleteId(null);
    setEditingId(conv.id);
    setDraftTitle(conv.title || `Consultation #${conv.id}`);
  };

  const cancelRename = () => {
    setEditingId(null);
    setDraftTitle('');
  };

  const commitRename = async (event, convId) => {
    event.preventDefault();
    const cleaned = draftTitle.trim();
    if (!cleaned || actionBusyId) return;
    setActionBusyId(convId);
    try {
      await onRenameConversation?.(convId, cleaned);
      setEditingId(null);
      setDraftTitle('');
    } finally {
      setActionBusyId(null);
    }
  };

  const commitDelete = async (convId) => {
    if (actionBusyId) return;
    setActionBusyId(convId);
    try {
      await onDeleteConversation?.(convId);
      setConfirmDeleteId(null);
    } finally {
      setActionBusyId(null);
    }
  };

  return (
    <aside
      aria-label="Conversation history"
      className="flex h-full min-w-0 flex-col rounded-[var(--radius-card)] border border-[var(--color-border)] bg-[var(--color-surface)] p-3.5 shadow-[var(--shadow-xs)]"
    >
      <div className="flex items-center justify-between gap-2 border-b border-[var(--color-border)] pb-3">
        <div className="flex min-w-0 items-center gap-2">
          <h2 className="font-heading text-[length:var(--text-h4)] text-[var(--color-text-primary)] truncate">
            Consultations
          </h2>
          <Badge variant="neutral" size="sm">
            {conversations.length}
          </Badge>
        </div>

        {showCloseButton && (
          <button
            type="button"
            onClick={onCloseMobile}
            aria-label="Close conversation history"
            className="inline-flex h-9 w-9 items-center justify-center rounded-[var(--radius-btn)] border border-[var(--color-border)] bg-[var(--color-surface-elevated)] text-[var(--color-text-primary)] hover:bg-[var(--color-accent-subtle)]"
          >
            <X size={16} aria-hidden="true" />
          </button>
        )}
      </div>

      <div className="pt-3">
        <Button
          type="button"
          variant="primary"
          size="sm"
          fullWidth
          disabled={busy}
          onClick={() => {
            setConfirmDeleteId(null);
            setEditingId(null);
            onStartNewChat?.();
            onCloseMobile?.();
          }}
          leftIcon={<MessageSquarePlus size={15} />}
        >
          New Conversation
        </Button>
      </div>

      <div className="mt-3 flex-1 space-y-1.5 overflow-y-auto pr-0.5 max-h-[56vh] lg:max-h-[470px]">
        {loading ? (
          <div className="space-y-2 py-1" aria-busy="true" aria-label="Loading conversations">
            <Skeleton height="44px" />
            <Skeleton height="44px" />
            <Skeleton height="44px" />
          </div>
        ) : conversations.length === 0 ? (
          <div className="rounded-[var(--radius-sm)] border border-dashed border-[var(--color-border)] bg-[#F5F3EA]/70 px-3 py-5 text-center">
            <MessageSquare
              size={18}
              className="mx-auto mb-1.5 text-[var(--color-text-muted)]"
              aria-hidden="true"
            />
            <p className="text-[length:var(--text-caption)] font-medium text-[var(--color-text-secondary)]">
              No saved sessions yet. Ask a styling question to start your lookbook dialogue.
            </p>
          </div>
        ) : (
          conversations.map((conv) => {
            const isActive = conv.id === activeConversationId;
            const isEditing = editingId === conv.id;
            const isConfirmingDelete = confirmDeleteId === conv.id;
            const isRowBusy = actionBusyId === conv.id;
            const label = conv.title || `Consultation #${conv.id}`;
            const timeLabel = formatConversationTimestamp(conv.updated_at || conv.created_at);

            if (isEditing) {
              return (
                <form
                  key={conv.id}
                  onSubmit={(e) => commitRename(e, conv.id)}
                  className="space-y-2 rounded-[var(--radius-input)] border border-[var(--color-primary)] bg-[var(--color-surface-elevated)] p-2"
                >
                  <input
                    type="text"
                    maxLength={200}
                    value={draftTitle}
                    onChange={(e) => setDraftTitle(e.target.value)}
                    aria-label="Rename conversation title"
                    autoFocus
                    disabled={isRowBusy}
                    className="min-h-[36px] w-full rounded-[var(--radius-sm)] border border-[var(--color-border-strong)] bg-[var(--color-bg)] px-2.5 py-1 text-[length:var(--text-small)] text-[var(--color-text-primary)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]"
                  />
                  <div className="flex justify-end gap-1.5">
                    <button
                      type="button"
                      onClick={cancelRename}
                      disabled={isRowBusy}
                      aria-label="Cancel rename"
                      className="inline-flex h-8 w-8 items-center justify-center rounded-[var(--radius-sm)] border border-[var(--color-border)] bg-[var(--color-surface)] text-[var(--color-text-secondary)] hover:text-[var(--color-text-primary)]"
                    >
                      <X size={14} />
                    </button>
                    <button
                      type="submit"
                      disabled={isRowBusy || !draftTitle.trim()}
                      aria-label="Save conversation title"
                      className="inline-flex h-8 w-8 items-center justify-center rounded-[var(--radius-sm)] bg-[var(--color-primary)] text-[var(--color-text-on-primary)] disabled:opacity-50"
                    >
                      <Check size={14} />
                    </button>
                  </div>
                </form>
              );
            }

            if (isConfirmingDelete) {
              return (
                <div
                  key={conv.id}
                  className="space-y-2 rounded-[var(--radius-input)] border border-[var(--color-error-border)] bg-[var(--color-error-bg)] p-2.5"
                >
                  <p className="truncate text-[length:var(--text-caption)] font-semibold text-[var(--color-text-primary)]">
                    Delete &ldquo;{label}&rdquo;?
                  </p>
                  <div className="flex items-center justify-end gap-1.5">
                    <button
                      type="button"
                      disabled={isRowBusy}
                      onClick={() => setConfirmDeleteId(null)}
                      className="min-h-[32px] rounded-[var(--radius-sm)] border border-[var(--color-border-strong)] bg-[var(--color-surface-elevated)] px-2.5 text-[11px] font-medium text-[var(--color-text-primary)]"
                    >
                      Keep
                    </button>
                    <button
                      type="button"
                      disabled={isRowBusy}
                      onClick={() => commitDelete(conv.id)}
                      className="min-h-[32px] rounded-[var(--radius-sm)] bg-[var(--color-error)] px-2.5 text-[11px] font-semibold text-white disabled:opacity-60"
                    >
                      {isRowBusy ? 'Deleting...' : 'Delete'}
                    </button>
                  </div>
                </div>
              );
            }

            return (
              <div
                key={conv.id}
                className={[
                  'group flex items-center justify-between gap-1.5 rounded-[var(--radius-input)] border px-2.5 py-2 transition-colors',
                  isActive
                    ? 'border-[var(--color-primary)] bg-[#DCE4D3]/70'
                    : 'border-[var(--color-border)] bg-[var(--color-surface-elevated)] hover:bg-[var(--color-accent-subtle)]',
                ].join(' ')}
              >
                <button
                  type="button"
                  onClick={() => {
                    onSelectConversation?.(conv.id);
                    onCloseMobile?.();
                  }}
                  aria-current={isActive ? 'true' : undefined}
                  className="min-w-0 flex-1 text-left focus:outline-none"
                >
                  <p className="truncate text-[length:var(--text-small)] font-medium text-[var(--color-text-primary)]">
                    {label}
                  </p>
                  {timeLabel && (
                    <p className="text-[11px] text-[var(--color-text-muted)]">
                      {timeLabel}
                    </p>
                  )}
                </button>

                <div className="flex shrink-0 items-center gap-0.5">
                  <button
                    type="button"
                    aria-label={`Rename ${label}`}
                    onClick={() => beginRename(conv)}
                    className="inline-flex h-7 w-7 items-center justify-center rounded text-[var(--color-text-secondary)] hover:bg-[var(--color-bg)] hover:text-[var(--color-text-primary)]"
                  >
                    <Pencil size={13} aria-hidden="true" />
                  </button>
                  <button
                    type="button"
                    aria-label={`Delete ${label}`}
                    onClick={() => {
                      setEditingId(null);
                      setConfirmDeleteId(conv.id);
                    }}
                    className="inline-flex h-7 w-7 items-center justify-center rounded text-[var(--color-text-secondary)] hover:bg-[var(--color-error-bg)] hover:text-[var(--color-error)]"
                  >
                    <Trash2 size={13} aria-hidden="true" />
                  </button>
                </div>
              </div>
            );
          })
        )}
      </div>
    </aside>
  );
}

export default ChatHistory;
