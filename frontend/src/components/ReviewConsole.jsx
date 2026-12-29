import { useState, useEffect, useCallback } from "react";
import { apiFetch } from "../api.js";
import {
  IconAlert,
  IconShieldCheck,
  IconFileText,
  IconKey,
  IconUpload,
  IconCopy,
  IconCheck,
  IconX,
  IconTrash,
  IconExternal,
  IconPlus,
} from "../icons.jsx";

const CATEGORY_LABELS = {
  ai: { hi: "AI / LLM प्रदाता (चैट और PDF नियम निष्कर्षण)", en: "AI / LLM Providers (Chat & PDF Extraction)" },
  voice: { hi: "वॉइस और अनुवाद सेवाएँ", en: "Voice & Translation" },
  ocr: { hi: "दस्तावेज़ OCR / स्कैन PDF", en: "Document OCR / Scanned PDFs" },
  rag: { hi: "वेक्टर DB और आधिकारिक खोज", en: "Vector DB & Search (RAG)" },
  storage: { hi: "डेटाबेस और क्लाउड स्टोरेज", en: "Database & Cloud Storage" },
  notify: { hi: "ईमेल और WhatsApp सूचनाएँ", en: "Email & WhatsApp Notifications" },
  security: { hi: "सुरक्षा और मॉनिटरिंग", en: "Security & Monitoring" },
};

const SCHEME_TEMPLATE = JSON.stringify(
  {
    id: "example-verified-scheme",
    groups: ["student"],
    category: "merit",
    name: { hi: "योजना का हिंदी नाम", en: "Official Scheme Name" },
    department: { hi: "विभाग का नाम", en: "Department Name" },
    summary: { hi: "संक्षिप्त आधिकारिक विवरण", en: "Short verified summary" },
    version: "v1.0",
    doc_date: "2026-01-01",
    last_checked: "2026-12-28",
    official_url: "https://rajasthan.gov.in",
    rules: [
      {
        field: "domicile",
        op: "eq",
        value: "rajasthan",
        label: { hi: "राजस्थान का मूल निवासी", en: "Rajasthan domicile required" },
        help: { hi: "मूल निवास प्रमाण पत्र", en: "Domicile certificate" },
        source: {
          title: "Official Guideline PDF",
          version: "v1.0",
          section: "Section 2.1",
          page: 1,
          doc_date: "2026-01-01",
          last_checked: "2026-12-28",
          clause: "Paste exact official clause here.",
          url: "https://rajasthan.gov.in",
        },
      },
    ],
    documents: [
      { hi: "मूल निवास प्रमाण पत्र", en: "Domicile Certificate", hint: { hi: "राजस्व विभाग", en: "Issued by Revenue Dept" } },
    ],
    steps: [{ hi: "आधिकारिक पोर्टल पर आवेदन करें", en: "Apply on the official portal" }],
  },
  null,
  2
);

