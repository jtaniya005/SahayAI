import { useState, useRef } from "react";
import {
  IconCheck,
  IconX,
  IconHelp,
  IconChevronDown,
  IconExternal,
  IconFileText,
  IconClipboard,
  IconPrinter,
  IconRotate,
  IconLock,
  IconTrash,
  IconAlert,
  IconCalendar,
  IconShieldCheck,
  IconArrowRight,
  IconInfo,
  IconBookmark,
  IconDownload,
} from "../icons.jsx";
import { formatRupeesLakh } from "../i18n.js";

const INCOME_PRESETS = [
  { value: "100000", key: "lakh1" },
  { value: "200000", key: "lakh2" },
  { value: "250000", key: "lakh25" },
  { value: "400000", key: "lakh4" },
];

const MARKS_PRESETS = ["55", "60", "75", "85"];

function StatusIcon({ status }) {
  if (status === "met") return <IconCheck size={15} />;
  if (status === "not_met") return <IconX size={15} />;
  return <IconHelp size={15} />;
}

export default function EligibilityChecker({
  lang,
  t,
  form,
  onFieldChange,
  onSubmit,
  onReset,
  results,
  busy,
  isDirty,
  error,
  onRetryBackend,
  consent,
  onConsentChange,
  onClearSaved,
  savedNotice,
  checkedDocs,
  onToggleDoc,
  bookmarks = [],
  onToggleBookmark,
  formRef,
}) {
  const [filter, setFilter] = useState("all");
  const [openProofs, setOpenProofs] = useState({});
  const [showStudyFields, setShowStudyFields] = useState(false);
  const [showMoreFilters, setShowMoreFilters] = useState(false);
  const fieldRefs = useRef({});

  const isStudentMode =
    !form.group || form.group === "student" || form.group === "citizen" || showStudyFields;

  const answeredCount = ["group", "domicile", "income", "course", "marks"].filter(
    (k) => form[k] !== "" && form[k] !== undefined
  ).length;
  const totalQuestions = isStudentMode ? 5 : 3;

  const toggleProof = (key) =>
    setOpenProofs((prev) => ({ ...prev, [key]: !prev[key] }));

  const jumpToField = (field) => {
    const el = fieldRefs.current[field];
    if (el) {
      el.scrollIntoView({ behavior: "smooth", block: "center" });
      el.classList.remove("pulse-focus");
      void el.offsetWidth;
      el.classList.add("pulse-focus");
      const focusable = el.querySelector("input, button, select");
      if (focusable) focusable.focus({ preventScroll: true });
    }
  };

  const handleExportJson = () => {
    if (!results) return;
    const blob = new Blob([JSON.stringify({ checked_at: new Date().toISOString(), profile: form, results }, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "sahayai-eligibility-report.json";
    a.click();
    URL.revokeObjectURL(url);
  };

  const counts = {
    all: results?.length || 0,
    likely: results?.filter((r) => r.result === "likely").length || 0,
    need_info: results?.filter((r) => r.result === "need_info").length || 0,
    unlikely: results?.filter((r) => r.result === "unlikely").length || 0,
  };

  const filteredResults = results
    ? results.filter((r) => filter === "all" || r.result === filter)
    : [];

  const incomePreview = formatRupeesLakh(form.income, lang);

  return (
    <div className="workspace-grid">
      <aside className="form-panel no-print" ref={formRef}>
        <div className="card form-card">
          <div className="form-card-head">
            <div>
              <h2>{t.form.heading}</h2>
              <p className="muted-sm">{t.form.helper}</p>
            </div>
            <span className="progress-pill">
              {Math.min(answeredCount, totalQuestions)}/{totalQuestions} {t.form.stepProgress}
            </span>
          </div>

          <div className="progress-track" aria-hidden="true">
            <div
              className="progress-fill"
              style={{
                width: `${Math.min(100, (answeredCount / totalQuestions) * 100)}%`,
              }}
            />
          </div>

          <form onSubmit={onSubmit} className="guided-form" noValidate>
            <fieldset className="q-block q-group" ref={(el) => (fieldRefs.current.group = el)}>
              <legend>{t.form.groupLabel}</legend>
              <p className="q-hint">{t.form.groupHint}</p>
              <div className="choice-grid cols-2">
                {["student", "family", "farmer", "senior", "citizen"].map((g) => (
                  <button
                    key={g}
                    type="button"
                    className={`choice-btn ${form.group === g ? "active" : ""}`}
                    aria-pressed={form.group === g}
                    onClick={() => onFieldChange("group", g)}
                  >
                    {t.form.groups[g]}
                  </button>
                ))}
              </div>
            </fieldset>

            <fieldset className="q-block" ref={(el) => (fieldRefs.current.domicile = el)}>
              <legend>{t.form.domicileLabel}</legend>
              <p className="q-hint">{t.form.domicileHint}</p>
              <div className="choice-grid cols-3">
                {[
                  ["rajasthan", t.form.raj],
                  ["other", t.form.other],
                  ["", t.form.skip],
                ].map(([val, label]) => (
                  <button
                    key={val || "skip"}
                    type="button"
                    className={`choice-btn ${form.domicile === val ? "active" : ""}`}
                    aria-pressed={form.domicile === val}
                    onClick={() => onFieldChange("domicile", val)}
                  >
                    {label}
                  </button>
                ))}
              </div>
            </fieldset>

            <div className="q-block" ref={(el) => (fieldRefs.current.income = el)}>
              <label htmlFor="income-input" className="q-legend">
                {t.form.incomeLabel}
              </label>
              <p className="q-hint">{t.form.incomeHint}</p>
              <div className="preset-row">
                {INCOME_PRESETS.map((p) => (
                  <button
                    key={p.value}
                    type="button"
                    className={`chip-btn ${form.income === p.value ? "active" : ""}`}
                    onClick={() => onFieldChange("income", p.value)}
                  >
                    {t.form[p.key]}
                  </button>
                ))}
                <button
                  type="button"
                  className={`chip-btn ${form.income === "" ? "active" : ""}`}
                  onClick={() => onFieldChange("income", "")}
                >
                  {t.form.skip}
                </button>
              </div>
              <div className="input-with-prefix">
                <span className="prefix" aria-hidden="true">₹</span>
                <input
                  id="income-input"
                  type="number"
                  min="0"
                  step="1000"
                  inputMode="numeric"
                  placeholder={t.form.incomePlaceholder}
                  value={form.income}
                  onChange={(e) => onFieldChange("income", e.target.value)}
                />
              </div>
              {incomePreview && (
                <p className="live-helper">
                  {t.form.incomePreviewPrefix} <strong>{incomePreview}</strong> {t.form.perYear}
                </p>
              )}
            </div>

            {!isStudentMode && (
              <button
                type="button"
                className="optional-toggle"
                onClick={() => setShowStudyFields(true)}
              >
                + {t.form.optionalStudyToggle}
              </button>
            )}

            {isStudentMode && (
              <>
                <fieldset className="q-block" ref={(el) => (fieldRefs.current.course = el)}>
                  <legend>{t.form.courseLabel}</legend>
                  <p className="q-hint">{t.form.courseHint}</p>
                  <div className="choice-grid cols-3">
                    {[
                      ["school", t.form.school],
                      ["btech", t.form.btech],
                      ["degree", t.form.degree],
                      ["other", t.form.other],
                      ["", t.form.skip],
                    ].map(([val, label]) => (
                      <button
                        key={val || "skip"}
                        type="button"
                        className={`choice-btn ${form.course === val ? "active" : ""}`}
                        aria-pressed={form.course === val}
                        onClick={() => onFieldChange("course", val)}
                      >
                        {label}
                      </button>
                    ))}
                  </div>
                </fieldset>

                <div className="q-block" ref={(el) => (fieldRefs.current.marks = el)}>
                  <label htmlFor="marks-input" className="q-legend">
                    {t.form.marksLabel}
                  </label>
                  <p className="q-hint">{t.form.marksHint}</p>
                  <div className="preset-row">
                    {MARKS_PRESETS.map((val) => (
                      <button
                        key={val}
                        type="button"
                        className={`chip-btn ${form.marks === val ? "active" : ""}`}
                        onClick={() => onFieldChange("marks", val)}
                      >
                        {val}%
                      </button>
                    ))}
                    <button
                      type="button"
                      className={`chip-btn ${form.marks === "" ? "active" : ""}`}
                      onClick={() => onFieldChange("marks", "")}
                    >
                      {t.form.skip}
                    </button>
                  </div>
                  <div className="input-with-suffix">
                    <input
                      id="marks-input"
                      type="number"
                      min="0"
                      max="100"
                      step="0.1"
                      inputMode="decimal"
                      placeholder={t.form.marksPlaceholder}
                      value={form.marks}
                      onChange={(e) => onFieldChange("marks", e.target.value)}
                    />
                    <span className="suffix" aria-hidden="true">%</span>
                  </div>
                </div>
              </>
            )}

            <button
              type="button"
              className="optional-toggle"
              onClick={() => setShowMoreFilters((prev) => !prev)}
            >
              {showMoreFilters ? "− " : "+ "}
              {lang === "hi" ? "अतिरिक्त फ़िल्टर (आयु, वर्ग, लिंग — वैकल्पिक)" : "More details (Age, Category, Gender — optional)"}
            </button>

            {showMoreFilters && (
              <div className="inline-form-grid" style={{ padding: "4px 0" }}>
                <div className="field-stack" ref={(el) => (fieldRefs.current.age = el)}>
                  <label htmlFor="age-input">{lang === "hi" ? "आयु (वर्ष)" : "Age (years)"}</label>
                  <input
                    id="age-input"
                    type="number"
                    min="0"
                    max="120"
                    placeholder="e.g. 21"
                    value={form.age || ""}
                    onChange={(e) => onFieldChange("age", e.target.value)}
                  />
                </div>
                <div className="field-stack" ref={(el) => (fieldRefs.current.gender = el)}>
                  <label htmlFor="gender-input">{lang === "hi" ? "लिंग" : "Gender"}</label>
                  <select
                    id="gender-input"
                    value={form.gender || ""}
                    onChange={(e) => onFieldChange("gender", e.target.value)}
                  >
                    <option value="">{t.form.skip}</option>
                    <option value="female">{lang === "hi" ? "महिला" : "Female"}</option>
                    <option value="male">{lang === "hi" ? "पुरुष" : "Male"}</option>
                    <option value="other">{lang === "hi" ? "अन्य" : "Other"}</option>
                  </select>
                </div>
                <div className="field-stack" ref={(el) => (fieldRefs.current.category = el)}>
                  <label htmlFor="cat-input">{lang === "hi" ? "वर्ग (Category)" : "Category"}</label>
                  <select
                    id="cat-input"
                    value={form.category || ""}
                    onChange={(e) => onFieldChange("category", e.target.value)}
                  >
                    <option value="">{t.form.skip}</option>
                    <option value="general">General</option>
                    <option value="obc">OBC</option>
                    <option value="sc">SC</option>
                    <option value="st">ST</option>
                    <option value="ews">EWS</option>
                    <option value="minority">Minority</option>
                  </select>
                </div>
                <div className="field-stack" ref={(el) => (fieldRefs.current.occupation = el)}>
                  <label htmlFor="occ-input">{lang === "hi" ? "व्यवसाय" : "Occupation"}</label>
                  <input
                    id="occ-input"
                    type="text"
                    placeholder={lang === "hi" ? "जैसे: छात्र / किसान" : "e.g. student / farmer"}
                    value={form.occupation || ""}
                    onChange={(e) => onFieldChange("occupation", e.target.value)}
                  />
                </div>
              </div>
            )}

            <div className="form-actions">
              <button type="submit" className="btn btn-primary btn-lg" disabled={busy}>
                {busy ? t.form.checking : t.form.submit}
                {!busy && <IconArrowRight size={18} />}
              </button>
              <button type="button" className="btn btn-ghost" onClick={onReset}>
                <IconRotate size={16} />
                {t.form.reset}
              </button>
            </div>
          </form>

          <div className="privacy-box">
            <div className="privacy-head">
              <IconLock size={15} />
              <strong>{t.form.privacyTitle}</strong>
            </div>
            <p className="muted-xs">{t.form.privacyNote}</p>
            <label className="consent-row">
              <input
                type="checkbox"
                checked={consent}
                onChange={(e) => onConsentChange(e.target.checked)}
              />
              <span>{t.form.consentLabel}</span>
            </label>
            {consent && (
              <button type="button" className="link-danger" onClick={onClearSaved}>
                <IconTrash size={14} />
                {t.form.clearSaved}
              </button>
            )}
            {savedNotice && <p className="saved-notice">{t.form.savedCleared}</p>}
          </div>
        </div>
      </aside>

      <section className="results-panel" aria-live="polite">
        {error && (
          <div className="banner banner-warn no-print">
            <IconAlert size={18} />
            <span>{t.results.errorBanner}</span>
            <button type="button" className="btn btn-sm btn-outline" onClick={onRetryBackend}>
              {t.results.retryBackend}
            </button>
          </div>
        )}

        {isDirty && results && results.length > 0 && (
          <div className="banner banner-info no-print">
            <IconInfo size={18} />
            <span>{t.form.dirtyBanner}</span>
            <button type="button" className="btn btn-sm btn-primary" onClick={onSubmit}>
              {t.form.recheck}
            </button>
          </div>
        )}

        {results === null ? (
          <div className="card empty-state">
            <div className="empty-icon">
              <IconShieldCheck size={28} />
            </div>
            <h2>{t.results.emptyTitle}</h2>
            <p>{t.results.emptyBody}</p>
          </div>
        ) : results.length === 0 ? (
          <div className="card empty-state">
            <div className="empty-icon">
              <IconInfo size={28} />
            </div>
            <h2>{t.results.noSchemesTitle}</h2>
            <p>{t.results.noSchemesBody}</p>
          </div>
        ) : (
          <>
            <div className="results-header">
              <div>
                <h2>{t.results.heading}</h2>
                <p className="muted-sm">{t.results.disclaimerShort}</p>
              </div>
              <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }} className="no-print">
                <button type="button" className="btn btn-outline btn-sm" onClick={handleExportJson}>
                  <IconDownload size={15} />
                  JSON
                </button>
                <button type="button" className="btn btn-outline btn-sm" onClick={() => window.print()}>
                  <IconPrinter size={15} />
                  {t.results.print}
                </button>
              </div>
            </div>

            <div className="summary-stats">
              {[
                { key: "all", label: t.results.summaryAll, cls: "stat-all" },
                { key: "likely", label: t.results.likely, cls: "stat-likely" },
                { key: "need_info", label: t.results.need_info, cls: "stat-need" },
                { key: "unlikely", label: t.results.unlikely, cls: "stat-no" },
              ].map((s) => (
                <button
                  key={s.key}
                  type="button"
                  className={`stat-pill ${s.cls} ${filter === s.key ? "selected" : ""}`}
                  onClick={() => setFilter(s.key)}
                >
                  <span className="stat-num">{counts[s.key]}</span>
                  <span className="stat-label">{s.label}</span>
                </button>
              ))}
            </div>

            {filteredResults.length === 0 ? (
              <div className="card empty-inline">
                <p>{t.results.noMatchFilter}</p>
              </div>
            ) : (
              <div className="scheme-list">
                {filteredResults.map((scheme) => {
                  const metCount = scheme.rules.filter((r) => r.status === "met").length;
                  const scorePct = scheme.match_score ?? Math.round((metCount / Math.max(1, scheme.rules.length)) * 100);
                  const missingRules = scheme.rules.filter((r) => r.status === "unknown");
                  const failedRules = scheme.rules.filter((r) => r.status === "not_met");
                  const docList = scheme.documents || [];
                  const readyDocs = docList.filter((d) => checkedDocs[`${scheme.id}:${d.en}`]).length;
                  const isBookmarked = bookmarks.includes(scheme.id);

                  return (
                    <article
                      key={scheme.id}
                      className={`card scheme-card status-border-${scheme.result}`}
                    >
                      <div className="scheme-card-head">
                        <div className="scheme-meta-top" style={{ justifyContent: "space-between", width: "100%" }}>
                          <div style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center" }}>
                            <span className="tag-verified">{t.results.verifiedTag}</span>
                            {scheme.department && (
                              <span className="dept-tag">{scheme.department[lang]}</span>
                            )}
                          </div>
                          {onToggleBookmark && (
                            <button
                              type="button"
                              className={`icon-btn no-print ${isBookmarked ? "active" : ""}`}
                              aria-label="Bookmark scheme"
                              onClick={() => onToggleBookmark(scheme.id)}
                            >
                              <IconBookmark size={15} filled={isBookmarked} />
                            </button>
                          )}
                        </div>
                        <div className="scheme-title-row">
                          <h3>{scheme.name[lang]}</h3>
                          <span className={`verdict-badge badge-${scheme.result}`}>
                            {scheme.result === "likely" && <IconCheck size={14} />}
                            {scheme.result === "need_info" && <IconHelp size={14} />}
                            {scheme.result === "unlikely" && <IconX size={14} />}
                            {t.results[scheme.result]}
                          </span>
                        </div>
                        {scheme.summary && (
                          <p className="scheme-summary">{scheme.summary[lang]}</p>
                        )}
                        <div className="score-bar-row">
                          <div className="progress-track sm" aria-hidden="true">
                            <div
                              className={`progress-fill ${scheme.result === "likely" ? "fill-met" : ""}`}
                              style={{ width: `${scorePct}%` }}
                            />
                          </div>
                          <span className="score-pct">
                            {scorePct}% {lang === "hi" ? "मेल" : "match"}
                          </span>
                        </div>
                        <div className="meta-strip">
                          {scheme.last_checked && (
                            <span>
                              <IconCalendar size={14} />
                              {t.results.lastChecked}: <strong>{scheme.last_checked}</strong>
                            </span>
                          )}
                          {scheme.version && (
                            <span>
                              {t.results.version}: <strong>{scheme.version}</strong>
                            </span>
                          )}
                          {scheme.deadline?.[lang] && (
                            <span>
                              {t.results.deadlineLabel}: <strong>{scheme.deadline[lang]}</strong>
                            </span>
                          )}
                        </div>
                      </div>

                      <div className="section-block">
                        <div className="section-row">
                          <h4>{t.results.ruleTitle}</h4>
                          <span className="mini-count">
                            {metCount}/{scheme.rules.length} {t.results.metCount}
                          </span>
                        </div>
                        <ul className="rule-list">
                          {scheme.rules.map((r, idx) => {
                            const proofKey = `${scheme.id}-${idx}`;
                            const isOpen = !!openProofs[proofKey];
                            return (
                              <li key={`${r.field}-${idx}`} className={`rule-item rule-${r.status}`}>
                                <span className={`rule-dot dot-${r.status}`} aria-hidden="true">
                                  <StatusIcon status={r.status} />
                                </span>
                                <div className="rule-body">
                                  <div className="rule-top">
                                    <span className="rule-label">{r.label[lang]}</span>
                                    <span className={`rule-status-text text-${r.status}`}>
                                      {t.results[r.status]}
                                    </span>
                                  </div>
                                  {r.help?.[lang] && <p className="rule-help">{r.help[lang]}</p>}
                                  <button
                                    type="button"
                                    className="proof-toggle no-print"
                                    aria-expanded={isOpen}
                                    onClick={() => toggleProof(proofKey)}
                                  >
                                    <IconFileText size={14} />
                                    {isOpen ? t.results.proofClose : t.results.proofOpen}
                                    <IconChevronDown size={14} className={isOpen ? "chev-open" : ""} />
                                  </button>

                                  {isOpen && (
                                    <div className="proof-drawer">
                                      <blockquote>“{r.source.clause}”</blockquote>
                                      <dl className="proof-meta">
                                        <div>
                                          <dt>{t.results.docTitle}</dt>
                                          <dd>{r.source.title}</dd>
                                        </div>
                                        {r.source.version && (
                                          <div>
                                            <dt>{t.results.version}</dt>
                                            <dd>{r.source.version}</dd>
                                          </div>
                                        )}
                                        <div>
                                          <dt>{t.results.section} / {t.results.page}</dt>
                                          <dd>
                                            {r.source.section || "—"} • {t.results.page} {r.source.page}
                                          </dd>
                                        </div>
                                        {r.source.last_checked && (
                                          <div>
                                            <dt>{t.results.lastChecked}</dt>
                                            <dd>{r.source.last_checked}</dd>
                                          </div>
                                        )}
                                      </dl>
                                      {r.source.url ? (
                                        <a href={r.source.url} target="_blank" rel="noreferrer" className="source-link">
                                          {t.results.openOfficialSource}
                                          <IconExternal size={14} />
                                        </a>
                                      ) : (
                                        <p className="muted-xs" style={{ marginTop: 8 }}>
                                          {t.results.sourceUnavailable}
                                        </p>
                                      )}
                                    </div>
                                  )}
                                </div>
                              </li>
                            );
                          })}
                        </ul>
                      </div>

                      {scheme.result === "need_info" && (
                        <div className="gap-box gap-need">
                          <h4>{t.results.gapTitleMissing}</h4>
                          <p>{t.results.gapDescMissing}</p>
                          <div className="gap-actions">
                            {[...new Set(missingRules.map((r) => r.field))].map((field) => (
                              <button
                                key={field}
                                type="button"
                                className="btn btn-sm btn-accent no-print"
                                onClick={() => jumpToField(field)}
                              >
                                {t.form.fieldNames[field] || field} — {t.results.fillNow}
                                <IconArrowRight size={14} />
                              </button>
                            ))}
                          </div>
                        </div>
                      )}

                      {scheme.result === "unlikely" && failedRules.length > 0 && (
                        <div className="gap-box gap-no">
                          <h4>{t.results.gapTitleUnlikely}</h4>
                          <p>{t.results.gapDescUnlikely}</p>
                        </div>
                      )}

                      {scheme.result !== "unlikely" && (
                        <div className="prep-grid">
                          <div className="prep-box">
                            <div className="section-row">
                              <h4>
                                <IconClipboard size={16} />
                                {t.results.docsHeading}
                              </h4>
                              <span className="mini-count">
                                {readyDocs}/{docList.length} {t.results.docsReady}
                              </span>
                            </div>
                            <div className="progress-track sm" aria-hidden="true">
                              <div
                                className="progress-fill fill-met"
                                style={{
                                  width: `${docList.length ? (readyDocs / docList.length) * 100 : 0}%`,
                                }}
                              />
                            </div>
                            <ul className="doc-checklist">
                              {docList.map((d) => {
                                const docKey = `${scheme.id}:${d.en}`;
                                const isChecked = !!checkedDocs[docKey];
                                return (
                                  <li key={docKey}>
                                    <label className={`doc-row ${isChecked ? "checked" : ""}`}>
                                      <input
                                        type="checkbox"
                                        checked={isChecked}
                                        onChange={() => onToggleDoc(docKey, d[lang])}
                                      />
                                      <span className="doc-text">
                                        <span className="doc-name">{d[lang]}</span>
                                        {d.hint?.[lang] && (
                                          <small className="doc-hint">{d.hint[lang]}</small>
                                        )}
                                      </span>
                                    </label>
                                  </li>
                                );
                              })}
                            </ul>
                          </div>

                          {scheme.steps?.length > 0 && (
                            <div className="prep-box">
                              <h4>{t.results.stepsHeading}</h4>
                              <ol className="steps-list">
                                {scheme.steps.map((st, i) => (
                                  <li key={i}>{st[lang]}</li>
                                ))}
                              </ol>
                              <div className="official-cta">
                                <p className="muted-xs">{t.results.officialLinkNote}</p>
                                {scheme.official_url && (
                                  <a href={scheme.official_url} target="_blank" rel="noreferrer" className="btn btn-sm btn-outline">
                                    {scheme.portal_label?.[lang] || t.results.portalBtn}
                                    <IconExternal size={14} />
                                  </a>
                                )}
                              </div>
                            </div>
                          )}
                        </div>
                      )}
                    </article>
                  );
                })}
              </div>
            )}
          </>
        )}
      </section>
    </div>
  );
}
