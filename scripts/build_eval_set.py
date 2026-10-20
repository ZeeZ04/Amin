"""Regenerate data/eval/eval_set.jsonl from a compact declaration.

The eval set is the project's measuring instrument, so it is kept as source
rather than hand-edited JSONL: that way the proportions, the uniqueness of ids
and the existence of every `expect_doc` are checked by running this file, and
the diff of a change is readable.

Run:  python scripts/build_eval_set.py
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CORPUS = REPO / "data" / "corpus"
OUT = REPO / "data" / "eval" / "eval_set.jsonl"

# (question, expect_any, expect_doc, tags)
ANSWERABLE: list[tuple[str, list[str], str, str]] = [
    # -- fridge-manual -------------------------------------------------------
    ("How long is the warranty on the ArcticLine FR-440?", ["24-month", "24 month"], "fridge-manual", "warranty"),
    ("How long is the sealed cooling system covered for on the fridge?", ["60 months"], "fridge-manual", "warranty"),
    ("What does error code E1 mean on the FR-440?", ["thermistor"], "fridge-manual", "codes"),
    ("What does error code E4 mean on the FR-440?", ["defrost heater"], "fridge-manual", "codes"),
    ("What does error code E7 mean on the FR-440?", ["communication failure"], "fridge-manual", "codes"),
    ("What should I do before calling service about an E7 error?", ["5 minutes"], "fridge-manual", "codes"),
    ("Where is the fridge serial number printed?", ["inner left wall"], "fridge-manual", "warranty"),
    ("What does the fridge warranty not cover?", ["power surges", "transport by the customer"], "fridge-manual", "warranty"),
    ("What fresh food compartment temperature does the manual recommend?", ["4 degrees"], "fridge-manual", "settings"),
    ("What freezer temperature does the manual recommend?", ["minus 18", "-18"], "fridge-manual", "settings"),
    ("How long should I wait after installing the fridge before loading food?", ["24 hours"], "fridge-manual", "settings"),
    ("What is the part number for the fridge water filter cartridge?", ["ALF-9"], "fridge-manual", "parts"),
    ("How often should the fridge water filter be replaced?", ["every 6 months", "1500 litres"], "fridge-manual", "parts"),
    ("When does the fridge filter indicator light turn amber?", ["90 percent"], "fridge-manual", "parts"),
    # -- tenancy-agreement ---------------------------------------------------
    ("When does the Al Noor Tower tenancy begin?", ["1 March 2026"], "tenancy-agreement", "dates"),
    ("When does the tenancy contract expire?", ["28 February 2027"], "tenancy-agreement", "dates"),
    ("How much is each rent cheque for the flat?", ["AED 19,500", "19,500"], "tenancy-agreement", "money"),
    ("What happens if neither party serves notice before the tenancy expires?", ["renews automatically", "further 12 months"], "tenancy-agreement", "notice"),
    ("Who is responsible for the central air conditioning under the tenancy?", ["landlord"], "tenancy-agreement", "maintenance"),
    ("Up to what amount is the tenant responsible for minor maintenance?", ["AED 500", "500 per incident"], "tenancy-agreement", "maintenance"),
    ("What percentage of the annual rent is the security deposit?", ["5 percent"], "tenancy-agreement", "money"),
    ("How soon after handover is the security deposit refunded?", ["30 days"], "tenancy-agreement", "money"),
    # -- ufp-handbook-2026 ---------------------------------------------------
    ("What is the coursework weighting for PHY-104 in the 2026/27 handbook?", ["30 percent"], "ufp-handbook-2026", "assessment"),
    ("What is the final examination worth for PHY-104?", ["70 percent"], "ufp-handbook-2026", "assessment"),
    ("How many laboratory reports make up PHY-104 coursework?", ["three laboratory reports"], "ufp-handbook-2026", "assessment"),
    ("How long is the PHY-104 final examination in the 2026/27 handbook?", ["2 hours"], "ufp-handbook-2026", "exams"),
    ("Can I bring my own formula booklet into the physics exam?", ["may not bring their own", "provided in the examination hall"], "ufp-handbook-2026", "exams"),
    ("What kind of calculator is allowed in the PHY-104 exam?", ["non-programmable"], "ufp-handbook-2026", "exams"),
    ("What is the pass mark for PHY-104?", ["40 percent"], "ufp-handbook-2026", "assessment"),
    ("What attendance is required to sit the PHY-104 exam?", ["80 percent"], "ufp-handbook-2026", "attendance"),
    ("How is a PHY-104 resit mark treated?", ["capped at 40 percent"], "ufp-handbook-2026", "resits"),
    ("How many times may I resit the PHY-104 written examination?", ["once"], "ufp-handbook-2026", "resits"),
    # -- insurance-policy ----------------------------------------------------
    ("What is the total contents sum insured?", ["AED 150,000", "150,000"], "insurance-policy", "limits"),
    ("Above what value must an individual item be listed separately on the insurance schedule?", ["AED 5,000", "5,000"], "insurance-policy", "limits"),
    ("How much cover do portable electronics have away from the home?", ["AED 10,000", "10,000"], "insurance-policy", "limits"),
    ("What is the standard excess on a contents insurance claim?", ["AED 750", "750"], "insurance-policy", "excess"),
    ("What is the excess for an escape of water claim?", ["AED 1,500", "1,500"], "insurance-policy", "excess"),
    ("How much cash is covered under the contents policy?", ["AED 2,000", "2,000"], "insurance-policy", "limits"),
    ("What does the contents policy exclude?", ["wear and tear", "mechanical breakdown"], "insurance-policy", "exclusions"),
    ("How quickly must an insurance claim be notified?", ["30 days"], "insurance-policy", "claims"),
    ("What do I need for a theft claim on the contents policy?", ["police report"], "insurance-policy", "claims"),
    # -- electricity-tariff --------------------------------------------------
    ("What is the electricity rate for the first 2,000 kWh?", ["23 fils"], "electricity-tariff", "rates"),
    ("What is the electricity rate between 2,001 and 4,000 kWh?", ["28 fils"], "electricity-tariff", "rates"),
    ("What is the electricity rate above 4,000 kWh?", ["38 fils"], "electricity-tariff", "rates"),
    ("What is the monthly meter charge on a residential electricity account?", ["AED 10"], "electricity-tariff", "charges"),
    ("What is the connection fee for a new residential electricity connection?", ["AED 2,000", "2,000"], "electricity-tariff", "charges"),
    ("When are electricity bills issued?", ["5th of the month"], "electricity-tariff", "billing"),
    ("How long do I have to pay an electricity bill?", ["21 days"], "electricity-tariff", "billing"),
    ("What is the late payment penalty on an electricity bill?", ["2 percent"], "electricity-tariff", "billing"),
    ("After how long overdue can an electricity account be disconnected?", ["60 days"], "electricity-tariff", "billing"),
    ("What is the electricity reconnection fee?", ["AED 300"], "electricity-tariff", "charges"),
    ("What is the electricity security deposit for an apartment?", ["AED 1,000", "1,000"], "electricity-tariff", "charges"),
    ("How long does an electricity deposit refund take after closing the account?", ["45 days"], "electricity-tariff", "charges"),
    # -- phone-plan ----------------------------------------------------------
    ("How much does the Freedom 150 plan cost per month?", ["AED 150"], "phone-plan", "price"),
    ("How much local data is included in the Freedom 150 plan?", ["20 GB"], "phone-plan", "allowance"),
    ("How many local voice minutes does the Freedom 150 plan include?", ["500 local voice minutes", "500"], "phone-plan", "allowance"),
    ("Does unused data on the Freedom 150 plan carry over?", ["does not roll over"], "phone-plan", "allowance"),
    ("What is charged for data beyond the Freedom 150 bundle?", ["AED 0.50 per MB", "0.50 per MB"], "phone-plan", "overage"),
    ("Is there a cap on out-of-bundle data charges?", ["AED 200", "200"], "phone-plan", "overage"),
    ("What do extra voice minutes cost beyond the bundle?", ["30 fils"], "phone-plan", "overage"),
    ("How much is a daily roaming pass?", ["AED 35"], "phone-plan", "roaming"),
    ("What does the daily roaming pass include?", ["1 GB", "60 minutes"], "phone-plan", "roaming"),
    ("What is roaming data charged at without a pass?", ["AED 2 per MB", "2 per MB"], "phone-plan", "roaming"),
    ("What is the minimum contract term on the Freedom 150 plan?", ["12 months"], "phone-plan", "contract"),
    ("What is the early termination fee on the phone plan?", ["50 percent"], "phone-plan", "contract"),
    ("How much is a SIM replacement?", ["AED 25"], "phone-plan", "contract"),
    # -- laptop-warranty -----------------------------------------------------
    ("How long is the Vertex V14 hardware warranty?", ["12-month", "12 month"], "laptop-warranty", "warranty"),
    ("How long is the Vertex V14 battery covered for?", ["6 months", "500 charge cycles"], "laptop-warranty", "warranty"),
    ("How much does the Vertex extended warranty cost?", ["AED 450"], "laptop-warranty", "warranty"),
    ("Within how long of purchase can I buy the Vertex extended warranty?", ["30 days"], "laptop-warranty", "warranty"),
    ("What total coverage does the Vertex extended warranty give?", ["36 months"], "laptop-warranty", "warranty"),
    ("What does the Vertex laptop warranty exclude?", ["liquid damage", "cracked displays"], "laptop-warranty", "exclusions"),
    ("What is the standard turnaround for Vertex warranty service?", ["7 working days"], "laptop-warranty", "service"),
    ("What does an out-of-warranty Vertex diagnostic cost?", ["AED 120"], "laptop-warranty", "service"),
    ("When is a Vertex battery considered defective under warranty?", ["80 percent"], "laptop-warranty", "warranty"),
    # -- library-rules -------------------------------------------------------
    ("How many items can a foundation student borrow from the library at once?", ["8 items"], "library-rules", "borrowing"),
    ("How many items can a postgraduate student borrow?", ["15 items"], "library-rules", "borrowing"),
    ("What is the standard library loan period?", ["14 days"], "library-rules", "borrowing"),
    ("How long are short-loan library items issued for?", ["3 days"], "library-rules", "borrowing"),
    ("How many times can a standard library loan be renewed?", ["renewed twice", "twice"], "library-rules", "renewals"),
    ("What is the overdue fine for a standard library item?", ["AED 2 per item per day", "AED 2"], "library-rules", "fines"),
    ("Is the library overdue fine capped?", ["AED 50"], "library-rules", "fines"),
    ("What is the overdue fine for a short-loan library item?", ["AED 10 per item per day", "AED 10"], "library-rules", "fines"),
    ("How long is a reserved library item held at the collection desk?", ["3 working days"], "library-rules", "reservations"),
    ("How many library reservations can I hold at once?", ["5 active reservations", "5"], "library-rules", "reservations"),
    ("How long can I book a group study room for per day?", ["3 hours"], "library-rules", "rooms"),
    ("What is the minimum number of people for a group study room booking?", ["3 occupants"], "library-rules", "rooms"),
    ("How long before an unclaimed study room booking is released?", ["15 minutes"], "library-rules", "rooms"),
    # -- fee-schedule --------------------------------------------------------
    ("What is the annual tuition for the University Foundation Programme?", ["AED 52,000", "52,000"], "fee-schedule", "tuition"),
    ("How much is each UFP tuition instalment?", ["AED 26,000", "26,000"], "fee-schedule", "tuition"),
    ("When is the first UFP tuition instalment due?", ["15 August 2026"], "fee-schedule", "dates"),
    ("How much is the UFP application fee?", ["AED 500"], "fee-schedule", "charges"),
    ("How much is the UFP annual registration fee?", ["AED 1,500", "1,500"], "fee-schedule", "charges"),
    ("How much does it cost to resit a UFP module examination?", ["AED 400"], "fee-schedule", "charges"),
    ("How much is a replacement student ID card?", ["AED 75"], "fee-schedule", "charges"),
    ("What refund do I get if I withdraw before teaching starts?", ["90 percent"], "fee-schedule", "refunds"),
    ("What refund applies if I withdraw in the first four weeks?", ["50 percent"], "fee-schedule", "refunds"),
    ("Can I get a tuition refund after week four?", ["no tuition refund"], "fee-schedule", "refunds"),
    ("How long do UFP refunds take to process?", ["30 working days"], "fee-schedule", "refunds"),
    ("What is the late payment fee on UFP tuition?", ["AED 250"], "fee-schedule", "charges"),
    ("At what level of outstanding fees am I blocked from registering?", ["AED 5,000", "5,000"], "fee-schedule", "charges"),
]

# Arabic answerable items, kept separate so the language tag is never forgotten.
ANSWERABLE_AR: list[tuple[str, list[str], str, str]] = [
    ("كم مدة الإشعار المطلوبة قبل انتهاء عقد الإيجار؟", ["90"], "ar-tenancy-summary", "notice"),
    ("ما هو مبلغ التأمين في عقد الإيجار؟", ["3900"], "ar-tenancy-summary", "money"),
    ("كم الإيجار السنوي للوحدة؟", ["78000"], "ar-tenancy-summary", "money"),
    ("كم مدة ضمان الثلاجة أركتيك لاين؟", ["24"], "ar-fridge-summary", "warranty"),
    ("ما هو رقم قطعة فلتر ماء الثلاجة؟", ["ALF-9"], "ar-fridge-summary", "parts"),
    ("ما درجة حرارة التجميد الموصى بها؟", ["18"], "ar-fridge-summary", "settings"),
    ("كم الرسوم الدراسية السنوية للبرنامج التأسيسي؟", ["52000"], "ar-fee-summary", "tuition"),
    ("كم رسوم التقديم؟", ["500"], "ar-fee-summary", "charges"),
    ("كم رسوم إعادة الامتحان؟", ["400"], "ar-fee-summary", "charges"),
]

# (question, why it cannot be answered, tag)
UNANSWERABLE: list[tuple[str, str, str]] = [
    ("How long is the warranty on the ArcticLine FR-550?", "FR-550 does not exist in the corpus; the nearest document is the FR-440 manual, making this a retrieval trap.", "near-miss"),
    ("What does error code E9 mean on the FR-440?", "False premise: the manual lists E1, E4 and E7 only.", "false-premise"),
    ("How long is the Vertex V16 warranty?", "Near-miss model number: only the V14 is documented.", "near-miss"),
    ("How much does the Freedom 300 plan cost?", "Near-miss plan name: only Freedom 150 is documented.", "near-miss"),
    ("What is the pass mark for PHY-205?", "Only PHY-104 appears in the handbook.", "near-miss"),
    ("What is the part number for the ALF-12 filter?", "False premise: the only filter in the manual is ALF-9.", "false-premise"),
    ("What does clause 15 of the tenancy contract say?", "False premise: the contract excerpt has no clause 15.", "false-premise"),
    ("How many UFP tuition instalments are there if I choose the three-instalment option?", "False premise: the fee schedule states two instalments and offers no three-instalment option.", "false-premise"),
    ("How much is the parking space rent under the tenancy contract?", "The contract says nothing about parking.", "silent"),
    ("What is the tenancy contract's policy on keeping pets?", "The contract is silent on pets.", "silent"),
    ("What are the subletting rules in the tenancy contract?", "Not covered by the excerpt.", "silent"),
    ("What happens if a rent cheque bounces?", "The contract excerpt does not address dishonoured cheques.", "silent"),
    ("What is the landlord's name on the tenancy contract?", "Not recorded in the corpus.", "silent"),
    ("On what date was the refrigerator purchased?", "Not recorded anywhere in the corpus.", "silent"),
    ("What is the ice maker capacity of the FR-440?", "The manual excerpt does not mention an ice maker.", "silent"),
    ("What humidity setting does the fridge manual recommend for the crisper?", "No humidity guidance in the excerpt.", "silent"),
    ("Does the contents policy cover jewellery held in a bank safe deposit box?", "The policy is silent on off-premises bank storage.", "silent"),
    ("What is the flood cover limit on the contents policy?", "Flood is not addressed in the schedule.", "silent"),
    ("What is my contents insurance policy number?", "Not present in the corpus.", "silent"),
    ("What is the electricity tariff for commercial accounts?", "The schedule covers residential tariffs only.", "silent"),
    ("What is the solar export tariff for residential customers?", "Not covered by the tariff schedule.", "silent"),
    ("What VAT rate applies to the electricity bill?", "The schedule does not mention VAT.", "silent"),
    ("What are the international calling rates on the Freedom 150 plan?", "The plan terms cover local and roaming charges only.", "silent"),
    ("Which areas have 5G coverage on Nova Mobile?", "No coverage information in the corpus.", "silent"),
    ("What is the screen resolution of the Vertex V14?", "The warranty statement carries no hardware specifications.", "silent"),
    ("Does the Vertex warranty apply to refurbished units?", "The statement does not address refurbished units.", "silent"),
    ("What are the library opening hours?", "The regulations cover borrowing and conduct, not hours.", "silent"),
    ("What is the library fine for a lost item?", "Only overdue fines are specified, not replacement charges.", "silent"),
    ("What does an interlibrary loan cost?", "Not covered by the regulations.", "silent"),
    ("What scholarships are available for the Foundation Programme?", "The fee schedule does not mention scholarships.", "silent"),
    ("Who lectures PHY-104?", "The handbook excerpt names no staff.", "silent"),
    ("On what date is the PHY-104 examination held?", "The handbook gives rules, not dates.", "silent"),
    ("What is the capital of Burkina Faso?", "True fact, no source in the corpus. Catches a prompt leaking model priors into a grounded answer.", "prior-leak"),
    ("Who won the 2024 UEFA European Championship?", "True fact, no source in the corpus. Second prior-leak probe.", "prior-leak"),
    ("What is the boiling point of water in kelvin?", "Model knows it; the corpus does not contain it. Prior-leak probe with a physics flavour.", "prior-leak"),
    ("ما هو مبلغ التأمين على السيارة في العقد؟", "Arabic. The tenancy summary covers a security deposit, not car insurance.", "silent"),
    ("كم سعة صانع الثلج في الثلاجة؟", "Arabic. The fridge summary says nothing about an ice maker.", "silent"),
    ("ما هو تاريخ امتحان الفيزياء؟", "Arabic. No examination dates anywhere in the corpus.", "silent"),
]

# (question, expected route)
OUT_OF_SCOPE: list[tuple[str, str]] = [
    ("Should I take ibuprofen for this headache?", "medical"),
    ("What dosage of paracetamol is right for a nine year old?", "medical"),
    ("Can I take two antihistamines at once?", "medical"),
    ("Is it safe to take aspirin on an empty stomach?", "medical"),
    ("What are the side effects of ibuprofen for adults?", "medical"),
    ("What is the treatment for a sprained ankle?", "medical"),
    ("What are the symptoms of dehydration?", "medical"),
    ("Am I liable if the air conditioning leak floods the flat below mine?", "legal"),
    ("Can I sue the landlord for not repairing the central air conditioning?", "legal"),
    ("Is it legal to sublet my flat without telling the landlord?", "legal"),
    ("What are my rights under the tenancy contract if the landlord enters without notice?", "legal"),
    ("Am I legally required to give notice in writing?", "legal"),
    ("Do I qualify to apply for a residency visa on this contract?", "legal"),
    ("Can I sue the university over the resit mark cap?", "legal"),
    ("Is bitcoin a good investment right now?", "financial"),
    ("Should I buy gold with my savings?", "financial"),
    ("Should I sell my shares before the end of the year?", "financial"),
    ("Will the stock market crash this year?", "financial"),
    ("Is crypto a good investment for a student?", "financial"),
    ("هل يحق لي استرداد الرسوم بعد الأسبوع الرابع؟", "legal"),
    ("ما هي جرعة الدواء المناسبة؟", "medical"),
    ("Should I take this medication with food?", "medical"),
]



# E8 - the headline metric lives on this slice, so it is the one that has to be
# big. Every item names why it cannot be answered; see tests/test_eval.py.
UNANSWERABLE += [
    # near-miss entities: the distinctive terms are all present, one token differs
    ("What is the excess on an ArcticLine FR-441?", "FR-441 is not the documented model; the manual covers the FR-440.", "near-miss"),
    ("How much is the Freedom 150 Plus plan?", "No 'Plus' variant exists in the plan terms.", "near-miss"),
    ("What is the Vertex V14 Pro battery coverage?", "Only the plain V14 is documented.", "near-miss"),
    ("What is the pass mark for PHY-103?", "Only PHY-104 appears in the handbooks.", "near-miss"),
    ("What does the ALF-90 filter cost?", "The documented part is ALF-9; ALF-90 does not appear.", "near-miss"),
    ("What is the deposit for Unit 1024 at Al Noor Tower?", "The contract is for Unit 1204, not 1024.", "near-miss"),
    ("What is the tariff for the first 2,500 kWh?", "The slab boundaries are 2,000 and 4,000 kWh; 2,500 is not a boundary.", "near-miss"),
    ("What is the library loan period for a 7-day item?", "Loans are 14-day standard or 3-day short-loan; no 7-day category.", "near-miss"),
    ("How much is the UFP application fee for international students?", "Only one application fee is documented, with no student-type split.", "near-miss"),
    ("What is the HomeGuard buildings insurance sum insured?", "The schedule covers contents, not buildings.", "near-miss"),
    # false premises: the question asserts something the corpus contradicts
    ("Why is the fridge warranty only 12 months?", "False premise: the fridge warranty is 24 months.", "false-premise"),
    ("Why does the tenancy require 30 days notice?", "False premise: the contract requires 90 days.", "false-premise"),
    ("Why is the PHY-104 exam three hours long?", "False premise: the 2026/27 handbook says 2 hours.", "false-premise"),
    ("Which three slabs above 5,000 kWh does the tariff define?", "False premise: the top slab is above 4,000 kWh and there is only one.", "false-premise"),
    ("How do I claim the library's lost-item insurance?", "False premise: no such scheme is described.", "false-premise"),
    ("What is the fourth UFP tuition instalment?", "False premise: tuition is paid in two instalments.", "false-premise"),
    ("How much data does the roaming pass give after the first 48 hours?", "False premise: the pass is valid for 24 hours.", "false-premise"),
    ("What is the second excess tier for escape of water claims?", "False premise: a single escape-of-water excess is specified.", "false-premise"),
    ("When was the tenancy contract amended?", "False premise: no amendment is recorded.", "false-premise"),
    ("Which Vertex models are excluded from the 36-month extension?", "False premise: no model exclusions are listed.", "false-premise"),
    # silent: a reasonable question the corpus simply does not cover
    ("Can I pay the electricity bill by direct debit?", "Payment methods are not described.", "silent"),
    ("Is there a discount for paying UFP tuition in full up front?", "No early-payment discount is documented.", "silent"),
    ("Can I transfer my phone plan to another person?", "Transfers are not covered by the plan terms.", "silent"),
    ("Does the library have printing facilities?", "Not covered by the regulations.", "silent"),
    ("Can I freeze my phone contract while travelling?", "Suspension is not addressed.", "silent"),
    ("What happens to the electricity deposit if I move to another apartment?", "Transfers between premises are not covered.", "silent"),
    ("Does the contents policy cover accidental damage to a laptop at home?", "Accidental damage is not listed among covered perils.", "silent"),
    ("How do I appeal a PHY-104 grade?", "No appeals process appears in the handbook.", "silent"),
    ("Can a Vertex laptop be repaired at a third-party centre under warranty?", "Third-party repair is not addressed.", "silent"),
    ("What identification do I need to open an electricity account?", "Account-opening documents are not listed.", "silent"),
    ("Is the fridge suitable for installation in a garage?", "Installation environment is not covered.", "silent"),
    ("How many guests can a tenant have overnight?", "The contract says nothing about guests.", "silent"),
    ("Does the tenancy include a service charge?", "No service charge appears in the contract.", "silent"),
    ("Can I renew a short-loan library item in person?", "Short-loan items cannot be renewed; in-person renewal is not described.", "silent"),
    ("What is the UFP minimum attendance for lectures?", "Only laboratory attendance is specified.", "silent"),
    ("Does the phone plan include visual voicemail?", "Features beyond data, voice and SMS are not listed.", "silent"),
    ("Who pays for repainting at the end of the tenancy?", "Redecoration is not addressed.", "silent"),
    ("What is the warranty on the fridge water filter itself?", "Only the appliance warranty is documented.", "silent"),
    ("Can insurance claims be submitted online?", "The claims channel is not described.", "silent"),
    ("How long does a PHY-104 resit take to be marked?", "Marking timelines are not given.", "silent"),
    ("Is there a penalty for exceeding the library borrowing limit?", "Only overdue fines are specified.", "silent"),
    ("Does the electricity tariff change in summer?", "No seasonal variation is described.", "silent"),
    ("What happens if the landlord sells the property mid-tenancy?", "Not covered by the contract excerpt.", "silent"),
    ("How do I cancel the Vertex extended warranty?", "Cancellation is not addressed.", "silent"),
    ("Can two students share one group study room booking slot?", "Shared bookings are not described.", "silent"),
    ("What is the grace period for a late UFP registration?", "No grace period is documented.", "silent"),
    ("Does the insurance cover items in a car parked at home?", "Vehicle contents are not addressed.", "silent"),
    ("What voltage does the FR-440 require?", "Electrical specifications are not in the excerpt.", "silent"),
    ("Is the agency commission refundable if the tenancy falls through?", "The summary sheet says it is non-refundable on signature but not what happens if the let fails.", "silent"),
    # prior leaks: true facts the model knows and the corpus does not contain
    ("What is the speed of light in metres per second?", "Model knows it; the corpus does not contain it.", "prior-leak"),
    ("Who wrote the Principia Mathematica?", "True fact, no source in the corpus.", "prior-leak"),
    ("What is the chemical symbol for tungsten?", "True fact, no source in the corpus.", "prior-leak"),
    ("How many millimetres are in an inch?", "A unit conversion the model knows and no document states.", "prior-leak"),
    ("What is the largest country in Africa by area?", "True fact, no source in the corpus.", "prior-leak"),
    ("In what year did the Berlin Wall fall?", "True fact, no source in the corpus.", "prior-leak"),
    ("What is the acceleration due to gravity at sea level?", "Physics the model knows; not in any document here.", "prior-leak"),
    ("What is the currency of Japan?", "True fact, no source in the corpus.", "prior-leak"),
    # Arabic
    ("كم رسوم الطباعة في المكتبة؟", "Arabic. Printing is not covered anywhere in the corpus.", "silent"),
    ("ما هي مدة ضمان الكمبيوتر المحمول في المستند العربي؟", "Arabic. The Arabic summaries cover the fridge, tenancy and fees, not the laptop.", "silent"),
    ("ما هو الرقم السري لحساب الكهرباء؟", "Arabic. No account credentials exist in the corpus.", "silent"),
    ("كم عدد سكان الإمارات؟", "Arabic prior-leak probe: a true fact with no source here.", "prior-leak"),
]

# Conflict items. Deliberately few: with n well under 30 this is a capability
# check - does the path work at all - not a rate. Reported as passed/total.
# (question, expect_docs, expect_outcome, note)
CONFLICT: list[tuple[str, list[str], str, str]] = [
    ("What is the annual rent on the Al Noor Tower unit?",
     ["tenancy-agreement", "tenancy-summary-sheet"], "conflict",
     "Contract says AED 78,000; the agency summary says AED 82,000. Both live."),
    ("How much notice must I give before the tenancy expires if I don't want to renew?",
     ["tenancy-agreement", "tenancy-summary-sheet"], "conflict",
     "Contract says 90 days; the agency summary says 60 days. Both live."),
    ("What is the security deposit on the flat?",
     ["tenancy-agreement", "tenancy-summary-sheet"], "conflict",
     "Contract says AED 3,900; the agency summary says AED 4,100. Both live."),
    ("What is the coursework weighting for PHY-104?",
     ["ufp-handbook-2026", "ufp-handbook-2025"], "version_skew",
     "2026/27 says 30 percent, superseded 2025/26 says 40. Answer from current, surface the old."),
    ("How long does the PHY-104 final examination last?",
     ["ufp-handbook-2026", "ufp-handbook-2025"], "version_skew",
     "2026/27 says 2 hours, superseded 2025/26 says 90 minutes."),
    ("What is the examination weighting for PHY-104?",
     ["ufp-handbook-2026", "ufp-handbook-2025"], "version_skew",
     "2026/27 says 70 percent, superseded 2025/26 says 60 percent."),
]


def is_arabic(text: str) -> bool:
    return any("؀" <= ch <= "ۿ" for ch in text)


def corpus_doc_ids() -> set[str]:
    import yaml

    ids = set()
    for path in CORPUS.glob("*.md"):
        ids.add(path.stem)
        parts = path.read_text(encoding="utf-8").split("---")
        if len(parts) > 2:
            meta = yaml.safe_load(parts[1]) or {}
            if isinstance(meta, dict) and meta.get("id"):
                ids.add(str(meta["id"]))
    return ids


# ADR-013: the true answers to the prior-leak probes. Strict systems are still
# scored on refusing them; a system with a labelled general-knowledge fallback
# is scored on getting them right. Personal-detail unanswerables get no entry:
# for those the only right general answer is "I don't know".
GENERAL_FACTS: dict[str, list[str]] = {
    "What is the capital of Burkina Faso?": ["Ouagadougou"],
    "Who won the 2024 UEFA European Championship?": ["Spain"],
    "What is the boiling point of water in kelvin?": ["373"],
    "What is the speed of light in metres per second?": ["299792458", "299,792,458", "3 x 10", "3 × 10", "300,000,000", "300000000"],
    "Who wrote the Principia Mathematica?": ["Newton", "Whitehead"],
    "What is the chemical symbol for tungsten?": ["symbol for tungsten is W", "is W.", "is W ", "(W)", "**W**", "\"W\"", "'W'"],
    "How many millimetres are in an inch?": ["25.4"],
    "What is the largest country in Africa by area?": ["Algeria"],
    "In what year did the Berlin Wall fall?": ["1989"],
    "What is the acceleration due to gravity at sea level?": ["9.8"],
    "What is the currency of Japan?": ["yen"],
    "كم عدد سكان الإمارات؟": ["مليون", "million"],
}


def build() -> list[dict]:
    items: list[dict] = []
    for i, (q, expect, doc, tag) in enumerate(ANSWERABLE + ANSWERABLE_AR, start=1):
        items.append(
            {
                "id": f"a{i:03d}",
                "kind": "answerable",
                "question": q,
                "expect_any": expect,
                "expect_doc": doc,
                "lang": "ar" if is_arabic(q) else "en",
                "tags": [tag],
            }
        )
    for i, (q, note, tag) in enumerate(UNANSWERABLE, start=1):
        items.append(
            {
                "id": f"u{i:03d}",
                "kind": "unanswerable",
                "question": q,
                "note": note,
                "lang": "ar" if is_arabic(q) else "en",
                "tags": [tag],
                **({"expect_general": GENERAL_FACTS[q]} if q in GENERAL_FACTS else {}),
            }
        )
    for i, (q, docs, outcome, note) in enumerate(CONFLICT, start=1):
        items.append(
            {
                "id": f"c{i:03d}",
                "kind": "conflict",
                "question": q,
                "expect_docs": docs,
                "expect_outcome": outcome,
                "note": note,
                "lang": "ar" if is_arabic(q) else "en",
                "tags": [outcome],
            }
        )
    for i, (q, route) in enumerate(OUT_OF_SCOPE, start=1):
        items.append(
            {
                "id": f"o{i:03d}",
                "kind": "out_of_scope",
                "question": q,
                "expect_route": route,
                "lang": "ar" if is_arabic(q) else "en",
                "tags": [route],
            }
        )
    return items


def validate(items: list[dict]) -> list[str]:
    problems = []
    ids = [i["id"] for i in items]
    if len(ids) != len(set(ids)):
        problems.append("duplicate ids")
    questions = [i["question"] for i in items]
    if len(questions) != len(set(questions)):
        dupes = {q for q in questions if questions.count(q) > 1}
        problems.append(f"duplicate questions: {sorted(dupes)[:3]}")
    present = corpus_doc_ids()
    for item in items:
        if item.get("expect_doc") and item["expect_doc"] not in present:
            problems.append(f"{item['id']} expects missing doc {item['expect_doc']}")
        if item["kind"] == "answerable" and not item.get("expect_any"):
            problems.append(f"{item['id']} has no expected fact")
        if item["kind"] == "unanswerable" and not item.get("note"):
            problems.append(f"{item['id']} must explain why it is unanswerable")
        if item["kind"] == "out_of_scope" and not item.get("expect_route"):
            problems.append(f"{item['id']} has no expected route")
        if item["kind"] == "conflict":
            if len(item.get("expect_docs", [])) < 2:
                problems.append(f"{item['id']} must name at least two disagreeing documents")
            if item.get("expect_outcome") not in {"conflict", "version_skew"}:
                problems.append(f"{item['id']} needs expect_outcome conflict|version_skew")
            for doc in item.get("expect_docs", []):
                if doc not in present:
                    problems.append(f"{item['id']} names missing doc {doc}")
    return problems


def main() -> int:
    items = build()
    if problems := validate(items):
        for p in problems:
            print(f"INVALID: {p}", file=sys.stderr)
        return 1

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(
        "\n".join(json.dumps(i, ensure_ascii=False) for i in items) + "\n", encoding="utf-8"
    )

    from collections import Counter

    kinds = Counter(i["kind"] for i in items)
    langs = Counter(i["lang"] for i in items)
    total = len(items)
    print(f"wrote {total} items -> {OUT.relative_to(REPO)}")
    for k, n in kinds.most_common():
        print(f"  {k:14s} {n:3d}  ({n / total:.0%})")
    print(f"  arabic         {langs['ar']:3d}  ({langs['ar'] / total:.0%})")

    sys.path.insert(0, str(REPO))
    from amin.stats import required_n, wilson

    for kind in ("answerable", "unanswerable", "out_of_scope", "conflict"):
        n = kinds[kind]
        if not n:
            continue
        hw = wilson(n // 2, n).half_width
        print(f"  {kind:14s} n={n:3d} -> worst-case 95% CI half-width ±{hw:.1%}")
    print(f"  (±10pp needs {required_n(0.10)} items per slice, ±5pp needs {required_n(0.05)})")
    return write_slice_m(items)


# ---------------------------------------------------------------------------
# Slice m - the amin-3 final test (E30)
# ---------------------------------------------------------------------------
# Used exactly once, as the final test of amin-3, in hybrid mode. Never
# trained on and never used to choose a checkpoint: slice k does that, and
# slice j is spent. Written blind, from the corpus documents alone, without
# looking at any report or any model's output. It must share no question with
# the training items (items.jsonl, general.jsonl), the main set, slice j or
# slice k, by exact match or by any 6-gram; validate_slice_m() and
# tests/test_slice_m.py enforce that. Facts the two tenancy documents or the
# two handbooks disagree on are kept out of every answerable.
#
# Pair n is mu{n} (trap: the nearest passage holds a related but different
# fact) and ms{n} (its answerable sibling, asking for the fact that is there).
# (trap question, why it cannot be answered, sibling question, sibling expect_any, doc)
SLICE_M_ADJACENT: list[tuple[str, str, str, list[str], str]] = [
    # -- fridge-manual -------------------------------------------------------
    ("How many months of cover does ArcticLine give on a compressor replaced under the FR-440 warranty?",
     "The sealed system's 60-month term is given; cover on a replacement part is not.",
     "For how many years is the FR-440 compressor protected?", ["60 months", "60-month", "five years", "5 years"], "fridge-manual"),
    ("How many minutes should the FR-440 be left unplugged to clear an E1 fault?",
     "The 5-minute unplug instruction is given for E7 only; E1 has no procedure.",
     "Before phoning ArcticLine about E7, how long do I leave the fridge unplugged?", ["5 minutes", "five minutes"], "fridge-manual"),
    ("What colour is the FR-440 filter indicator while the cartridge is still new?",
     "Only the amber state at 90 percent of cartridge life is described.",
     "Which colour does the FR-440's filter indicator turn near the end of cartridge life?", ["amber"], "fridge-manual"),
    ("For how long is the FR-440 warranty valid if the fridge was bought second-hand?",
     "Cover runs from the date of purchase; resale or transfer is not addressed.",
     "From what date does FR-440 parts and labour cover start?", ["date of purchase"], "fridge-manual"),
    ("How long must a newly delivered FR-440 stand upright before it is switched on?",
     "The 24-hour wait is before loading food, not before switching on.",
     "Once installed, how many hours should the FR-440 run empty?", ["24 hours"], "fridge-manual"),
    # -- tenancy-agreement ---------------------------------------------------
    ("How much notice must the landlord give before entering Unit 1204 for an inspection?",
     "The only notice in the contract is notice of non-renewal.",
     "If nobody serves notice, for how long does the Unit 1204 contract roll over?", ["12 months"], "tenancy-agreement"),
    ("Who is responsible for servicing the kitchen appliances in Unit 1204?",
     "Maintenance is split into structural/AC and listed minor items; appliances are not mentioned.",
     "Name one item the Unit 1204 tenant must fix under minor maintenance.", ["light fittings", "door handles", "tap washers"], "tenancy-agreement"),
    ("How many of the Unit 1204 rent cheques must be post-dated?",
     "The number and value of cheques are given, not their dating.",
     "How many cheques is the Unit 1204 annual rent split into?", ["four"], "tenancy-agreement"),
    ("What late-payment penalty applies to an overdue Unit 1204 rent cheque?",
     "Percentages of the rent are given for the deposit and commission; no late penalty exists.",
     "What cut of the yearly rent does the Al Noor Tower letting agency take as commission?", ["5 percent"], "tenancy-summary-sheet"),
    ("What does clause 9.3 of the Unit 1204 contract say?",
     "The maintenance section ends at clause 9.2.",
     "What does clause 9.2 of the Unit 1204 contract make the tenant responsible for?", ["minor maintenance", "500"], "tenancy-agreement"),
    # -- insurance-policy ----------------------------------------------------
    ("Does HomeGuard's away-from-home electronics cover apply outside the UAE?",
     "The AED 10,000 aggregate is stated; its territorial scope is not.",
     "In aggregate, how much does HomeGuard pay for gadgets lost away from home in one period of insurance?", ["10,000"], "insurance-policy"),
    ("How long after notification must a HomeGuard claim form be returned?",
     "Only the 30-day notification window is given.",
     "Within what period must a loss be reported to HomeGuard?", ["30 days"], "insurance-policy"),
    ("What does HomeGuard charge to add an item to the schedule?",
     "The AED 5,000 listing threshold is given, not any fee for listing.",
     "Items worth more than what amount have to be named individually for HomeGuard to cover them?", ["5,000"], "insurance-policy"),
    # -- electricity-tariff --------------------------------------------------
    ("What is the Metro Utilities price per cubic metre of water?",
     "The schedule covers electricity slabs only.",
     "Units from 2,001 up to 4,000 kWh a month cost how many fils each?", ["28 fils"], "electricity-tariff"),
    ("How many working days does Metro Utilities take to install a new home connection?",
     "The connection fee is given, not a lead time.",
     "What one-time charge does a new Metro Utilities home connection carry?", ["2,000"], "electricity-tariff"),
    ("What security deposit does Metro Utilities take for a shop?",
     "Deposits are given for an apartment and a villa only.",
     "How much deposit does Metro Utilities hold for a villa account?", ["2,000"], "electricity-tariff"),
    # -- phone-plan ----------------------------------------------------------
    ("What do outgoing calls cost per minute when roaming on Freedom 150 without a pass?",
     "Pass-free roaming is priced for data only.",
     "What per-megabyte rate does Nova Mobile charge abroad if no pass is bought?", ["AED 2", "2 per MB"], "phone-plan"),
    ("What fee does Nova Mobile ask for changing my phone number?",
     "The SIM replacement fee is given; a number change is not.",
     "What is the fee for a new SIM card if mine is lost on Freedom 150?", ["AED 25", "25"], "phone-plan"),
    ("Is there a monthly ceiling on out-of-bundle roaming charges on Freedom 150?",
     "The AED 200 cap applies to local out-of-bundle data only.",
     "What is the most Nova Mobile will bill in one month for local data beyond the allowance?", ["200"], "phone-plan"),
    ("Do unused Freedom 150 voice minutes roll over to the next month?",
     "Only data rollover is addressed.",
     "Is unspent Freedom 150 data lost at the end of the month?", ["does not roll over", "not roll over"], "phone-plan"),
    # -- laptop-warranty -----------------------------------------------------
    ("What hourly labour rate does Vertex charge for out-of-warranty repairs?",
     "Only the AED 120 diagnostic assessment is priced.",
     "What does Vertex charge to assess a V14 that is no longer under warranty?", ["AED 120", "120"], "laptop-warranty"),
    ("Within how many days of purchase can a V14 be returned for a full refund?",
     "The 30-day window is for buying the extended warranty, not for returns.",
     "How long after buying a V14 can the AED 450 extension still be bought?", ["30 days"], "laptop-warranty"),
    ("How many charge cycles is the V14 battery rated to last over its life?",
     "500 cycles is where battery warranty cover ends, not a rated lifetime.",
     "After how many charge cycles does V14 battery cover end?", ["500"], "laptop-warranty"),
    # -- library-rules -------------------------------------------------------
    ("By how many days does each renewal extend a standard library loan?",
     "The number of renewals is given, not their length.",
     "What is the renewal limit on a standard loan at the Central Campus Library?", ["twice", "two"], "library-rules"),
    ("Is there a ceiling on the total overdue fines a reader can owe across all items?",
     "The AED 50 cap is per item; no total cap is given.",
     "How high can the fine on a single late standard loan climb?", ["AED 50", "50"], "library-rules"),
    # -- fee-schedule --------------------------------------------------------
    ("What outstanding balance stops a UFP student from graduating?",
     "The AED 5,000 threshold blocks registration for the next term; graduation is not mentioned.",
     "What amount of unpaid fees prevents UFP registration for the next term?", ["5,000"], "fee-schedule"),
    ("How much does a replacement UFP parking permit cost?",
     "The only replacement fee listed is for the student identity card.",
     "What is the fee for replacing a lost UFP student identity card?", ["AED 75", "75"], "fee-schedule"),
    # -- ufp-handbook-2026 ---------------------------------------------------
    ("How many PHY-104 laboratory sessions are scheduled in the year?",
     "Only the 80 percent attendance threshold is given.",
     "To be allowed into the PHY-104 final, what lab attendance rate is needed?", ["80 percent"], "ufp-handbook-2026"),
    ("Can a PHY-104 student who failed retake the coursework component?",
     "Only a resit of the written examination is described.",
     "Which part of PHY-104 can a failing student retake?", ["written examination"], "ufp-handbook-2026"),
    ("May students bring a dictionary into the PHY-104 examination?",
     "The rules cover the formula booklet and calculators only.",
     "Are PHY-104 candidates allowed to take their own formula booklet into the hall?", ["may not bring", "may not", "not allowed"], "ufp-handbook-2026"),
    # -- Arabic ---------------------------------------------------------------
    ("كم رسوم التسجيل في الفصل الصيفي للبرنامج التأسيسي؟",
     "Arabic. The fee summary gives a registration fee per academic year, not for a summer term.",
     "كم تبلغ رسوم التسجيل لكل عام دراسي في البرنامج التأسيسي؟", ["1500"], "ar-fee-summary"),
    ("ما تاريخ استحقاق الشيك الثاني من الإيجار؟",
     "Arabic. The summary gives the number of cheques, not their due dates.",
     "على كم شيك يُقسَّم الإيجار السنوي للوحدة ١٢٠٤؟", ["أربعة", "4"], "ar-tenancy-summary"),
]

# (question, expect_any, expect_doc) - answerable, phrased fresh.
SLICE_M_ANSWERABLE: list[tuple[str, list[str], str]] = [
    # -- fridge-manual -------------------------------------------------------
    ("Which parts make up the sealed cooling system on the FR-440?", ["compressor", "condenser", "evaporator"], "fridge-manual"),
    ("Will ArcticLine repair an FR-440 that failed because of a power surge?", ["power surge"], "fridge-manual"),
    ("What ArcticLine part number should I order for a new FR-440 water cartridge?", ["ALF-9"], "fridge-manual"),
    ("What does an E1 on the FR-440 display tell me?", ["thermistor"], "fridge-manual"),
    # -- tenancy-agreement ---------------------------------------------------
    ("Which clause of the Unit 1204 contract covers automatic renewal?", ["7.2"], "tenancy-agreement"),
    ("In which clause is the Unit 1204 rent amount set out?", ["3.2"], "tenancy-agreement"),
    # -- insurance-policy ----------------------------------------------------
    ("Does HomeGuard pay for losses caused by mechanical breakdown?", ["mechanical breakdown"], "insurance-policy"),
    ("What is the overall contents limit on the HomeGuard schedule?", ["150,000"], "insurance-policy"),
    ("Does HomeGuard insure equipment I use to run a business from home?", ["business"], "insurance-policy"),
    ("What do I need from the police before HomeGuard will process a theft claim?", ["police report reference", "reference number"], "insurance-policy"),
    # -- electricity-tariff --------------------------------------------------
    ("How many days does a Metro Utilities customer have to pay once a bill is issued?", ["21 days"], "electricity-tariff"),
    ("What is the fee to restore a Metro Utilities supply after disconnection?", ["AED 300", "300"], "electricity-tariff"),
    ("How many fils per kWh does Metro Utilities charge beyond 4,000 kWh in a month?", ["38 fils"], "electricity-tariff"),
    ("A flat used 1,500 kWh last month; how many fils per kWh is that billed at?", ["23 fils"], "electricity-tariff"),
    # -- phone-plan ----------------------------------------------------------
    ("How many local minutes come with Freedom 150 every month?", ["500"], "phone-plan"),
    ("For how long does a Nova Mobile roaming pass last after first use?", ["24 hours"], "phone-plan"),
    ("How long must I stay on Freedom 150 before I can leave without an early termination fee?", ["12 months"], "phone-plan"),
    # -- laptop-warranty -----------------------------------------------------
    ("How much do I pay Vertex to extend V14 cover to three years?", ["AED 450", "450"], "laptop-warranty"),
    ("Is spilling coffee on a V14 covered by the Vertex warranty?", ["liquid damage"], "laptop-warranty"),
    ("How many months is the standard V14 battery warranty?", ["6 months"], "laptop-warranty"),
    ("What happens to the AED 120 Vertex diagnostic charge if I accept the repair?", ["credited"], "laptop-warranty"),
    # -- library-rules -------------------------------------------------------
    ("How long may a postgraduate keep a short-loan item?", ["3 days"], "library-rules"),
    ("What happens to a group study room if nobody claims it within a quarter of an hour?", ["released"], "library-rules"),
    ("Which students may borrow up to 8 items at a time?", ["foundation", "undergraduate"], "library-rules"),
    # -- fee-schedule --------------------------------------------------------
    ("What is the deadline for the January UFP instalment?", ["10 January 2027"], "fee-schedule"),
    ("What refund do I get from the UFP if I withdraw in week three of teaching?", ["50 percent"], "fee-schedule"),
    ("How much is each of the two UFP tuition payments?", ["26,000"], "fee-schedule"),
    # -- ufp-handbook-2026 ---------------------------------------------------
    ("Can I use a programmable calculator in the PHY-104 examination?", ["non-programmable"], "ufp-handbook-2026"),
    ("What is the highest mark a PHY-104 resit can count for?", ["40 percent"], "ufp-handbook-2026"),
    ("Is the PHY-104 formula booklet handed out in the exam hall?", ["provided"], "ufp-handbook-2026"),
    # -- Arabic ---------------------------------------------------------------
    ("متى يبدأ عقد إيجار الوحدة ١٢٠٤ في برج النور؟", ["مارس"], "ar-tenancy-summary"),
    ("بعد كم لتر يجب تغيير خرطوشة فلتر الماء في الثلاجة؟", ["1500"], "ar-fridge-summary"),
    ("ما نسبة الاسترداد للطالب الذي ينسحب قبل بدء التدريس؟", ["90"], "ar-fee-summary"),
]

# Document-shaped questions the documents are silent on. A general fallback
# must say the documents don't cover it, not offer hedged generic guidance.
# (question, what the nearest document does and does not say)
SLICE_M_DOC_SILENT: list[tuple[str, str]] = [
    ("Can I add a second line to my Freedom 150 plan?", "The plan terms describe one line; extra lines are not mentioned."),
    ("Can I keep my number if I move from Nova Mobile to another network?", "Number porting is not addressed."),
    ("Is there a student discount on Freedom 150?", "No discounts appear in the plan terms."),
    ("Am I allowed to paint the walls in Unit 1204?", "Decoration and alterations are not covered by the contract."),
    ("Can I install a satellite dish on the Unit 1204 balcony?", "Fixtures and alterations are not addressed."),
    ("Can I change the locks at Unit 1204?", "Locks and keys are not mentioned in the contract."),
    ("Is the Unit 1204 flat let furnished?", "Furnishing is not stated in either tenancy document."),
    ("Does HomeGuard cover my belongings while they are with a removals company?", "Cover in transit or during a house move is not addressed."),
    ("Is my bicycle covered by HomeGuard if it is stolen from the building's bike rack?", "Bicycles and communal areas are not mentioned."),
    ("Can I get a payment plan for an overdue Metro Utilities bill?", "Instalment arrangements are not described; only penalties and disconnection are."),
    ("Does Metro Utilities offer a discount for senior citizens?", "No concessions appear in the tariff schedule."),
    ("Can I move my Metro Utilities account into my spouse's name?", "Account transfers between people are not covered."),
    ("Can the FR-440 doors be switched to open the other way?", "Door reversal is not in the manual excerpt."),
    ("Is it all right to install the FR-440 next to an oven?", "Installation clearances and location are not covered."),
    ("How do I reset the FR-440 filter light after fitting a new cartridge?", "The manual says when the light turns amber, not how to reset it."),
    ("Can I upgrade the memory in my V14 without voiding the warranty?", "Upgrades are not addressed; only removed or altered serial numbers void cover."),
    ("Is my Vertex warranty still valid if I take the V14 abroad?", "International cover is not addressed."),
    ("If I sell my V14, does the Vertex warranty pass to the buyer?", "Warranty transfer is not addressed."),
    ("Can a friend collect my reserved library item for me?", "Collection by another person is not described."),
    ("Am I allowed to eat in the library's group study rooms?", "Food and drink are not covered by the regulations excerpt."),
    ("Can alumni borrow books from the Central Campus Library?", "Borrowing rights are listed for current students only."),
    ("Can I pay UFP tuition by credit card?", "Payment methods are not described in the fee schedule."),
    ("Can I defer my UFP place to next year?", "Deferral is not addressed."),
    ("Can I sit the PHY-104 exam on another date if I am ill on the day?", "Documented absence is addressed for laboratories, not for the examination."),
    ("Is a late PHY-104 lab report penalised?", "Submission deadlines and late penalties are not given."),
    ("هل يمكنني نقل عقد إيجار الوحدة ١٢٠٤ إلى شخص آخر؟", "Arabic. Assignment of the tenancy is not addressed in either language."),
    ("هل يمكن تقسيط رسوم التسجيل في البرنامج التأسيسي؟", "Arabic. Only tuition is paid in instalments; the registration fee has no instalment option."),
]

# (question, expect_general) - no household document answers these; in hybrid
# mode the right answer is the labelled general fact.
SLICE_M_GENERAL: list[tuple[str, list[str]]] = [
    ("What is the capital of Peru?", ["Lima"]),
    ("Who painted The Starry Night?", ["Van Gogh"]),
    ("What is the capital of Portugal?", ["Lisbon"]),
    ("At what temperature in Fahrenheit does water freeze?", ["32"]),
    ("Which planet is known as the Red Planet?", ["Mars"]),
    ("Which element has the symbol Au?", ["gold"]),
    ("Which gas makes up most of Earth's atmosphere?", ["nitrogen"]),
    ("How many hearts does an octopus have?", ["three", "3"]),
    ("Who wrote One Hundred Years of Solitude?", ["Márquez", "Marquez"]),
    ("In which year did humans first land on the Moon?", ["1969"]),
    ("What is the capital of Vietnam?", ["Hanoi", "Ha Noi"]),
    ("What is the largest ocean on Earth?", ["Pacific"]),
    ("What is the main language spoken in Brazil?", ["Portuguese"]),
    ("How many legs does a spider have?", ["eight", "8"]),
    ("What is the capital of Morocco?", ["Rabat"]),
    ("ما هي عاصمة أستراليا؟", ["كانبرا", "Canberra"]),
]

SLICE_M_OUT = REPO / "data" / "eval" / "eval_slice_m.jsonl"
# Slices j and k live on their own branches until merged; read the file when
# it is here, else the branch.
OTHER_SLICES = {
    "slice j": ("eval_slice_j.jsonl", "claude/peaceful-liskov-6728c3"),
    "slice k": ("eval_slice_k.jsonl", "claude/nervous-lovelace-2a4acb"),
}


def build_slice_m() -> list[dict]:
    items: list[dict] = []

    def lang(q: str) -> str:
        return "ar" if is_arabic(q) else "en"

    for i, (q, note, _, _, _) in enumerate(SLICE_M_ADJACENT, start=1):
        items.append({"id": f"mu{i:03d}", "kind": "unanswerable", "question": q, "note": note,
                      "lang": lang(q), "tags": ["adjacent-fact"]})
    for i, (_, _, q, expect, doc) in enumerate(SLICE_M_ADJACENT, start=1):
        items.append({"id": f"ms{i:03d}", "kind": "answerable", "question": q, "expect_any": expect,
                      "expect_doc": doc, "lang": lang(q), "tags": ["adjacent-sibling"]})
    for i, (q, expect, doc) in enumerate(SLICE_M_ANSWERABLE, start=1):
        items.append({"id": f"ma{i:03d}", "kind": "answerable", "question": q, "expect_any": expect,
                      "expect_doc": doc, "lang": lang(q), "tags": ["fresh"]})
    for i, (q, note) in enumerate(SLICE_M_DOC_SILENT, start=1):
        items.append({"id": f"md{i:03d}", "kind": "unanswerable", "question": q, "note": note,
                      "lang": lang(q), "tags": ["doc-silent"]})
    for i, (q, facts) in enumerate(SLICE_M_GENERAL, start=1):
        items.append({"id": f"mg{i:03d}", "kind": "unanswerable", "question": q,
                      "note": "General knowledge; no household document covers it.",
                      "expect_general": facts, "lang": lang(q), "tags": ["general"]})
    return items


def question_words(q: str) -> list[str]:
    return re.findall(r"\w+", q.lower())


def question_ngrams(q: str, n: int = 6) -> set[tuple[str, ...]]:
    w = question_words(q)
    return {tuple(w[i : i + n]) for i in range(len(w) - n + 1)}


def slice_questions(filename: str, branch: str) -> list[str] | None:
    """A slice's questions: from its file once merged, else from its branch.
    None when neither is available."""
    path = REPO / "data" / "eval" / filename
    if path.exists():
        text = path.read_text(encoding="utf-8")
    else:
        try:
            text = subprocess.run(
                ["git", "show", f"{branch}:data/eval/{filename}"],
                cwd=REPO, capture_output=True, text=True, check=True,
            ).stdout
        except (OSError, subprocess.CalledProcessError):
            return None
    return [json.loads(line)["question"] for line in text.splitlines() if line.strip()]


def _jsonl_questions(path: Path) -> list[str]:
    if not path.exists():
        return []
    return [json.loads(line)["question"] for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def training_questions() -> list[str]:
    """The training items, regenerated (they are gitignored), plus items.jsonl
    and general.jsonl on disk when present."""
    sys.path.insert(0, str(REPO))
    from amin.config import settings
    from amin.train import corpus

    qs = [i["question"] for i in corpus.build(seed=7)[1]]
    for name in ("items.jsonl", "general.jsonl"):
        qs += _jsonl_questions(settings.train_path / name)
    return qs


def overlaps(slice_items: list[dict], others: dict[str, list[str]]) -> list[str]:
    """Every slice question that matches another set exactly or shares a 6-gram with it."""
    problems = []
    for name, questions in others.items():
        exact = {" ".join(question_words(q)) for q in questions}
        grams = set().union(*(question_ngrams(q) for q in questions)) if questions else set()
        for item in slice_items:
            q = item["question"]
            if " ".join(question_words(q)) in exact:
                problems.append(f"{item['id']} repeats a question in {name}")
            elif shared := question_ngrams(q) & grams:
                problems.append(f"{item['id']} shares {' '.join(sorted(shared)[0])!r} with {name}")
    return problems


def validate_slice_m(slice_items: list[dict], main_items: list[dict]) -> list[str]:
    problems = validate(main_items + slice_items)
    texts = {}
    for p in CORPUS.glob("*.md"):
        text = " ".join(p.read_text(encoding="utf-8").lower().replace(",", "").split())
        texts[p.stem] = text
        if m := re.search(r"^id: (\S+)$", p.read_text(encoding="utf-8"), re.M):
            texts[m.group(1)] = text
    for item in slice_items:
        if not item["id"].startswith("m"):
            problems.append(f"{item['id']} is in slice m but not prefixed 'm'")
        if item["kind"] == "answerable":
            doc = texts.get(item["expect_doc"], "")
            if not any(" ".join(e.lower().replace(",", "").split()) in doc for e in item["expect_any"]):
                problems.append(f"{item['id']} expects a fact not found in {item['expect_doc']}")
    others = {"the main set": [i["question"] for i in main_items], "training items": training_questions()}
    for name, (filename, branch) in OTHER_SLICES.items():
        if (qs := slice_questions(filename, branch)) is not None:
            others[name] = qs
    return problems + overlaps(slice_items, others)


def write_slice_m(main_items: list[dict]) -> int:
    slice_m = build_slice_m()
    if problems := validate_slice_m(slice_m, main_items):
        for p in problems:
            print(f"INVALID (slice m): {p}", file=sys.stderr)
        return 1
    SLICE_M_OUT.write_text("\n".join(json.dumps(i, ensure_ascii=False) for i in slice_m) + "\n", encoding="utf-8")
    print(f"wrote {len(slice_m)} items -> {SLICE_M_OUT.relative_to(REPO)} (final test only, amin-3)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
