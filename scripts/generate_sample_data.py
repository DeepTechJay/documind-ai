"""
generate_sample_data.py — creates ALL the fake data this project uses.

Run:   python -m scripts.generate_sample_data

It creates:
    data/samples/    -> 9 realistic business documents (PDFs + 1 "scanned" image)
                        used for RAG, extraction, OCR and the live demo
    data/training/documents.csv
                     -> 600 short labelled texts (invoice / contract / resume / policy)
                        used to train the machine-learning classifier (app/classifier.py)

All companies and people are invented. The output is already committed to Git,
so you only need to run this if you want to re-create or change the data.
"""

import csv
import random
from pathlib import Path

from fpdf import FPDF
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "data" / "samples"
TRAINING = ROOT / "data" / "training"

OUR_COMPANY = "Sunrise Retail Pvt. Ltd., Pune"

# ---------------------------------------------------------------
# Part 1: Sample documents (long, realistic)
# ---------------------------------------------------------------

SAMPLE_DOCS = {
    "invoice_abc_traders.pdf": f"""TAX INVOICE

ABC Traders
14 MG Road, Mumbai 400001 | GSTIN 27ABCDE1234F1Z5

Invoice Number: INV-2026-001
Invoice Date: 05 January 2026
Due Date: 04 February 2026
Bill To: {OUR_COMPANY}

Item                              Qty    Rate (INR)    Amount (INR)
Office chairs (ergonomic)          10        3,000          30,000
Office desks                        3        5,000          15,000

Subtotal: INR 45,000
GST (18%): INR 8,100
Total Amount Due: INR 53,100

Payment Status: UNPAID
Payment terms: Net 30 days. Late payments attract 1.5% interest per month.
Bank: HDFC Bank, A/C 50100234567, IFSC HDFC0000123""",

    "invoice_xyz_logistics.pdf": f"""TAX INVOICE

XYZ Logistics
Plot 7, MIDC Chakan, Pune 410501 | GSTIN 27XYZLO9876K1Z2

Invoice Number: XYZ-INV-0142
Invoice Date: 15 January 2026
Due Date: 14 February 2026
Bill To: {OUR_COMPANY}

Description                                   Amount (INR)
Monthly goods transport - January 2026          1,20,000
Warehousing charges - January 2026                 36,780

Subtotal: INR 1,56,780
GST (18%): INR 28,220
Total Amount Due: INR 1,85,000

Payment Status: UNPAID
As per Service Agreement dated 01 April 2025. Payment within 30 days of delivery.""",

    "invoice_cloudnet.pdf": f"""INVOICE

CloudNet Solutions
Level 3, Cyber Towers, Hyderabad 500081

Invoice Number: CN-2026-077
Invoice Date: 01 February 2026
Due Date: 15 February 2026
Bill To: {OUR_COMPANY}

Description                                   Amount (INR)
DocuCloud SaaS subscription - February 2026       10,593

Subtotal: INR 10,593
GST (18%): INR 1,907
Total Amount Due: INR 12,500

Payment Status: PAID (paid on 10 February 2026 via NEFT)""",

    "contract_xyz_logistics.pdf": f"""SERVICE AGREEMENT

This Service Agreement is made on 01 April 2025 between
{OUR_COMPANY} ("Client") and XYZ Logistics, Pune ("Service Provider").

1. SERVICES
The Service Provider will transport goods from the Client's warehouse to its 12 retail stores
every week, and provide warehousing space of 5,000 square feet.

2. TERM
This Agreement starts on 01 April 2025 and ends on 31 March 2027 (24 months).

3. FEES AND PAYMENT
The Client will pay a monthly transport fee of INR 1,20,000 plus warehousing charges
as per actual usage. Payment is due within 30 days of each monthly invoice.

4. LATE DELIVERY PENALTY
If a delivery is late by more than 48 hours, the Service Provider will pay a penalty of
2% of that month's transport fee for every week of delay, up to a maximum of 10%.

5. TERMINATION
Either party may terminate this Agreement by giving 60 days written notice.
The Client may terminate immediately if the Service Provider misses 3 deliveries in a month.

6. CONFIDENTIALITY
Both parties will keep business information confidential during the Agreement and for
2 years after it ends.

7. GOVERNING LAW
This Agreement is governed by the laws of India. Courts in Pune have jurisdiction.

Signed: Anil Mehta (Director, Sunrise Retail)    Signed: Rohit Kulkarni (CEO, XYZ Logistics)""",

    "contract_cloudnet_saas.pdf": f"""SOFTWARE SUBSCRIPTION AGREEMENT

This Agreement is made on 01 January 2026 between CloudNet Solutions, Hyderabad ("Provider")
and {OUR_COMPANY} ("Customer").

1. SUBSCRIPTION
The Provider grants the Customer access to the DocuCloud document storage software
for up to 50 users.

2. TERM AND RENEWAL
The subscription runs for 12 months from 01 January 2026 to 31 December 2026.
It renews automatically for another 12 months unless cancelled.

3. FEES
The fee is INR 12,500 per month including GST, billed monthly in advance.
Fees may increase by up to 8% at renewal.

4. SERVICE LEVEL (SLA)
The Provider guarantees 99.5% monthly uptime. For each 0.5% below this, the Customer
gets a 5% credit on that month's fee.

5. DATA PROTECTION
Customer data is stored in India and is encrypted. The Provider will delete all
Customer data within 30 days after the Agreement ends.

6. TERMINATION
The Customer may cancel by giving 30 days written notice before the renewal date.

7. GOVERNING LAW
Laws of India. Courts in Hyderabad have jurisdiction.""",

    "resume_priya_sharma.pdf": """PRIYA SHARMA
Data Analyst | Pune | priya.sharma@example.com | +91 98765 43210

SUMMARY
Data analyst with 3 years of experience turning sales and operations data into
clear dashboards and decisions.

SKILLS
Python, SQL, Pandas, Power BI, Excel, Scikit-learn, Statistics, PostgreSQL

EXPERIENCE
Data Analyst - Sunrise Retail Pvt. Ltd., Pune (June 2023 - Present)
- Built a Power BI sales dashboard used by 12 store managers.
- Automated weekly inventory reports with Python, saving 6 hours per week.

Junior Analyst - Kiran Finance, Mumbai (July 2022 - May 2023)
- Cleaned and analysed loan data using SQL and Excel.

EDUCATION
B.Tech in Computer Science, Pune University, 2022 (CGPA 8.4)

CERTIFICATIONS
Google Data Analytics Certificate (2023)""",

    "policy_leave.pdf": """SUNRISE RETAIL PVT. LTD. - EMPLOYEE LEAVE POLICY
Effective from: 01 January 2026 | Applies to: all full-time employees

1. ANNUAL LEAVE
Employees get 24 days of paid annual leave per calendar year.
Up to 10 unused days can be carried forward to the next year. Extra days lapse.

2. SICK LEAVE
Employees get 12 days of paid sick leave per year. A doctor's certificate is needed
for sick leave longer than 2 days in a row.

3. MATERNITY AND PATERNITY LEAVE
Maternity leave: 26 weeks paid. Paternity leave: 2 weeks paid.

4. HOW TO APPLY
Apply on the HR portal at least 7 days before planned leave.
Your reporting manager must approve the request.

5. PUBLIC HOLIDAYS
The company follows 10 public holidays a year, published by HR every December.""",

    "policy_expense.pdf": """SUNRISE RETAIL PVT. LTD. - EXPENSE REIMBURSEMENT POLICY
Effective from: 01 April 2025

1. PURPOSE
This policy explains how employees get money back for business expenses.

2. SUBMISSION
Submit claims on the finance portal within 30 days of the expense, with original receipts.
Claims submitted after 30 days will not be reimbursed.

3. LIMITS
- Travel by train or bus: actual cost.
- Flights: economy class only, booked at least 7 days in advance.
- Hotel: up to INR 4,000 per night in metro cities, INR 2,500 elsewhere.
- Meals during travel: up to INR 800 per day.

4. APPROVALS
Claims up to INR 25,000 are approved by the reporting manager.
Claims above INR 25,000 also need approval from the Finance Head.

5. PAYMENT
Approved claims are paid with the next monthly salary.""",
}

