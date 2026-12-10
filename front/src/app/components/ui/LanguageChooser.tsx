"use client";

import { useEffect, useRef, useState } from "react";
import { Languages } from "lucide-react";

import { LANGUAGES, useLanguage, type LangCode } from "../../context/LanguageContext";
import { dirOf } from "../../context/languages";

/**
 * First visit: the site opens in French, and asks once which language to use.
 * Written in every language at once — the visitor may not read French yet.
 * Any choice, French included, is remembered (cookie, and the account when
 * signed in), so the question does not come back.
 */
const TITLE: Record<LangCode, string> = {
  fr: "Choisissez votre langue",
  en: "Choose your language",
  ar: "اختر لغتك",
  es: "Elige tu idioma",
};
const HINT: Record<LangCode, string> = {
  fr: "Modifiable à tout moment dans les paramètres.",
  en: "You can change it any time in the settings.",
  ar: "يمكنك تغييرها في أي وقت من الإعدادات.",
  es: "Puedes cambiarlo en cualquier momento en los ajustes.",
};

export default function LanguageChooser() {
  const { lang, setLang } = useLanguage();
  const [open, setOpen] = useState(true);
  const dialog = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    if (open && dialog.current && !dialog.current.open) dialog.current.showModal();
  }, [open]);

  const choose = (code: LangCode) => {
    setOpen(false);
    dialog.current?.close();
    setLang(code);
  };

  if (!open) return null;
  return (
    <dialog
      ref={dialog}
      aria-labelledby="language-chooser-title"
      // Escape keeps French, as a choice: the question does not come back.
      onCancel={(event) => {
        event.preventDefault();
        choose(lang);
      }}
      className="m-auto w-[calc(100%-2rem)] max-w-md rounded-2xl border border-gray-200 bg-white p-6 shadow-xl backdrop:bg-gray-900/50"
    >
      <div className="mb-5 flex items-start gap-3">
        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-brand-50 text-brand-700">
          <Languages className="h-5 w-5" aria-hidden="true" />
        </div>
        <div id="language-chooser-title" className="space-y-0.5">
          {LANGUAGES.map((option) => (
            <p key={option.code} lang={option.code} dir={dirOf(option.code)}
               className={option.code === "fr" ? "font-semibold text-gray-900" : "text-sm text-gray-600"}>
              {TITLE[option.code]}
            </p>
          ))}
        </div>
      </div>
      <div className="grid grid-cols-2 gap-3">
        {LANGUAGES.map((option) => (
          <button
            key={option.code}
            type="button"
            lang={option.code}
            onClick={() => choose(option.code)}
            autoFocus={option.code === lang}
            className={`rounded-xl border px-4 py-3 text-center font-medium transition ${
              option.code === lang
                ? "border-brand-600 bg-brand-50 text-brand-900 ring-1 ring-brand-600"
                : "border-gray-200 text-gray-900 hover:border-gray-300 hover:bg-gray-50"
            }`}
          >
            {option.label}
          </button>
        ))}
      </div>
      <p className="mt-4 text-xs text-gray-500" lang={lang}>{HINT[lang]}</p>
    </dialog>
  );
}
