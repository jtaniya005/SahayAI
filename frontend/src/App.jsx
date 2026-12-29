import { useState, useRef, useEffect, useCallback } from "react";
import { T } from "./i18n.js";
import { apiFetch, getStoredToken, setStoredToken, clearStoredToken } from "./api.js";
import {
  IconShieldCheck,
  IconHome,
  IconBook,
  IconCalendar,
  IconClipboard,
  IconReview,
  IconLogOut,
  IconMenu,
  IconX,
  IconSearch,
  IconLock,
  IconSun,
  IconMoon,
  IconUser,
  IconCheckCircle,
  IconAlert,
  IconInfo,
} from "./icons.jsx";
import LoginPage from "./components/LoginPage.jsx";
import DashboardOverview from "./components/DashboardOverview.jsx";
import EligibilityChecker from "./components/EligibilityChecker.jsx";
import SchemeCatalogue from "./components/SchemeCatalogue.jsx";
import ExamsDirectory from "./components/ExamsDirectory.jsx";
import ReviewConsole from "./components/ReviewConsole.jsx";
import ChecklistView from "./components/ChecklistView.jsx";
import FloatingChatWidget from "./components/FloatingChatWidget.jsx";

const STORAGE_KEY = "sahayai_prefs_v1";
const SESSION_KEY = "sahayai_session_v1";
const THEME_KEY = "sahayai_theme_v1";
const BOOKMARKS_KEY = "sahayai_bookmarks_v1";
const EMPTY_FORM = {
  group: "",
  domicile: "",
  course: "",
  income: "",
  marks: "",
  age: "",
  gender: "",
  category: "",
  occupation: "",
};

