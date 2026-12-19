import type { AskResult } from "./types";
import { ApiError } from "./types";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "/api";

async function parseErrorMessage(response: Response): Promise<string> {
  try {
    const body = await response.json();
    if (typeof body?.detail === "string") {
      return body.detail;
    }
  } catch {
    // not JSON - fall through
  }
  if (response.status === 422) {
    return "La requête a été refusée par le serveur.";
  }
  return "Une erreur est survenue.";
}

export async function askQuestion(question: string, signal?: AbortSignal): Promise<AskResult> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}/ask`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
      signal,
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") {
      throw error;
    }
    throw new ApiError(0, "Impossible de contacter le serveur. Vérifie ta connexion et réessaie.");
  }

  if (!response.ok) {
    throw new ApiError(response.status, await parseErrorMessage(response));
  }

  return (await response.json()) as AskResult;
}
