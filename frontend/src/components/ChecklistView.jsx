import { useState } from "react";
import {
  IconClipboard,
  IconArrowRight,
  IconTrash,
  IconCheckCircle,
  IconPlus,
  IconPrinter,
} from "../icons.jsx";

export default function ChecklistView({
  lang,
  t,
  checkedDocs,
  onToggleDoc,
  onClearDocs,
  onGoCheck,
}) {
  const [customItem, setCustomItem] = useState("");
  const checkedKeys = Object.keys(checkedDocs).filter((k) => checkedDocs[k]);

  const handleAddCustom = (e) => {
    e.preventDefault();
    const label = customItem.trim();
    if (!label) return;
    onToggleDoc(`custom:${label}`, label);
    setCustomItem("");
  };

  return (
    <div className="catalogue-wrap">
      <div className="page-header-row">
        <div className="page-intro">
          <h2>{t.checklistPage.title}</h2>
          <p>{t.checklistPage.sub}</p>
        </div>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }} className="no-print">
          {checkedKeys.length > 0 && (
            <>
              <button type="button" className="btn btn-outline btn-sm" onClick={() => window.print()}>
                <IconPrinter size={15} />
                {t.results.print}
              </button>
              <button type="button" className="btn btn-outline btn-sm" onClick={onClearDocs}>
                <IconTrash size={15} />
                {t.checklistPage.clearAll}
              </button>
            </>
          )}
        </div>
      </div>

      <form onSubmit={handleAddCustom} className="card add-item-bar no-print">
        <input
          type="text"
          value={customItem}
          onChange={(e) => setCustomItem(e.target.value)}
          placeholder={
            lang === "hi"
              ? "अपना दस्तावेज़ रिमाइंडर जोड़ें (जैसे: आय प्रमाण पत्र, बोनाफ़ाइड)…"
              : "Add a personal document reminder (e.g. Income Certificate, Bonafide)…"
          }
        />
        <button type="submit" className="btn btn-primary btn-sm" disabled={!customItem.trim()}>
          <IconPlus size={15} />
          {lang === "hi" ? "जोड़ें" : "Add Item"}
        </button>
      </form>

      {checkedKeys.length === 0 ? (
        <div className="card empty-state">
          <div className="empty-icon">
            <IconClipboard size={28} />
          </div>
          <h3>{t.checklistPage.emptyTitle}</h3>
          <p>{t.checklistPage.emptyBody}</p>
          <button type="button" className="btn btn-primary" onClick={onGoCheck}>
            {t.checklistPage.goCheck}
            <IconArrowRight size={16} />
          </button>
        </div>
      ) : (
        <div className="card">
          <div className="card-head-row">
            <h3>
              <IconCheckCircle size={18} />
              {checkedKeys.length} {t.checklistPage.readyCount}
            </h3>
          </div>
          <ul className="doc-checklist">
            {checkedKeys.map((key) => {
              const [schemeId, ...rest] = key.split(":");
              const docLabel = rest.join(":") || key;
              return (
                <li key={key}>
                  <label className="doc-row checked">
                    <input
                      type="checkbox"
                      checked={true}
                      onChange={() => onToggleDoc(key, docLabel)}
                    />
                    <span className="doc-text">
                      <span className="doc-name">{docLabel}</span>
                      <small className="doc-hint">
                        {schemeId === "custom"
                          ? lang === "hi"
                            ? "व्यक्तिगत रिमाइंडर"
                            : "Personal reminder"
                          : schemeId}
                      </small>
                    </span>
                  </label>
                </li>
              );
            })}
          </ul>
        </div>
      )}
    </div>
  );
}
