import {
  IconShieldCheck,
  IconBook,
  IconArrowRight,
  IconClipboard,
  IconDatabase,
  IconInfo,
  IconActivity,
  IconBookmark,
  IconChat,
} from "../icons.jsx";
import { formatRupeesLakh } from "../i18n.js";

const QUICK_ICONS = {
  check: IconShieldCheck,
  schemes: IconBook,
  checklist: IconClipboard,
};

function RingProgress({ pct }) {
  const r = 17;
  const circ = 2 * Math.PI * r;
  const offset = circ - (pct / 100) * circ;
  return (
    <svg className="ring-svg" viewBox="0 0 44 44" aria-hidden="true">
      <circle cx="22" cy="22" r={r} fill="none" stroke="var(--border)" strokeWidth="4.5" />
      <circle
        cx="22"
        cy="22"
        r={r}
        fill="none"
        stroke="var(--blue-600)"
        strokeWidth="4.5"
        strokeLinecap="round"
        strokeDasharray={circ}
        strokeDashoffset={offset}
        style={{ transition: "stroke-dashoffset 0.4s ease" }}
      />
    </svg>
  );
}

export default function DashboardOverview({
  lang,
  t,
  user,
  isAuthenticated = false,
  form,
  results,
  history = [],
  bookmarksCount = 0,
  checkedDocsCount,
  schemeStats,
  onNavigate,
  onOpenAuth,
  onOpenChat,
}) {
  const filledKeys = ["group", "domicile", "income", "course", "marks", "age", "category"].filter(
    (k) => form[k] !== "" && form[k] !== undefined
  );
  const completionPct = Math.round((filledKeys.length / 7) * 100);
  const firstName =
    isAuthenticated && user?.name ? user.name.split(" ")[0] : null;

  const groupLabel = form.group ? t.form.groups[form.group] : t.dashboard.notSet;
  const domicileLabel =
    form.domicile === "rajasthan"
      ? t.form.raj
      : form.domicile === "other"
        ? t.form.other
        : t.dashboard.notSet;
  const courseLabel =
    form.course === "school"
      ? t.form.school
      : form.course === "btech"
        ? t.form.btech
        : form.course === "degree"
          ? t.form.degree
          : form.course === "other"
            ? t.form.other
            : t.dashboard.notSet;
  const incomeLabel =
    form.income !== "" ? formatRupeesLakh(form.income, lang) : t.dashboard.notSet;
  const marksLabel = form.marks !== "" ? `${form.marks}%` : t.dashboard.notSet;

  return (
    <div className="dashboard-wrap">
      <section className="welcome-banner">
        <div className="welcome-copy">
          <span className="welcome-pill">
            <IconShieldCheck size={14} />
            {t.brandSub}
          </span>
          <h2>
            {firstName
              ? `${t.dashboard.welcome}, ${firstName}`
              : lang === "hi"
                ? "राजस्थान की सरकारी योजनाएँ आसानी से खोजें"
                : "Find Rajasthan Government Schemes Easily"}
          </h2>
          <p>{t.dashboard.subtitle}</p>
        </div>
        <div className="welcome-actions">
          <button
            type="button"
            className="btn btn-accent btn-lg"
            onClick={() => onNavigate("check")}
          >
            {t.dashboard.startCheckBtn}
            <IconArrowRight size={17} />
          </button>
          <button
            type="button"
            className="btn btn-hero-outline btn-lg"
            onClick={() => onNavigate("schemes")}
          >
            <IconBook size={17} />
            {t.dashboard.browseBtn}
          </button>
        </div>
      </section>

      <section className="kpi-grid kpi-grid-3" aria-label="Overview statistics">
        <article className="card kpi-card" onClick={() => onNavigate("schemes")}>
          <div className="kpi-top">
            <span className="kpi-label">{t.dashboard.stats.schemes}</span>
            <span className="kpi-icon kpi-blue" aria-hidden="true">
              <IconDatabase size={18} />
            </span>
          </div>
          <strong className="kpi-value">
            {schemeStats.loading ? "—" : schemeStats.count}
          </strong>
          <small className="kpi-hint">
            {schemeStats.error
              ? t.dashboard.stats.schemesHintOffline
              : schemeStats.count > 0
                ? t.dashboard.stats.schemesHintConnected
                : t.dashboard.stats.schemesHintUpdating}
          </small>
        </article>

        <article className="card kpi-card" onClick={() => onNavigate("check")}>
          <div className="kpi-top">
            <span className="kpi-label">{t.dashboard.stats.profile}</span>
            <span className="kpi-icon kpi-indigo" aria-hidden="true">
              <IconShieldCheck size={18} />
            </span>
          </div>
          <div className="kpi-ring-row">
            <RingProgress pct={completionPct} />
            <div>
              <strong className="kpi-value" style={{ fontSize: "1.45rem" }}>{completionPct}%</strong>
              <div className="muted-xs">{filledKeys.length}/7 {lang === "hi" ? "फ़ील्ड" : "fields"}</div>
            </div>
          </div>
        </article>

        <article className="card kpi-card" onClick={() => onNavigate("checklist")}>
          <div className="kpi-top">
            <span className="kpi-label">{t.dashboard.stats.docs}</span>
            <span className="kpi-icon kpi-emerald" aria-hidden="true">
              <IconClipboard size={18} />
            </span>
          </div>
          <strong className="kpi-value">{checkedDocsCount}</strong>
          <small className="kpi-hint">
            <IconBookmark size={12} /> {bookmarksCount} {lang === "hi" ? "सेव की गई योजनाएँ" : "saved schemes"}
          </small>
        </article>
      </section>

      <section className="section-spacer">
        <div className="section-heading-row">
          <div>
            <h3>{t.dashboard.quickTitle}</h3>
            <p className="muted-sm">{t.dashboard.quickSub}</p>
          </div>
        </div>

        <div className="quick-grid quick-grid-3">
          {t.dashboard.quickCards.map((item) => {
            const Icon = QUICK_ICONS[item.id] || IconShieldCheck;
            return (
              <button
                key={item.id}
                type="button"
                className="card quick-card"
                onClick={() => onNavigate(item.id)}
              >
                <span className={`quick-icon quick-icon-${item.id}`} aria-hidden="true">
                  <Icon size={20} />
                </span>
                <h4>{item.title}</h4>
                <p>{item.desc}</p>
                <span className="quick-cta">
                  {item.cta}
                  <IconArrowRight size={15} />
                </span>
              </button>
            );
          })}
        </div>
      </section>

      <section className="dash-split">
        <article className="card">
          <div className="card-head-row">
            <div>
              <h3>{t.dashboard.profileCardTitle}</h3>
              <p className="muted-sm">{t.dashboard.profileCardSub}</p>
            </div>
            <button
              type="button"
              className="btn btn-outline btn-sm"
              onClick={() => onNavigate("check")}
            >
              {t.dashboard.editProfile}
            </button>
          </div>

          <dl className="profile-kv">
            <div>
              <dt>{t.auth.groupLabel}</dt>
              <dd>{groupLabel}</dd>
            </div>
            <div>
              <dt>{t.form.fieldNames.domicile}</dt>
              <dd>{domicileLabel}</dd>
            </div>
            <div>
              <dt>{t.form.fieldNames.income}</dt>
              <dd>{incomeLabel}</dd>
            </div>
            <div>
              <dt>{t.form.fieldNames.course}</dt>
              <dd>{courseLabel}</dd>
            </div>
            <div>
              <dt>{t.form.fieldNames.marks}</dt>
              <dd>{marksLabel}</dd>
            </div>
            <div>
              <dt>{lang === "hi" ? "आयु / वर्ग" : "Age / Category"}</dt>
              <dd>
                {form.age || "—"} / {form.category ? form.category.toUpperCase() : "—"}
              </dd>
            </div>
          </dl>
        </article>

        <article className="card">
          <div className="card-head-row">
            <div>
              <h3>
                <IconActivity size={17} />{" "}
                {isAuthenticated
                  ? lang === "hi"
                    ? "आपकी हाल की जाँच"
                    : "Your Recent Checks"
                  : lang === "hi"
                    ? "सहायता व सेव सुविधा"
                    : "Save Progress & Get Help"}
              </h3>
            </div>
          </div>

          {!isAuthenticated ? (
            <div className="info-callout" style={{ flexDirection: "column", alignItems: "flex-start", gap: 12 }}>
              <div style={{ display: "flex", gap: 10, alignItems: "flex-start" }}>
                <IconChat size={18} />
                <div>
                  <strong>
                    {lang === "hi"
                      ? "SahayAI सहायक अनलॉक करें"
                      : "Unlock SahayAI Assistant"}
                  </strong>
                  <p>
                    {lang === "hi"
                      ? "अपनी चेकलिस्ट, बुकमार्क और जाँच इतिहास सेव करने और AI चैटबॉट से सवाल पूछने के लिए लॉग इन करें।"
                      : "Sign in to unlock the floating AI assistant, save your document checklist, and keep your check history."}
                  </p>
                </div>
              </div>
              <button type="button" className="btn btn-primary btn-sm" onClick={onOpenAuth}>
                {t.nav.signIn}
                <IconArrowRight size={14} />
              </button>
            </div>
          ) : history.length > 0 ? (
            <div className="history-list">
              {history.slice(0, 4).map((h) => (
                <div key={h.id} className="history-item">
                  <div>
                    <strong style={{ fontSize: "0.84rem" }}>
                      {h.profile?.group
                        ? t.form.groups[h.profile.group] || h.profile.group
                        : lang === "hi"
                          ? "सामान्य जाँच"
                          : "General Check"}
                    </strong>
                    <div className="muted-xs">{h.created_at?.replace("T", " ").slice(0, 16)}</div>
                  </div>
                  <div className="history-badges">
                    <span className="mini-pill mini-pill-green">{h.likely_count} ✓</span>
                    <span className="mini-pill mini-pill-amber">{h.need_info_count} ?</span>
                    <span className="mini-pill mini-pill-red">{h.unlikely_count} ✕</span>
                  </div>
                </div>
              ))}
            </div>
          ) : !schemeStats.loading && schemeStats.count === 0 ? (
            <div className="info-callout">
              <IconInfo size={17} />
              <div>
                <strong>{t.dashboard.noticeEmptyTitle}</strong>
                <p>{t.dashboard.noticeEmptyBody}</p>
              </div>
            </div>
          ) : (
            <div className="info-callout" style={{ flexDirection: "column", alignItems: "flex-start", gap: 10 }}>
              <div style={{ display: "flex", gap: 10, alignItems: "flex-start" }}>
                <IconChat size={18} />
                <div>
                  <strong>
                    {results
                      ? lang === "hi"
                        ? "ताज़ा जाँच तैयार है"
                        : "Latest check ready"
                      : lang === "hi"
                        ? "कोई सवाल है?"
                        : "Have a question?"}
                  </strong>
                  <p>
                    {results
                      ? `${results.length} ${lang === "hi" ? "योजनाओं का मूल्यांकन किया गया।" : "schemes evaluated."}`
                      : lang === "hi"
                        ? "दाईं ओर नीचे दिए चैट आइकन से कभी भी पूछें।"
                        : "Tap the chat icon at the bottom-right corner anytime to ask SahayAI."}
                  </p>
                </div>
              </div>
              {onOpenChat && (
                <button type="button" className="btn btn-outline btn-sm" onClick={onOpenChat}>
                  <IconChat size={14} />
                  {t.nav.ask}
                </button>
              )}
            </div>
          )}
        </article>
      </section>
    </div>
  );
}
