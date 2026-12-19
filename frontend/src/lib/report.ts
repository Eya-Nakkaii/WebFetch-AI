import type { AskResult } from "./types";

export function findInvalidCitations(answer: string, sourceCount: number): string[] {
  const allowed = new Set(Array.from({ length: sourceCount }, (_, i) => `S${i + 1}`));
  const invalid = new Set<string>();
  for (const match of answer.matchAll(/\[([A-Za-z]\d+)\]/g)) {
    if (!allowed.has(match[1])) invalid.add(match[1]);
  }
  return Array.from(invalid).sort();
}

export function buildMarkdownReport(result: AskResult): string {
  return [
    "# WebFetch AI",
    "",
    `Question : ${result.question}`,
    "",
    "## Rapport",
    "",
    result.final_report,
    "",
    "## Vérification",
    "",
    `Statut : ${result.verification_status}`,
    "",
    `Valide : ${result.verification_valid}`,
    "",
    `Score : ${result.verification_score ?? "—"}`,
    "",
    `Corrections : ${result.revision_count}`,
    "",
    `Chiffres contrôlés (pourcentages) : ${result.numeric_checked_claims}`,
    "",
    `Problèmes : ${result.verification_issues.length ? result.verification_issues.join(" ; ") : "aucun"}`,
    "",
  ].join("\n");
}

export function downloadMarkdown(filename: string, content: string): void {
  const blob = new Blob([content], { type: "text/markdown;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}
