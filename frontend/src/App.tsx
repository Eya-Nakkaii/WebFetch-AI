import { useRef, useState, type FormEvent } from "react";
import { TopNav } from "./components/TopNav";
import { FetchMascot } from "./components/FetchMascot";
import { QuestionField } from "./components/QuestionField";
import { SearchButton } from "./components/SearchButton";
import { HistoryDialog } from "./components/HistoryDialog";
import { AnswerSheet } from "./components/AnswerSheet";
import { Feedback } from "./components/Feedback";
import { ApiError, type AskResult, type HistoryEntry } from "./lib/types";
import { askQuestion } from "./lib/api";

interface Banner {
  message: string;
  onRetry: () => void;
}

export default function App() {
  const [question, setQuestion] = useState("");

  const [askLoading, setAskLoading] = useState(false);
  const [result, setResult] = useState<AskResult | null>(null);
  const [banner, setBanner] = useState<Banner | null>(null);
  const [bounce, setBounce] = useState(false);

  const [history, setHistory] = useState<HistoryEntry[]>([]);
  const [historyOpen, setHistoryOpen] = useState(false);

  const questionRef = useRef<HTMLTextAreaElement>(null);
  const requestIdRef = useRef(0);
  const abortRef = useRef<AbortController | null>(null);

  function runSearch(q: string) {
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    const requestId = ++requestIdRef.current;

    setAskLoading(true);
    setBanner(null);

    askQuestion(q, controller.signal)
      .then((response) => {
        if (requestIdRef.current !== requestId) return;
        setResult(response);
        setHistory((prev) => [
          { id: crypto.randomUUID(), question: q, result: response, askedAt: Date.now() },
          ...prev,
        ]);
        setBounce(true);
        setTimeout(() => setBounce(false), 260);
      })
      .catch((error: unknown) => {
        if (error instanceof DOMException && error.name === "AbortError") return;
        if (requestIdRef.current !== requestId) return;
        const message = error instanceof ApiError ? error.message : "Une erreur est survenue.";
        setBanner({ message, onRetry: () => runSearch(q) });
      })
      .finally(() => {
        if (requestIdRef.current === requestId) setAskLoading(false);
      });
  }

  function handleSubmit(event?: FormEvent) {
    event?.preventDefault();
    const trimmed = question.trim();
    if (!trimmed) {
      questionRef.current?.focus();
      return;
    }
    runSearch(trimmed);
  }

  function handleNewSearch() {
    setQuestion("");
    setResult(null);
    setBanner(null);
    questionRef.current?.focus();
  }

  function handleHome() {
    abortRef.current?.abort();
    handleNewSearch();
  }

  function handleHistorySelect(entry: HistoryEntry) {
    setQuestion(entry.question);
    setResult(entry.result);
    setBanner(null);
  }

  return (
    <div className="app-shell">
      <TopNav initials="—" onHome={handleHome} onOpenHistory={() => setHistoryOpen(true)} />
      <main>
        <div className={`notebook${result ? " notebook--condensed" : ""}`}>
          <div className="top">
            <FetchMascot bounce={bounce} />
          </div>
          <form className="sheet" onSubmit={handleSubmit}>
            <QuestionField
              ref={questionRef}
              value={question}
              onChange={setQuestion}
              onSubmitShortcut={() => handleSubmit()}
            />
            <div className="tools">
              <small>L'agent cherche sur le web, analyse plusieurs sources et vérifie son rapport.</small>
              <SearchButton loading={askLoading} />
            </div>
          </form>
        </div>

        {banner && <Feedback message={banner.message} onRetry={banner.onRetry} />}

        {result && <AnswerSheet result={result} onNewSearch={handleNewSearch} />}
      </main>

      <HistoryDialog
        open={historyOpen}
        entries={history}
        onClose={() => setHistoryOpen(false)}
        onSelect={handleHistorySelect}
      />
    </div>
  );
}
