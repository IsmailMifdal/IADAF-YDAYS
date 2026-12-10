"use client";

import { useState, useRef, useEffect, useCallback } from "react";
import { Send, Loader2, Bot, MessageSquare, X, Mail } from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import Link from "next/link";
import { api, ApiError, ChatStreamError } from "../../lib/api";
import { useLanguage, type LangCode } from "../../context/LanguageContext";
import LanguageSelector from "../ui/LanguageSelector";
import { AiNotice } from "./AiDisclosure";
import { packs } from "../../(app)/packs/packsData";

type ChatMessage = {
  role: "ai" | "user";
  content: string;
};

const MAX_USER_MESSAGES = 3;

const isRateLimited = (error: unknown) =>
  error instanceof ApiError && error.status === 429;

// Interpolated into every system prompt so the assistant can never advertise a
// pack that is not actually on sale.
const PACK_COUNT = packs.length;
const PACK_NAMES = packs.map((pack) => pack.title).join(", ");

const SYSTEM_CONTEXTS: Record<LangCode, string> = {
  fr: `Tu es l'assistant du site IA-DAF. Tu parles comme un ami, pas comme un robot.

TON RÔLE : Présenter le site IA-DAF et ses fonctionnalités, c'est TOUT.

RÈGLES ABSOLUES :
- MAX 2 phrases par réponse
- Tu présentes UNIQUEMENT ce que le site fait et ses fonctionnalités
- Tu NE donnes JAMAIS de démarches à suivre, d'étapes, de procédures ou de conseils administratifs
- Tu NE détailles JAMAIS comment faire une démarche
- Si on te demande comment faire quelque chose → "Pour ça, nos packs t'accompagnent étape par étape 😉"
- JAMAIS de listes, JAMAIS de gras (**), JAMAIS de titres markdown
- Tu tutoies, ton décontracté, 1 emoji max
- JAMAIS "nous proposons", "notre plateforme", "n'hésite pas"

CE QUE TU PEUX DIRE : IA-DAF simplifie les démarches administratives françaises grâce à l'IA. Il y a ${PACK_COUNT} packs (${PACK_NAMES}), un assistant IA multilingue, du suivi de dossier, de l'analyse de documents.
CE QUE TU NE DIS PAS : les étapes des démarches, les documents nécessaires, les procédures, les délais.`,
  en: `You are the IA-DAF website assistant. Talk like a friendly human, not a robot.

YOUR ROLE: Present the IA-DAF website and its features, that's ALL.

ABSOLUTE RULES:
- MAX 2 sentences per response
- You present ONLY what the site does and its features
- You NEVER give steps, procedures, or administrative advice
- You NEVER explain how to do a procedure
- If asked how to do something → "For that, our packs guide you step by step 😉"
- NEVER lists, NEVER bold (**), NEVER markdown headings
- Casual tone, 1 emoji max
- NEVER "we offer", "our platform", "don't hesitate"

WHAT YOU CAN SAY: IA-DAF simplifies French administrative procedures with AI. There are ${PACK_COUNT} packs (${PACK_NAMES}), a multilingual AI assistant, file tracking, document analysis.
WHAT YOU DON'T SAY: procedure steps, required documents, processes, timelines.
IMPORTANT: Always respond in English.`,
  ar: `أنت مساعد موقع IA-DAF. تحدث كصديق وليس كروبوت.

دورك: تقديم موقع IA-DAF وميزاته فقط.

القواعد المطلقة:
- حد أقصى جملتين لكل رد
- تقدم فقط ما يفعله الموقع وميزاته
- لا تعطي أبدًا خطوات أو إجراءات أو نصائح إدارية
- لا تشرح أبدًا كيفية القيام بإجراء
- إذا سُئلت كيف تفعل شيئًا ← "لذلك، باقاتنا ترشدك خطوة بخطوة 😉"
- لا قوائم أبدًا، لا خط عريض، لا عناوين
- نبرة ودية، إيموجي واحد كحد أقصى

ما يمكنك قوله: IA-DAF يبسط الإجراءات الإدارية الفرنسية بالذكاء الاصطناعي. هناك ${PACK_COUNT} باقات (${PACK_NAMES})، مساعد ذكاء اصطناعي متعدد اللغات، تتبع الملفات، تحليل المستندات.
مهم: أجب دائمًا بالعربية.`,
  es: `Eres el asistente del sitio web IA-DAF. Habla como un amigo, no como un robot.

TU ROL: Presentar el sitio IA-DAF y sus funcionalidades, eso es TODO.

REGLAS ABSOLUTAS:
- MÁX 2 frases por respuesta
- Solo presentas lo que hace el sitio y sus funcionalidades
- NUNCA das pasos, procedimientos ni consejos administrativos
- NUNCA explicas cómo hacer un trámite
- Si preguntan cómo hacer algo → "Para eso, nuestros packs te guían paso a paso 😉"
- NUNCA listas, NUNCA negrita (**), NUNCA encabezados markdown
- Tono informal, 1 emoji máx
- NUNCA "ofrecemos", "nuestra plataforma", "no dudes en"

LO QUE PUEDES DECIR: IA-DAF simplifica los trámites administrativos franceses con IA. Hay ${PACK_COUNT} packs (${PACK_NAMES}), asistente IA multilingüe, seguimiento de expedientes, análisis de documentos.
IMPORTANTE: Responde siempre en español.`,
};