# A "scanned" invoice: saved as an image, so its text can only be read with OCR.
SCANNED_INVOICE = f"""INVOICE

GreenLeaf Stationery
22 FC Road, Pune 411004

Invoice Number: GL-5521
Invoice Date: 20 January 2026
Due Date: 05 February 2026
Bill To: {OUR_COMPANY}

A4 paper boxes (50)          INR 6,000
Printer cartridges (4)       INR 1,118.64
Subtotal                     INR 7,118.64
GST 18%                      INR 1,281.36

Total Amount Due: INR 8,400 (incl. GST)
Payment Status: UNPAID"""


def make_pdf(path: Path, text: str) -> None:
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Courier", size=9)  # fixed-width font keeps tables aligned
    for line in text.splitlines():
        pdf.multi_cell(0, 5, line or " ", new_x="LMARGIN", new_y="NEXT")
    pdf.output(str(path))


def make_scanned_image(path: Path, text: str) -> None:
    font = ImageFont.load_default(size=26)
    lines = text.splitlines()
    img = Image.new("RGB", (900, 60 + 38 * len(lines)), "white")
    draw = ImageDraw.Draw(img)
    for i, line in enumerate(lines):
        draw.text((40, 30 + 38 * i), line, fill=(20, 20, 20), font=font)
    img = img.rotate(0.7, expand=True, fillcolor="white")  # slightly crooked, like a real scan
    img.save(path)


