/** Language of the signed-in account: the interface on every device, and its e-mails. */

import { NextResponse } from "next/server";

import { auth } from "../../../../auth";
import { isLangCode } from "../../../context/languages";
import { setAccountLanguage } from "../../../lib/users";
import { getMessages } from "../../../i18n/server";

export const runtime = "nodejs";

export async function PUT(request: Request) {
  const m = await getMessages();
  const session = await auth();
  if (!session?.user?.id) return NextResponse.json({ error: m.errors.authRequired }, { status: 401 });
  let lang: unknown;
  try {
    ({ lang } = await request.json());
  } catch {
    return NextResponse.json({ error: m.errors.invalidBody }, { status: 400 });
  }
  if (typeof lang !== "string" || !isLangCode(lang)) return NextResponse.json({ error: m.errors.invalidBody }, { status: 400 });
  await setAccountLanguage(session.user.id, lang);
  return NextResponse.json({ lang });
}
