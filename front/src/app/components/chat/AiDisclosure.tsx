"use client";

import { useState } from "react";
import { Sparkles, ThumbsDown, ThumbsUp } from "lucide-react";
import { api } from "../../lib/api";
import { useLanguage } from "../../context/LanguageContext";

/**
 * Standing notice under a chat's input: the visitor is talking to an AI, and
 * it can be wrong (AI Act, art. 50(1): to be told, at the latest at the first
 * interaction, that one interacts with an AI system).
 */
export function AiNotice({ className = "" }: { className?: string }) {
  const { m } = useLanguage();
  return (
    <p className={`text-[11px] leading-snug text-gray-500 flex items-start gap-1.5 ${className}`}>
      <Sparkles className="w-3 h-3 mt-0.5 shrink-0 text-brand-500" aria-hidden="true" />
      <span>{m.aiDisclosure.notice}</span>
    </p>
  );
}

type Rating = 1 | -1 | 0;

/**
 * Under each answer: marks it as AI-generated and, once it is stored
 * (`messageId`), lets the user say whether it helped.
 */
export function AiAnswerFooter({ messageId }: { messageId?: string }) {
  const { m } = useLanguage();
  const t = m.aiDisclosure;
  const [rating, setRating] = useState<Rating>(0);
  const [failed, setFailed] = useState(false);

  const rate = async (value: 1 | -1) => {
    if (!messageId) return;
    // A second click on the same thumb withdraws the rating.
    const next: Rating = rating === value ? 0 : value;
    const previous = rating;
    setRating(next);
    setFailed(false);
    try {
      await api.feedback(messageId, next);
    } catch {
      setRating(previous);
      setFailed(true);
    }
  };

  const thumb = (value: 1 | -1, label: string, Icon: typeof ThumbsUp) => (
    <button
      type="button"
      onClick={() => rate(value)}
      aria-label={label}
      aria-pressed={rating === value}
      title={label}
      className={`rounded-md p-1 transition ${
        rating === value
          ? value === 1
            ? "text-emerald-600 bg-emerald-50"
            : "text-rose-600 bg-rose-50"
          : "text-gray-400 hover:text-gray-600 hover:bg-gray-100"
      }`}
    >
      <Icon className="w-3.5 h-3.5" />
    </button>
  );

  return (
    <div className="flex items-center gap-1.5 mt-1">
      <span className="text-[10px] text-gray-500 bg-gray-50 border border-gray-200 rounded-full px-2 py-0.5 flex items-center gap-1">
        <Sparkles className="w-2.5 h-2.5" aria-hidden="true" /> {t.badge}
      </span>
      {messageId && (
        <>
          {thumb(1, t.useful, ThumbsUp)}
          {thumb(-1, t.notUseful, ThumbsDown)}
          <span role="status" className="text-[10px] text-gray-400">
            {failed ? t.failed : rating !== 0 ? t.thanks : ""}
          </span>
        </>
      )}
    </div>
  );
}