# ---------------------------------------------------------------
# Part 2: Training dataset (many short, varied texts)
# ---------------------------------------------------------------

VENDORS = ["ABC Traders", "Metro Supplies", "Om Electricals", "BlueSky IT", "Fresh Foods Co",
           "Prime Packaging", "Shakti Steels", "Nova Printers", "Urban Movers", "Delta Pharma"]
PEOPLE = ["Rahul Verma", "Sneha Patil", "Amit Joshi", "Neha Gupta", "Vikram Rao",
          "Pooja Nair", "Arjun Singh", "Kavya Iyer", "Rohan Das", "Meera Shah"]
ITEMS = ["laptops", "printer paper", "office chairs", "cleaning services", "steel rods",
         "packaging boxes", "software licences", "transport services", "LED lights", "medicines"]
ROLES = ["Software Engineer", "Data Analyst", "Accountant", "HR Executive", "Sales Manager",
         "Python Developer", "Marketing Executive", "Business Analyst"]
SKILLS = ["Python", "SQL", "Excel", "Java", "Tally", "Power BI", "Communication", "React",
          "Machine Learning", "Negotiation", "AWS", "Recruitment"]
TOPICS = ["leave", "travel", "work from home", "expense reimbursement", "code of conduct",
          "data privacy", "IT security", "overtime", "dress code", "anti-harassment"]


def r_amount() -> str:
    return f"{random.randint(2, 900) * 500:,}"


def invoice_text() -> str:
    v, item = random.choice(VENDORS), random.choice(ITEMS)
    options = [
        f"Invoice No. {random.randint(100, 9999)} from {v}. Supply of {item}. Amount due: INR {r_amount()}. Due date: {random.randint(1, 28)} March.",
        f"TAX INVOICE. {v}. Bill to: Sunrise Retail. {item.title()} - total INR {r_amount()} including GST. Pay within 30 days.",
        f"{v} invoice for {item}. Subtotal {r_amount()}, GST 18%, grand total payable INR {r_amount()}. Bank details attached.",
        f"Please pay INR {r_amount()} for {item} delivered last month. Invoice reference {v[:3].upper()}-{random.randint(10, 999)}.",
        f"Bill for {item}: quantity {random.randint(1, 50)}, rate {random.randint(100, 9000)}, amount payable {r_amount()}. Payment status unpaid.",
        f"Payment reminder: invoice {random.randint(1000, 9999)} from {v} for {item} is overdue. Balance due INR {r_amount()}.",
    ]
    return random.choice(options)


