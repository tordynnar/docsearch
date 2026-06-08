interface Props {
  onPick: (text: string) => void;
}

const SUGGESTIONS = [
  {
    title: "What is the magic word?",
    desc: "Pull a fact from the .txt sample.",
  },
  {
    title: "What is the secret pass-phrase?",
    desc: "Pull a fact from the .docx sample.",
  },
  {
    title: "What is Project Wilkinson's codename?",
    desc: "Pull a fact from the .pdf sample.",
  },
  {
    title: "What documents do I have indexed?",
    desc: "Ask the assistant to list its sources.",
  },
];

export default function EmptyState({ onPick }: Props) {
  return (
    <div className="empty-state">
      <h2>What can I help with?</h2>
      <div className="suggestions">
        {SUGGESTIONS.map((s) => (
          <button
            key={s.title}
            className="suggestion"
            onClick={() => onPick(s.title)}
            data-testid="suggestion"
          >
            <div className="suggestion-title">{s.title}</div>
            <div className="suggestion-desc">{s.desc}</div>
          </button>
        ))}
      </div>
    </div>
  );
}