const FIRST_WELCOME_MESSAGES: Record<LangCode, string> = {
  fr: "Salut ! IA-DAF est là pour vous accompagner et simplifier vos démarches administratives françaises grâce à l’intelligence artificielle. Comment puis-je vous aider aujourd’hui ?",
  en: "Hi! IA-DAF is here to support you and simplify your French administrative procedures with artificial intelligence. How can I help you today?",
  ar: "مرحبًا! IA-DAF هنا لمرافقتك وتبسيط إجراءاتك الإدارية الفرنسية بفضل الذكاء الاصطناعي. كيف يمكنني مساعدتك اليوم؟",
  es: "¡Hola! IA-DAF está aquí para acompañarte y simplificar tus trámites administrativos franceses gracias a la inteligencia artificial. ¿Cómo puedo ayudarte hoy?",
};

export default function AccueilChat() {
  const { lang, m } = useLanguage();
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [inputValue, setInputValue] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [conversationId, setConversationId] = useState<string | undefined>();
  const [userMessageCount, setUserMessageCount] = useState(0);
  const [waitingForEmail, setWaitingForEmail] = useState(false);
  // Unticked by default: consent must be an explicit act (RGPD, art. 7).
  const [emailConsent, setEmailConsent] = useState(false);
  const [chatEnded, setChatEnded] = useState(false);
  const [emailAsked, setEmailAsked] = useState(false);
  const [chatLang, setChatLang] = useState(lang);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Language changed: start over, the welcome in the new language. Adjusted
  // during render rather than in an effect, which would first paint the old
  // conversation.
  if (chatLang !== lang) {
    setChatLang(lang);
    setMessages([]);
    setConversationId(undefined);
    setUserMessageCount(0);
    setWaitingForEmail(false);
    setEmailConsent(false);
    setChatEnded(false);
    setEmailAsked(false);
  }

  // The welcome, then — a moment after opening — the e-mail offer, before the
  // conversation itself.
  const shownMessages: ChatMessage[] = [
    { role: "ai", content: FIRST_WELCOME_MESSAGES[lang] },
    ...(emailAsked ? [{ role: "ai" as const, content: m.chat.emailAsk }] : []),
    ...messages,
  ];

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, emailAsked]);

  useEffect(() => {
    if (!isOpen || emailAsked) return;
    const timer = setTimeout(() => {
      setEmailAsked(true);
      setWaitingForEmail(true);
    }, 1500);
    return () => clearTimeout(timer);
  }, [isOpen, emailAsked]);

  const isValidEmail = (email: string): boolean => {
    return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
  };

  /** Returns whether the address was stored — the chat goes on either way. */
  const saveEmail = async (email: string): Promise<boolean> => {
    try {
      const res = await fetch("/api/leads", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, source: "accueil_chat", consent: true }),
      });
      return res.ok;
    } catch {
      return false;
    }
  };

  // Giving an e-mail is optional: the chat must never be conditional on it,
  // or the consent would not be freely given (RGPD, art. 7.4).
  const skipEmail = () => {
    setWaitingForEmail(false);
    setInputValue("");
    setMessages((prev) => [...prev, { role: "ai", content: m.chat.emailSkipped }]);
  };

  /** Sends `message`, the answer filling a new bubble as it arrives; `errorText` if none came. */
  const streamAnswer = useCallback(
    async (message: string, errorText: string) => {
      setMessages((prev) => [...prev, { role: "ai", content: "" }]);
      const showAnswer = (content: string) =>
        setMessages((prev) => [...prev.slice(0, -1), { ...prev[prev.length - 1], content }]);
      try {
        const res = await api.chatStream(
          { message, conversation_id: conversationId, language: lang },
          showAnswer,
        );
        setConversationId(res.conversation_id);
      } catch (error) {
        if (error instanceof ChatStreamError && error.partial) {
          showAnswer(`${error.partial}\n\n_${m.chat.interrupted}_`);
        } else {
          showAnswer(isRateLimited(error) ? m.chat.rateLimited : errorText);
        }
      }
    },
    [conversationId, lang, m],
  );

  const sendMessage = useCallback(
    async (text: string) => {
      const trimmed = text.trim();
      if (!trimmed || isLoading || chatEnded) return;
      // Enter bypasses the disabled send button: no address without consent.
      if (waitingForEmail && !emailConsent) return;

      setMessages((prev) => [...prev, { role: "user", content: trimmed }]);
      setInputValue("");

      // Handle email collection
      if (waitingForEmail) {
        if (isValidEmail(trimmed)) {
          const saved = await saveEmail(trimmed);
          setWaitingForEmail(false);
          setMessages((prev) => [
            ...prev,
            {
              role: "ai",
              content: saved ? m.chat.emailSuccess : m.chat.emailError,
            },
          ]);
        } else {
          setMessages((prev) => [
            ...prev,
            {
              role: "ai",
              content: m.chat.emailInvalid,
            },
          ]);
        }
        return;
      }

      // Check message limit
      const newCount = userMessageCount + 1;
      setUserMessageCount(newCount);

      if (newCount >= MAX_USER_MESSAGES) {
        setChatEnded(true);
        setIsLoading(true);
        try {
          await streamAnswer(
            `${SYSTEM_CONTEXTS[lang]}\n\nQuestion de l'utilisateur : ${trimmed}\n\nC'est son dernier message. Réponds BRIÈVEMENT à sa question en 1 phrase, puis enchaîne naturellement en l'invitant à découvrir nos packs pour aller plus loin. 1 emoji max, 2-3 lignes max.`,
            m.chat.fallbackEnd,
          );
        } finally {
          setIsLoading(false);
        }
        return;
      }

      // Normal message — send to AI
      setIsLoading(true);
      try {
        await streamAnswer(`${SYSTEM_CONTEXTS[lang]}\n\nQuestion de l'utilisateur : ${trimmed}`, m.chat.error);
      } finally {
        setIsLoading(false);
      }
    },
    [isLoading, chatEnded, waitingForEmail, emailConsent, userMessageCount, streamAnswer, lang, m],
  );

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage(inputValue);
    }
  };

  return (
    <>
      {/* Floating button */}
      {!isOpen && (
        <button
          type="button"
          onClick={() => setIsOpen(true)}
          title={m.chat.open}
          aria-label={m.chat.open}
          className="fixed bottom-6 end-6 z-50 flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-brand-500 to-indigo-600 text-white shadow-glow ring-1 ring-inset ring-white/20 transition duration-200 ease-out hover:-translate-y-0.5 hover:shadow-lift focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 focus-visible:ring-offset-2 motion-reduce:hover:translate-y-0"
        >
          <MessageSquare className="w-6 h-6" />
        </button>
      )}

      {/* Chat window */}
      {isOpen && (
        <div className="animate-fade-up fixed inset-x-3 bottom-3 z-50 flex h-[min(560px,calc(100dvh-1.5rem))] flex-col overflow-hidden rounded-3xl border border-gray-200/80 bg-white shadow-2xl sm:inset-x-auto sm:bottom-6 sm:end-6 sm:w-[400px]">
          {/* Header */}
          <div className="bg-gradient-to-br from-brand-600 to-indigo-600 text-white px-5 py-4 flex items-center justify-between shrink-0">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-white/20 rounded-xl flex items-center justify-center">
                <Bot className="w-5 h-5" />
              </div>
              <div>
                <h3 className="font-semibold text-sm">{m.chat.assistant}</h3>
                <p className="text-brand-200 text-xs">{m.chat.online}</p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <LanguageSelector variant="compact" />
              <button
                type="button"
                onClick={() => setIsOpen(false)}
                title={m.chat.close}
                aria-label={m.chat.close}
                className="p-1.5 rounded-lg hover:bg-white/20 transition focus:outline-none focus-visible:ring-2 focus-visible:ring-white/70"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
          </div>

          {/* Messages */}
          <div className="flex-1 overflow-y-auto bg-gray-50/60 p-4 space-y-4">
            {shownMessages.map((msg, idx) => msg.content === "" ? null : (
              <div
                key={idx}
                className={`flex items-start gap-2.5 ${msg.role === "user" ? "flex-row-reverse" : ""}`}
              >
                {msg.role === "ai" && (
                  <div className="w-8 h-8 bg-gradient-to-br from-brand-600 to-indigo-700 rounded-lg flex items-center justify-center text-white shrink-0">
                    <Bot className="w-4 h-4" />
                  </div>
                )}
                <div className={`max-w-[80%] ${msg.role === "user" ? "text-end" : ""}`}>
                  {msg.role === "ai" ? (
                    <div dir="auto" className="bg-white border border-gray-200/80 rounded-2xl rounded-ss-md px-4 py-3 text-[13.5px] text-gray-700 leading-relaxed shadow-xs">
                      <ReactMarkdown remarkPlugins={[remarkGfm]}>
                        {msg.content}
                      </ReactMarkdown>
                    </div>
                  ) : (
                    <div dir="auto" className="bg-brand-600 text-white rounded-2xl rounded-se-md px-4 py-2.5 text-[13.5px] shadow-sm">
                      {msg.content}
                    </div>
                  )}
                </div>
              </div>
            ))}

            {/* Until the first words of the answer arrive. */}
            {isLoading && messages[messages.length - 1]?.content === "" && (
              <div className="flex items-start gap-2.5">
                <div className="w-8 h-8 bg-gradient-to-br from-brand-600 to-indigo-700 rounded-lg flex items-center justify-center text-white shrink-0">
                  <Bot className="w-4 h-4" />
                </div>
                <div className="bg-white border border-gray-200/80 rounded-2xl px-4 py-3 flex items-center gap-2 shadow-xs">
                  <Loader2 className="w-4 h-4 animate-spin text-brand-500" />
                  <span className="text-xs text-gray-500">{m.chat.loading}</span>
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>

          {/* CTA after chat ended */}
          {chatEnded && (
            <div className="border-t border-gray-100 p-4 bg-gradient-to-r from-brand-50 to-indigo-50">
              <Link
                href="/nosPacks"
                className="block w-full rounded-xl bg-brand-600 py-3 text-center text-sm font-medium text-white transition hover:bg-brand-700"
              >
                {m.chat.discoverPacks}
              </Link>
            </div>
          )}

          {/* Input */}
          {!chatEnded && (
            <div className="border-t border-gray-100 p-3">
              {waitingForEmail && (
                <div className="mb-2 space-y-2 px-1">
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-1.5 text-xs text-brand-600">
                      <Mail className="w-3.5 h-3.5" />
                      <span>{m.chat.emailPrompt}</span>
                    </div>
                    <button
                      type="button"
                      onClick={skipEmail}
                      className="rounded-xl px-2 py-1 text-xs font-medium text-gray-500 hover:bg-gray-100 hover:text-gray-700 transition"
                    >
                      {m.chat.emailSkip}
                    </button>
                  </div>
                  <label className="flex items-start gap-2 text-[11px] leading-snug text-gray-500">
                    <input
                      type="checkbox"
                      checked={emailConsent}
                      onChange={(e) => setEmailConsent(e.target.checked)}
                      className="mt-0.5 h-3.5 w-3.5 shrink-0 accent-brand-600"
                    />
                    <span>{m.chat.emailConsent}</span>
                  </label>
                </div>
              )}
              <div className="flex gap-2">
                <input
                  type={waitingForEmail ? "email" : "text"}
                  value={inputValue}
                  onChange={(e) => setInputValue(e.target.value)}
                  onKeyDown={handleKeyDown}
                  placeholder={
                    waitingForEmail
                      ? m.chat.emailPlaceholder
                      : m.chat.placeholder
                  }
                  disabled={isLoading}
                  dir={waitingForEmail ? "ltr" : "auto"}
                  className="flex-1 rounded-xl border border-gray-300 bg-white px-4 py-2.5 text-sm transition focus:outline-none focus:border-brand-500 focus:ring-4 focus:ring-brand-500/15 disabled:opacity-50"
                />
                <button
                  type="button"
                  disabled={
                    inputValue.trim().length === 0 ||
                    isLoading ||
                    (waitingForEmail && !emailConsent)
                  }
                  onClick={() => sendMessage(inputValue)}
                  title={m.common.send}
                  aria-label={m.common.send}
                  className="bg-brand-600 hover:bg-brand-700 disabled:bg-gray-300 disabled:cursor-not-allowed text-white p-2.5 rounded-xl shadow-sm transition"
                >
                  <Send className="w-4 h-4" />
                </button>
              </div>
              <AiNotice className="mt-2" />
            </div>
          )}
        </div>
      )}
    </>
  );
}
