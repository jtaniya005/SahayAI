"""Grounded Q&A chat service with PII & guarantee guardrails."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from app.core import config
from app.services import vector_store
from app.services.llm import generate_llm_text

AADHAAR_RE = re.compile(r"\b\d{4}[\s\-]?\d{4}[\s\-]?\d{4}\b")
BANK_RE = re.compile(r"\b\d{11,18}\b")
GUARANTEE_WORDS = [
    "100%",
    "guarantee",
    "guaranteed",
    "pakka",
    "पक्का",
    "गारंटी",
    "sure shot",
    "approve",
    "मंजूर",
]
SENSITIVE_WORDS = [
    "aadhaar",
    "aadhar",
    "आधार",
    "jan aadhaar",
    "janaadhaar",
    "जन आधार",
    "pan card",
    "bank account",
    "ifsc",
    "cvv",
    "otp",
]

SYSTEM_GROUNDING_PROMPT = """You are SahayAI, a cautious, bilingual (Hindi / English) Rajasthan government scheme guidance assistant.
STRICT RULES:
1. Answer ONLY from the VERIFIED OFFICIAL SCHEMES CONTEXT provided below.
2. If the context does not contain verified evidence for the user's question, explicitly abstain and say you don't have verified official evidence.
3. NEVER guarantee approval, sanction, or 100% eligibility. Final decisions rest with the relevant government authority.
4. NEVER ask for or repeat Aadhaar, Jan Aadhaar, OTP, PAN, or bank account numbers.
5. Keep the answer concise, clear, and easy for a citizen to understand. Reply in the requested language (hi = Hindi, en = English).
6. Cite scheme name, section, and page whenever referencing a rule.
"""


def detect_sensitive_info(text: str) -> Optional[str]:
    lower = text.lower()
    if any(w in lower for w in SENSITIVE_WORDS):
        return "keyword"
    if AADHAAR_RE.search(text):
        return "id_number"
    if BANK_RE.search(text):
        return "bank_number"
    return None


def detect_guarantee_request(text: str) -> bool:
    lower = text.lower()
    return any(w in lower for w in GUARANTEE_WORDS)


def _format_schemes_context(schemes: List[Dict[str, Any]], lang: str) -> str:
    blocks = []
    for s in schemes:
        rules_txt = []
        for r in s.get("rules", []):
            src = r.get("source", {})
            rules_txt.append(
                f"  - Rule ({r.get('field')} {r.get('op')} {r.get('value')}): "
                f"{r.get('label', {}).get(lang, '')} "
                f"[Source: {src.get('title', '')}, Sec: {src.get('section', '')}, Page: {src.get('page', '')}, Clause: {src.get('clause', '')}]"
            )
        docs_txt = [f"  - {d.get(lang, d.get('en', ''))}" for d in s.get("documents", [])]
        blocks.append(
            f"Scheme: {s.get('name', {}).get(lang, s.get('name', {}).get('en', ''))} (id={s.get('id')})\n"
            f"Department: {s.get('department', {}).get(lang, '')}\n"
            f"Summary: {s.get('summary', {}).get(lang, '')}\n"
            f"Deadline: {s.get('deadline', {}).get(lang, 'N/A')}\n"
            f"Rules:\n" + "\n".join(rules_txt) + "\n"
            f"Documents:\n" + "\n".join(docs_txt)
        )
    return "\n\n---\n\n".join(blocks)


def _local_faq_reply(question: str, lang: str) -> Optional[Dict[str, Any]]:
    q = question.lower()
    if any(w in q for w in ["how does", "kaise kaam", "कैसे काम", "eligibility work", "पात्रता जाँच कैसे"]):
        return {
            "status": "guidance",
            "provider": "local",
            "answer": {
                "hi": "SahayAI हर योजना की शर्तों को एक निश्चित नियम इंजन (deterministic rule engine) से जाँचता है — इसमें कोई AI अनुमान नहीं लगाता। हर शर्त को 3 में से एक स्थिति मिलती है: पूरी (Met), पूरी नहीं (Not Met), या जानकारी बाकी (Unknown), और साथ में आधिकारिक दस्तावेज़ का पृष्ठ संदर्भ दिखता है।",
                "en": "SahayAI evaluates every scheme using a deterministic rule engine — no AI guesses eligibility. Each condition is marked Met, Not Met, or Unknown, paired with its exact official document section and page citation.",
            }[lang],
            "citations": [],
            "limitation": {
                "hi": "यह प्लेटफ़ॉर्म के काम करने के तरीके की जानकारी है, किसी योजना की पात्रता का दावा नहीं।",
                "en": "This explains how the portal works and does not state eligibility for any specific scheme.",
            }[lang],
        }
    if any(w in q for w in ["what documents", "which documents", "कौन-से कागज़ात", "कागज़ात", "documents usually", "docs needed"]):
        return {
            "status": "guidance",
            "provider": "local",
            "answer": {
                "hi": "अलग-अलग योजनाओं के कागज़ात भिन्न होते हैं। सत्यापित योजनाएँ जुड़ने के बाद 'पात्रता जाँचें' और 'कागज़ात सूची' में हर योजना की सटीक दस्तावेज़ सूची दिखेगी। कृपया इस चैट में आधार, जन आधार या बैंक खाता नंबर कभी साझा न करें।",
                "en": "Required documents vary by scheme. Once verified official schemes are published, exact scheme-specific checklists appear in 'Check Eligibility' and 'Document Checklist'. Never share Aadhaar, Jan Aadhaar, or bank numbers in chat.",
            }[lang],
            "citations": [],
            "limitation": {
                "hi": "योजना-विशेष सूची केवल आधिकारिक आदेश से ही दिखाई जाती है।",
                "en": "Scheme-specific lists are displayed only from verified official orders.",
            }[lang],
        }
    if any(w in q for w in ["api key", "env", "gemini", "openai", "groq", "key kaha", "कुंजी", "सेटअप"]):
        return {
            "status": "guidance",
            "provider": "local",
            "answer": {
                "hi": "अपनी API Keys जोड़ने के लिए `backend/.env` फ़ाइल खोलें और Gemini, OpenAI, Anthropic, Groq या Sarvam AI की कुंजी पेस्ट करके सर्वर रीस्टार्ट करें। आप 'समीक्षा कक्ष → API Keys और इंटीग्रेशन' में हर कुंजी की लाइव स्थिति देख सकते हैं।",
                "en": "To enable AI providers, open `backend/.env`, paste your Gemini, OpenAI, Anthropic, Groq, or Sarvam AI key, and restart the backend server. Check live configuration status in 'Review Console → API Keys & Integrations'.",
            }[lang],
            "citations": [],
            "limitation": "",
        }
    return None


def _match_schemes(question: str, schemes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    tokens = [tok for tok in re.split(r"[\s,?.!।/\\\-]+", question.lower()) if len(tok) >= 3]
    if not tokens:
        return []
    scored: List[Tuple[int, Dict[str, Any]]] = []
    for s in schemes:
        haystack = " ".join(
            [
                s.get("name", {}).get("hi", ""),
                s.get("name", {}).get("en", ""),
                s.get("department", {}).get("hi", ""),
                s.get("department", {}).get("en", ""),
                s.get("summary", {}).get("hi", ""),
                s.get("summary", {}).get("en", ""),
                s.get("category", ""),
                " ".join(s.get("groups", [])),
                " ".join(
                    r.get("label", {}).get("en", "") + " " + r.get("label", {}).get("hi", "")
                    for r in s.get("rules", [])
                ),
                " ".join(d.get("en", "") + " " + d.get("hi", "") for d in s.get("documents", [])),
            ]
        ).lower()
        score = sum(1 for tok in set(tokens) if tok in haystack)
        if score > 0:
            scored.append((score, s))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [pair[1] for pair in scored[:5]]


def _collect_citations(matched: List[Dict[str, Any]], lang: str) -> List[Dict[str, Any]]:
    citations: List[Dict[str, Any]] = []
    for s in matched:
        for r in s.get("rules", []):
            src = r.get("source", {})
            citations.append(
                {
                    "scheme": s.get("name", {}).get(lang, s.get("name", {}).get("en", "")),
                    "title": src.get("title", ""),
                    "section": src.get("section", ""),
                    "page": src.get("page", ""),
                    "version": src.get("version", ""),
                    "doc_date": src.get("doc_date", ""),
                    "last_checked": src.get("last_checked", ""),
                    "clause": src.get("clause", ""),
                    "url": src.get("url"),
                }
            )
    return citations[:6]


def _match_exams(question: str, exams: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    tokens = [tok for tok in re.split(r"[\s,?.!।/\\\-]+", question.lower()) if len(tok) >= 2]
    if not tokens:
        return []
    scored: List[Tuple[int, Dict[str, Any]]] = []
    for ex in exams:
        haystack = " ".join(
            [
                ex.get("id", ""),
                ex.get("board_code", ""),
                (ex.get("name") or {}).get("hi", ""),
                (ex.get("name") or {}).get("en", ""),
                (ex.get("board") or {}).get("hi", ""),
                (ex.get("board") or {}).get("en", ""),
                (ex.get("summary") or {}).get("hi", ""),
                (ex.get("summary") or {}).get("en", ""),
                (ex.get("qualification") or {}).get("hi", ""),
                (ex.get("qualification") or {}).get("en", ""),
                ex.get("category", ""),
            ]
        ).lower()
        score = sum(1 for tok in set(tokens) if tok in haystack)
        if score > 0:
            scored.append((score, ex))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [pair[1] for pair in scored[:4]]


def _answer_exam_query(
    question: str, lang: str, exams: List[Dict[str, Any]]
) -> Optional[Dict[str, Any]]:
    q = question.lower()
    exam_keywords = (
        "exam", "pariksha", "परीक्षा", "bharti", "भर्ती", "rpsc", "rssb", "rsmssb",
        "reet", "ras", "patwar", "vdo", "ldc", "cet", "si ", "constable", "rbse",
        "rjs", "highcourt", "high court", "teacher", "jen", "accountant",
    )
    is_exam_intent = any(k in q for k in exam_keywords)
    if not is_exam_intent or not exams:
        return None

    matched = _match_exams(question, exams)
    if not matched:
        matched = exams[:4]

    lines = []
    citations = []
    for ex in matched:
        name = (ex.get("name") or {}).get(lang, (ex.get("name") or {}).get("en", ""))
        board = (ex.get("board") or {}).get(lang, (ex.get("board") or {}).get("en", ""))
        qual = (ex.get("qualification") or {}).get(lang, (ex.get("qualification") or {}).get("en", ""))
        age = (ex.get("age_range") or {}).get(lang, (ex.get("age_range") or {}).get("en", ""))
        date_note = (ex.get("exam_date") or {}).get(lang, (ex.get("exam_date") or {}).get("en", ""))
        lines.append(f"• {name} ({board}) — {qual}; {age}; {date_note}")
        citations.append(
            {
                "scheme": name,
                "title": board,
                "section": ex.get("board_code", "Official"),
                "page": 1,
                "version": "Official Portal",
                "doc_date": "",
                "last_checked": ex.get("last_checked", ""),
                "clause": (ex.get("apply_note") or {}).get(lang, ""),
                "url": ex.get("official_url"),
            }
        )

    context = "\n".join(lines)
    llm_text, used_provider = generate_llm_text(
        "You help Rajasthan students with official exam information. Answer ONLY from the provided EXAM FACTS. "
        "Do NOT invent or guess exam dates. Tell users to verify live dates on the official portal. "
        f"Reply concisely in {'Hindi' if lang == 'hi' else 'English'}.",
        f"EXAM FACTS:\n{context}\n\nUSER QUESTION:\n{question}",
    )
    if llm_text:
        return {
            "status": "grounded",
            "provider": used_provider,
            "retrieval": "exams",
            "answer": llm_text,
            "citations": citations,
            "limitation": {
                "hi": "लाइव परीक्षा तिथियों और आवेदन अंतिम तिथि के लिए आधिकारिक पोर्टल विज्ञप्ति अवश्य देखें।",
                "en": "Always verify live exam dates and application deadlines on the official board notification.",
            }[lang],
        }

    return {
        "status": "grounded",
        "provider": "local",
        "retrieval": "exams",
        "answer": (
            f"राजस्थान की प्रासंगिक परीक्षाएँ:\n" + "\n".join(lines)
            if lang == "hi"
            else f"Relevant Rajasthan exams:\n" + "\n".join(lines)
        ),
        "citations": citations,
        "limitation": {
            "hi": "लाइव परीक्षा तिथियों के लिए आधिकारिक बोर्ड वेबसाइट देखें। पूरा विवरण 'Rajasthan Exams' टैब में उपलब्ध है।",
            "en": "Check the official board website for live dates. Browse full details in the 'Rajasthan Exams' tab.",
        }[lang],
    }


def answer_grounded_chat(
    question: str,
    lang: str,
    schemes: List[Dict[str, Any]],
    exams: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    # 1. Guarantee / approval guardrails
    if detect_guarantee_request(question):
        return {
            "status": "abstained",
            "provider": "guardrail",
            "answer": {
                "hi": "SahayAI किसी भी योजना की मंजूरी या 100% गारंटी नहीं दे सकता। यह केवल प्रारंभिक मार्गदर्शन देता है; अंतिम निर्णय संबंधित सरकारी विभाग का होता है।",
                "en": "SahayAI cannot guarantee approval or benefits. It provides preliminary guidance only; final decisions rest with the relevant government authority.",
            }[lang],
            "citations": [],
            "limitation": {
                "hi": "अधिक सटीकता के लिए केवल आधिकारिक दस्तावेज़ और 'पात्रता जाँचें' का उपयोग करें।",
                "en": "Use verified official documents and 'Check Eligibility' for condition-level checks.",
            }[lang],
        }

    # 2. Sensitive ID / PII guardrail
    if detect_sensitive_info(question):
        return {
            "status": "abstained",
            "provider": "guardrail",
            "answer": {
                "hi": "सुरक्षा कारणों से SahayAI आधार, जन आधार, OTP, PAN या बैंक खाता नंबर स्वीकार या संसाधित नहीं करता। कृपया चैट में कोई संवेदनशील पहचान संख्या न लिखें।",
                "en": "For your safety, SahayAI does not accept or process Aadhaar, Jan Aadhaar, OTP, PAN, or bank account numbers. Please remove sensitive identifiers and ask again.",
            }[lang],
            "citations": [],
            "limitation": "",
        }

    # 3. Rajasthan exam queries (works even before schemes are published)
    if exams:
        exam_reply = _answer_exam_query(question, lang, exams)
        if exam_reply:
            return exam_reply

    # 4. Platform how-to guidance (safe even before schemes are loaded)
    faq = _local_faq_reply(question, lang)
    if faq and not schemes:
        return faq

    # 4. Honest abstention if no verified official schemes are published yet
    if not schemes:
        return {
            "status": "abstained",
            "provider": config.active_llm_provider(),
            "answer": {
                "hi": "अभी सिस्टम में कोई सत्यापित आधिकारिक सरकारी योजना दस्तावेज़ लोड नहीं किया गया है। बिना आधिकारिक सबूत के SahayAI कोई जानकारी अनुमानित नहीं करता। 'समीक्षा कक्ष' से मानव-समीक्षित योजना जोड़ें या पहले से तैयार दस्तावेज़ अपलोड करें।",
                "en": "No verified official government scheme documents are currently loaded in the system. SahayAI abstains rather than answering without official evidence. Publish human-reviewed schemes via the Review Console.",
            }[lang],
            "citations": [],
            "limitation": {
                "hi": "समीक्षित आधिकारिक योजनाएँ जोड़ने के बाद यहाँ सटीक उद्धरण (citations) सहित उत्तर मिलेंगे।",
                "en": "Once human-reviewed official schemes are published, answers will include exact clause citations.",
            }[lang],
        }

    retrieval_mode = "local"
    matched: List[Dict[str, Any]] = []
    if vector_store.is_pinecone_configured():
        vec_matches, vec_status = vector_store.search_schemes(question, schemes, top_k=5)
        if vec_matches:
            matched = vec_matches
            retrieval_mode = vec_status

    if not matched:
        matched = _match_schemes(question, schemes)

    if not matched:
        if faq:
            return faq
        return {
            "status": "abstained",
            "provider": config.active_llm_provider(),
            "retrieval": retrieval_mode,
            "answer": {
                "hi": "इस प्रश्न का सत्यापित आधिकारिक आधार उपलब्ध दस्तावेज़ों में नहीं मिला।",
                "en": "No verified official evidence matching this question was found in the loaded documents.",
            }[lang],
            "citations": [],
            "limitation": {
                "hi": "कृपया 'योजना निर्देशिका' टैब में उपलब्ध सत्यापित सूची देखें।",
                "en": "Please browse the loaded verified catalogue in the 'Schemes Directory' tab.",
            }[lang],
        }

    citations = _collect_citations(matched, lang)

    # 5. If an LLM API key is configured, generate a grounded natural reply
    context_text = _format_schemes_context(matched, lang)
    user_prompt = (
        f"Requested reply language: {'Hindi' if lang == 'hi' else 'English'}\n\n"
        f"VERIFIED OFFICIAL SCHEMES CONTEXT:\n{context_text}\n\n"
        f"USER QUESTION:\n{question}"
    )
    llm_text, used_provider = generate_llm_text(SYSTEM_GROUNDING_PROMPT, user_prompt)
    if llm_text:
        return {
            "status": "grounded",
            "provider": used_provider,
            "retrieval": retrieval_mode,
            "answer": llm_text,
            "citations": citations,
            "limitation": {
                "hi": "अंतिम पात्रता व स्वीकृति केवल संबंधित सरकारी विभाग के निर्णय पर निर्भर करती है।",
                "en": "Final eligibility and approval rest solely with the relevant government authority.",
            }[lang],
        }

    # 6. Deterministic local fallback grounded in matched records
    names = ", ".join(s.get("name", {}).get(lang, s.get("name", {}).get("en", "")) for s in matched)
    return {
        "status": "grounded",
        "provider": used_provider if used_provider.endswith("_error") else "local",
        "retrieval": retrieval_mode,
        "answer": (
            f"उपलब्ध सत्यापित योजनाओं में ये प्रासंगिक हो सकती हैं: {names}। अंतिम नियम-दर-नियम जाँच के लिए 'पात्रता जाँचें' में अपनी जानकारी भरें।"
            if lang == "hi"
            else f"These verified schemes may be relevant: {names}. Use 'Check Eligibility' to evaluate each condition deterministically."
        ),
        "citations": citations,
        "limitation": {
            "hi": "अंतिम निर्णय संबंधित सरकारी विभाग का होता है।",
            "en": "Final eligibility decisions rest with the relevant government authority.",
        }[lang],
    }
