/**
 * Alerts on the user's documents, computed by ai-service from the dates read
 * in them (end of validity, date of a proof of address).
 */

import "server-only";

import { GATEWAY_URL, backendAuthHeaders } from "./aiService";
import type { DocumentAlert } from "./alertTypes";

const TIMEOUT = 10_000;

/** The user's current alerts, most urgent first; [] if the service is down. */
export async function listAlerts(userId: string): Promise<DocumentAlert[]> {
  try {
    const res = await fetch(`${GATEWAY_URL}/api/ai/alerts`, {
      headers: await backendAuthHeaders(userId),
      cache: "no-store",
      signal: AbortSignal.timeout(TIMEOUT),
    });
    return res.ok ? await res.json() : [];
  } catch (error) {
    console.error("[alerts] could not load", error);
    return [];
  }
}

/** A removed document takes its pre-check and its alerts with it (best effort). */
export async function forgetDocumentCheck(userId: string, documentId: string): Promise<void> {
  try {
    await fetch(`${GATEWAY_URL}/api/ai/documents/${encodeURIComponent(documentId)}/check`, {
      method: "DELETE",
      headers: await backendAuthHeaders(userId),
      signal: AbortSignal.timeout(TIMEOUT),
    });
  } catch (error) {
    console.error("[alerts] could not forget a removed document", error);
  }
}
