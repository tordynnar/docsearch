import type { UIMessage } from "ai";
import Reasoning from "./Reasoning";

interface Props {
  messages: UIMessage[];
  streaming: boolean;
}

type ToolPart = {
  type: string;
  state: "input-streaming" | "input-available" | "output-available" | "output-error";
  toolCallId?: string;
  input?: unknown;
  output?: unknown;
  errorText?: string;
};

type TextPart = { type: "text"; text: string };
type ReasoningPart = { type: "reasoning"; text: string };
type SourceUrlPart = { type: "source-url"; url: string; title?: string };

function toolName(part: ToolPart): string {
  if (part.type === "dynamic-tool") {
    return (part as ToolPart & { toolName?: string }).toolName ?? "tool";
  }
  return part.type.replace(/^tool-/, "");
}

function formatJson(value: unknown, max = 1000): string {
  const s = typeof value === "string" ? value : JSON.stringify(value, null, 2);
  return s.length > max ? s.slice(0, max) + "…" : s;
}

function isToolPart(p: { type: string }): p is ToolPart {
  return p.type.startsWith("tool-") || p.type === "dynamic-tool";
}

export default function MessageList({ messages, streaming }: Props) {
  return (
    <>
      {messages.map((m, idx) => {
        const isLastMessage = idx === messages.length - 1;
        const lastPartIdx = m.parts.length - 1;
        // Sources are metadata about the whole turn, not a chronological step —
        // pull them out and render in a footer block.
        const sourceParts = m.parts.filter(
          (p) => p.type === "source-url",
        ) as unknown as SourceUrlPart[];
        const inlineParts = m.parts.filter((p) => p.type !== "source-url");

        return (
          <div key={m.id} className={`message message-${m.role}`} data-role={m.role}>
            {inlineParts.map((part, i) => {
              const isLastInlinePart =
                isLastMessage &&
                m.role === "assistant" &&
                streaming &&
                m.parts.indexOf(part) === lastPartIdx;

              if (part.type === "reasoning") {
                const r = part as unknown as ReasoningPart;
                return (
                  <Reasoning key={i} text={r.text} isStreaming={isLastInlinePart} />
                );
              }

              if (part.type === "text") {
                const t = part as unknown as TextPart;
                return (
                  <div key={i} className="bubble">
                    {t.text}
                    {isLastInlinePart && (
                      <span className="streaming-dot" aria-hidden />
                    )}
                  </div>
                );
              }

              if (isToolPart(part)) {
                const tp = part as unknown as ToolPart;
                return (
                  <details key={i} className="tool-call" data-state={tp.state}>
                    <summary>
                      <span className="tool-name">{toolName(tp)}</span>
                      <span className="tool-state">{tp.state}</span>
                    </summary>
                    <div className="tool-body">
                      {tp.input !== undefined && (
                        <div className="tool-block">
                          <div className="tool-block-label">input</div>
                          <pre>{formatJson(tp.input)}</pre>
                        </div>
                      )}
                      {tp.output !== undefined && (
                        <div className="tool-block">
                          <div className="tool-block-label">output</div>
                          <pre>{formatJson(tp.output)}</pre>
                        </div>
                      )}
                      {tp.errorText && (
                        <div className="tool-block">
                          <div className="tool-block-label">error</div>
                          <pre>{tp.errorText}</pre>
                        </div>
                      )}
                    </div>
                  </details>
                );
              }

              return null;
            })}

            {/* A bubble with just the streaming dot while we wait for the first
                part to arrive (no reasoning, no text, no tool yet). */}
            {isLastMessage &&
              m.role === "assistant" &&
              streaming &&
              inlineParts.length === 0 && (
                <div className="bubble">
                  <span className="streaming-dot" aria-hidden />
                </div>
              )}

            {sourceParts.length > 0 && (
              <div className="sources" data-role="sources">
                {sourceParts.map((p, i) => (
                  <div key={i} className="source-card">
                    <div className="source-card-label">source</div>
                    <div className="source-card-title">{p.title || p.url}</div>
                  </div>
                ))}
              </div>
            )}
          </div>
        );
      })}
    </>
  );
}
