/** An alert on one document, as ai-service computes it (GET /ai/alerts). */
export type DocumentAlert = {
  document_id: string;
  document_type: string;
  kind:
    | "residence_expired"
    | "residence_renew_late"
    | "residence_renew_deadline"
    | "residence_renew_open"
    | "residence_renew_soon"
    | "identity_expired"
    | "identity_expiring"
    | "address_stale"
    | "address_stale_soon";
  severity: "error" | "warning" | "info";
  /** ISO dates. */
  date: string;
  days_left: number;
  window_opens: string | null;
  window_closes: string | null;
};

export const ANEF_URL = "https://administration-etrangers-en-france.interieur.gouv.fr/";
/** Free help, for when the situation goes beyond a reminder. */
export const HELP_URL = "https://www.france-services.gouv.fr/";

const RESIDENCE_KINDS = new Set(["residence_expired", "residence_renew_late", "residence_renew_deadline",
  "residence_renew_open", "residence_renew_soon"]);

export function isResidenceAlert(alert: DocumentAlert): boolean {
  return RESIDENCE_KINDS.has(alert.kind);
}

/** The text of an alert in the given messages, dates in the given locale. */
export function alertText(
  alert: DocumentAlert,
  texts: Record<DocumentAlert["kind"], string>,
  locale: string,
  label: string,
): string {
  const day = (iso: string | null) =>
    iso ? new Date(`${iso}T12:00:00`).toLocaleDateString(locale, { day: "numeric", month: "long", year: "numeric" }) : "";
  return texts[alert.kind]
    .replaceAll("{label}", label)
    .replaceAll("{date}", day(alert.date))
    .replaceAll("{opens}", day(alert.window_opens))
    .replaceAll("{closes}", day(alert.window_closes));
}
