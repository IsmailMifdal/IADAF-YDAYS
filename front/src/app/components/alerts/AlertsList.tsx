import { AlertTriangle, BellRing, Info, ExternalLink } from "lucide-react";

import type { Messages } from "../../i18n";
import {
  ANEF_URL,
  HELP_URL,
  alertText,
  isResidenceAlert,
  type DocumentAlert,
} from "../../lib/alertTypes";

const TONE = {
  error: { box: "border-red-200 bg-red-50", icon: "text-red-600", Icon: AlertTriangle },
  warning: { box: "border-amber-200 bg-amber-50", icon: "text-amber-600", Icon: BellRing },
  info: { box: "border-sky-200 bg-sky-50", icon: "text-sky-600", Icon: Info },
} as const;

/**
 * Alerts on the user's documents: expiry, renewal window, proof too old.
 * Plain markup, usable from server and client components alike.
 */
export default function AlertsList({
  alerts,
  m,
  locale,
  labelOf = (label) => label,
}: {
  alerts: DocumentAlert[];
  m: Messages;
  locale: string;
  labelOf?: (documentType: string) => string;
}) {
  if (alerts.length === 0) return null;
  const t = m.alerts;
  return (
    <section aria-label={t.title} className="space-y-2">
      <h2 className="text-sm font-semibold text-gray-900">{t.title}</h2>
      <ul className="space-y-2">
        {alerts.map((alert) => {
          const tone = TONE[alert.severity];
          return (
            <li
              key={`${alert.document_id}-${alert.kind}`}
              className={`flex items-start gap-3 rounded-xl border px-4 py-3 text-sm ${tone.box}`}
            >
              <tone.Icon className={`mt-0.5 h-4 w-4 shrink-0 ${tone.icon}`} aria-hidden="true" />
              <div className="min-w-0 flex-1 text-gray-800">
                <p>{alertText(alert, t.kinds, locale, labelOf(alert.document_type))}</p>
                {isResidenceAlert(alert) && (
                  <p className="mt-1 flex flex-wrap gap-x-4 gap-y-1">
                    <a href={ANEF_URL} target="_blank" rel="noopener noreferrer"
                       className="inline-flex items-center gap-1 font-medium text-brand-700 hover:underline">
                      {t.anef} <ExternalLink className="h-3 w-3" aria-hidden="true" />
                    </a>
                    {alert.severity === "error" && (
                      <a href={HELP_URL} target="_blank" rel="noopener noreferrer"
                         className="inline-flex items-center gap-1 font-medium text-brand-700 hover:underline">
                        {t.help} <ExternalLink className="h-3 w-3" aria-hidden="true" />
                      </a>
                    )}
                  </p>
                )}
              </div>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
