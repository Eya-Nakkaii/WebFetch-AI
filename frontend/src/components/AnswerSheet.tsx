import { useMemo, useState } from "react";
import copyIcon from "../assets/copy.svg";
import downloadIcon from "../assets/download.svg";
import type { AskResult } from "../lib/types";
import { renderSafeMarkdown } from "../lib/markdown";
import { buildMarkdownReport, downloadMarkdown, findInvalidCitations } from "../lib/report";
import { SourcesPanel } from "./SourcesPanel";

interface AnswerSheetProps {
  result: AskResult;
  onNewSearch: () => void;
}

export function AnswerSheet({ result, onNewSearch }: AnswerSheetProps) {
  const [copied, setCopied] = useState(false);

  const displayReport = useMemo(
    () => result.final_report.split("=== SOURCES ===")[0].trim(),
    [result.final_report]
  );
  const invalidCitations = useMemo(
    () => findInvalidCitations(result.draft_report, result.sources.length),
    [result.draft_report, result.sources.length]
  );
  const html = useMemo(() => renderSafeMarkdown(displayReport), [displayReport]);

  function handleCopy() {
    navigator.clipboard.writeText(result.final_report).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    });
  }

  function handleExport() {
    downloadMarkdown("webfetch_result.md", buildMarkdownReport(result));
  }

  let verificationMessage: string;
  let tone: "ok" | "warn" | "bad" = "ok";
  if (result.verification_status === "not_run") {
    verificationMessage = "Aucune verification : aucune source trouvee.";
    tone = "warn";
  } else if (result.verification_status !== "completed") {
    verificationMessage = "La verification n'a pas pu etre terminee.";
    tone = "warn";
  } else if (result.verification_valid === false) {
    verificationMessage = "Le rapport n'a pas ete valide par le verificateur.";
    tone = "bad";
  } else {
    verificationMessage = "Rapport verifie et accepte. Cette validation reste indicative.";
  }

  return (
    <section className="answer-sheet" aria-label="Rapport de recherche">
      <div className="stat-row">
        <span className="stat-badge">Sous-questions : {result.sub_questions.length}</span>
        <span className="stat-badge">Sources utilisées : {result.sources.length}</span>
        <span className="stat-badge">Corrections : {result.revision_count}</span>
      </div>

      <div className="answer-body" dangerouslySetInnerHTML={{ __html: html }} />

      {invalidCitations.length > 0 && (
        <p className="critic-banner critic-banner--warn">
          Citations non reconnues : {invalidCitations.join(", ")}
        </p>
      )}

      <div className={`critic-banner critic-banner--${tone}`}>
        <p>{verificationMessage}</p>
        <div className="stat-row">
          {result.verification_score !== null && (
            <span className="stat-badge">Score : {result.verification_score.toFixed(2)} / 1</span>
          )}
          <span className="stat-badge">
            Chiffres contrôlés : {result.numeric_checked_claims}
            {result.numeric_checked_claims === 0 ? " (aucun pourcentage dans ce rapport)" : ""}
          </span>
        </div>
        {result.verification_issues.length > 0 && (
          <ul>
            {result.verification_issues.map((issue, i) => (
              <li key={i}>{issue}</li>
            ))}
          </ul>
        )}
      </div>

      <div className="answer-actions">
        <button type="button" className="action-btn" onClick={handleCopy}>
          <img src={copyIcon} alt="" />
          {copied ? "Copié !" : "Copier"}
        </button>
        <button type="button" className="action-btn" onClick={handleExport}>
          <img src={downloadIcon} alt="" />
          Exporter en Markdown
        </button>
        <button type="button" className="action-btn action-btn--primary" onClick={onNewSearch}>
          Nouvelle recherche
        </button>
      </div>

      <SourcesPanel sources={result.sources} />
    </section>
  );
}