def contract_text() -> str:
    a, b = random.sample(VENDORS, 2)
    months = random.choice([6, 12, 24, 36])
    options = [
        f"This Agreement is made between {a} and {b}. {b} will provide {random.choice(ITEMS)} for {months} months. Either party may terminate with {random.choice([30, 60, 90])} days notice.",
        f"SERVICE AGREEMENT. The Service Provider shall deliver {random.choice(ITEMS)}. The Client shall pay INR {r_amount()} per month. Governed by the laws of India.",
        f"Non-disclosure agreement between {a} and {b}. Both parties agree to keep confidential information secret for {random.choice([2, 3, 5])} years.",
        f"This contract starts on 1 April and runs for {months} months. Termination clause: written notice required. Disputes settled by arbitration in Pune.",
        f"Lease agreement: {a} rents office space to {b} at INR {r_amount()} per month for {months} months. Security deposit refundable.",
        "The parties hereby agree to the terms and conditions below. Liability is limited. This agreement renews automatically unless cancelled.",
    ]
    return random.choice(options)


def resume_text() -> str:
    p, role = random.choice(PEOPLE), random.choice(ROLES)
    skills = ", ".join(random.sample(SKILLS, 4))
    years = random.randint(0, 12)
    options = [
        f"{p}. {role}. {years} years of experience. Skills: {skills}. B.Tech Computer Science.",
        f"Curriculum Vitae - {p}. Objective: seeking a {role} role. Key skills: {skills}.",
        f"{p} | {role} | Email: {p.split()[0].lower()}@example.com. Experience: worked at {random.choice(VENDORS)} for {years} years. Education: MBA.",
        f"Professional summary: {role} with {years} years experience in {skills}. Certifications and projects listed below.",
        f"RESUME. Name: {p}. Education: B.Com. Work history: {role} at {random.choice(VENDORS)}. Hobbies: reading, cricket.",
        f"Fresher with internship as {role}. Skills include {skills}. Looking for full-time opportunities.",
    ]
    return random.choice(options)


def policy_text() -> str:
    t = random.choice(TOPICS)
    options = [
        f"{t.title()} policy. This policy applies to all employees from 1 January. Employees must follow the rules below.",
        f"Company policy on {t}: employees must get approval from their reporting manager. Violations may lead to disciplinary action.",
        f"Purpose: this document explains the {t} rules for all staff. Scope: full-time and contract employees.",
        f"{t.title()} guidelines. Employees are entitled to {random.randint(2, 30)} days per year. HR will review this policy annually.",
        f"All staff must comply with the {t} policy. Managers are responsible for making sure their teams follow it.",
        f"Effective immediately, the following {t} rules apply. Questions should be sent to the HR department.",
    ]
    return random.choice(options)


def add_noise(text: str) -> str:
    """Make the data a bit messy, like real life."""
    if random.random() < 0.15:
        text = text.lower()
    if random.random() < 0.10:
        text = text.replace("e", "3", 1)  # a small typo
    return text


def main() -> None:
    random.seed(42)  # same "random" data every time
    SAMPLES.mkdir(parents=True, exist_ok=True)
    TRAINING.mkdir(parents=True, exist_ok=True)

    for name, text in SAMPLE_DOCS.items():
        make_pdf(SAMPLES / name, text)
    make_scanned_image(SAMPLES / "scanned_invoice_greenleaf.png", SCANNED_INVOICE)
    print(f"✅ {len(SAMPLE_DOCS) + 1} sample documents -> {SAMPLES}")

    makers = {"invoice": invoice_text, "contract": contract_text,
              "resume": resume_text, "policy": policy_text}
    rows = [(add_noise(make()), label) for label, make in makers.items() for _ in range(150)]
    random.shuffle(rows)
    with open(TRAINING / "documents.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["text", "label"])
        writer.writerows(rows)
    print(f"✅ {len(rows)} training examples -> {TRAINING / 'documents.csv'}")


if __name__ == "__main__":
    main()