function readJson(storage, key) {
  try {
    const raw = storage.getItem(key);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

function getInitials(name) {
  if (!name) return "U";
  const parts = name.trim().split(/\s+/);
  return (parts[0][0] + (parts[1]?.[0] || "")).toUpperCase();
}

export default function App() {
  const initialSaved = readJson(localStorage, STORAGE_KEY);
  const initialSession =
    readJson(localStorage, SESSION_KEY) || readJson(sessionStorage, SESSION_KEY);

  const GUEST_SESSION = { name: "", email: "", group: "", role: "citizen", isGuest: true };
  const [session, setSession] = useState(initialSession || GUEST_SESSION);
  const [showAuth, setShowAuth] = useState(false);
  const [chatOpen, setChatOpen] = useState(false);
  const [lang, setLang] = useState(initialSaved?.lang === "hi" ? "hi" : "en");
  const [theme, setTheme] = useState(() => {
    try {
      return localStorage.getItem(THEME_KEY) === "dark" ? "dark" : "light";
    } catch {
      return "light";
    }
  });
  const [tab, setTab] = useState("overview");
  const [reviewInitialTab, setReviewInitialTab] = useState("proposals");
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [globalSearch, setGlobalSearch] = useState("");
  const [toasts, setToasts] = useState([]);

  const [consent, setConsent] = useState(Boolean(initialSaved?.consent));
  const [form, setForm] = useState(() => {
    if (initialSaved?.consent && initialSaved?.form) return { ...EMPTY_FORM, ...initialSaved.form };
    if (initialSession?.profile) return { ...EMPTY_FORM, ...initialSession.profile };
    if (initialSession?.group) return { ...EMPTY_FORM, group: initialSession.group };
    return EMPTY_FORM;
  });
  const [checkedDocs, setCheckedDocs] = useState(
    initialSaved?.consent && initialSaved?.checkedDocs ? initialSaved.checkedDocs : {}
  );
  const [bookmarks, setBookmarks] = useState(() => readJson(localStorage, BOOKMARKS_KEY) || []);
  const [history, setHistory] = useState([]);
  const [results, setResults] = useState(null);
  const [busy, setBusy] = useState(false);
  const [isDirty, setIsDirty] = useState(false);
  const [error, setError] = useState(false);
  const [savedNotice, setSavedNotice] = useState(false);

  const [schemeStats, setSchemeStats] = useState({
    loading: true,
    error: false,
    count: 0,
    sourcesCount: 0,
    activeProvider: "local",
    configuredKeys: 0,
    totalKeys: 0,
  });

  const formRef = useRef(null);
  const t = T[lang];

  const showToast = useCallback((message, type = "info") => {
    const id = `${Date.now()}_${Math.random().toString(36).slice(2, 7)}`;
    setToasts((prev) => [...prev.slice(-3), { id, message, type }]);
    window.setTimeout(() => {
      setToasts((prev) => prev.filter((item) => item.id !== id));
    }, 3400);
  }, []);

  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      localStorage.setItem(THEME_KEY, theme);
    } catch {
      // Ignore storage errors
    }
  }, [theme]);

  useEffect(() => {
    if (!consent) return;
    try {
      localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({ consent: true, lang, form, checkedDocs })
      );
    } catch {
      // Ignore storage errors
    }
  }, [consent, lang, form, checkedDocs]);

  useEffect(() => {
    try {
      localStorage.setItem(BOOKMARKS_KEY, JSON.stringify(bookmarks));
    } catch {
      // Ignore storage errors
    }
  }, [bookmarks]);

  // Verify stored JWT on mount
  useEffect(() => {
    const token = getStoredToken();
    if (!token) return;
    let active = true;
    apiFetch("/api/auth/me")
      .then((user) => {
        if (!active) return;
        setSession(user);
        if (user.profile) {
          setForm((prev) => ({
            ...EMPTY_FORM,
            ...prev,
            ...Object.fromEntries(
              Object.entries(user.profile).filter(([, v]) => v !== "" && v !== null)
            ),
          }));
        }
      })
      .catch(() => {
        if (!active) return;
        clearStoredToken();
      });
    return () => {
      active = false;
    };
  }, []);

  const refreshSystemStats = useCallback(async () => {
    try {
      const [healthRes, schemes, sources] = await Promise.all([
        apiFetch("/api/health").catch(() => null),
        apiFetch("/api/schemes"),
        apiFetch("/api/admin/sources").catch(() => []),
      ]);
      setSchemeStats({
        loading: false,
        error: false,
        count: Array.isArray(schemes) ? schemes.length : 0,
        sourcesCount: Array.isArray(sources) ? sources.length : 0,
        activeProvider: healthRes?.active_llm_provider || "local",
        configuredKeys: healthRes?.configured_integrations ?? 0,
        totalKeys: healthRes?.total_integrations ?? 0,
      });
    } catch {
      setSchemeStats((prev) => ({ ...prev, loading: false, error: true }));
    }
  }, []);

  const refreshUserSyncedData = useCallback(async () => {
    if (!getStoredToken()) return;
    try {
      const [bmList, clList, histList] = await Promise.all([
        apiFetch("/api/bookmarks").catch(() => []),
        apiFetch("/api/checklist").catch(() => []),
        apiFetch("/api/history").catch(() => []),
      ]);
      if (Array.isArray(bmList)) {
        setBookmarks(bmList.map((b) => b.scheme_id));
      }
      if (Array.isArray(clList) && clList.length > 0) {
        const map = {};
        clList.forEach((item) => {
          if (item.checked) map[item.doc_key] = true;
        });
        setCheckedDocs((prev) => ({ ...prev, ...map }));
      }
      if (Array.isArray(histList)) {
        setHistory(histList);
      }
    } catch {
      // Ignore silent sync error
    }
  }, []);

  useEffect(() => {
    if (!session) return;
    refreshSystemStats();
    if (!session.isGuest && getStoredToken()) {
      refreshUserSyncedData();
    }
  }, [session, refreshSystemStats, refreshUserSyncedData]);

  const handleAuthenticate = (userData, remember, token = "") => {
    if (token) setStoredToken(token, remember);
    setSession(userData);
    setShowAuth(false);
    setTab("overview");
    if (userData.profile) {
      setForm((prev) => ({
        ...EMPTY_FORM,
        ...prev,
        ...Object.fromEntries(
          Object.entries(userData.profile).filter(([, v]) => v !== "" && v !== null)
        ),
      }));
    } else if (userData.group && !form.group) {
      setForm((prev) => ({ ...prev, group: userData.group }));
    }
    try {
      localStorage.removeItem(SESSION_KEY);
      sessionStorage.removeItem(SESSION_KEY);
      const target = remember ? localStorage : sessionStorage;
      target.setItem(SESSION_KEY, JSON.stringify(userData));
    } catch {
      // Ignore storage errors
    }
    showToast(
      userData.isGuest
        ? lang === "hi"
          ? "अतिथि मोड में प्रवेश हुआ"
          : "Entered guest mode"
        : lang === "hi"
          ? `स्वागत है, ${userData.name}!`
          : `Welcome back, ${userData.name}!`,
      "success"
    );
  };

  const handleSignOut = () => {
    setSession(GUEST_SESSION);
    setChatOpen(false);
    setShowAuth(false);
    setTab("overview");
    setHistory([]);
    setMobileMenuOpen(false);
    clearStoredToken();
    try {
      localStorage.removeItem(SESSION_KEY);
      sessionStorage.removeItem(SESSION_KEY);
    } catch {
      // Ignore storage errors
    }
    showToast(lang === "hi" ? "सफलतापूर्वक लॉग आउट हो गए" : "Signed out safely", "info");
  };

  const handleNavigate = (nextTab, subTab = null) => {
    if (nextTab === "review" && subTab) setReviewInitialTab(subTab);
    setTab(nextTab);
    setMobileMenuOpen(false);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const handleGlobalSearchSubmit = (e) => {
    e.preventDefault();
    if (!globalSearch.trim()) return;
    handleNavigate("schemes");
  };

  const handleFieldChange = (field, value) => {
    setForm((prev) => ({ ...prev, [field]: value }));
    if (results) setIsDirty(true);
    setSavedNotice(false);
  };

  async function runCheck(profileData) {
    setBusy(true);
    setIsDirty(false);
    setError(false);
    const body = {};
    if (profileData.group) body.group = profileData.group;
    if (profileData.domicile) body.domicile = profileData.domicile;
    if (profileData.course) body.course = profileData.course;
    if (profileData.income !== "" && profileData.income !== undefined)
      body.income = Number(profileData.income);
    if (profileData.marks !== "" && profileData.marks !== undefined)
      body.marks = Number(profileData.marks);
    if (profileData.age !== "" && profileData.age !== undefined)
      body.age = Number(profileData.age);
    if (profileData.gender) body.gender = profileData.gender;
    if (profileData.category) body.category = profileData.category;
    if (profileData.occupation) body.occupation = profileData.occupation;

    try {
      const data = await apiFetch("/api/eligibility/check", {
        method: "POST",
        body: JSON.stringify(body),
      });
      setResults(data);
      if (getStoredToken()) {
        apiFetch("/api/profile", { method: "PUT", body: JSON.stringify(body) }).catch(() => {});
        refreshUserSyncedData();
      }
      showToast(
        lang === "hi"
          ? `पात्रता जाँच पूरी (${data.length} योजनाएँ)`
          : `Eligibility check complete (${data.length} schemes)`,
        "success"
      );
    } catch {
      setError(true);
      setResults(null);
      showToast(lang === "hi" ? "सर्वर से संपर्क नहीं हो पाया" : "Could not reach backend server", "error");
    }
    setBusy(false);
  }

  const handleSubmit = (e) => {
    if (e) e.preventDefault();
    runCheck(form);
  };

  const handleReset = () => {
    setForm(EMPTY_FORM);
    setResults(null);
    setIsDirty(false);
    setError(false);
  };

  const scrollToForm = () => {
    setTab("check");
    setMobileMenuOpen(false);
    requestAnimationFrame(() => {
      formRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  };

  const handleConsentChange = (next) => {
    setConsent(next);
    setSavedNotice(false);
    if (!next) {
      try {
        localStorage.removeItem(STORAGE_KEY);
      } catch {
        // Ignore
      }
    }
  };

  const handleClearSaved = () => {
    setConsent(false);
    setCheckedDocs({});
    setForm(EMPTY_FORM);
    setResults(null);
    setIsDirty(false);
    setError(false);
    try {
      localStorage.removeItem(STORAGE_KEY);
    } catch {
      // Ignore
    }
    setSavedNotice(true);
    showToast(lang === "hi" ? "सेव डेटा हटाया गया" : "Local saved data cleared", "info");
  };

  const handleToggleDoc = (key, labelOverride = "") => {
    const nextChecked = !checkedDocs[key];
    setCheckedDocs((prev) => ({ ...prev, [key]: nextChecked }));
    if (getStoredToken()) {
      const [schemeId, ...rest] = key.split(":");
      apiFetch("/api/checklist", {
        method: "PUT",
        body: JSON.stringify({
          doc_key: key,
          label: labelOverride || rest.join(":") || key,
          scheme_id: schemeId || "custom",
          checked: nextChecked,
        }),
      }).catch(() => {});
    }
  };

  const handleClearAllDocs = () => {
    setCheckedDocs({});
    if (getStoredToken()) {
      apiFetch("/api/checklist", { method: "DELETE" }).catch(() => {});
    }
  };

  const handleToggleBookmark = (schemeId) => {
    const exists = bookmarks.includes(schemeId);
    setBookmarks((prev) =>
      exists ? prev.filter((id) => id !== schemeId) : [schemeId, ...prev]
    );
    if (getStoredToken()) {
      apiFetch(`/api/bookmarks/${encodeURIComponent(schemeId)}`, { method: "POST" }).catch(() => {});
    }
    showToast(
      exists
        ? lang === "hi"
          ? "बुकमार्क हटाया गया"
          : "Bookmark removed"
        : lang === "hi"
          ? "योजना बुकमार्क की गई"
          : "Scheme bookmarked",
      "success"
    );
  };

  const checkedDocsCount = Object.values(checkedDocs).filter(Boolean).length;
  const isAuthenticated = Boolean(session && !session.isGuest && getStoredToken());
  const isAdmin = isAuthenticated && (session.role === "admin" || session.role === "reviewer");
  const displayName = !session.isGuest && session.name ? session.name : t.nav.guestUser;
  const displaySub = !session.isGuest && session.email
    ? session.email
    : lang === "hi"
      ? "लॉग इन नहीं है"
      : "Not signed in";

  if (showAuth) {
    return (
      <>
        <LoginPage
          lang={lang}
          setLang={setLang}
          t={t}
          onAuthenticate={handleAuthenticate}
          onBack={() => setShowAuth(false)}
          showToast={showToast}
        />
        <div className="toast-stack" aria-live="polite">
          {toasts.map((item) => (
            <div key={item.id} className={`toast toast-${item.type}`}>
              {item.type === "success" ? <IconCheckCircle size={16} /> : item.type === "error" ? <IconAlert size={16} /> : <IconInfo size={16} />}
              <span>{item.message}</span>
            </div>
          ))}
        </div>
      </>
    );
  }

  const mainNavItems = [
    { id: "overview", label: t.nav.overview, icon: IconHome },
    { id: "check", label: t.nav.check, icon: IconShieldCheck },
    { id: "schemes", label: t.nav.schemes, icon: IconBook },
    { id: "exams", label: t.nav.exams, icon: IconCalendar },
    {
      id: "checklist",
      label: t.nav.checklist,
      icon: IconClipboard,
      badge: checkedDocsCount > 0 ? checkedDocsCount : null,
    },
  ];

  const pageTitleMap = {
    overview: t.nav.overview,
    check: t.nav.check,
    schemes: t.nav.schemes,
    exams: t.nav.exams,
    checklist: t.nav.checklist,
    review: t.nav.review,
  };

  return (
    <div className="portal-shell" lang={lang}>
      {mobileMenuOpen && (
        <button
          type="button"
          className="sidebar-backdrop no-print"
          aria-label="Close navigation menu"
          onClick={() => setMobileMenuOpen(false)}
        />
      )}

      <aside className={`sidebar no-print ${mobileMenuOpen ? "open" : ""}`}>
        <div className="sidebar-head">
          <button
            type="button"
            className="brand brand-light"
            onClick={() => handleNavigate("overview")}
          >
            <span className="brand-mark brand-mark-light" aria-hidden="true">
              <IconShieldCheck size={20} />
            </span>
            <span className="brand-text">
              <strong>SahayAI</strong>
              <small>{t.brandSub}</small>
            </span>
          </button>

          <button
            type="button"
            className="sidebar-close-btn"
            aria-label="Close menu"
            onClick={() => setMobileMenuOpen(false)}
          >
            <IconX size={18} />
          </button>
        </div>

        <nav className="sidebar-nav" aria-label="Portal navigation">
          <span className="sidebar-section-label">{t.nav.mainSection}</span>
          {mainNavItems.map(({ id, label, icon: Icon, badge }) => (
            <button
              key={id}
              type="button"
              className={`sidebar-link ${tab === id ? "active" : ""}`}
              aria-current={tab === id ? "page" : undefined}
              onClick={() => handleNavigate(id)}
            >
              <Icon size={18} />
              <span className="sidebar-link-text">{label}</span>
              {badge !== null && badge !== undefined && (
                <span className="sidebar-badge">{badge}</span>
              )}
            </button>
          ))}

          {isAdmin && (
            <>
              <span className="sidebar-section-label">{t.nav.govSection}</span>
              <button
                type="button"
                className={`sidebar-link ${tab === "review" ? "active" : ""}`}
                onClick={() => handleNavigate("review", "proposals")}
              >
                <IconReview size={18} />
                <span className="sidebar-link-text">{t.nav.review}</span>
              </button>
            </>
          )}
        </nav>

        <div className="sidebar-footer">
          <div className="user-chip">
            <span className="user-avatar" aria-hidden="true">
              {getInitials(displayName)}
            </span>
            <div className="user-meta">
              <strong>{displayName}</strong>
              <small>{displaySub}</small>
            </div>
          </div>
          {isAuthenticated ? (
            <button
              type="button"
              className="sidebar-signout"
              onClick={handleSignOut}
            >
              <IconLogOut size={16} />
              <span>{t.nav.signOut}</span>
            </button>
          ) : (
            <button
              type="button"
              className="sidebar-signout sidebar-signin"
              onClick={() => {
                setMobileMenuOpen(false);
                setShowAuth(true);
              }}
            >
              <IconUser size={16} />
              <span>{t.nav.signIn}</span>
            </button>
          )}
        </div>
      </aside>

      <div className="portal-main">
        <header className="topbar no-print">
          <div className="topbar-left">
            <button
              type="button"
              className="menu-toggle-btn"
              aria-label="Open menu"
              onClick={() => setMobileMenuOpen(true)}
            >
              <IconMenu size={20} />
            </button>
            <h1 className="topbar-title">{pageTitleMap[tab] || t.nav.overview}</h1>
          </div>

          <div className="topbar-right">
            <form onSubmit={handleGlobalSearchSubmit} className="topbar-search">
              <IconSearch size={15} />
              <input
                type="search"
                value={globalSearch}
                onChange={(e) => setGlobalSearch(e.target.value)}
                placeholder={t.nav.searchPlaceholder}
                aria-label={t.nav.searchPlaceholder}
              />
            </form>

            <span className="trust-chip hide-sm" title={t.disclaimerLine}>
              <IconLock size={13} />
              <span>{t.trustShort}</span>
            </span>

            <button
              type="button"
              className="icon-btn"
              aria-label="Toggle color theme"
              title={theme === "dark" ? "Light mode" : "Dark mode"}
              onClick={() => setTheme((prev) => (prev === "dark" ? "light" : "dark"))}
            >
              {theme === "dark" ? <IconSun size={16} /> : <IconMoon size={16} />}
            </button>

            <div className="lang-switch" role="group" aria-label="Language">
              <button
                type="button"
                className={lang === "en" ? "active" : ""}
                onClick={() => setLang("en")}
              >
                EN
              </button>
              <button
                type="button"
                className={lang === "hi" ? "active" : ""}
                onClick={() => setLang("hi")}
              >
                हिंदी
              </button>
            </div>

            {!isAuthenticated && (
              <button
                type="button"
                className="btn btn-primary btn-sm"
                onClick={() => setShowAuth(true)}
              >
                {t.nav.signIn}
              </button>
            )}
          </div>
        </header>

        <main className="portal-content">
          {tab === "overview" && (
            <DashboardOverview
              lang={lang}
              t={t}
              user={session}
              isAuthenticated={isAuthenticated}
              form={form}
              results={results}
              history={history}
              bookmarksCount={bookmarks.length}
              checkedDocsCount={checkedDocsCount}
              schemeStats={schemeStats}
              onNavigate={handleNavigate}
              onOpenAuth={() => setShowAuth(true)}
              onOpenChat={isAuthenticated ? () => setChatOpen(true) : null}
            />
          )}

          {tab === "check" && (
            <EligibilityChecker
              lang={lang}
              t={t}
              form={form}
              onFieldChange={handleFieldChange}
              onSubmit={handleSubmit}
              onReset={handleReset}
              results={results}
              busy={busy}
              isDirty={isDirty}
              error={error}
              onRetryBackend={() => runCheck(form)}
              consent={consent}
              onConsentChange={handleConsentChange}
              onClearSaved={handleClearSaved}
              savedNotice={savedNotice}
              checkedDocs={checkedDocs}
              onToggleDoc={handleToggleDoc}
              bookmarks={bookmarks}
              onToggleBookmark={handleToggleBookmark}
              formRef={formRef}
            />
          )}

          {tab === "schemes" && (
            <SchemeCatalogue
              lang={lang}
              t={t}
              initialQuery={globalSearch}
              bookmarks={bookmarks}
              onToggleBookmark={handleToggleBookmark}
              onStartCheck={scrollToForm}
              onGoReview={isAdmin ? () => handleNavigate("review", "sources") : null}
            />
          )}

          {tab === "exams" && (
            <ExamsDirectory
              lang={lang}
              initialQuery={globalSearch}
              bookmarks={bookmarks}
              onToggleBookmark={handleToggleBookmark}
            />
          )}

          {tab === "checklist" && (
            <ChecklistView
              lang={lang}
              t={t}
              checkedDocs={checkedDocs}
              onToggleDoc={handleToggleDoc}
              onClearDocs={handleClearAllDocs}
              onGoCheck={() => handleNavigate("check")}
            />
          )}

          {tab === "review" && isAdmin && (
            <ReviewConsole
              lang={lang}
              t={t}
              initialSubTab={reviewInitialTab === "keys" ? "proposals" : reviewInitialTab}
              isAuthenticated={isAuthenticated}
              onDataChanged={refreshSystemStats}
              showToast={showToast}
            />
          )}
        </main>

        <footer className="portal-footer">
          <strong>{t.footer.left}</strong>
          <span>{t.footer.right}</span>
        </footer>
      </div>

      {/* Floating Chatbot Icon — visible on Guest (prompts Sign In) & full chat after login */}
      <FloatingChatWidget
        lang={lang}
        t={t}
        isAuthenticated={isAuthenticated}
        isOpen={chatOpen}
        onToggle={() => setChatOpen((prev) => !prev)}
        onClose={() => setChatOpen(false)}
        onOpenAuth={() => setShowAuth(true)}
        showToast={showToast}
      />

      <div
        className="toast-stack no-print with-fab"
        aria-live="polite"
      >
        {toasts.map((item) => (
          <div key={item.id} className={`toast toast-${item.type}`}>
            {item.type === "success" ? <IconCheckCircle size={16} /> : item.type === "error" ? <IconAlert size={16} /> : <IconInfo size={16} />}
            <span>{item.message}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
