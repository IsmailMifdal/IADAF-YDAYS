/**
 * Messages de la pré-vérification automatique dans la langue du visiteur.
 *
 * Le service IA rédige ses verdicts en français, avec des tournures fixes
 * (ai-service/app/documents/analyzer.py et rules.py) dont seule la date varie.
 * On reconnaît la tournure à la vérification, au verdict et, quand il y en a
 * deux, à un mot du message ; une tournure inconnue reste en français plutôt
 * que d'être mal traduite.
 */

import { intlLocale, type LangCode } from "../context/languages";
import { fmt, type Messages } from "../i18n";
import type { DocumentAnalysis } from "./documentTypes";

type Check = DocumentAnalysis["checks"][number];

/** The kind names ai-service writes (rules._KIND_NAMES), longest first: « un visa » is in no other. */
const FRENCH_KINDS = {
  work: "un contrat de travail ou un certificat de scolarité",
  income: "un justificatif de ressources",
  health: "une pièce d'assurance maladie",
  address: "un justificatif de domicile",
  identity_card: "une carte d'identité",
  birth: "un acte de naissance",
  residence_permit: "un titre de séjour",
  tax: "un document fiscal",
  passport: "un passeport",
  visa: "un visa",
  bank: "un RIB",
};
type Key = keyof Messages["precheck"]["messages"];

function keyOf({ id, status, message }: Check): Key | null {
  switch (`${id}/${status}`) {
    case "readable/error":
      return message.startsWith("Fichier PDF") ? "readablePdf" : "readableImage";
    case "readable/ok":
      return "readableOk";
    case "resolution/warning":
      return "resolutionLow";
    case "sharpness/warning":
      return "blurred";
    case "lighting/warning":
      return message.includes("sombre") ? "tooDark" : "overexposed";
    case "quality/ok":
      return "qualityOk";
    case "content/unknown":
      return "contentUnread";
    case "mrz/ok":
      return "mrzOk";
    case "mrz/warning":
      return "mrzBad";
    case "expiry/unknown":
      return message.startsWith("Attestation de validation") ? "visaValidation" : "expiryUnread";
    case "format/ok":
      return "formatOk";
    case "format/error":
      return "formatBad";
    case "type_coherence/unknown":
      return message.startsWith("Contenu texte insuffisant") ? "typeUnread" : "typeUnknown";
    case "type_coherence/error":
      return "typeHealth";
    case "type_coherence/ok":
      return message.startsWith("Type de pièce reconnu") ? "typeOk" : "typeConsistent";
    case "type_coherence/warning":
      return "typeOther";
    case "siret/ok":
      return "siretOk";
    case "siret/warning":
      return "siretBad";
    case "chemin_slot/ok":
      return "slotOk";
    case "chemin_slot/warning":
      return "slotOff";
    case "expiry/error":
      return "expired";
    case "expiry/warning":
      return "expiresSoon";
    case "expiry/ok":
      return "validUntil";
    case "recency/unknown":
      return "recencyUnread";
    case "recency/error":
      return "tooOld";
    case "recency/ok":
      return "recent";
    case "iban/unknown":
      return "ibanUnread";
    case "iban/ok":
      return "ibanOk";
    case "iban/error":
      return "ibanInvalid";
    default:
      return null;
  }
}

export function precheckMessage(m: Messages, lang: LangCode, check: Check): string {
  // Le service parle déjà français : son message, tel quel.
  if (lang === "fr") return check.message;

  const key = keyOf(check);
  if (!key) return check.message;
  const template = m.precheck.messages[key];

  if (template.includes("{kind}")) {
    // The French name the service wrote, back to its kind, then into this language.
    const fr = Object.entries(FRENCH_KINDS).find(([, name]) => check.message.includes(name));
    if (!fr) return check.message;
    return fmt(template, { kind: m.precheck.kinds[fr[0] as keyof typeof FRENCH_KINDS] });
  }
  if (template.includes("{siret}")) {
    const siret = /SIRET (\S+)/.exec(check.message)?.[1];
    return siret ? fmt(template, { siret }) : check.message;
  }
  if (!template.includes("{date}")) return template;

  const found = /(\d{2})\/(\d{2})\/(\d{4})/.exec(check.message);
  if (!found) return check.message;
  const [, day, month, year] = found;
  const date = new Intl.DateTimeFormat(intlLocale(lang), {
    dateStyle: "long",
    timeZone: "UTC",
  }).format(new Date(Date.UTC(Number(year), Number(month) - 1, Number(day))));
  return fmt(template, { date });
}
