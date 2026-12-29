import { useState, useEffect, useRef } from "react";
import { apiFetch } from "../api.js";
import {
  IconChat,
  IconSend,
  IconShieldCheck,
  IconAlert,
  IconFileText,
  IconLock,
  IconMic,
  IconVolume,
  IconCopy,
  IconTrash,
  IconX,
} from "../icons.jsx";

const AADHAAR_WARN_RE = /\b\d{4}[\s\-]?\d{4}[\s\-]?\d{4}\b/;

export default function FloatingChatWidget({
  lang,
  t,
  isAuthenticated = false,
  isOpen,
  onToggle,
  onClose,
  onOpenAuth,
  showToast,
}) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [listening, setListening] = useState(false);
  const [loadedHistory, setLoadedHistory] = useState(false);
  const endRef = useRef(null);

  const hasPiiWarning = AADHAAR_WARN_RE.test(input);

  useEffect(() => {
    if (!isAuthenticated || !isOpen || loadedHistory) return;
    let active = true;
    apiFetch("/api/chat/history")
      .then((rows) => {
        if (active && Array.isArray(rows) && rows.length > 0) {
          setMessages(rows);
        }
      })
      .catch(() => {})
      .finally(() => {
        if (active) setLoadedHistory(true);
      });
    return () => {
      active = false;
    };
  }, [isAuthenticated, isOpen, loadedHistory]);

  useEffect(() => {
    if (isOpen) {
      endRef.current?.scrollIntoView({ behavior: "smooth" });
    }
  }, [messages, busy, isOpen]);

  async function ask(questionText) {
    const q = questionText.trim();
    if (!q || busy) return;
    setMessages((prev) => [...prev, { role: "user", text: q }]);
    setInput("");
    setBusy(true);

    try {
      const reply = await apiFetch("/api/chat", {
        method: "POST",
        body: JSON.stringify({ question: q, lang }),
      });
      setMessages((prev) => [...prev, { role: "ai", ...reply }]);
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          role: "ai",
          status: "error",
          answer: t.chat.errorText,
          citations: [],
          limitation: "",
        },
      ]);
    }
    setBusy(false);
  }

  function handleSubmit(e) {
    e.preventDefault();
    ask(input);
  }

  function handleCopy(text) {
    navigator.clipboard?.writeText(text).then(() => {
      showToast?.(lang === "hi" ? "उत्तर कॉपी हो गया" : "Answer copied", "success");
    });
  }

  function handleSpeak(text) {
    if (!("speechSynthesis" in window)) {
      showToast?.(
        lang === "hi"
          ? "इस ब्राउज़र में वॉइस सपोर्ट नहीं है"
          : "Speech not supported in this browser",
        "info"
      );
      return;
    }
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = lang === "hi" ? "hi-IN" : "en-IN";
    window.speechSynthesis.speak(utter);
  }

  function handleVoiceInput() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      showToast?.(
        lang === "hi"
          ? "ब्राउज़र माइक उपलब्ध नहीं है — Chrome या Edge इस्तेमाल करें।"
          : "Browser voice input unavailable — please use Chrome or Edge.",
        "info"
      );
      return;
    }
    const rec = new SpeechRecognition();
    rec.lang = lang === "hi" ? "hi-IN" : "en-IN";
    rec.interimResults = false;
    rec.maxAlternatives = 1;
    setListening(true);
    rec.onresult = (event) => {
      const transcript = event.results?.[0]?.[0]?.transcript || "";
      if (transcript) setInput((prev) => (prev ? `${prev} ${transcript}` : transcript));
      setListening(false);
    };
    rec.onerror = () => setListening(false);
    rec.onend = () => setListening(false);
    rec.start();
  }

  async function handleClearChat() {
    setMessages([]);
    apiFetch("/api/chat/history", { method: "DELETE" }).catch(() => {});
    showToast?.(lang === "hi" ? "चैट इतिहास साफ़ किया गया" : "Chat cleared", "info");
  }

  return (
    <div className="floating-chat-root no-print">
      {isOpen && !isAuthenticated && (
        <section
          className="floating-chat-drawer floating-chat-locked"
          role="dialog"
          aria-label={t.chat.title}
        >
          <header className="fc-header">
            <div className="fc-title-group">
              <span className="fc-avatar" aria-hidden="true">
                <IconChat size={17} />
              </span>
              <div>
                <strong>{t.chat.title}</strong>
                <small>
                  {lang === "hi" ? "आधिकारिक स्रोतों पर आधारित" : "Verified scheme guidance"}
                </small>
              </div>
            </div>
            <button
              type="button"
              className="fc-icon-btn"
              title={lang === "hi" ? "बंद करें" : "Close"}
              aria-label={lang === "hi" ? "बंद करें" : "Close"}
              onClick={onClose}
            >
              <IconX size={17} />
            </button>
          </header>

          <div className="fc-locked-body">
            <div className="empty-icon">
              <IconLock size={24} />
            </div>
            <h4>
              {lang === "hi"
                ? "SahayAI सहायक से पूछने के लिए लॉग इन करें"
                : "Sign in to chat with SahayAI"}
            </h4>
            <p>
              {lang === "hi"
                ? "सरकारी योजनाओं पर तुरंत जवाब पाएँ और अपनी चैट हिस्ट्री सुरक्षित रखें।"
                : "Get instant answers about Rajasthan schemes and keep your chat history saved."}
            </p>
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => {
                onClose();
                onOpenAuth?.();
              }}
            >
              {lang === "hi" ? "लॉग इन / नया खाता बनाएँ" : "Sign In / Create Account"}
            </button>
          </div>
        </section>
      )}

      {isOpen && isAuthenticated && (
        <section
          className="floating-chat-drawer"
          role="dialog"
          aria-label={t.chat.title}
        >
          <header className="fc-header">
            <div className="fc-title-group">
              <span className="fc-avatar" aria-hidden="true">
                <IconChat size={17} />
              </span>
              <div>
                <strong>{t.chat.title}</strong>
                <small>
                  {lang === "hi" ? "आधिकारिक स्रोतों पर आधारित" : "Verified scheme guidance"}
                </small>
              </div>
            </div>
            <div className="fc-head-actions">
              {messages.length > 0 && (
                <button
                  type="button"
                  className="fc-icon-btn"
                  title={lang === "hi" ? "चैट साफ़ करें" : "Clear chat"}
                  aria-label={lang === "hi" ? "चैट साफ़ करें" : "Clear chat"}
                  onClick={handleClearChat}
                >
                  <IconTrash size={15} />
                </button>
              )}
              <button
                type="button"
                className="fc-icon-btn"
                title={lang === "hi" ? "बंद करें" : "Close"}
                aria-label={lang === "hi" ? "बंद करें" : "Close"}
                onClick={onClose}
              >
                <IconX size={17} />
              </button>
            </div>
          </header>

          <div className="fc-messages" aria-live="polite">
            {messages.length === 0 ? (
              <div className="fc-welcome">
                <div className="empty-icon">
                  <IconChat size={24} />
                </div>
                <h4>{t.chat.welcomeTitle}</h4>
                <p>{t.chat.welcomeSub}</p>
                {t.chat.suggestions?.length > 0 && (
                  <div className="chat-suggestions">
                    {t.chat.suggestions.map((s) => (
                      <button
                        key={s}
                        type="button"
                        className="suggestion-pill"
                        onClick={() => ask(s)}
                      >
                        {s}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            ) : (
              messages.map((m, idx) => (
                <div
                  key={idx}
                  className={`msg fc-msg ${m.role === "user" ? "msg-user" : "msg-ai"}`}
                >
                  <div className="msg-meta">
                    <strong>{m.role === "user" ? t.chat.youLabel : t.chat.aiLabel}</strong>
                    {m.role === "ai" && m.status === "grounded" && (
                      <span className="chat-badge badge-likely">
                        <IconShieldCheck size={12} />
                        {t.chat.groundedBadge}
                      </span>
                    )}
                    {m.role === "ai" && m.status === "abstained" && (
                      <span className="chat-badge badge-need_info">
                        <IconAlert size={12} />
                        {t.chat.abstainedBadge}
                      </span>
                    )}
                  </div>
                  <p className="msg-text">{m.role === "user" ? m.text : m.answer}</p>

                  {m.citations?.length > 0 && (
                    <div className="citations-box">
                      <span className="citations-title">
                        <IconFileText size={13} />
                        {t.chat.sourcesTitle}
                      </span>
                      <div className="citation-list">
                        {m.citations.map((c, i) => (
                          <details key={i} className="citation-item">
                            <summary>
                              [{i + 1}] {c.scheme} — {c.section}, {t.results.page} {c.page}
                            </summary>
                            <div className="citation-detail">
                              <p>“{c.clause}”</p>
                              <small>
                                {c.title} · {c.version} · {t.results.lastChecked}: {c.last_checked}
                              </small>
                            </div>
                          </details>
                        ))}
                      </div>
                    </div>
                  )}

                  {m.limitation && <p className="msg-limitation">{m.limitation}</p>}

                  {m.role === "ai" && m.answer && (
                    <div className="msg-actions">
                      <button
                        type="button"
                        className="msg-action-btn"
                        onClick={() => handleCopy(m.answer)}
                      >
                        <IconCopy size={12} /> {lang === "hi" ? "कॉपी" : "Copy"}
                      </button>
                      <button
                        type="button"
                        className="msg-action-btn"
                        onClick={() => handleSpeak(m.answer)}
                      >
                        <IconVolume size={12} /> {lang === "hi" ? "सुनें" : "Listen"}
                      </button>
                    </div>
                  )}
                </div>
              ))
            )}
            {busy && <div className="chat-typing">{t.chat.thinking}</div>}
            <div ref={endRef} />
          </div>

          <div className="fc-composer-wrap">
            {hasPiiWarning && (
              <div className="pii-warn-bar" role="alert">
                <IconAlert size={14} />
                <span>
                  {lang === "hi"
                    ? "कृपया आधार या पहचान नंबर न भेजें!"
                    : "Please remove Aadhaar or sensitive ID numbers!"}
                </span>
              </div>
            )}
            <form onSubmit={handleSubmit} className="fc-composer">
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder={t.chat.placeholder}
                aria-label={t.chat.placeholder}
              />
              <button
                type="button"
                className={`icon-btn ${listening ? "recording" : ""}`}
                title={lang === "hi" ? "बोलकर पूछें" : "Voice input"}
                aria-label={lang === "hi" ? "बोलकर पूछें" : "Voice input"}
                onClick={handleVoiceInput}
              >
                <IconMic size={16} />
              </button>
              <button
                type="submit"
                className="btn btn-primary fc-send-btn"
                disabled={busy || !input.trim()}
                aria-label={t.chat.send}
              >
                <IconSend size={15} />
              </button>
            </form>
            <p className="composer-hint" style={{ margin: "6px 0 0" }}>
              <IconLock size={12} />
              {t.chat.privacyHint}
            </p>
          </div>
        </section>
      )}

      <button
        type="button"
        className={`floating-chat-fab ${isOpen ? "open" : ""}`}
        aria-label={isOpen ? (lang === "hi" ? "चैट बंद करें" : "Close assistant") : t.nav.ask}
        title={t.nav.ask}
        aria-expanded={isOpen}
        onClick={onToggle}
      >
        {isOpen ? <IconX size={24} /> : <IconChat size={26} />}
      </button>
    </div>
  );
}
