/**
 * Daily e-mail reminders about the user's documents.
 *
 * ai-service knows the dates read in the documents and hands out each due
 * reminder once (POST /ai/alerts/claim, ``alerts:send`` scope); this side
 * owns the accounts, the consent and the mailer. Started by
 * src/instrumentation.ts when the server starts.
 *
 * Only reminders that matter enough for an e-mail are handed out: a residence
 * permit to renew or expired, an identity document expiring. A proof of
 * address growing old shows in the app only.
 */

import "server-only";

import { getDictionary } from "../i18n/server";
import { documentLabel } from "../i18n/documents";
import { intlLocale, type LangCode } from "../context/languages";
import { ANEF_URL, HELP_URL, alertText, isResidenceAlert, type DocumentAlert } from "./alertTypes";
import { GATEWAY_URL, backendAuthHeaders } from "./aiService";
import { sendMail } from "./mailer";
import { reminderRecipient } from "./users";

const DAY_MS = 24 * 60 * 60 * 1000;
// After start-up, so a restart loop does not hammer the services.
const FIRST_RUN_DELAY_MS = Number(process.env.REMINDERS_FIRST_DELAY_MS ?? 60_000);

type DueGroup = { user_id: string; alerts: DocumentAlert[] };

/** One run: claim the due reminders, mail each consenting user once. */
export async function runReminders(): Promise<{ users: number; mailed: number }> {
  const res = await fetch(`${GATEWAY_URL}/api/ai/alerts/claim`, {
    method: "POST",
    headers: await backendAuthHeaders(undefined, "alerts:send"),
    signal: AbortSignal.timeout(60_000),
  });
  if (!res.ok) throw new Error(`alerts claim failed with HTTP ${res.status}`);
  const groups: DueGroup[] = await res.json();

  let mailed = 0;
  for (const group of groups) {
    const recipient = await reminderRecipient(group.user_id);
    // Account gone, or reminders switched off in the settings.
    if (!recipient) continue;
    try {
      await sendMail(reminderMail(recipient, group.alerts));
      mailed += 1;
    } catch (error) {
      console.error("[reminders] e-mail not sent", error instanceof Error ? error.message : error);
    }
  }
  return { users: groups.length, mailed };
}

/** The e-mail, in the account's language. */
export function reminderMail(
  recipient: { email: string; name: string | null; language: LangCode },
  alerts: DocumentAlert[],
) {
  const site = process.env.AUTH_URL ?? "http://localhost:3000";
  const m = getDictionary(recipient.language);
  const t = m.alerts.mail;
  const at = (text: string, url: string) => text.replace("{url}", url);
  const lines = alerts.map(
    (a) => `- ${alertText(a, m.alerts.kinds, intlLocale(recipient.language), documentLabel(recipient.language, a.document_type))}`,
  );
  const residence = alerts.some(isResidenceAlert);
  const urgent = alerts.some((a) => a.severity === "error");
  return {
    to: recipient.email,
    subject: urgent ? t.subjectUrgent : t.subject,
    text: [
      t.greeting.replace("{name}", recipient.name ? ` ${recipient.name}` : ""),
      "",
      t.intro,
      "",
      ...lines,
      "",
      ...(residence ? [at(t.anef, ANEF_URL)] : []),
      ...(urgent ? [at(t.help, HELP_URL)] : []),
      at(t.link, `${site}/dashboard`),
      "",
      t.disclaimer,
      at(t.unsubscribe, `${site}/settings?section=preferences`),
    ].join("\n"),
  };
}

let started = false;

/** Runs the reminders shortly after start-up, then once a day. */
export function startReminderSchedule(): void {
  if (started) return;
  started = true;
  const run = async () => {
    try {
      const { users, mailed } = await runReminders();
      console.info(`[reminders] ${mailed} e-mail(s) sent, ${users} user(s) with due reminders.`);
    } catch (error) {
      console.error("[reminders] run failed", error instanceof Error ? error.message : error);
    }
  };
  setTimeout(() => {
    void run();
    setInterval(() => void run(), DAY_MS).unref();
  }, FIRST_RUN_DELAY_MS).unref();
}
