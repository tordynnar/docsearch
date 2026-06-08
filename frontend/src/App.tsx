import { useState } from "react";
import { useChat } from "@ai-sdk/react";
import { DefaultChatTransport } from "ai";
import MessageList from "./components/MessageList";
import ChatInput from "./components/ChatInput";
import EmptyState from "./components/EmptyState";

export default function App() {
  const [input, setInput] = useState("");
  const { messages, sendMessage, status } = useChat({
    transport: new DefaultChatTransport({ api: "http://localhost:8000/chat" }),
  });

  const busy = status === "streaming" || status === "submitted";

  const submit = (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || busy) return;
    sendMessage({ text: trimmed });
    setInput("");
  };

  return (
    <div className="app">
      <header className="app-header">
        <h1>doc-chat</h1>
      </header>
      <div className="scroll-area">
        {messages.length === 0 ? (
          <EmptyState onPick={submit} />
        ) : (
          <div className="conversation">
            <MessageList messages={messages} streaming={status === "streaming"} />
          </div>
        )}
      </div>
      <div className="composer-wrap">
        <ChatInput
          input={input}
          onChange={setInput}
          onSubmit={() => submit(input)}
          disabled={busy}
        />
      </div>
    </div>
  );
}
