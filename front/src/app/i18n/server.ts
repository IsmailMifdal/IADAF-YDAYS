/**
 * Langue et traductions côté serveur : pages, layouts et routes d'API lisent
 * le même cookie que le sélecteur de langue écrit.
 */

import { cache } from "react";
import "server-only";

import { cookies } from "next/headers";

import { isLangCode, LANG_COOKIE, type LangCode } from "../context/languages";
import type { Messages } from "./index";
import { ar } from "./messages/ar";
import { en } from "./messages/en";
import { es } from "./messages/es";
import { fr } from "./messages/fr";

const DICTIONARIES: Record<LangCode, Messages> = { fr, en, ar, es };

export function getDictionary(lang: LangCode): Messages {
  return DICTIONARIES[lang];
}

/** The signed-in account's language, once per request. */
const accountLang = cache(async (): Promise<string | undefined> => {
  try {
    const { auth } = await import("../../auth");
    return (await auth())?.user?.lang;
  } catch {
    // Outside a request (build, scripts): no session to read.
    return undefined;
  }
});

/**
 * The language to render in: the account's, so it follows the user from one
 * device to another; for a visitor, or an account that never chose one, the
 * device's cookie.
 */
/** False on a first visit: no account language, no cookie — French, and ask. */
export async function languageChosen(): Promise<boolean> {
  if (isLangCode(await accountLang())) return true;
  return isLangCode((await cookies()).get(LANG_COOKIE)?.value);
}

export async function getLang(): Promise<LangCode> {
  const account = await accountLang();
  if (isLangCode(account)) return account;
  const stored = (await cookies()).get(LANG_COOKIE)?.value;
  return isLangCode(stored) ? stored : "fr";
}

export async function getMessages(): Promise<Messages> {
  return getDictionary(await getLang());
}

type ErrorKey = keyof Messages["errors"];

/**
 * Message d'une erreur de validation (zod) dans la langue du visiteur. Les
 * schémas de `lib/validation.ts` portent des clés de `errors`, pas des
 * phrases ; un message inconnu (défaut de zod) devient « Données invalides ».
 */
export function validationMessage(m: Messages, issue: string | undefined): string {
  return issue && issue in m.errors ? m.errors[issue as ErrorKey] : m.errors.invalidData;
}
