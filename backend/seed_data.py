"""Seed data script to populate the case database."""

import urllib.request
import json
import sys

# Sample legal cases
cases = [
    {
        "case_name": "Kharak Singh v. Union of India",
        "citation": "AIR 1962 SC 1287",
        "court": "Supreme Court of India",
        "year": 1962,
        "judges": ["B.P. Sinha CJ", "P.B. Gajendragadkar", "K. Subba Rao", "J.M. Shelat", "N. Rajagopala Ayyangar"],
        "facts": "The case concerned the right to privacy in the context of police surveillance and domicile visits.",
        "ratio_decidendi": "The right to privacy is not a fundamental right under Article 21 of the Indian Constitution.",
        "judgment_text": "The Supreme Court held that the right to privacy is not explicitly guaranteed in the Indian Constitution and therefore is not a fundamental right. However, the court acknowledged that certain aspects of personal liberty are protected.",
        "doctrine": "Right to Privacy - Not a Fundamental Right",
        "jurisdiction": "India"
    },
    {
        "case_name": "Justice K.S. Puttaswamy v. Union of India",
        "citation": "(2017) 10 SCC 1",
        "court": "Supreme Court of India",
        "year": 2017,
        "judges": ["Dipak Misra CJ", "A.K. Sikri", "S.A. Bobde", "N.V. Ramana", "A.M. Khanwilkar", "D.Y. Chandrachud", "Indu Malhotra", "R.F. Nariman"],
        "facts": "The case challenged the constitutionality of the Aadhaar scheme on grounds of privacy violation.",
        "ratio_decidendi": "The right to privacy is a fundamental right under Article 21 of the Indian Constitution. It is intrinsic to dignity and personal autonomy.",
        "judgment_text": "The Supreme Court unanimously held that privacy is a fundamental right, protected under Part III of the Indian Constitution. This landmark judgment reversed the earlier ruling in Kharak Singh v. Union of India.",
        "doctrine": "Right to Privacy - Fundamental Right",
        "jurisdiction": "India"
    },
    {
        "case_name": "Roe v. Wade",
        "citation": "410 U.S. 113 (1973)",
        "court": "U.S. Supreme Court",
        "year": 1973,
        "judges": ["Harry Blackmun", "Warren Burger", "William Douglas", "William Rehnquist", "Potter Stewart", "Thurgood Marshall", "Lewis Powell", "John Harlan"],
        "facts": "The case concerned a Texas law that prohibited abortion except to save the life of the mother.",
        "ratio_decidendi": "The right to privacy under the Due Process Clause of the Fourteenth Amendment protects a woman's right to choose whether to have an abortion.",
        "judgment_text": "The Supreme Court held that the Due Process Clause of the Fourteenth Amendment provides a fundamental right to privacy that protects a woman's right to choose abortion.",
        "doctrine": "Right to Privacy - Reproductive Rights",
        "jurisdiction": "US"
    },
    {
        "case_name": "Dobbs v. Jackson Women's Health Organization",
        "citation": "597 U.S. ___ (2022)",
        "court": "U.S. Supreme Court",
        "year": 2022,
        "judges": ["John Roberts", "Clarence Thomas", "Samuel Alito", "Neil Gorsuch", "Brett Kavanaugh", "Amy Coney Barrett"],
        "facts": "The case concerned a Mississippi law that banned most abortions after 15 weeks of pregnancy.",
        "ratio_decidendi": "The Constitution does not confer a right to abortion. Roe v. Wade and Planned Parenthood v. Casey are overruled.",
        "judgment_text": "The Supreme Court held that the Constitution does not confer a right to abortion, returning the authority to regulate or prohibit abortion to the people and their elected representatives.",
        "doctrine": "Abortion - Not a Constitutional Right",
        "jurisdiction": "US"
    },
    {
        "case_name": "M v. Home Office",
        "citation": "[1994] 1 AC 377",
        "court": "House of Lords (UK)",
        "year": 1994,
        "judges": ["Lord Keith", "Lord Bridge", "Lord Ackner", "Lord Browne-Wilkinson", "Lord Lloyd"],
        "facts": "The case concerned the extradition of a suspected murderer to the USA and whether the UK courts could grant injunctive relief against the Crown.",
        "ratio_decidendi": "The courts have jurisdiction to grant injunctive relief against the Crown to prevent the violation of fundamental rights.",
        "judgment_text": "The House of Lords held that the courts have power to grant interim relief against the Crown in cases involving fundamental rights.",
        "doctrine": "Injunctive Relief against Crown",
        "jurisdiction": "UK"
    },
    {
        "case_name": "Anns v. Merton London Borough Council",
        "citation": "[1978] AC 728",
        "court": "House of Lords (UK)",
        "year": 1978,
        "judges": ["Lord Wilberforce", "Lord Simon", "Lord Kilmurry", "Lord Russell", "Lord Salmon"],
        "facts": "The case concerned the liability of a local authority for negligent building inspection.",
        "ratio_decidendi": "A local authority owes a duty of care in negligence when it exercises its statutory powers in a manner that causes loss to individuals.",
        "judgment_text": "The House of Lords established the two-stage test for negligence in statutory duty cases.",
        "doctrine": "Negligence - Local Authority Liability",
        "jurisdiction": "UK"
    }
]

# Add cases to database
base_url = "http://localhost:8000/api/cases"

for case in cases:
    data = json.dumps(case).encode('utf-8')
    req = urllib.request.Request(base_url, data=data, headers={'Content-Type': 'application/json'})
    try:
        response = urllib.request.urlopen(req)
        print("[OK] Added: " + case['case_name'])
    except urllib.error.HTTPError as e:
        print("[FAIL] Failed: " + case['case_name'])

# Get all cases
req = urllib.request.Request(base_url)
response = urllib.request.urlopen(req)
cases_list = json.loads(response.read().decode('utf-8'))
print("\nTotal cases in database: " + str(len(cases_list)))
