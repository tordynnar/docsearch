import { useEffect, useRef, useState } from "react";
import { Brain, ChevronDown } from "lucide-react";

interface Props {
  text: string;
  isStreaming: boolean;
}

const AUTO_CLOSE_DELAY_MS = 1000;

export default function Reasoning({ text, isStreaming }: Props) {
  const [open, setOpen] = useState(false);
  const [duration, setDuration] = useState<number | null>(null);
  const [wasEverStreaming, setWasEverStreaming] = useState(false);
  const startedAtRef = useRef<number | null>(null);
  const userToggledRef = useRef(false);
  const autoClosedRef = useRef(false);

  useEffect(() => {
    if (isStreaming) {
      if (startedAtRef.current == null) startedAtRef.current = Date.now();
      setWasEverStreaming(true);
      if (!userToggledRef.current) setOpen(true);
    } else if (startedAtRef.current != null && duration == null) {
      setDuration(Math.max(1, Math.round((Date.now() - startedAtRef.current) / 1000)));
    }
  }, [isStreaming, duration]);

  useEffect(() => {
    if (isStreaming || autoClosedRef.current || userToggledRef.current) return;
    if (duration == null) return;
    const t = setTimeout(() => {
      autoClosedRef.current = true;
      setOpen(false);
    }, AUTO_CLOSE_DELAY_MS);
    return () => clearTimeout(t);
  }, [isStreaming, duration]);

  const label = isStreaming
    ? "Thinking…"
    : wasEverStreaming && duration != null
      ? `Thought for ${duration}s`
      : "Thought";

  // Use a click handler on summary (not onToggle) so we only flag the user as
  // having interacted when they actually click — programmatic setOpen() calls
  // from the streaming auto-open won't trip this.
  const onSummaryClick = (e: React.MouseEvent<HTMLElement>) => {
    e.preventDefault();
    userToggledRef.current = true;
    setOpen((o) => !o);
  };

  return (
    <details className="reasoning" open={open} data-streaming={isStreaming}>
      <summary onClick={onSummaryClick}>
        <Brain className="reasoning-icon" aria-hidden />
        <span className={isStreaming ? "reasoning-label shimmer" : "reasoning-label"}>
          {label}
        </span>
        <ChevronDown className="reasoning-chevron" aria-hidden />
      </summary>
      <div className="reasoning-body">{text}</div>
    </details>
  );
}
