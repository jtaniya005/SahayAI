import { useState, useEffect } from "react";
import { apiFetch } from "../api.js";
import {
  IconSearch,
  IconArrowRight,
  IconCalendar,
  IconInfo,
  IconAlert,
  IconFileText,
  IconClipboard,
  IconBookmark,
  IconX,
  IconExternal,
} from "../icons.jsx";

export default function SchemeCatalogue({
  lang,
  t,
  initialQuery = "",
  bookmarks = [],
  onToggleBookmark,
  onStartCheck,
  onGoReview,
}) {
  const [schemes, setSchemes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
  const [query, setQuery] = useState(initialQuery);
  const [category, setCategory] = useState("all");
  const [sortBy, setSortBy] = useState("name");
  const [savedOnly, setSavedOnly] = useState(false);
  const [activeScheme, setActiveScheme] = useState(null);

  useEffect(() => {
    setQuery(initialQuery);
  }, [initialQuery]);

  useEffect(() => {
    let active = true;
    apiFetch("/api/schemes")
      .then((data) => {
        if (active) {
          setSchemes(Array.isArray(data) ? data : []);
          setLoading(false);
        }
      })
      .catch(() => {
        if (active) {
          setError(true);
          setLoading(false);
        }
      });
    return () => {
      active = false;
    };
  }, []);

  const filtered = schemes
    .filter((s) => {
      const matchCat = category === "all" || s.category === category;
      const matchSaved = !savedOnly || bookmarks.includes(s.id);
      const text = `${s.name?.hi || ""} ${s.name?.en || ""} ${s.department?.hi || ""} ${s.department?.en || ""} ${s.summary?.hi || ""} ${s.summary?.en || ""}`.toLowerCase();
      const matchQ = !query.trim() || text.includes(query.trim().toLowerCase());
      return matchCat && matchSaved && matchQ;
    })
    .sort((a, b) => {
      if (sortBy === "rules") return (b.rules?.length || 0) - (a.rules?.length || 0);
      if (sortBy === "updated") return (b.last_checked || "").localeCompare(a.last_checked || "");
      return (a.name?.[lang] || "").localeCompare(b.name?.[lang] || "");
    });

  return (
    <div className="catalogue-wrap">
      <div className="page-intro">
        <h2>{t.catalogue.title}</h2>
        <p>{t.catalogue.sub}</p>
      </div>

      {error && (
        <div className="banner banner-warn">
          <IconAlert size={18} />
          <span>{t.catalogue.errorText}</span>
        </div>
      )}

      <div className="catalogue-toolbar card">
        <div className="search-box">
          <IconSearch size={18} />
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={t.catalogue.searchPlaceholder}
            aria-label={t.catalogue.searchPlaceholder}
          />
        </div>
        <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value)}
            aria-label="Sort schemes"
            style={{ height: 38, borderRadius: 8, border: "1px solid var(--border-strong)", padding: "0 10px" }}
          >
            <option value="name">{lang === "hi" ? "नाम से" : "Sort: Name"}</option>
            <option value="rules">{lang === "hi" ? "नियम संख्या" : "Sort: Rules"}</option>
            <option value="updated">{lang === "hi" ? "नवीनतम सत्यापित" : "Sort: Latest verified"}</option>
          </select>
          <button
            type="button"
            className={`chip-btn ${savedOnly ? "active" : ""}`}
            onClick={() => setSavedOnly((prev) => !prev)}
          >
            <IconBookmark size={14} filled={savedOnly} /> {lang === "hi" ? "सहेजी गई" : "Saved"} ({bookmarks.length})
          </button>
        </div>
        <div className="filter-pills" style={{ width: "100%" }}>
          {["all", "merit", "income", "school", "farmer", "family"].map((cat) => (
            <button
              key={cat}
              type="button"
              className={`chip-btn ${category === cat ? "active" : ""}`}
              onClick={() => setCategory(cat)}
            >
              {t.catalogue.filters[cat]}
            </button>
          ))}
        </div>
      </div>

      {loading ? (
        <div className="card empty-inline">
          <p>{t.catalogue.loading}</p>
        </div>
      ) : schemes.length === 0 ? (
        <div className="card empty-state">
          <div className="empty-icon">
            <IconInfo size={28} />
          </div>
          <h3>{t.catalogue.emptyTitle}</h3>
          <p>{t.catalogue.emptyBody}</p>
          {onGoReview && (
            <button type="button" className="btn btn-primary" onClick={onGoReview}>
              {lang === "hi" ? "समीक्षा कक्ष से सत्यापित योजना जोड़ें" : "Add Verified Scheme in Review Console"}
              <IconArrowRight size={16} />
            </button>
          )}
        </div>
      ) : filtered.length === 0 ? (
        <div className="card empty-inline">
          <p>{t.catalogue.noResults}</p>
        </div>
      ) : (
        <div className="catalogue-grid">
          {filtered.map((s) => {
            const isBookmarked = bookmarks.includes(s.id);
            return (
              <article key={s.id} className="card catalogue-card">
                <div className="scheme-meta-top" style={{ justifyContent: "space-between", width: "100%" }}>
                  <div style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center" }}>
                    <span className="tag-verified">{t.results.verifiedTag}</span>
                    {s.department?.[lang] && <span className="dept-tag">{s.department[lang]}</span>}
                  </div>
                  {onToggleBookmark && (
                    <button
                      type="button"
                      className={`icon-btn ${isBookmarked ? "active" : ""}`}
                      aria-label="Bookmark scheme"
                      onClick={() => onToggleBookmark(s.id)}
                    >
                      <IconBookmark size={15} filled={isBookmarked} />
                    </button>
                  )}
                </div>
                <h3>{s.name[lang]}</h3>
                <p className="scheme-summary">{s.summary?.[lang]}</p>

                <div className="meta-strip">
                  <span>
                    <IconFileText size={14} />
                    {s.rules?.length || 0} {t.catalogue.rulesCount}
                  </span>
                  <span>
                    <IconClipboard size={14} />
                    {s.documents?.length || 0} {t.catalogue.docsCount}
                  </span>
                  {s.last_checked && (
                    <span>
                      <IconCalendar size={14} />
                      {s.last_checked}
                    </span>
                  )}
                </div>

                <div className="catalogue-actions">
                  <button type="button" className="btn btn-primary btn-sm" onClick={onStartCheck}>
                    {t.catalogue.checkFit}
                    <IconArrowRight size={15} />
                  </button>
                  <button
                    type="button"
                    className="btn btn-outline btn-sm"
                    onClick={() => setActiveScheme(s)}
                  >
                    {t.catalogue.viewDetails}
                  </button>
                </div>
              </article>
            );
          })}
        </div>
      )}

      {activeScheme && (
        <div className="modal-backdrop" onClick={() => setActiveScheme(null)}>
          <div className="modal-card" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true">
            <div className="modal-head">
              <div>
                <span className="tag-verified">{t.results.verifiedTag}</span>
                <h2 style={{ marginTop: 8 }}>{activeScheme.name[lang]}</h2>
                {activeScheme.department?.[lang] && (
                  <p className="muted-sm">{activeScheme.department[lang]}</p>
                )}
              </div>
              <button type="button" className="icon-btn" onClick={() => setActiveScheme(null)} aria-label="Close">
                <IconX size={18} />
              </button>
            </div>

            {activeScheme.summary?.[lang] && <p>{activeScheme.summary[lang]}</p>}

            <div>
              <h4>{t.results.ruleTitle}</h4>
              <ul className="plain-list" style={{ marginTop: 8 }}>
                {(activeScheme.rules || []).map((r, i) => (
                  <li key={i}>
                    <strong>{r.label[lang]}</strong>
                    {r.source?.section && (
                      <small className="muted-xs"> — {r.source.section}, {t.results.page} {r.source.page}</small>
                    )}
                  </li>
                ))}
              </ul>
            </div>

            {(activeScheme.documents || []).length > 0 && (
              <div>
                <h4>{t.results.docsHeading}</h4>
                <ul className="plain-list" style={{ marginTop: 8 }}>
                  {activeScheme.documents.map((d, i) => (
                    <li key={i}>{d[lang]}</li>
                  ))}
                </ul>
              </div>
            )}

            <div style={{ display: "flex", gap: 10, flexWrap: "wrap", justifyContent: "flex-end" }}>
              {activeScheme.official_url && (
                <a href={activeScheme.official_url} target="_blank" rel="noreferrer" className="btn btn-outline">
                  {t.results.openOfficialSource} <IconExternal size={15} />
                </a>
              )}
              <button type="button" className="btn btn-primary" onClick={() => { setActiveScheme(null); onStartCheck(); }}>
                {t.catalogue.checkFit} <IconArrowRight size={15} />
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
