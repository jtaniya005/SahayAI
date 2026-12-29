"""Verified evergreen directory of major Rajasthan government & board exams.

No fabricated exam dates or deadlines are bundled here — live notification dates
should be added/updated via the Admin console (POST /api/admin/exams) after verifying
official board circulars.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple

from app.db import database as db

_CHECK_NOTICE = {
    "en": "Check official notification",
    "hi": "आधिकारिक विज्ञप्ति देखें",
}

_SSO_APPLY = {
    "en": "Apply online via Rajasthan SSO Portal / official board website when the notification opens.",
    "hi": "विज्ञप्ति जारी होने पर राजस्थान SSO पोर्टल / संबंधित बोर्ड वेबसाइट से ऑनलाइन आवेदन करें।",
}

DEFAULT_EXAMS: List[Dict[str, Any]] = [
    {
        "id": "rpsc-ras",
        "board_code": "RPSC",
        "category": "civil_services",
        "name": {
            "en": "RPSC RAS / RTS (State & Subordinate Services)",
            "hi": "RPSC RAS / RTS (राज्य एवं अधीनस्थ सेवाएँ)",
        },
        "board": {
            "en": "Rajasthan Public Service Commission (RPSC)",
            "hi": "राजस्थान लोक सेवा आयोग (RPSC)",
        },
        "qualification": {
            "en": "Graduation (any discipline) from a recognized university",
            "hi": "मान्यता प्राप्त विश्वविद्यालय से स्नातक",
        },
        "age_range": {"en": "21 – 40 years (relaxation as per rules)", "hi": "21 – 40 वर्ष (नियमानुसार छूट)"},
        "exam_mode": {"en": "Prelims + Mains + Interview", "hi": "प्रारंभिक + मुख्य परीक्षा + साक्षात्कार"},
        "exam_date": _CHECK_NOTICE,
        "application_end": _CHECK_NOTICE,
        "summary": {
            "en": "Rajasthan's premier state civil services examination for administrative, police, accounts, and allied posts.",
            "hi": "प्रशासनिक, पुलिस, लेखा एवं संबद्ध राज्य सेवाओं के लिए राजस्थान की प्रमुख सिविल सेवा परीक्षा।",
        },
        "official_url": "https://rpsc.rajasthan.gov.in/",
        "apply_note": _SSO_APPLY,
    },
    {
        "id": "rpsc-si",
        "board_code": "RPSC",
        "category": "police_defence",
        "name": {
            "en": "RPSC Police Sub-Inspector (SI) / Platoon Commander",
            "hi": "RPSC पुलिस उप-निरीक्षक (SI) / प्लाटून कमांडर",
        },
        "board": {
            "en": "Rajasthan Public Service Commission (RPSC)",
            "hi": "राजस्थान लोक सेवा आयोग (RPSC)",
        },
        "qualification": {
            "en": "Graduation from a recognized university + working knowledge of Hindi & Rajasthani culture",
            "hi": "स्नातक + देवनागरी हिंदी एवं राजस्थानी संस्कृति का ज्ञान",
        },
        "age_range": {"en": "20 – 25 years (relaxation as per rules)", "hi": "20 – 25 वर्ष (नियमानुसार छूट)"},
        "exam_mode": {"en": "Written Exam + PET + Interview", "hi": "लिखित परीक्षा + शारीरिक दक्षता + साक्षात्कार"},
        "exam_date": _CHECK_NOTICE,
        "application_end": _CHECK_NOTICE,
        "summary": {
            "en": "State-level recruitment for Sub-Inspector (AP, IB, MBC) and Platoon Commander in Rajasthan Police.",
            "hi": "राजस्थान पुलिस में उप-निरीक्षक एवं प्लाटून कमांडर पदों के लिए राज्य स्तरीय भर्ती।",
        },
        "official_url": "https://rpsc.rajasthan.gov.in/",
        "apply_note": _SSO_APPLY,
    },
    {
        "id": "rpsc-school-lecturer",
        "board_code": "RPSC",
        "category": "teaching",
        "name": {
            "en": "RPSC School Lecturer (1st Grade Teacher)",
            "hi": "RPSC स्कूल व्याख्याता (प्रथम श्रेणी शिक्षक)",
        },
        "board": {
            "en": "Rajasthan Public Service Commission (RPSC)",
            "hi": "राजस्थान लोक सेवा आयोग (RPSC)",
        },
        "qualification": {
            "en": "Postgraduate in relevant subject + B.Ed.",
            "hi": "संबंधित विषय में स्नातकोत्तर (PG) + B.Ed.",
        },
        "age_range": {"en": "21 – 40 years (relaxation as per rules)", "hi": "21 – 40 वर्ष (नियमानुसार छूट)"},
        "exam_mode": {"en": "Written Exam (Paper I & II)", "hi": "लिखित परीक्षा (पेपर I एवं II)"},
        "exam_date": _CHECK_NOTICE,
        "application_end": _CHECK_NOTICE,
        "summary": {
            "en": "Recruitment for senior secondary school lecturers across government schools in Rajasthan.",
            "hi": "राजस्थान के राजकीय उच्च माध्यमिक विद्यालयों में व्याख्याता पदों के लिए भर्ती।",
        },
        "official_url": "https://rpsc.rajasthan.gov.in/",
        "apply_note": _SSO_APPLY,
    },
    {
        "id": "rpsc-senior-teacher",
        "board_code": "RPSC",
        "category": "teaching",
        "name": {
            "en": "RPSC Senior Teacher (2nd Grade)",
            "hi": "RPSC वरिष्ठ अध्यापक (द्वितीय श्रेणी)",
        },
        "board": {
            "en": "Rajasthan Public Service Commission (RPSC)",
            "hi": "राजस्थान लोक सेवा आयोग (RPSC)",
        },
        "qualification": {
            "en": "Graduation in relevant subject + B.Ed. / equivalent",
            "hi": "संबंधित विषय में स्नातक + B.Ed.",
        },
        "age_range": {"en": "18 – 40 years (relaxation as per rules)", "hi": "18 – 40 वर्ष (नियमानुसार छूट)"},
        "exam_mode": {"en": "Written Exam (Paper I & II)", "hi": "लिखित परीक्षा (पेपर I एवं II)"},
        "exam_date": _CHECK_NOTICE,
        "application_end": _CHECK_NOTICE,
        "summary": {
            "en": "Recruitment for secondary-level subject teachers across Rajasthan government schools.",
            "hi": "राजस्थान के राजकीय विद्यालयों में विषयवार वरिष्ठ अध्यापकों की भर्ती।",
        },
        "official_url": "https://rpsc.rajasthan.gov.in/",
        "apply_note": _SSO_APPLY,
    },
    {
        "id": "rpsc-assistant-professor",
        "board_code": "RPSC",
        "category": "teaching",
        "name": {
            "en": "RPSC Assistant Professor (College Education)",
            "hi": "RPSC सहायक आचार्य (कॉलेज शिक्षा)",
        },
        "board": {
            "en": "Rajasthan Public Service Commission (RPSC)",
            "hi": "राजस्थान लोक सेवा आयोग (RPSC)",
        },
        "qualification": {
            "en": "PG with minimum 55% + NET / SLET / SET or Ph.D. as per UGC rules",
            "hi": "न्यूनतम 55% के साथ PG + NET / SLET / SET या Ph.D.",
        },
        "age_range": {"en": "21 – 40 years (relaxation as per rules)", "hi": "21 – 40 वर्ष (नियमानुसार छूट)"},
        "exam_mode": {"en": "Written Exam + Interview", "hi": "लिखित परीक्षा + साक्षात्कार"},
        "exam_date": _CHECK_NOTICE,
        "application_end": _CHECK_NOTICE,
        "summary": {
            "en": "College faculty recruitment under the Department of College Education, Rajasthan.",
            "hi": "कॉलेज शिक्षा विभाग, राजस्थान के अंतर्गत सहायक आचार्य पदों की भर्ती।",
        },
        "official_url": "https://rpsc.rajasthan.gov.in/",
        "apply_note": _SSO_APPLY,
    },
    {
        "id": "rssb-cet-grad",
        "board_code": "RSSB",
        "category": "clerical_patwar",
        "name": {
            "en": "Rajasthan CET (Graduation Level)",
            "hi": "राजस्थान CET (स्नातक स्तर)",
        },
        "board": {
            "en": "Rajasthan Staff Selection Board (RSSB)",
            "hi": "राजस्थान कर्मचारी चयन बोर्ड (RSSB)",
        },
        "qualification": {
            "en": "Graduation from a recognized university",
            "hi": "मान्यता प्राप्त विश्वविद्यालय से स्नातक",
        },
        "age_range": {"en": "18 – 40 years (relaxation as per rules)", "hi": "18 – 40 वर्ष (नियमानुसार छूट)"},
        "exam_mode": {"en": "Common Eligibility Written Test", "hi": "समान पात्रता लिखित परीक्षा"},
        "exam_date": _CHECK_NOTICE,
        "application_end": _CHECK_NOTICE,
        "summary": {
            "en": "Mandatory qualifying test for several graduate-level Rajasthan state recruitments (e.g., Junior Accountant, Supervisor, Platoon Commander posts as notified).",
            "hi": "विभिन्न स्नातक स्तरीय राज्य भर्तियों (जैसे कनिष्ठ लेखाकार, पर्यवेक्षक आदि) के लिए सामान्य पात्रता परीक्षा।",
        },
        "official_url": "https://rssb.rajasthan.gov.in/",
        "apply_note": _SSO_APPLY,
    },
    {
        "id": "rssb-cet-12th",
        "board_code": "RSSB",
        "category": "clerical_patwar",
        "name": {
            "en": "Rajasthan CET (Senior Secondary / 12th Level)",
            "hi": "राजस्थान CET (सीनियर सेकेंडरी / 12वीं स्तर)",
        },
        "board": {
            "en": "Rajasthan Staff Selection Board (RSSB)",
            "hi": "राजस्थान कर्मचारी चयन बोर्ड (RSSB)",
        },
        "qualification": {
            "en": "12th Pass (Senior Secondary) from a recognized board",
            "hi": "मान्यता प्राप्त बोर्ड से 12वीं उत्तीर्ण",
        },
        "age_range": {"en": "18 – 40 years (relaxation as per rules)", "hi": "18 – 40 वर्ष (नियमानुसार छूट)"},
        "exam_mode": {"en": "Common Eligibility Written Test", "hi": "समान पात्रता लिखित परीक्षा"},
        "exam_date": _CHECK_NOTICE,
        "application_end": _CHECK_NOTICE,
        "summary": {
            "en": "Common qualifying examination for 12th-level posts such as LDC, Forester, Constable, and Jamadar (as per official notification).",
            "hi": "LDC, वनपाल, कांस्टेबल आदि 12वीं स्तरीय पदों के लिए सामान्य पात्रता परीक्षा।",
        },
        "official_url": "https://rssb.rajasthan.gov.in/",
        "apply_note": _SSO_APPLY,
    },
    {
        "id": "rssb-patwari",
        "board_code": "RSSB",
        "category": "clerical_patwar",
        "name": {
            "en": "Rajasthan Patwari Recruitment",
            "hi": "राजस्थान पटवारी भर्ती",
        },
        "board": {
            "en": "Rajasthan Staff Selection Board (RSSB)",
            "hi": "राजस्थान कर्मचारी चयन बोर्ड (RSSB)",
        },
        "qualification": {
            "en": "Graduation + RS-CIT / equivalent computer certificate",
            "hi": "स्नातक + RS-CIT / समकक्ष कंप्यूटर प्रमाण पत्र",
        },
        "age_range": {"en": "18 – 40 years (relaxation as per rules)", "hi": "18 – 40 वर्ष (नियमानुसार छूट)"},
        "exam_mode": {"en": "Written Objective Exam", "hi": "वस्तुनिष्ठ लिखित परीक्षा"},
        "exam_date": _CHECK_NOTICE,
        "application_end": _CHECK_NOTICE,
        "summary": {
            "en": "Revenue Department recruitment for Patwari posts across Rajasthan districts.",
            "hi": "राजस्व विभाग में राजस्थान के विभिन्न ज़िलों के लिए पटवारी पदों की भर्ती।",
        },
        "official_url": "https://rssb.rajasthan.gov.in/",
        "apply_note": _SSO_APPLY,
    },
    {
        "id": "rssb-vdo",
        "board_code": "RSSB",
        "category": "clerical_patwar",
        "name": {
            "en": "Rajasthan VDO (Gram Vikas Adhikari)",
            "hi": "राजस्थान VDO (ग्राम विकास अधिकारी)",
        },
        "board": {
            "en": "Rajasthan Staff Selection Board (RSSB)",
            "hi": "राजस्थान कर्मचारी चयन बोर्ड (RSSB)",
        },
        "qualification": {
            "en": "Graduation + computer qualification (RS-CIT / O-Level / Diploma)",
            "hi": "स्नातक + कंप्यूटर योग्यता (RS-CIT / O-Level / डिप्लोमा)",
        },
        "age_range": {"en": "18 – 40 years (relaxation as per rules)", "hi": "18 – 40 वर्ष (नियमानुसार छूट)"},
        "exam_mode": {"en": "Written Exam", "hi": "लिखित परीक्षा"},
        "exam_date": _CHECK_NOTICE,
        "application_end": _CHECK_NOTICE,
        "summary": {
            "en": "Village Development Officer recruitment under the Panchayati Raj Department, Rajasthan.",
            "hi": "पंचायती राज विभाग, राजस्थान में ग्राम विकास अधिकारी पदों के लिए भर्ती।",
        },
        "official_url": "https://rssb.rajasthan.gov.in/",
        "apply_note": _SSO_APPLY,
    },
    {
        "id": "rssb-ldc",
        "board_code": "RSSB",
        "category": "clerical_patwar",
        "name": {
            "en": "RSSB Clerk Grade-II / Junior Assistant (LDC)",
            "hi": "RSSB लिपिक ग्रेड-II / कनिष्ठ सहायक (LDC)",
        },
        "board": {
            "en": "Rajasthan Staff Selection Board (RSSB)",
            "hi": "राजस्थान कर्मचारी चयन बोर्ड (RSSB)",
        },
        "qualification": {
            "en": "12th Pass + RS-CIT / equivalent computer certificate (CET qualified as notified)",
            "hi": "12वीं उत्तीर्ण + RS-CIT / समकक्ष कंप्यूटर योग्यता",
        },
        "age_range": {"en": "18 – 40 years (relaxation as per rules)", "hi": "18 – 40 वर्ष (नियमानुसार छूट)"},
        "exam_mode": {"en": "Written Exam + Typing Test", "hi": "लिखित परीक्षा + टाइपिंग टेस्ट"},
        "exam_date": _CHECK_NOTICE,
        "application_end": _CHECK_NOTICE,
        "summary": {
            "en": "Clerical recruitment for Rajasthan Secretariat, RPSC, and subordinate state offices.",
            "hi": "राजस्थान सचिवालय, RPSC एवं अधीनस्थ विभागों में लिपिक ग्रेड-II / कनिष्ठ सहायक भर्ती।",
        },
        "official_url": "https://rssb.rajasthan.gov.in/",
        "apply_note": _SSO_APPLY,
    },
    {
        "id": "rssb-junior-accountant",
        "board_code": "RSSB",
        "category": "clerical_patwar",
        "name": {
            "en": "Junior Accountant & Tehsil Revenue Accountant (TRA)",
            "hi": "कनिष्ठ लेखाकार एवं तहसील राजस्व लेखाकार (TRA)",
        },
        "board": {
            "en": "Rajasthan Staff Selection Board (RSSB)",
            "hi": "राजस्थान कर्मचारी चयन बोर्ड (RSSB)",
        },
        "qualification": {
            "en": "Graduation + RS-CIT / equivalent (or CA/ICWA/CS Inter as notified)",
            "hi": "स्नातक + RS-CIT / समकक्ष कंप्यूटर योग्यता",
        },
        "age_range": {"en": "21 – 40 years (relaxation as per rules)", "hi": "21 – 40 वर्ष (नियमानुसार छूट)"},
        "exam_mode": {"en": "Written Exam (Paper I & II)", "hi": "लिखित परीक्षा (पेपर I एवं II)"},
        "exam_date": _CHECK_NOTICE,
        "application_end": _CHECK_NOTICE,
        "summary": {
            "en": "Accounts cadre recruitment for state government treasuries, departments, and revenue offices.",
            "hi": "राज्य सरकार के कोषागार एवं विभिन्न विभागों में लेखा संवर्ग के पदों की भर्ती।",
        },
        "official_url": "https://rssb.rajasthan.gov.in/",
        "apply_note": _SSO_APPLY,
    },
    {
        "id": "rssb-3rd-grade-teacher",
        "board_code": "RSSB",
        "category": "teaching",
        "name": {
            "en": "Rajasthan 3rd Grade Teacher (Level 1 & Level 2)",
            "hi": "राजस्थान तृतीय श्रेणी शिक्षक (लेवल 1 एवं 2)",
        },
        "board": {
            "en": "Rajasthan Staff Selection Board (RSSB)",
            "hi": "राजस्थान कर्मचारी चयन बोर्ड (RSSB)",
        },
        "qualification": {
            "en": "REET qualified + D.El.Ed. (Level 1) or Graduation + B.Ed./D.El.Ed. (Level 2)",
            "hi": "REET उत्तीर्ण + D.El.Ed. (लेवल 1) या स्नातक + B.Ed. (लेवल 2)",
        },
        "age_range": {"en": "18 – 40 years (relaxation as per rules)", "hi": "18 – 40 वर्ष (नियमानुसार छूट)"},
        "exam_mode": {"en": "Mains Written Exam", "hi": "मुख्य लिखित परीक्षा"},
        "exam_date": _CHECK_NOTICE,
        "application_end": _CHECK_NOTICE,
        "summary": {
            "en": "Primary and upper primary teacher recruitment following REET eligibility qualification.",
            "hi": "REET पात्रता के बाद प्राथमिक एवं उच्च प्राथमिक शिक्षक पदों के लिए मुख्य परीक्षा।",
        },
        "official_url": "https://rssb.rajasthan.gov.in/",
        "apply_note": _SSO_APPLY,
    },
    {
        "id": "rssb-jen",
        "board_code": "RSSB",
        "category": "technical",
        "name": {
            "en": "RSSB Junior Engineer (JEN — Civil / Electrical / Mechanical)",
            "hi": "RSSB कनिष्ठ अभियंता (JEN — सिविल / इलेक्ट्रिकल / मैकेनिकल)",
        },
        "board": {
            "en": "Rajasthan Staff Selection Board (RSSB)",
            "hi": "राजस्थान कर्मचारी चयन बोर्ड (RSSB)",
        },
        "qualification": {
            "en": "Degree or Diploma in relevant Engineering branch",
            "hi": "संबंधित इंजीनियरिंग शाखा में डिग्री या डिप्लोमा",
        },
        "age_range": {"en": "18 – 40 years (relaxation as per rules)", "hi": "18 – 40 वर्ष (नियमानुसार छूट)"},
        "exam_mode": {"en": "Written Objective Exam", "hi": "वस्तुनिष्ठ लिखित परीक्षा"},
        "exam_date": _CHECK_NOTICE,
        "application_end": _CHECK_NOTICE,
        "summary": {
            "en": "Junior Engineer recruitment across PWD, PHED, WRD, and Panchayati Raj departments.",
            "hi": "PWD, PHED, WRD एवं पंचायती राज विभागों में कनिष्ठ अभियंता पदों की भर्ती।",
        },
        "official_url": "https://rssb.rajasthan.gov.in/",
        "apply_note": _SSO_APPLY,
    },
    {
        "id": "rbse-reet",
        "board_code": "RBSE",
        "category": "teaching",
        "name": {
            "en": "REET (Rajasthan Eligibility Examination for Teachers)",
            "hi": "REET (राजस्थान अध्यापक पात्रता परीक्षा)",
        },
        "board": {
            "en": "Board of Secondary Education, Rajasthan (RBSE)",
            "hi": "माध्यमिक शिक्षा बोर्ड, राजस्थान (RBSE)",
        },
        "qualification": {
            "en": "12th + D.El.Ed. (Level 1) or Graduation + B.Ed. (Level 2)",
            "hi": "12वीं + D.El.Ed. (लेवल 1) या स्नातक + B.Ed. (लेवल 2)",
        },
        "age_range": {"en": "No upper age limit (eligibility exam)", "hi": "कोई अधिकतम आयु सीमा नहीं (पात्रता परीक्षा)"},
        "exam_mode": {"en": "Offline Objective Test (OMR)", "hi": "ऑफ़लाइन वस्तुनिष्ठ परीक्षा (OMR)"},
        "exam_date": _CHECK_NOTICE,
        "application_end": _CHECK_NOTICE,
        "summary": {
            "en": "State teacher eligibility test required to apply for Level 1 (Classes 1–5) and Level 2 (Classes 6–8) teacher posts.",
            "hi": "कक्षा 1–5 (लेवल 1) और 6–8 (लेवल 2) शिक्षक भर्ती के लिए राज्य पात्रता परीक्षा।",
        },
        "official_url": "https://rajeduboard.rajasthan.gov.in/",
        "apply_note": {
            "en": "Apply online through RBSE's official REET portal when released.",
            "hi": "विज्ञप्ति जारी होने पर RBSE के आधिकारिक REET पोर्टल से आवेदन करें।",
        },
    },
    {
        "id": "rbse-10th-12th",
        "board_code": "RBSE",
        "category": "board_entrance",
        "name": {
            "en": "RBSE Class 10th & 12th Board Examinations",
            "hi": "RBSE कक्षा 10वीं एवं 12वीं बोर्ड परीक्षाएँ",
        },
        "board": {
            "en": "Board of Secondary Education, Rajasthan (RBSE)",
            "hi": "माध्यमिक शिक्षा बोर्ड, राजस्थान (RBSE)",
        },
        "qualification": {
            "en": "Enrolled regular or private students of Class 10 / 12 in Rajasthan",
            "hi": "राजस्थान में कक्षा 10 / 12 के नियमित अथवा स्वयंपाठी विद्यार्थी",
        },
        "age_range": {"en": "As per RBSE board norms", "hi": "RBSE बोर्ड नियमों के अनुसार"},
        "exam_mode": {"en": "Offline Written Board Exams", "hi": "ऑफ़लाइन लिखित बोर्ड परीक्षाएँ"},
        "exam_date": _CHECK_NOTICE,
        "application_end": _CHECK_NOTICE,
        "summary": {
            "en": "Annual secondary and senior secondary board exams, timetables, and results conducted by RBSE Ajmer.",
            "hi": "माध्यमिक शिक्षा बोर्ड अजमेर द्वारा आयोजित वार्षिक 10वीं एवं 12वीं बोर्ड परीक्षाएँ, टाइम-टेबल व परिणाम।",
        },
        "official_url": "https://rajeduboard.rajasthan.gov.in/",
        "apply_note": {
            "en": "Check exam forms, timetable, and results directly on rajeduboard.rajasthan.gov.in.",
            "hi": "परीक्षा फ़ॉर्म, टाइम-टेबल और परिणाम rajeduboard.rajasthan.gov.in पर देखें।",
        },
    },
    {
        "id": "raj-police-constable",
        "board_code": "POLICE",
        "category": "police_defence",
        "name": {
            "en": "Rajasthan Police Constable Recruitment",
            "hi": "राजस्थान पुलिस कांस्टेबल भर्ती",
        },
        "board": {
            "en": "Rajasthan Police Department",
            "hi": "राजस्थान पुलिस विभाग",
        },
        "qualification": {
            "en": "12th Pass (or 10th for RAC/MBC/Police Telecom as notified) + CET qualification if applicable",
            "hi": "12वीं उत्तीर्ण (RAC/MBC के लिए विज्ञप्ति अनुसार 10वीं)",
        },
        "age_range": {"en": "18 – 23 years (varies by post & category)", "hi": "18 – 23 वर्ष (पद एवं वर्ग अनुसार छूट)"},
        "exam_mode": {"en": "Written Exam + PET/PST", "hi": "लिखित परीक्षा + शारीरिक दक्षता एवं माप-तौल"},
        "exam_date": _CHECK_NOTICE,
        "application_end": _CHECK_NOTICE,
        "summary": {
            "en": "District, RAC, MBC, Telecom, and Driver constable recruitment across Rajasthan Police.",
            "hi": "राजस्थान पुलिस में सामान्य, RAC, MBC, टेलीकॉम व ड्राइवर कांस्टेबल पदों की भर्ती।",
        },
        "official_url": "https://police.rajasthan.gov.in/",
        "apply_note": _SSO_APPLY,
    },
    {
        "id": "rhc-rjs",
        "board_code": "HIGHCOURT",
        "category": "judicial",
        "name": {
            "en": "Rajasthan Judicial Service (RJS — Civil Judge)",
            "hi": "राजस्थान न्यायिक सेवा (RJS — सिविल न्यायाधीश)",
        },
        "board": {
            "en": "Rajasthan High Court, Jodhpur",
            "hi": "राजस्थान उच्च न्यायालय, जोधपुर",
        },
        "qualification": {
            "en": "LL.B. degree from a recognized university",
            "hi": "मान्यता प्राप्त विश्वविद्यालय से विधि स्नातक (LL.B.)",
        },
        "age_range": {"en": "21 – 40 years (relaxation as per rules)", "hi": "21 – 40 वर्ष (नियमानुसार छूट)"},
        "exam_mode": {"en": "Prelims + Mains + Interview", "hi": "प्रारंभिक + मुख्य परीक्षा + साक्षात्कार"},
        "exam_date": _CHECK_NOTICE,
        "application_end": _CHECK_NOTICE,
        "summary": {
            "en": "Judicial officer recruitment for Civil Judge (Junior Division) posts in Rajasthan district courts.",
            "hi": "राजस्थान के अधीनस्थ न्यायालयों में सिविल न्यायाधीश पदों के लिए भर्ती परीक्षा।",
        },
        "official_url": "https://hcraj.nic.in/",
        "apply_note": {
            "en": "Check official recruitment notices and apply via hcraj.nic.in.",
            "hi": "hcraj.nic.in पर आधिकारिक विज्ञप्ति देखें और आवेदन करें।",
        },
    },
    {
        "id": "rhc-ldc",
        "board_code": "HIGHCOURT",
        "category": "judicial",
        "name": {
            "en": "Rajasthan High Court LDC / Junior Judicial Assistant",
            "hi": "राजस्थान हाईकोर्ट LDC / कनिष्ठ न्यायिक सहायक",
        },
        "board": {
            "en": "Rajasthan High Court, Jodhpur",
            "hi": "राजस्थान उच्च न्यायालय, जोधपुर",
        },
        "qualification": {
            "en": "Graduation + basic computer knowledge",
            "hi": "स्नातक + कंप्यूटर का बुनियादी ज्ञान",
        },
        "age_range": {"en": "18 – 40 years (relaxation as per rules)", "hi": "18 – 40 वर्ष (नियमानुसार छूट)"},
        "exam_mode": {"en": "Written Exam + Computer Typing Test", "hi": "लिखित परीक्षा + कंप्यूटर टाइपिंग टेस्ट"},
        "exam_date": _CHECK_NOTICE,
        "application_end": _CHECK_NOTICE,
        "summary": {
            "en": "Recruitment for Clerk Grade-II, Junior Assistant, and Junior Judicial Assistant in High Court and district courts.",
            "hi": "उच्च न्यायालय व ज़िला न्यायालयों में लिपिक एवं कनिष्ठ न्यायिक सहायक पदों की भर्ती।",
        },
        "official_url": "https://hcraj.nic.in/",
        "apply_note": {
            "en": "Apply directly on hcraj.nic.in when recruitment opens.",
            "hi": "भर्ती खुलने पर hcraj.nic.in पर ऑनलाइन आवेदन करें।",
        },
    },
]

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9\-]{1,78}[a-z0-9]$")


def get_all_published_exams() -> List[Dict[str, Any]]:
    """Merge evergreen verified Rajasthan exams with DB-published updates."""
    by_id: Dict[str, Dict[str, Any]] = {}
    for ex in DEFAULT_EXAMS:
        by_id[ex["id"]] = ex
    for ex in db.list_db_exams(status="published"):
        by_id[ex["id"]] = {k: v for k, v in ex.items() if not k.startswith("_")}
    return list(by_id.values())


def validate_exam_payload(data: Dict[str, Any]) -> Tuple[bool, List[str]]:
    errors: List[str] = []
    if not isinstance(data, dict):
        return False, ["Exam payload must be a JSON object."]
    eid = str(data.get("id", "")).strip()
    if not eid or not SLUG_RE.match(eid):
        errors.append("id must be a lowercase slug (letters, digits, hyphens; min 3 chars).")
    name = data.get("name")
    if not isinstance(name, dict) or not (name.get("en") or name.get("hi")):
        errors.append("name must include at least 'en' or 'hi' text.")
    board = data.get("board")
    if not isinstance(board, dict) or not (board.get("en") or board.get("hi")):
        errors.append("board must include at least 'en' or 'hi' text.")
    return len(errors) == 0, errors
