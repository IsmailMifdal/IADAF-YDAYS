/**
 * Server start-up hook (Next.js instrumentation): schedules the daily e-mail
 * reminders about the users' documents. Node.js runtime only — the Edge
 * runtime has no timers that outlive a request, nor a database client.
 * REMINDERS_ENABLED=false turns them off (e.g. a second instance).
 */

export async function register() {
  if (process.env.NEXT_RUNTIME !== "nodejs") return;
  if (process.env.REMINDERS_ENABLED === "false") return;
  const { startReminderSchedule } = await import("./app/lib/reminders");
  startReminderSchedule();
}
