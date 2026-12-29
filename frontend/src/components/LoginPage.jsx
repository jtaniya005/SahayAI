import { useState } from "react";
import { apiFetch } from "../api.js";
import {
  IconShieldCheck,
  IconLock,
  IconCheckCircle,
  IconClipboard,
  IconMail,
  IconUser,
  IconEye,
  IconEyeOff,
  IconArrowRight,
  IconAlert,
} from "../icons.jsx";

function getPasswordStrength(pwd) {
  let score = 0;
  if (pwd.length >= 6) score += 1;
  if (pwd.length >= 10) score += 1;
  if (/[0-9]/.test(pwd) && /[a-zA-Z]/.test(pwd)) score += 1;
  if (/[^a-zA-Z0-9]/.test(pwd)) score += 1;
  return score; // 0..4
}

export default function LoginPage({ lang, setLang, t, onAuthenticate, onBack }) {
  const [mode, setMode] = useState("login"); // "login" | "register"
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [group, setGroup] = useState("student");
  const [remember, setRemember] = useState(true);
  const [showPwd, setShowPwd] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const switchMode = (nextMode) => {
    setMode(nextMode);
    setError("");
  };

  const pwdScore = getPasswordStrength(password);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    const trimmedEmail = email.trim().toLowerCase();
    const emailOk = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(trimmedEmail);

    if (mode === "register" && !name.trim()) {
      setError(t.auth.errors.nameRequired);
      return;
    }
    if (!emailOk) {
      setError(t.auth.errors.emailInvalid);
      return;
    }
    if (password.length < 6) {
      setError(t.auth.errors.passwordShort);
      return;
    }

    setBusy(true);
    try {
      const endpoint = mode === "register" ? "/api/auth/register" : "/api/auth/login";
      const payload =
        mode === "register"
          ? { name: name.trim(), email: trimmedEmail, password, group }
          : { email: trimmedEmail, password };
      const data = await apiFetch(endpoint, {
        method: "POST",
        body: JSON.stringify(payload),
      });
      onAuthenticate(data.user, remember, data.access_token);
    } catch (err) {
      if (err.status === 401) {
        setError(t.auth.errors.wrongPassword);
      } else if (err.status === 409) {
        setError(
          lang === "hi"
            ? "इस ईमेल से पहले से खाता मौजूद है। कृपया 'लॉग इन' करें।"
            : "An account with this email already exists. Please sign in."
        );
      } else {
        setError(
          err.message ||
            (lang === "hi"
              ? "सर्वर (पोर्ट 8000) से संपर्क नहीं हो पाया।"
              : "Could not reach backend server (port 8000).")
        );
      }
    } finally {
      setBusy(false);
    }
  };

  const handleGuest = () => {
    if (onBack) {
      onBack();
      return;
    }
    onAuthenticate(
      {
        name: "",
        email: "",
        group: "",
        role: "citizen",
        isGuest: true,
      },
      false,
      ""
    );
  };

  const pointIcons = [IconCheckCircle, IconLock, IconClipboard];

  return (
    <div className="auth-shell" lang={lang}>
      <div className="auth-brand-panel">
        <div className="auth-brand-top">
          <div className="brand brand-light">
            <span className="brand-mark brand-mark-light" aria-hidden="true">
              <IconShieldCheck size={22} />
            </span>
            <span className="brand-text">
              <strong>SahayAI</strong>
              <small>{t.brandSub}</small>
            </span>
          </div>

          <div className="lang-switch lang-switch-dark" role="group" aria-label="Language">
            <button
              type="button"
              className={lang === "hi" ? "active" : ""}
              onClick={() => setLang("hi")}
            >
              हिंदी
            </button>
            <button
              type="button"
              className={lang === "en" ? "active" : ""}
              onClick={() => setLang("en")}
            >
              EN
            </button>
          </div>
        </div>

        <div className="auth-hero-copy">
          <span className="auth-badge">
            <IconShieldCheck size={14} />
            {t.auth.badge}
          </span>
          <h1>{t.auth.heroTitle}</h1>
          <p>{t.auth.heroSub}</p>

          <ul className="auth-points">
            {t.auth.points.map((pt, idx) => {
              const Icon = pointIcons[idx] || IconShieldCheck;
              return (
                <li key={pt.title}>
                  <span className="auth-point-icon" aria-hidden="true">
                    <Icon size={18} />
                  </span>
                  <div>
                    <strong>{pt.title}</strong>
                    <small>{pt.desc}</small>
                  </div>
                </li>
              );
            })}
          </ul>
        </div>

        <div className="auth-brand-footer">
          <IconLock size={14} />
          <span>{t.auth.portalFooter}</span>
        </div>
      </div>

      <div className="auth-form-panel">
        <div className="auth-card">
          {onBack && (
            <button
              type="button"
              className="btn btn-outline btn-sm"
              style={{ alignSelf: "flex-start", marginBottom: 6 }}
              onClick={onBack}
            >
              ← {lang === "hi" ? "होम पर वापस जाएँ" : "Back to Home"}
            </button>
          )}
          <div className="auth-tabs" role="tablist">
            <button
              type="button"
              role="tab"
              aria-selected={mode === "login"}
              className={`auth-tab ${mode === "login" ? "active" : ""}`}
              onClick={() => switchMode("login")}
            >
              {t.auth.tabs.login}
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={mode === "register"}
              className={`auth-tab ${mode === "register" ? "active" : ""}`}
              onClick={() => switchMode("register")}
            >
              {t.auth.tabs.register}
            </button>
          </div>

          <div className="auth-card-head">
            <h2>{mode === "login" ? t.auth.loginTitle : t.auth.registerTitle}</h2>
            <p>{mode === "login" ? t.auth.loginSub : t.auth.registerSub}</p>
          </div>

          {error && (
            <div className="auth-error" role="alert">
              <IconAlert size={16} />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="auth-form" noValidate>
            {mode === "register" && (
              <div className="field-group">
                <label htmlFor="auth-name">{t.auth.nameLabel}</label>
                <div className="input-icon-wrap">
                  <IconUser size={16} className="input-lead-icon" />
                  <input
                    id="auth-name"
                    type="text"
                    autoComplete="name"
                    placeholder={t.auth.namePlaceholder}
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                  />
                </div>
              </div>
            )}

            <div className="field-group">
              <label htmlFor="auth-email">{t.auth.emailLabel}</label>
              <div className="input-icon-wrap">
                <IconMail size={16} className="input-lead-icon" />
                <input
                  id="auth-email"
                  type="email"
                  autoComplete="email"
                  placeholder={t.auth.emailPlaceholder}
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                />
              </div>
            </div>

            <div className="field-group">
              <label htmlFor="auth-password">{t.auth.passwordLabel}</label>
              <div className="input-icon-wrap">
                <IconLock size={16} className="input-lead-icon" />
                <input
                  id="auth-password"
                  type={showPwd ? "text" : "password"}
                  autoComplete={mode === "login" ? "current-password" : "new-password"}
                  placeholder={t.auth.passwordPlaceholder}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
                <button
                  type="button"
                  className="input-eye-btn"
                  aria-label={showPwd ? "Hide password" : "Show password"}
                  onClick={() => setShowPwd((prev) => !prev)}
                >
                  {showPwd ? <IconEyeOff size={16} /> : <IconEye size={16} />}
                </button>
              </div>
              {mode === "register" && password.length > 0 && (
                <div className="pwd-strength" aria-label="Password strength">
                  {[1, 2, 3, 4].map((lvl) => (
                    <span
                      key={lvl}
                      className={`pwd-bar ${
                        pwdScore >= lvl
                          ? pwdScore <= 1
                            ? "weak"
                            : pwdScore <= 2
                              ? "medium"
                              : "strong"
                          : ""
                      }`}
                    />
                  ))}
                </div>
              )}
            </div>

            {mode === "register" && (
              <div className="field-group">
                <label htmlFor="auth-group">{t.auth.groupLabel}</label>
                <select
                  id="auth-group"
                  value={group}
                  onChange={(e) => setGroup(e.target.value)}
                >
                  {["student", "family", "farmer", "senior", "citizen"].map((g) => (
                    <option key={g} value={g}>
                      {t.form.groups[g]}
                    </option>
                  ))}
                </select>
              </div>
            )}

            <label className="auth-remember">
              <input
                type="checkbox"
                checked={remember}
                onChange={(e) => setRemember(e.target.checked)}
              />
              <span>{t.auth.rememberLabel}</span>
            </label>

            <button type="submit" className="btn btn-primary btn-lg btn-block" disabled={busy}>
              {busy
                ? lang === "hi"
                  ? "कृपया प्रतीक्षा करें…"
                  : "Please wait…"
                : mode === "login"
                  ? t.auth.loginBtn
                  : t.auth.registerBtn}
              {!busy && <IconArrowRight size={17} />}
            </button>
          </form>

          <div className="auth-divider">
            <span>{t.auth.orDivider}</span>
          </div>

          <button
            type="button"
            className="btn btn-outline btn-lg btn-block"
            onClick={handleGuest}
          >
            {t.auth.guestBtn}
          </button>

          <p className="auth-switch-hint">
            {mode === "login" ? t.auth.switchToRegister : t.auth.switchToLogin}{" "}
            <button
              type="button"
              className="text-link-btn"
              onClick={() => switchMode(mode === "login" ? "register" : "login")}
            >
              {mode === "login" ? t.auth.tabs.register : t.auth.tabs.login}
            </button>
          </p>

          <div className="auth-privacy-note">
            <IconLock size={13} />
            <span>
              {lang === "hi"
                ? "खाता सुरक्षित SQLite बैकएंड + JWT टोकन व scrypt एन्क्रिप्शन से संचालित है।"
                : "Accounts are secured on the FastAPI backend with scrypt hashing and JWT tokens."}
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
