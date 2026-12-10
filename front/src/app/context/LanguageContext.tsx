"use client";

import { createContext, useCallback, useContext, useEffect, useTransition, type ReactNode } from "react";
import { useRouter } from "next/navigation";

import type { Messages } from "../i18n";
import { dirOf, LANG_COOKIE, type LangCode } from "./languages";

// Réexportés pour que les imports existants depuis ce module continuent de
// fonctionner ; la définition vit dans `languages.ts`, utilisable côté serveur.
export {
  LANGUAGES,
  LANG_COOKIE,
  isLangCode,
  type LangCode,
  type LangOption,
} from "./languages";

interface LanguageContextValue {
  lang: LangCode;
  /** Textes de l'interface dans la langue courante. */
  m: Messages;
  setLang: (lang: LangCode) => void;
  /** Vrai pendant que le serveur renvoie la page dans la nouvelle langue. */
  isSwitching: boolean;
}

// Sans valeur par défaut : un dictionnaire ici partirait dans le JavaScript
// de chaque page. Tout l'arbre est sous LanguageProvider (layout racine).
const LanguageContext = createContext<LanguageContextValue | null>(null);

export function LanguageProvider({
  children,
  lang,
  messages,
  chosen = true,
}: {
  children: ReactNode;
  /**
   * Lue côté serveur dans le cookie par le layout racine, avec le dictionnaire
   * correspondant : la page arrive directement dans la bonne langue, sans
   * flash de français ni écart d'hydratation.
   */
  lang: LangCode;
  messages: Messages;
  /** False on a first visit: the cookie waits for the visitor's choice. */
  chosen?: boolean;
}) {
  const router = useRouter();
  const [isSwitching, startTransition] = useTransition();

  const setLang = useCallback(
    (next: LangCode) => {
      // Un an, même site : une préférence d'affichage, rien de sensible.
      document.cookie = `${LANG_COOKIE}=${next}; path=/; max-age=31536000; samesite=lax`;
      document.documentElement.lang = next;
      document.documentElement.dir = dirOf(next);
      // Connecté : la langue est enregistrée sur le compte, pour tous ses
      // appareils et ses e-mails, avant que le serveur ne rende la page.
      // Visiteur : 401, le cookie suffit.
      void fetch("/api/account/language", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ lang: next }),
      })
        .catch(() => undefined)
        .finally(() => startTransition(() => router.refresh()));
    },
    [router],
  );

  // La page arrive dans la langue du compte : le cookie de l'appareil la
  // suit, et la garde après une déconnexion.
  useEffect(() => {
    if (!chosen) return;
    const cookie = document.cookie.match(new RegExp(`(?:^|; )${LANG_COOKIE}=([^;]*)`))?.[1];
    if (cookie !== lang) {
      document.cookie = `${LANG_COOKIE}=${lang}; path=/; max-age=31536000; samesite=lax`;
    }
  }, [lang, chosen]);

  return (
    <LanguageContext.Provider value={{ lang, m: messages, setLang, isSwitching }}>
      {children}
    </LanguageContext.Provider>
  );
}

export function useLanguage(): LanguageContextValue {
  const value = useContext(LanguageContext);
  if (!value) throw new Error("useLanguage() hors de LanguageProvider");
  return value;
}
