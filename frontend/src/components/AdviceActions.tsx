import { MessageCircle, Square, Volume2 } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { BigButton, Note, bigButtonCls } from "./ui";

/** Opens WhatsApp with the message ready. The farmer picks who gets it and sends it. */
export function WhatsAppButton({ text, label }: { text: string; label: string }) {
  return (
    <a
      href={`https://wa.me/?text=${encodeURIComponent(text)}`}
      target="_blank"
      rel="noopener noreferrer"
      className={bigButtonCls("secondary")}
    >
      <MessageCircle aria-hidden className="h-6 w-6 shrink-0" />
      {label}
    </a>
  );
}

/** Reads the text aloud with the phone's own voice, for people who don't read easily. */
export function ListenButton({ text }: { text: string }) {
  const { t, i18n } = useTranslation();
  const [state, setState] = useState<"idle" | "speaking" | "failed">("idle");
  const current = useRef<SpeechSynthesisUtterance | null>(null);

  function stop() {
    current.current = null;
    window.speechSynthesis?.cancel();
    setState("idle");
  }

  // Stop when the language or the advice changes, and when leaving the page.
  useEffect(() => stop, [text]);

  function speak() {
    const synth = window.speechSynthesis;
    const voices = synth?.getVoices() ?? [];
    const voice = voices.find((v) => v.lang.startsWith(i18n.language));
    // Some browsers list no voices at first but can still speak. If there is a list
    // without this language, another voice would only read it wrongly.
    if (!synth || (voices.length > 0 && !voice)) return setState("failed");
    const u = new SpeechSynthesisUtterance(text);
    u.lang = voice?.lang ?? (i18n.language === "ar" ? "ar-AE" : "en-GB");
    u.voice = voice ?? null;
    u.rate = 0.9;
    const finish = (next: "idle" | "failed") => () => {
      if (current.current === u) setState(next);
    };
    u.onend = finish("idle");
    u.onerror = finish("failed");
    current.current = u;
    synth.cancel();
    synth.speak(u);
    setState("speaking");
  }

  const speaking = state === "speaking";
  return (
    <>
      <BigButton variant="secondary" onClick={speaking ? stop : speak}>
        {speaking ? <Square aria-hidden className="h-6 w-6" /> : <Volume2 aria-hidden className="h-6 w-6" />}
        {t(speaking ? "today.stop" : "today.listen")}
      </BigButton>
      {state === "failed" && (
        <div className="order-last col-span-2">
          <Note kind="warn">{t("today.no_voice")}</Note>
        </div>
      )}
    </>
  );
}
