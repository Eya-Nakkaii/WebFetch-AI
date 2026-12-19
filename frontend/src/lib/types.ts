export interface WebSource {
  title: string;
  url: string;
  content: string;
}

export interface AskResult {
  question: string;
  sub_questions: string[];
  sources: WebSource[];
  draft_report: string;
  final_report: string;
  verification_status: string;
  verification_valid: boolean | null;
  verification_score: number | null;
  verification_issues: string[];
  numeric_checked_claims: number;
  numeric_issues: string[];
  revision_count: number;
}

export interface HistoryEntry {
  id: string;
  question: string;
  result: AskResult;
  askedAt: number;
}

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
    this.name = "ApiError";
  }
}
