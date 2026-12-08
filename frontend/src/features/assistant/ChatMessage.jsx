import { Fragment } from 'react';
import { BookOpen, Bot, Shirt, Sparkles, User } from 'lucide-react';
import Badge from '../../components/common/Badge.jsx';
import useAuthorizedClosetImage from '../closet/useAuthorizedClosetImage.js';
import { formatConversationTimestamp } from './assistantApi.js';

function renderInlineFormatting(text, keyPrefix) {
  if (typeof text !== 'string' || !text) return null;
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
  return parts.map((part, idx) => {
    const key = `${keyPrefix}-${idx}`;
    if (part.startsWith('**') && part.endsWith('**') && part.length > 4) {
      return (
        <strong key={key} className="font-semibold text-[var(--color-text-primary)]">
          {part.slice(2, -2)}
        </strong>
      );
    }
    if (part.startsWith('`') && part.endsWith('`') && part.length > 2) {
      return (
        <code
          key={key}
          className="rounded bg-[var(--color-bg)] px-1 py-0.5 text-[0.9em] text-[var(--color-primary)]"
        >
          {part.slice(1, -1)}
        </code>
      );
    }
    return <Fragment key={key}>{part}</Fragment>;
  });
}

function SafeAssistantMarkdown({ content }) {
  const lines = String(content || '').replace(/\r\n/g, '\n').split('\n');
  const blocks = [];
  let i = 0;

  while (i < lines.length) {
    const rawLine = lines[i];
    const trimmed = rawLine.trim();

    if (!trimmed) {
      i += 1;
      continue;
    }

    if (/^#{1,3}\s+/.test(trimmed)) {
      const headingText = trimmed.replace(/^#{1,3}\s+/, '');
      blocks.push({ type: 'heading', text: headingText, key: `h-${i}` });
      i += 1;
      continue;
    }

    if (/^[-*•]\s+/.test(trimmed)) {
      const listItems = [];
      const start = i;
      while (i < lines.length && /^[-*•]\s+/.test(lines[i].trim())) {
        listItems.push(lines[i].trim().replace(/^[-*•]\s+/, ''));
        i += 1;
      }
      blocks.push({ type: 'ul', items: listItems, key: `ul-${start}` });
      continue;
    }

    if (/^\d+\.\s+/.test(trimmed)) {
      const listItems = [];
      const start = i;
      while (i < lines.length && /^\d+\.\s+/.test(lines[i].trim())) {
        listItems.push(lines[i].trim().replace(/^\d+\.\s+/, ''));
        i += 1;
      }
      blocks.push({ type: 'ol', items: listItems, key: `ol-${start}` });
      continue;
    }

    const paragraphLines = [];
    const start = i;
    while (
      i < lines.length &&
      lines[i].trim() &&
      !/^#{1,3}\s+/.test(lines[i].trim()) &&
      !/^[-*•]\s+/.test(lines[i].trim()) &&
      !/^\d+\.\s+/.test(lines[i].trim())
    ) {
      paragraphLines.push(lines[i].trim());
      i += 1;
    }
    blocks.push({
      type: 'p',
      text: paragraphLines.join(' '),
      key: `p-${start}`,
    });
  }

  return (
    <div className="space-y-2 text-[length:var(--text-small)] leading-relaxed text-[var(--color-text-primary)]">
      {blocks.map((block) => {
        if (block.type === 'heading') {
          return (
            <h3
              key={block.key}
              className="pt-1 font-heading text-[length:var(--text-h4)] text-[var(--color-text-primary)]"
            >
              {renderInlineFormatting(block.text, block.key)}
            </h3>
          );
        }
        if (block.type === 'ul') {
          return (
            <ul key={block.key} className="list-disc space-y-1 pl-5">
              {block.items.map((item, idx) => (
                <li key={`${block.key}-${idx}`}>
                  {renderInlineFormatting(item, `${block.key}-${idx}`)}
                </li>
              ))}
            </ul>
          );
        }
        if (block.type === 'ol') {
          return (
            <ol key={block.key} className="list-decimal space-y-1 pl-5">
              {block.items.map((item, idx) => (
                <li key={`${block.key}-${idx}`}>
                  {renderInlineFormatting(item, `${block.key}-${idx}`)}
                </li>
              ))}
            </ol>
          );
        }
        return (
          <p key={block.key}>{renderInlineFormatting(block.text, block.key)}</p>
        );
      })}
    </div>
  );
}

function MatchedClosetChip({ item }) {
  const { resolvedUrl, hasError } = useAuthorizedClosetImage(
    item?.id,
    item?.image_url || item?.imageUrl || '',
    item?.updated_at || item?.updatedAt || ''
  );

  return (
    <span className="inline-flex items-center gap-1.5 rounded-full border border-[var(--color-border)] bg-[var(--color-surface)] px-2 py-0.5 text-[11px] font-medium text-[var(--color-text-primary)]">
      {resolvedUrl && !hasError ? (
        <img
          src={resolvedUrl}
          alt={item?.name || 'Closet garment'}
          className="h-4 w-4 rounded-full object-cover"
        />
      ) : (
        <Shirt size={12} className="text-[#55694C]" aria-hidden="true" />
      )}
      <span className="max-w-[130px] truncate">{item?.name}</span>
      {item?.color && (
        <span className="text-[var(--color-text-muted)]">· {item.color}</span>
      )}
    </span>
  );
}

function isRenderableChatImage(url) {
  return (
    typeof url === 'string' &&
    (url.startsWith('https://') || url.startsWith('data:image/'))
  );
}

function ChatMessage({ message, turnMeta = null }) {
  const isUser = message?.role === 'user';
  const timestamp = formatConversationTimestamp(message?.created_at);
  const retrievedContext = !isUser ? turnMeta?.retrieved_context || null : null;
  const sources = !isUser && Array.isArray(turnMeta?.sources) ? turnMeta.sources : [];
  const matchedWardrobeItems = Array.isArray(retrievedContext?.matched_wardrobe_items)
    ? retrievedContext.matched_wardrobe_items
    : [];

  return (
    <article
      className={[
        'flex gap-3 rounded-[var(--radius-card)] border p-3.5 sm:p-4',
        isUser
          ? 'border-[#C9CFC0] bg-[#DCE4D3]/35'
          : 'border-[var(--color-border)] bg-[var(--color-surface-elevated)] shadow-[var(--shadow-xs)]',
      ].join(' ')}
    >
      <div
        aria-hidden="true"
        className={[
          'mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-full border',
          isUser
            ? 'border-[#B9C5AE] bg-[#DCE4D3] text-[#30392B]'
            : 'border-[var(--color-primary)] bg-[var(--color-primary)] text-[var(--color-text-on-primary)]',
        ].join(' ')}
      >
        {isUser ? <User size={15} /> : <Bot size={15} />}
      </div>

      <div className="min-w-0 flex-1 space-y-2.5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-[11px] font-semibold uppercase tracking-[0.06em] text-[var(--color-text-secondary)]">
              {isUser ? 'You' : 'StyleSense AI Stylist'}
            </span>
            {!isUser && turnMeta?.model && (
              <Badge variant="neutral" size="sm">
                {turnMeta.model}
              </Badge>
            )}
          </div>
          {timestamp && (
            <time
              dateTime={message?.created_at}
              className="text-[11px] text-[var(--color-text-muted)]"
            >
              {timestamp}
            </time>
          )}
        </div>

        {isUser ? (
          <p className="whitespace-pre-wrap break-words text-[length:var(--text-small)] leading-relaxed text-[var(--color-text-primary)]">
            {message?.content}
          </p>
        ) : (
          <SafeAssistantMarkdown content={message?.content} />
        )}

        {isRenderableChatImage(message?.image_url) && (
          <div className="inline-block overflow-hidden rounded-[var(--radius-sm)] border border-[var(--color-border)] bg-[#F5F3EA] p-1">
            <img
              src={message.image_url}
              alt="Attached styling reference"
              className="max-h-44 max-w-full rounded-[var(--radius-sm)] object-contain"
            />
          </div>
        )}

        {/* Turn Grounding & Sources (when returned for this assistant message) */}
        {!isUser && (matchedWardrobeItems.length > 0 || sources.length > 0) && (
          <div className="space-y-2 border-t border-[var(--color-border)] pt-2.5 text-[11px]">
            {matchedWardrobeItems.length > 0 && (
              <div className="space-y-1">
                <div className="flex items-center gap-1 font-semibold uppercase tracking-[0.05em] text-[#55694C]">
                  <Sparkles size={11} aria-hidden="true" />
                  <span>Closet pieces referenced</span>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {matchedWardrobeItems.slice(0, 6).map((item) => (
                    <MatchedClosetChip key={item.id} item={item} />
                  ))}
                </div>
              </div>
            )}

            {sources.length > 0 && (
              <div className="space-y-1">
                <div className="flex items-center gap-1 font-semibold uppercase tracking-[0.05em] text-[var(--color-text-secondary)]">
                  <BookOpen size={11} aria-hidden="true" />
                  <span>Fashion Knowledge Sources</span>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {sources.slice(0, 5).map((src, idx) => {
                    const label = src.source_title || src.title || src.source;
                    return (
                      <span
                        key={`${src.chunk_index}-${idx}`}
                        className="rounded-full border border-[var(--color-border)] bg-[var(--color-bg)] px-2 py-0.5 text-[11px] text-[var(--color-text-secondary)]"
                      >
                        {src.publisher ? `${label} (${src.publisher})` : label}
                      </span>
                    );
                  })}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </article>
  );
}

export default ChatMessage;