export default function ReviewConsole({
  lang,
  t,
  initialSubTab = "proposals",
  isAuthenticated = false,
  onDataChanged,
  showToast,
}) {
  const [subTab, setSubTab] = useState(initialSubTab);
  const [sources, setSources] = useState([]);
  const [changes, setChanges] = useState([]);
  const [auditLog, setAuditLog] = useState([]);
  const [schemes, setSchemes] = useState([]);
  const [integrations, setIntegrations] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);

  // Source form state
  const [srcDomain, setSrcDomain] = useState("");
  const [srcLabel, setSrcLabel] = useState("");
  const [srcMethod, setSrcMethod] = useState("manual");

  // Upload / ingest PDF state
  const [uploadTitle, setUploadTitle] = useState("");
  const [uploadUrl, setUploadUrl] = useState("");
  const [uploadFile, setUploadFile] = useState(null);
  const [uploading, setUploading] = useState(false);

  // Manual scheme JSON publish
  const [schemeJson, setSchemeJson] = useState(SCHEME_TEMPLATE);
  const [publishing, setPublishing] = useState(false);

  useEffect(() => {
    setSubTab(initialSubTab);
  }, [initialSubTab]);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(false);
    try {
      const [srcData, changeData, integData, schemeData] = await Promise.all([
        apiFetch("/api/admin/sources"),
        apiFetch("/api/admin/policy-changes"),
        apiFetch("/api/admin/integrations"),
        apiFetch("/api/schemes"),
      ]);
      setSources(Array.isArray(srcData) ? srcData : []);
      setChanges(Array.isArray(changeData?.changes) ? changeData.changes : []);
      setAuditLog(Array.isArray(changeData?.audit_log) ? changeData.audit_log : []);
      setIntegrations(integData || null);
      setSchemes(Array.isArray(schemeData) ? schemeData : []);
    } catch {
      setError(true);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const copyEnvKey = (envName) => {
    navigator.clipboard?.writeText(`${envName}=`).then(() => {
      showToast?.(
        lang === "hi" ? `${envName}= कॉपी हो गया` : `Copied ${envName}=`,
        "success"
      );
    });
  };

  const handleAddSource = async (e) => {
    e.preventDefault();
    if (!srcDomain.trim()) return;
    try {
      await apiFetch("/api/admin/sources", {
        method: "POST",
        body: JSON.stringify({ domain: srcDomain.trim(), label: srcLabel.trim(), method: srcMethod }),
      });
      setSrcDomain("");
      setSrcLabel("");
      showToast?.(lang === "hi" ? "आधिकारिक स्रोत जोड़ा गया" : "Official source registered", "success");
      loadAll();
      onDataChanged?.();
    } catch (err) {
      showToast?.(err.message, "error");
    }
  };

  const handleDeleteSource = async (id) => {
    try {
      await apiFetch(`/api/admin/sources/${encodeURIComponent(id)}`, { method: "DELETE" });
      showToast?.(lang === "hi" ? "स्रोत हटाया गया" : "Source removed", "info");
      loadAll();
      onDataChanged?.();
    } catch (err) {
      showToast?.(err.message, "error");
    }
  };

  const handleIngestPdf = async (e) => {
    e.preventDefault();
    if (!uploadFile || !uploadTitle.trim()) return;
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append("file", uploadFile);
      fd.append("title", uploadTitle.trim());
      fd.append("source_url", uploadUrl.trim());
      const res = await apiFetch("/api/admin/ingest-pdf", { method: "POST", body: fd });
      setUploadFile(null);
      setUploadTitle("");
      setUploadUrl("");
      showToast?.(
        res.llm_status === "needs_llm_key"
          ? lang === "hi"
            ? "दस्तावेज़ अपलोड हुआ — AI निष्कर्षण के लिए backend/.env में कुंजी जोड़ें।"
            : "Uploaded! Add an LLM key in backend/.env to auto-extract rules."
          : lang === "hi"
            ? "दस्तावेज़ समीक्षा कतार में जोड़ा गया"
            : "Document queued for human review",
        "success"
      );
      loadAll();
    } catch (err) {
      showToast?.(err.message, "error");
    } finally {
      setUploading(false);
    }
  };

  const handleReviewProposal = async (id, decision) => {
    try {
      await apiFetch(`/api/admin/policy-changes/${encodeURIComponent(id)}/review`, {
        method: "POST",
        body: JSON.stringify({ decision, note: `Reviewed via console (${decision})` }),
      });
      showToast?.(
        decision === "approve"
          ? lang === "hi"
            ? "योजना स्वीकृत और प्रकाशित!"
            : "Proposal approved & published!"
          : lang === "hi"
            ? "प्रस्ताव अस्वीकृत किया गया"
            : "Proposal rejected",
        decision === "approve" ? "success" : "info"
      );
      loadAll();
      onDataChanged?.();
    } catch (err) {
      showToast?.(err.message, "error");
    }
  };

  const handlePublishSchemeJson = async (e) => {
    e.preventDefault();
    setPublishing(true);
    try {
      const parsed = JSON.parse(schemeJson);
      await apiFetch("/api/admin/schemes", {
        method: "POST",
        body: JSON.stringify(parsed),
      });
      showToast?.(lang === "hi" ? "योजना सफलतापूर्वक प्रकाशित हुई!" : "Verified scheme published!", "success");
      loadAll();
      onDataChanged?.();
    } catch (err) {
      showToast?.(err.message || "Invalid JSON", "error");
    } finally {
      setPublishing(false);
    }
  };

  const handleDeleteScheme = async (id) => {
    try {
      await apiFetch(`/api/admin/schemes/${encodeURIComponent(id)}`, { method: "DELETE" });
      showToast?.(lang === "hi" ? "योजना हटाई गई" : "Scheme removed", "info");
      loadAll();
      onDataChanged?.();
    } catch (err) {
      showToast?.(err.message, "error");
    }
  };

  const groupedIntegrations = (integrations?.items || []).reduce((acc, item) => {
    acc[item.category] = acc[item.category] || [];
    acc[item.category].push(item);
    return acc;
  }, {});

  const pendingCount = changes.filter((c) => c.status === "pending").length;

  return (
    <div className="catalogue-wrap">
      <div className="page-intro">
        <h2>{t.review.title}</h2>
        <p>{t.review.sub}</p>
      </div>

      {!isAuthenticated && subTab !== "keys" && (
        <div className="banner banner-info">
          <IconAlert size={18} />
          <span>
            {lang === "hi"
              ? "बदलाव करने (स्रोत/योजना जोड़ने या स्वीकृति देने) के लिए कृपया ईमेल खाते से लॉग इन करें। API Keys स्थिति आप अभी भी देख सकते हैं।"
              : "Sign in with an account (not Guest) to add sources, upload PDFs, or approve schemes. API key status is viewable anytime."}
          </span>
        </div>
      )}

      {error && (
        <div className="banner banner-warn">
          <IconAlert size={18} />
          <span>{t.review.errorText}</span>
        </div>
      )}

      <div className="sub-tabs" role="tablist">
        <button type="button" className={`sub-tab ${subTab === "proposals" ? "active" : ""}`} onClick={() => setSubTab("proposals")}>
          <IconUpload size={15} />
          {lang === "hi" ? "प्रस्ताव और PDF अपलोड" : "Proposals & PDF Upload"}
          <span className="sub-tab-count">{pendingCount}</span>
        </button>
        <button type="button" className={`sub-tab ${subTab === "sources" ? "active" : ""}`} onClick={() => setSubTab("sources")}>
          <IconShieldCheck size={15} />
          {lang === "hi" ? "स्रोत और योजनाएँ" : "Sources & Schemes"}
          <span className="sub-tab-count">{schemes.length}</span>
        </button>
        <button type="button" className={`sub-tab ${subTab === "audit" ? "active" : ""}`} onClick={() => setSubTab("audit")}>
          <IconFileText size={15} />
          {lang === "hi" ? "ऑडिट इतिहास" : "Audit Trail"}
          <span className="sub-tab-count">{auditLog.length}</span>
        </button>
      </div>

      {loading ? (
        <div className="card empty-inline">
          <p>{t.review.loading}</p>
        </div>
      ) : subTab === "proposals" && false ? (
        <div style={{ display: "grid", gap: 18 }}>
          <div className="keys-summary-banner">
            <div style={{ display: "grid", gap: 4 }}>
              <h3 style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <IconKey size={19} />
                {lang === "hi" ? "backend/.env में अपनी API Keys पेस्ट करें" : "Configure API Keys in backend/.env"}
              </h3>
              <p className="muted-sm">
                {lang === "hi"
                  ? "सभी कुंजियाँ वैकल्पिक हैं और सुरक्षा कारणों से कभी API या ब्राउज़र में दिखाई नहीं जातीं। कुंजी पेस्ट करने के बाद बैकएंड सर्वर रीस्टार्ट करें।"
                  : "All external keys are optional and secrets are never exposed over API. Paste any key into backend/.env and restart uvicorn."}
              </p>
            </div>
            <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
              <span className="mini-pill mini-pill-blue">
                {lang === "hi" ? "सक्रिय LLM" : "Active LLM"}: {integrations?.active_llm_provider?.toUpperCase() || "LOCAL"}
              </span>
              <span className="mini-pill mini-pill-green">
                {integrations?.configured_count || 0} / {integrations?.total_count || 0} {lang === "hi" ? "सेट" : "Configured"}
              </span>
              <button type="button" className="btn btn-outline btn-sm" onClick={loadAll}>
                {lang === "hi" ? "रीफ़्रेश" : "Refresh"}
              </button>
            </div>
          </div>

          {Object.entries(groupedIntegrations).map(([cat, list]) => (
            <section key={cat} className="keys-cat-section">
              <h4 className="keys-cat-title">{CATEGORY_LABELS[cat]?.[lang] || cat}</h4>
              <div className="keys-grid">
                {list.map((item) => (
                  <article key={item.id} className={`key-card ${item.configured ? "is-ready" : ""}`}>
                    <div className="key-card-head">
                      <div>
                        <strong style={{ fontSize: "0.95rem" }}>{item.name}</strong>
                        <p className="muted-xs" style={{ marginTop: 3 }}>{item.purpose?.[lang]}</p>
                      </div>
                      <span className={`mini-pill ${item.configured ? "mini-pill-green" : "mini-pill-amber"}`}>
                        {item.configured
                          ? lang === "hi"
                            ? "सक्रिय"
                            : "Configured"
                          : lang === "hi"
                            ? "Key खाली"
                            : "Not set"}
                      </span>
                    </div>

                    <div className="env-chip-list">
                      {item.env_keys.map((ek) => (
                        <button
                          key={ek}
                          type="button"
                          className="env-chip"
                          title={lang === "hi" ? "कॉपी करने के लिए क्लिक करें" : "Click to copy env variable name"}
                          onClick={() => copyEnvKey(ek)}
                        >
                          <span>{ek}=</span>
                          <IconCopy size={11} />
                        </button>
                      ))}
                    </div>

                    {item.docs_url && (
                      <a href={item.docs_url} target="_blank" rel="noreferrer" className="source-link" style={{ fontSize: "0.78rem" }}>
                        {lang === "hi" ? "API Key प्राप्त करें" : "Get API Key"} <IconExternal size={12} />
                      </a>
                    )}
                  </article>
                ))}
              </div>
            </section>
          ))}
        </div>
      ) : subTab === "proposals" ? (
        <div style={{ display: "grid", gap: 18 }}>
          <form onSubmit={handleIngestPdf} className="card" style={{ display: "grid", gap: 12 }}>
            <h3>
              <IconUpload size={18} /> {lang === "hi" ? "आधिकारिक PDF / आदेश अपलोड करें" : "Upload Official Guideline PDF / TXT"}
            </h3>
            <p className="muted-sm">
              {lang === "hi"
                ? "अपलोड किए गए दस्तावेज़ कभी सीधे प्रकाशित नहीं होते — वे मानव समीक्षा कतार में जाते हैं। LLM Key सेट होने पर नियम स्वतः प्रस्तावित होंगे।"
                : "Uploaded files never auto-publish — they enter the human review queue. When an LLM key is set in backend/.env, structured rules are drafted automatically."}
            </p>
            <div className="inline-form-grid">
              <div className="field-stack">
                <label>{lang === "hi" ? "दस्तावेज़ शीर्षक" : "Proposal Title"}</label>
                <input
                  type="text"
                  required
                  value={uploadTitle}
                  onChange={(e) => setUploadTitle(e.target.value)}
                  placeholder="e.g. Rajasthan Scholarship Order 2026"
                />
              </div>
              <div className="field-stack">
                <label>{lang === "hi" ? "आधिकारिक लिंक (वैकल्पिक)" : "Official Source URL (optional)"}</label>
                <input
                  type="url"
                  value={uploadUrl}
                  onChange={(e) => setUploadUrl(e.target.value)}
                  placeholder="https://sje.rajasthan.gov.in/..."
                />
              </div>
            </div>
            <div style={{ display: "flex", gap: 12, alignItems: "center", flexWrap: "wrap" }}>
              <input
                type="file"
                accept=".pdf,.txt,.md"
                onChange={(e) => setUploadFile(e.target.files?.[0] || null)}
              />
              <button type="submit" className="btn btn-primary btn-sm" disabled={uploading || !uploadFile || !uploadTitle.trim()}>
                <IconUpload size={15} />
                {uploading ? (lang === "hi" ? "प्रोसेस हो रहा है…" : "Processing…") : lang === "hi" ? "कतार में जोड़ें" : "Submit for Review"}
              </button>
            </div>
          </form>

          <article className="card" style={{ display: "grid", gap: 12 }}>
            <h3>
              <IconFileText size={18} /> {t.review.changesTitle}
            </h3>
            {changes.length === 0 ? (
              <p className="muted-sm">{t.review.changesEmpty}</p>
            ) : (
              <div style={{ display: "grid", gap: 10 }}>
                {changes.map((c) => (
                  <div key={c.id} className="proposal-card">
                    <div className="proposal-head">
                      <div>
                        <strong>{c.title}</strong>
                        <p className="muted-sm">{c.summary}</p>
                        <small className="muted-xs">
                          {c.submitted_by} • {c.created_at?.replace("T", " ").slice(0, 16)}
                        </small>
                      </div>
                      <span
                        className={`mini-pill ${
                          c.status === "approved"
                            ? "mini-pill-green"
                            : c.status === "rejected"
                              ? "mini-pill-red"
                              : "mini-pill-amber"
                        }`}
                      >
                        {c.status}
                      </span>
                    </div>
                    {c.extracted_scheme && (
                      <details>
                        <summary className="muted-xs" style={{ cursor: "pointer", fontWeight: 600 }}>
                          {lang === "hi" ? "प्रस्तावित JSON नियम देखें" : "Inspect proposed JSON"}
                        </summary>
                        <pre className="code-pre" style={{ marginTop: 8 }}>
                          {JSON.stringify(c.extracted_scheme, null, 2)}
                        </pre>
                      </details>
                    )}
                    {c.status === "pending" && (
                      <div className="proposal-actions">
                        <button
                          type="button"
                          className="btn btn-primary btn-sm"
                          disabled={!c.extracted_scheme}
                          onClick={() => handleReviewProposal(c.id, "approve")}
                        >
                          <IconCheck size={14} /> {lang === "hi" ? "स्वीकृत करें और प्रकाशित करें" : "Approve & Publish"}
                        </button>
                        <button
                          type="button"
                          className="btn btn-outline btn-sm"
                          onClick={() => handleReviewProposal(c.id, "reject")}
                        >
                          <IconX size={14} /> {lang === "hi" ? "अस्वीकृत करें" : "Reject"}
                        </button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </article>
        </div>
      ) : subTab === "sources" ? (
        <div style={{ display: "grid", gap: 18 }}>
          <div className="review-bottom-grid">
            <article className="card" style={{ display: "grid", gap: 12 }}>
              <h3>
                <IconShieldCheck size={18} /> {t.review.registryTitle}
              </h3>
              <form onSubmit={handleAddSource} style={{ display: "grid", gap: 8 }}>
                <div className="inline-form-grid">
                  <input
                    type="text"
                    placeholder="sje.rajasthan.gov.in"
                    value={srcDomain}
                    onChange={(e) => setSrcDomain(e.target.value)}
                    style={{ height: 38, borderRadius: 8, border: "1px solid var(--border-strong)", padding: "0 10px" }}
                  />
                  <input
                    type="text"
                    placeholder={lang === "hi" ? "विभाग का नाम" : "Department label"}
                    value={srcLabel}
                    onChange={(e) => setSrcLabel(e.target.value)}
                    style={{ height: 38, borderRadius: 8, border: "1px solid var(--border-strong)", padding: "0 10px" }}
                  />
                </div>
                <div style={{ display: "flex", gap: 8 }}>
                  <select
                    value={srcMethod}
                    onChange={(e) => setSrcMethod(e.target.value)}
                    style={{ height: 38, borderRadius: 8, border: "1px solid var(--border-strong)", padding: "0 10px" }}
                  >
                    <option value="manual">Manual PDF</option>
                    <option value="pdf_feed">PDF Feed</option>
                    <option value="official_api">Official API</option>
                    <option value="rss">RSS</option>
                  </select>
                  <button type="submit" className="btn btn-primary btn-sm">
                    <IconPlus size={14} /> {lang === "hi" ? "स्रोत जोड़ें" : "Add Domain"}
                  </button>
                </div>
              </form>

              {sources.length === 0 ? (
                <p className="muted-sm">{t.review.registryEmpty}</p>
              ) : (
                <div className="table-scroll">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Domain</th>
                        <th>Method</th>
                        <th></th>
                      </tr>
                    </thead>
                    <tbody>
                      {sources.map((src) => (
                        <tr key={src.id}>
                          <td>
                            <code>{src.domain}</code>
                            {src.label && <div className="muted-xs">{src.label}</div>}
                          </td>
                          <td>{src.method}</td>
                          <td style={{ textAlign: "right" }}>
                            <button type="button" className="icon-btn" onClick={() => handleDeleteSource(src.id)} aria-label="Remove source">
                              <IconTrash size={14} />
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </article>

            <article className="card" style={{ display: "grid", gap: 12 }}>
              <h3>{lang === "hi" ? "प्रकाशित सत्यापित योजनाएँ" : "Published Verified Schemes"} ({schemes.length})</h3>
              {schemes.length === 0 ? (
                <p className="muted-sm">
                  {lang === "hi" ? "अभी कोई योजना प्रकाशित नहीं है।" : "No schemes published yet."}
                </p>
              ) : (
                <ul className="audit-list">
                  {schemes.map((s) => (
                    <li key={s.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
                      <div>
                        <strong>{s.name?.[lang] || s.id}</strong>
                        <div className="muted-xs">{s.rules?.length || 0} rules • {s.last_checked}</div>
                      </div>
                      <button type="button" className="icon-btn" onClick={() => handleDeleteScheme(s.id)} aria-label="Delete scheme">
                        <IconTrash size={14} />
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </article>
          </div>

          <form onSubmit={handlePublishSchemeJson} className="card" style={{ display: "grid", gap: 10 }}>
            <h3>{lang === "hi" ? "सत्यापित योजना सीधे प्रकाशित करें (JSON)" : "Publish Human-Reviewed Scheme (JSON)"}</h3>
            <p className="muted-sm">
              {lang === "hi"
                ? "केवल आधिकारिक सरकारी आदेश से सत्यापित नियम ही जोड़ें।"
                : "Validated against strict schema before publishing into the SQLite registry."}
            </p>
            <textarea
              rows={11}
              value={schemeJson}
              onChange={(e) => setSchemeJson(e.target.value)}
              style={{ fontFamily: "ui-monospace, Consolas, monospace", fontSize: "0.78rem" }}
            />
            <div>
              <button type="submit" className="btn btn-primary btn-sm" disabled={publishing}>
                <IconCheck size={15} />
                {publishing ? (lang === "hi" ? "प्रकाशित हो रहा है…" : "Publishing…") : lang === "hi" ? "सत्यापित योजना प्रकाशित करें" : "Validate & Publish Scheme"}
              </button>
            </div>
          </form>
        </div>
      ) : (
        <article className="card">
          <h3>{t.review.auditTitle}</h3>
          {auditLog.length === 0 ? (
            <p className="muted-sm" style={{ marginTop: 8 }}>{t.review.auditEmpty}</p>
          ) : (
            <ul className="audit-list">
              {auditLog.map((entry) => (
                <li key={entry.id}>
                  <div className="audit-top">
                    <strong>{entry.action}</strong>
                    <span className="muted-xs">{entry.time?.replace("T", " ").slice(0, 19)}</span>
                  </div>
                  <p className="muted-sm">
                    {entry.actor} {entry.details ? `• ${entry.details}` : ""}
                  </p>
                </li>
              ))}
            </ul>
          )}
        </article>
      )}
    </div>
  );
}
