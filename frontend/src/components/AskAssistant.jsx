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
  IconKey,
} from "../icons.jsx";

const AADHAAR_WARN_RE = /\b\d{4}[\s\-]?\d{4}[\s\-]?\d{4}\b/;

export default function AskAssistant({
  lang,
  t,
  isAuthenticated = false,
  activeProvider = "local",
  onOpenKeys,
  showToast,
}) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [listening, setListening] = useState(false);
  const endRef = useRef(null);

  const hasPiiWarning = AADHAAR_WARN_RE.test(input);

  useEffect(() => {
    if (!isAuthenticated) return;
    let active = true;
    apiFetch("/api/chat/history")
      .then((rows) => {
        if (active && Array.isArray(rows) && rows.length > 0) {
          setMessages(rows);
        }
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [isAuthenticated]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, busy]);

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
      showToast?.(lang === "hi" ? "इस ब्राउज़र में वॉइस सपोर्ट नहीं है" : "Speech not supported in this browser", "info");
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
          ? "ब्राउज़र माइक डिक्टेशन उपलब्ध नहीं है — Chrome/Edge इस्तेमाल करें।"
          : "Browser voice dictation unavailable — use Chrome or Edge.",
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
    if (isAuthenticated) {
      apiFetch("/api/chat/history", { method: "DELETE" }).catch(() => {});
    }
    showToast?.(lang === "hi" ? "चैट इतिहास साफ़ किया गया" : "Chat cleared", "info");
  }

  return (
    <div className="narrow-wrap">
      <div className="page-intro">
        <h2>{t.chat.title}</h2>
        <p>{t.chat.sub}</p>
      </div>

      <div className="card chat-shell">
        <div className="chat-top-bar">
          <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
            <span className={`provider-pill ${activeProvider === "local" ? "local" : ""}`} onClick={onOpenKeys}>
              <span className="status-dot" />
              {activeProvider === "local"
                ? lang === "hi"
                  ? "लोकल ग्राउंडेड मोड"
                  : "Local Grounded Mode"
                : `${activeProvider.toUpperCase()} AI`}
            </span>
            {activeProvider === "local" && onOpenKeys && (
              <button type="button" className="msg-action-btn" onClick={onOpenKeys}>
                <IconKey size={13} />
                {lang === "hi" ? "API Key जोड़ें" : "Add AI Key"}
              </button>
            )}
          </div>
          {messages.length > 0 && (
            <button type="button" className="msg-action-btn" onClick={handleClearChat}>
              <IconTrash size={13} />
              {lang === "hi" ? "चैट साफ़ करें" : "Clear"}
            </button>
          )}
        </div>

        <div className="chat-messages" aria-live="polite">
          {messages.length === 0 ? (
            <div className="chat-welcome">
              <div className="empty-icon">
                <IconChat size={26} />
              </div>
              <h3>{t.chat.welcomeTitle}</h3>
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
                className={`msg ${m.role === "user" ? "msg-user" : "msg-ai"}`}
              >
                <div className="msg-meta">
                  <strong>{m.role === "user" ? t.chat.youLabel : t.chat.aiLabel}</strong>
                  {m.role === "ai" && (
                    <>
                      <span
                        className={`chat-badge ${
                          m.status === "grounded"
                            ? "badge-likely"
                            : m.status === "guidance"
                              ? "mini-pill-blue"
                              : m.status === "error"
                                ? "badge-unlikely"
                                : "badge-need_info"
                        }`}
                      >
                        {m.status === "grounded" ? (
                          <IconShieldCheck size={13} />
                        ) : (
                          <IconAlert size={13} />
                        )}
                        {m.status === "grounded"
                          ? t.chat.groundedBadge
                          : m.status === "guidance"
                            ? lang === "hi"
                              ? "सहायता जानकारी"
                              : "Portal Guide"
                            : m.status === "error"
                              ? t.chat.errorBadge
                              : t.chat.abstainedBadge}
                      </span>
                      {m.provider && (
                        <span className="muted-xs">via {m.provider}</span>
                      )}
                    </>
                  )}
                </div>
                <p className="msg-text">{m.role === "user" ? m.text : m.answer}</p>

                {m.citations?.length > 0 && (
                  <div className="citations-box">
                    <span className="citations-title">
                      <IconFileText size={14} />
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
                    <button type="button" className="msg-action-btn" onClick={() => handleCopy(m.answer)}>
                      <IconCopy size={12} /> {lang === "hi" ? "कॉपी" : "Copy"}
                    </button>
                    <button type="button" className="msg-action-btn" onClick={() => handleSpeak(m.answer)}>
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

        <div className="chat-composer-wrap">
          {hasPiiWarning && (
            <div className="pii-warn-bar" role="alert">
              <IconAlert size={15} />
              <span>
                {lang === "hi"
                  ? "चेतावनी: कृपया 12-अंकों का आधार या पहचान नंबर न भेजें!"
                  : "Warning: Please remove Aadhaar-like or sensitive ID numbers before sending!"}
              </span>
            </div>
          )}
          <form onSubmit={handleSubmit} className="chat-composer">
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
              style={{ height: 44, width: 44 }}
              title={lang === "hi" ? "बोलकर पूछें" : "Voice input"}
              aria-label={lang === "hi" ? "बोलकर पूछें" : "Voice input"}
              onClick={handleVoiceInput}
            >
              <IconMic size={17} />
            </button>
            <button type="submit" className="btn btn-primary" disabled={busy || !input.trim()}>
              <IconSend size={16} />
              <span>{t.chat.send}</span>
            </button>
          </form>
          <p className="composer-hint">
            <IconLock size={13} />
            {t.chat.privacyHint}
          </p>
        </div>
      </div>
    </div>
  );
}
