/** E-mail reminders about the user's documents: read or switch them. */

import { NextResponse } from "next/server";

import { auth } from "../../../../auth";
import { getReminderEmails, setReminderEmails } from "../../../lib/users";
import { getMessages } from "../../../i18n/server";

export const runtime = "nodejs";

export async function GET() {
  const m = await getMessages();
  const session = await auth();
  if (!session?.user?.id) return NextResponse.json({ error: m.errors.authRequired }, { status: 401 });
  return NextResponse.json({ enabled: await getReminderEmails(session.user.id) });
}

export async function PUT(request: Request) {
  const m = await getMessages();
  const session = await auth();
  if (!session?.user?.id) return NextResponse.json({ error: m.errors.authRequired }, { status: 401 });
  let enabled: unknown;
  try {
    ({ enabled } = await request.json());
  } catch {
    return NextResponse.json({ error: m.errors.invalidBody }, { status: 400 });
  }
  if (typeof enabled !== "boolean") return NextResponse.json({ error: m.errors.invalidBody }, { status: 400 });
  await setReminderEmails(session.user.id, enabled);
  return NextResponse.json({ enabled });
}
