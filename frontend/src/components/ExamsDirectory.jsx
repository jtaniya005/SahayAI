import { useState, useEffect } from "react";
import { apiFetch } from "../api.js";
import {
  IconSearch,
  IconAlert,
  IconExternal,
  IconCalendar,
  IconInfo,
  IconBookmark,
  IconShieldCheck,
} from "../icons.jsx";

const CATEGORY_LABELS = {
  all: { en: "All Exams", hi: "सभी परीक्षाएँ" },
  civil_services: { en: "Civil Services", hi: "सिविल सेवाएँ" },
  teaching: { en: "Teaching", hi: "शिक्षक भर्ती" },
  police_defence: { en: "Police", hi: "पुलिस भर्ती" },
  clerical_patwar: { en: "Clerical / Patwar / CET", hi: "लिपिक / पटवार / CET" },
  technical: { en: "Engineering / Tech", hi: "इंजीनियरिंग / तकनीकी" },
  judicial: { en: "High Court / Judicial", hi: "हाईकोर्ट / न्यायिक" },
  board_entrance: { en: "Board Exams", hi: "बोर्ड परीक्षाएँ" },
};

const BOARDS = ["ALL", "RPSC", "RSSB", "RBSE", "POLICE", "HIGHCOURT"];

export default function ExamsDirectory({
  lang,
  initialQuery = "",
  bookmarks = [],
  onToggleBookmark,
}) {
  const [exams, setExams] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
  const [query, setQuery] = useState(initialQuery);
  const [category, setCategory] = useState("all");
  const [board, setBoard] = useState("ALL");
  const [savedOnly, setSavedOnly] = useState(false);

  useEffect(() => {
    setQuery(initialQuery);
  }, [initialQuery]);

  useEffect(() => {
    let active = true;
    apiFetch("/api/exams")
      .then((data) => {
        if (active) {
          setExams(Array.isArray(data) ? data : []);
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

  const filtered = exams.filter((ex) => {
    const matchCat = category === "all" || ex.category === category;
    const matchBoard = board === "ALL" || String(ex.board_code || "").toUpperCase() === board;
    const bookmarkKey = `exam:${ex.id}`;
    const matchSaved = !savedOnly || bookmarks.includes(bookmarkKey);
    const haystack = [
      ex.name?.en || "",
      ex.name?.hi || "",
      ex.board?.en || "",
      ex.board?.hi || "",
      ex.board_code || "",
      ex.summary?.en || "",
      ex.summary?.hi || "",
      ex.qualification?.en || "",
      ex.qualification?.hi || "",
    ]
      .join(" ")
      .toLowerCase();
    const matchQ = !query.trim() || haystack.includes(query.trim().toLowerCase());
    return matchCat && matchBoard && matchSaved && matchQ;
  });

  return (
    <div className="catalogue-wrap">
      <div className="page-intro">
        <h2>{lang === "hi" ? "राजस्थान परीक्षाएँ" : "Rajasthan Exams"}</h2>
        <p>
          {lang === "hi"
            ? "RPSC, RSSB, RBSE, राजस्थान पुलिस और हाईकोर्ट की प्रमुख परीक्षाओं की योग्यता, प्रक्रिया और आधिकारिक पोर्टल लिंक। लाइव तिथियों के लिए आधिकारिक विज्ञप्ति अवश्य देखें।"
            : "Major RPSC, RSSB, RBSE, Rajasthan Police, and High Court exams with eligibility, exam pattern, and official portal links. Always check the official notification for live dates."}
        </p>
      </div>

      {error && (
        <div className="banner banner-warn">
          <IconAlert size={18} />
          <span>
            {lang === "hi"
              ? "परीक्षा सूची लोड नहीं हो सकी। कृपया देखें कि सर्वर चल रहा है।"
              : "Could not load exams right now. Please make sure the server is running."}
          </span>
        </div>
      )}

      <div className="catalogue-toolbar card">
        <div className="search-box">
          <IconSearch size={18} />
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={
              lang === "hi"
                ? "परीक्षा खोजें (जैसे RAS, Patwari, REET, LDC)…"
                : "Search exams (e.g. RAS, Patwari, REET, LDC)…"
            }
          />
        </div>

        <div className="filter-pills" style={{ flexWrap: "wrap" }}>
          {Object.entries(CATEGORY_LABELS).map(([key, label]) => (
            <button
              key={key}
              type="button"
              className={`chip-btn ${category === key ? "active" : ""}`}
              onClick={() => setCategory(key)}
            >
              {label[lang] || label.en}
            </button>
          ))}
        </div>

        <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center", justifyContent: "space-between" }}>
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
            {BOARDS.map((b) => (
              <button
                key={b}
                type="button"
                className={`mini-pill ${board === b ? "mini-pill-blue" : ""}`}
                style={{ cursor: "pointer", border: "1px solid var(--border)" }}
                onClick={() => setBoard(b)}
              >
                {b === "ALL" ? (lang === "hi" ? "सभी बोर्ड" : "All Boards") : b}
              </button>
            ))}
          </div>

          <button
            type="button"
            className={`chip-btn ${savedOnly ? "active" : ""}`}
            onClick={() => setSavedOnly((prev) => !prev)}
          >
            <IconBookmark size={14} />
            {lang === "hi" ? "सेव की गई" : "Saved"}
          </button>
        </div>
      </div>

      {loading ? (
        <div className="card empty-inline">
          <p>{lang === "hi" ? "परीक्षा सूची लोड हो रही है…" : "Loading Rajasthan exams…"}</p>
        </div>
      ) : filtered.length === 0 ? (
        <div className="card empty-inline">
          <div className="empty-icon">
            <IconInfo size={24} />
          </div>
          <h3>{lang === "hi" ? "कोई परीक्षा नहीं मिली" : "No matching exams found"}</h3>
          <p>
            {lang === "hi"
              ? "दूसरा फ़िल्टर या खोज शब्द आज़माएँ।"
              : "Try clearing a filter or searching with another keyword."}
          </p>
        </div>
      ) : (
        <div className="scheme-grid" style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(310px, 1fr))", gap: 16 }}>
          {filtered.map((ex) => {
            const bookmarkKey = `exam:${ex.id}`;
            const isSaved = bookmarks.includes(bookmarkKey);
            return (
              <article key={ex.id} className="card" style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 10 }}>
                  <div>
                    <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 6 }}>
                      <span className="mini-pill mini-pill-blue">{ex.board_code}</span>
                      <span className="mini-pill">
                        {CATEGORY_LABELS[ex.category]?.[lang] || ex.category}
                      </span>
                    </div>
                    <h3 style={{ fontSize: "1rem", margin: 0 }}>
                      {ex.name?.[lang] || ex.name?.en}
                    </h3>
                    <small className="muted-xs">{ex.board?.[lang] || ex.board?.en}</small>
                  </div>
                  {onToggleBookmark && (
                    <button
                      type="button"
                      className={`icon-btn ${isSaved ? "active" : ""}`}
                      aria-label={isSaved ? "Remove saved exam" : "Save exam"}
                      title={isSaved ? "Saved" : "Save exam"}
                      onClick={() => onToggleBookmark(bookmarkKey)}
                    >
                      <IconBookmark size={16} />
                    </button>
                  )}
                </div>

                <p className="muted-sm" style={{ margin: 0 }}>
                  {ex.summary?.[lang] || ex.summary?.en}
                </p>

                <dl className="profile-kv" style={{ marginTop: 2 }}>
                  <div>
                    <dt>{lang === "hi" ? "योग्यता" : "Qualification"}</dt>
                    <dd>{ex.qualification?.[lang] || ex.qualification?.en || "—"}</dd>
                  </div>
                  <div>
                    <dt>{lang === "hi" ? "आयु सीमा" : "Age Limit"}</dt>
                    <dd>{ex.age_range?.[lang] || ex.age_range?.en || "—"}</dd>
                  </div>
                  <div>
                    <dt>{lang === "hi" ? "परीक्षा पैटर्न" : "Pattern"}</dt>
                    <dd>{ex.exam_mode?.[lang] || ex.exam_mode?.en || "—"}</dd>
                  </div>
                  <div>
                    <dt style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>
                      <IconCalendar size={12} />
                      {lang === "hi" ? "परीक्षा तिथि" : "Exam Date"}
                    </dt>
                    <dd>{ex.exam_date?.[lang] || ex.exam_date?.en || "—"}</dd>
                  </div>
                </dl>

                <div style={{ marginTop: "auto", display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, paddingTop: 6, borderTop: "1px solid var(--border)" }}>
                  <span className="muted-xs" style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>
                    <IconShieldCheck size={12} />
                    {lang === "hi" ? "आधिकारिक पोर्टल" : "Official Portal"}
                  </span>
                  {ex.official_url && (
                    <a
                      href={ex.official_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="btn btn-outline btn-sm"
                    >
                      {lang === "hi" ? "वेबसाइट खोलें" : "Visit Portal"}
                      <IconExternal size={13} />
                    </a>
                  )}
                </div>
              </article>
            );
          })}
        </div>
      )}
    </div>
  );
}
