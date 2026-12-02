"""STEPBAE Google Ads: the keyword plan as data. Writes CSVs that import into Google Ads Editor
(Account → Import → From file) and checks every headline and description against Google's limits.

    python3 email-campaign/marketing/google-ads/build_ads.py

Edit the lists below, rerun, re-import. Intent tiers:
    P1 = primary: a dentist looking for a lab right now (gets the budget first)
    P2 = secondary: a dentist researching a specific restoration or scanner workflow
"""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAMPAIGN = "STEPBAE | Dentists | Search"
URL = "https://www.stepbae.com/partnership.html"

# ad group → (tier, landing page, keywords). [x] = exact, "x" = phrase. No broad match until conversions flow.
# Volumes/bids from Keyword Planner, Nov 24 2026 (US, 12 months). Volumes are Google's ranges: 50 = 10-100/mo,
# 500 = 100-1K, 5000 = 1K-10K, 50000 = 10K-100K. Keywords Planner had no data for are kept; Google pauses them if dead.
GROUPS = {
    "01 Dental Lab | Core": ("P1", URL, [
        # 5000/mo, low competition, $3.42-10.67: the cheapest high-volume B2B phrase in the data
        "[dental lab services]", "[dental laboratory services]", '"dental lab services"', '"dental laboratory services"',
        # 500/mo each
        "[full service dental lab]", "[full service dental laboratory]", "[best dental lab]", "[best dental laboratory]",
        "[cosmetic dental lab]", "[cosmetic dental laboratory]", "[esthetic dental lab]", "[esthetic dental laboratory]",
        "[ceramic dental lab]", "[dental ceramics lab]", "[custom dental lab]", "[restorative dental lab]",
        "[prosthetic dental laboratory]", "[dental prosthetic lab]", "[us dental lab]", "[american dental lab]",
        # 10-100/mo, but exactly the buyer
        "[dental lab for dentists]", "[boutique dental lab]", "[high end dental lab]", "[dental lab outsourcing]",
        "[best dental lab for crowns]", "[best dental lab for veneers]", "[dental lab prices]", "[dental lab price list]",
        '"full service dental lab"', '"cosmetic dental lab"', '"dental lab for dentists"', '"dental lab outsourcing"',
        # the 50K/mo head term: exact only, low bid (patients, jobs and competitor names hide behind it)
        "[dental lab]", "[dental laboratory]",
    ]),
    "02 Switching Labs": ("P1", URL, [
        "[switch dental labs]", "[change dental lab]", "[new dental lab for my practice]",
        "[looking for a new dental lab]", "[dental lab with no remakes]",
        '"switch dental labs"', '"looking for a dental lab"', '"find a dental lab"', '"choose a dental lab"',
        '"crowns open contacts"', '"too many remakes"',
    ]),
    "03 Digital & Scanners": ("P1", URL, [
        # 5000/mo, $4.73-44.60
        "[digital dental lab]", "[digital dental laboratory]", '"digital dental lab"', '"digital dental laboratory"',
        "[cad cam dental lab]", "[cad cam dental laboratory]", "[digital design dental lab]", "[digital dental design lab]",
        "[itero lab]", "[itero dental lab]", "[medit lab]", "[3shape trios dental lab]", "[primescan dental lab]",
        "[ds core dental lab]", "[add lab to itero]", "[adding a lab to itero scanner]",
        '"send scan to dental lab"', '"intraoral scan lab"',
    ]),
    "04 Veneers & Cosmetic": ("P1", URL, [
        "[veneer lab]", "[veneer dental lab]", "[porcelain veneer lab]", "[emax veneers lab]",
        "[feldspathic veneers lab]", "[layered porcelain veneers lab]", "[anterior crowns dental lab]",
        '"veneer lab"', '"porcelain veneer lab"',
    ]),
    "05 Crowns & Zirconia": ("P2", URL, [
        "[dental crown lab]", "[crown dental lab]", "[crown and bridge lab]", "[crown and bridge dental lab]",
        "[zirconia dental lab]", "[zirconia crown lab]", "[full contour zirconia crowns]",
        "[monolithic zirconia crowns lab]", "[full zirconia crown lab]", "[posterior crowns dental lab]",
        '"zirconia dental lab"', '"crown and bridge lab"',
    ]),
    "06 Implant & All-on-X": ("P1", URL, [
        "[implant dental lab]", "[dental implant laboratory]", "[implant lab]", "[full arch dental lab]",
        "[all on x dental lab]", "[all on 4 dental lab]", "[all on x lab]", "[full arch zirconia lab]",
        "[custom abutment lab]", "[screw retained crown lab]",
        '"implant dental lab"', '"full arch dental lab"', '"all on x lab"',
    ]),
    "07 Local | 60 mi Pineville": ("P2", URL, [
        # 'near me' is 1K-10K/mo but mostly patients nationally; only run it inside a 60-mile radius (own campaign)
        "[dental lab near me]", "[dental labs near me]", "[dental laboratory near me]", "[local dental labs]",
        "[dental lab charlotte nc]", "[dental lab charlotte]", "[dental laboratory charlotte]",
        "[dental lab north carolina]", "[dental lab south carolina]", "[dental lab pineville nc]",
        '"dental lab charlotte"', '"dental lab north carolina"',
    ]),
    "08 Wax-ups & Planning": ("P2", URL, [
        "[diagnostic wax up lab]", "[digital wax up lab]", "[smile design lab]", "[digital smile design lab]",
        '"diagnostic wax up lab"', '"wax up lab"',
    ]),
}
# starting max CPC per ad group (USD): about the middle of Keyword Planner's top-of-page range for its main terms.
MAX_CPC = {"01 Dental Lab | Core": 8, "02 Switching Labs": 8, "03 Digital & Scanners": 10,
           "04 Veneers & Cosmetic": 10, "05 Crowns & Zirconia": 8, "06 Implant & All-on-X": 10,
           "07 Local | 60 mi Pineville": 7, "08 Wax-ups & Planning": 6}
HEAD_TERM_CPC = 5   # [dental lab] / [dental laboratory] exact: cheap only
LOCAL_CAMPAIGN = "STEPBAE | Dentists | Local 60mi"   # same ads, 60-mile radius around Pineville, NC

# campaign-level negatives (phrase). Patients, job seekers, students, equipment shoppers, research-only,
# and other labs' names (most of the 1,961 ideas Google returned were people looking up a specific lab).
NEGATIVES = [
    # patients
    "cost", "costs", "how much", "price of veneers", "insurance", "medicaid", "financing", "payment plan",
    "cheap", "affordable", "discount", "near me dentist", "dentist near me", "emergency", "pain",
    "before and after", "pictures", "photos", "turkey", "mexico", "colombia", "costa rica", "thailand", "hungary",
    "snap on", "clip on", "press on", "temporary veneers", "diy", "at home", "kit", "teeth whitening", "whitening",
    "invisalign", "braces", "for seniors", "open to the public", "walk in", "dentist with", "dental office with",
    "dental offices with", "in house", "on site", "onsite", "on premises",
    # products we don't make
    "denture", "dentures", "valplast", "orthodontic", "ortho", "aligner", "aligners", "retainer", "retainers",
    "night guard", "nightguard", "mouthguard", "sleep appliance", "space maintainer", "x ray", "xray", "lab grown",
    # jobs and school
    "job", "jobs", "career", "careers", "hiring", "salary", "employment", "indeed", "resume", "school", "schools",
    "program", "programs", "course", "courses", "class", "classes", "degree", "certification", "training",
    "apprenticeship", "how to become", "cdt exam", "student", "working in a dental lab",
    # equipment, supplies, running a lab
    "equipment", "supplies", "supply", "furniture", "bench", "cabinets", "burs", "handpiece", "handpieces", "motor",
    "stone", "glue", "curing", "compressor", "packaging", "milling", "mill", "3d printer", "printer", "furnace",
    "oven", "lab scanner", "dental lab scanner", "scanner price", "software", "download", "for sale", "used",
    "ebay", "amazon", "business", "starting a dental lab", "website", "websites", "association", "analog",
    # research-only
    "what is", "definition", "meaning", "procedures", "wikipedia", "pdf", "ppt", "youtube", "reddit", "review", "reviews",
    # other labs and patient brands (people looking for them, not for a new lab)
    "glidewell", "dandy", "js dental", "jsdental", "arklign", "bonadent", "crownworld", "ndx", "national dentex",
    "dsg", "dental services group", "trident", "tridental", "dps dental", "dutton", "cadmus", "maverick", "panam",
    "prodirect", "4g dental", "next dental lab", "nextdentallab", "smile lab", "brighter image", "bilveneer",
    "bilveneers", "incredibil", "instasmile", "lumineers", "albensi", "keller", "great lakes", "dental direct",
    "direct dental lab", "oralarts", "vitality dental", "precise dental", "precision dental", "jb dental",
    "roe dental", "artisan dental", "on site dental", "lmt", "henry schein",
]
# extra negatives per ad group, where a word means "patient" in that group only
GROUP_NEGATIVES = {
    "04 Veneers & Cosmetic": ["near me", "veneers cost", "composite veneers"],
    "06 Implant & All-on-X": ["near me", "all on 4 cost", "all on 4 dentist", "clinic", "implant dentist"],
    "05 Crowns & Zirconia": ["near me", "crown cost", "crown pain"],
    "01 Dental Lab | Core": ["near me"],
    "03 Digital & Scanners": ["near me"],
}

# responsive search ads: 15 headlines (≤30 chars), 4 descriptions (≤90). Shared lines + group-specific lines.
SHARED_H = [
    "STEPBAE Dental Lab", "15% Off Your First Case", "Every Scanner Accepted", "10 Business Day Turnaround",
    "5-Year Warranty", "Handmade by Master Ceramists", "Perfect Contacts, Every Time",
]
SHARED_D = [
    "Master technicians led by Step Bae, CDT, DTG. Perfect contacts, no chairside adjusting.",
    "New practices: 15% off your first case through Jan 31. Send a scan from any scanner.",
]
ADS = {
    "01 Dental Lab | Core": (["A Dental Lab Dentists Trust", "Your New Dental Lab", "Done Right the First Time",
                              "Veneers, Crowns, All-on-X", "Send Your First Case Today", "High-End Lab Work",
                              "Open Your Account in 2 Min", "Predictable Posterior Work"],
                             ["The best veneers you'll place, predictable posterior work and All-on-X made easy.",
                              "Open your account in 2 minutes. We confirm every case before we start. Pay by ACH."]),
    "02 Switching Labs": (["Tired of Remakes?", "Crowns That Seat First Time", "Done Adjusting Contacts?",
                           "Switching Labs Made Easy", "Try Us on Your Next Case", "No Chairside Adjusting",
                           "We Check Every Scan First", "Send Your First Case Today"],
                          ["Perfect mesial and distal contacts, every time. Crowns that seat without adjusting.",
                           "We review every scan and Rx before we start, so the case is right the first time."]),
    "03 Digital & Scanners": (["iTero, TRIOS, Medit, Primescan", "Send Your Scan in Minutes", "100% Digital Workflow",
                               "No Physical Impressions", "DS Core Files Welcome", "Digital Dental Lab",
                               "Connect Your Scanner Today", "Scans In, Restorations Out"],
                              ["Connect your scanner portal once and send every case from your chair. All scanners.",
                               "We check every scan before we accept the case. If we need a rescan, we tell you first."]),
    "04 Veneers & Cosmetic": (["Veneers That Seat Perfectly", "Handmade Porcelain Veneers", "Layered Veneers by Hand",
                               "Esthetic Lab for Veneers", "Anterior Cases Done Right", "Natural Shade, Every Time",
                               "Master Ceramist Veneers", "Your Veneer Lab"],
                              ["Handmade porcelain veneers layered by master ceramists. Natural shade and perfect fit.",
                               "Send a pre-op scan, stump shade and shade photos. We plan esthetic cases with you."]),
    "05 Crowns & Zirconia": (["Full Zirconia Crowns", "Zirconia Crowns That Fit", "Predictable Posterior Work",
                                 "Seats Without Adjusting", "Full Contour Zirconia", "Zirconia Bridges",
                                 "Posterior Crowns Done Right", "Strong. Precise. On Time."],
                                ["Full zirconia crowns that seat without adjusting, with perfect contacts every time.",
                                 "Posterior crowns and bridges back in 10 business days, with a 5-year warranty."]),
    "06 Implant & All-on-X": (["All-on-X Made Easy", "All-on-X Every Time", "Full-Arch Zirconia Lab",
                               "Implant Crowns & Abutments", "Every Major Implant System", "Plan All-on-X With Us",
                               "Screw-Retained Crowns", "Implant Lab Dentists Trust"],
                              ["All-on-X cases made easy, every time. We plan the design and try-ins with you first.",
                               "Implant crowns, custom abutments and full-arch zirconia for every major system."]),
    "07 Local | 60 mi Pineville": (["Charlotte Dental Lab", "Dental Lab in Pineville NC", "North Carolina Dental Lab",
                              "Local Lab, Handmade Work", "Serving NC and SC Dentists", "Charlotte Area Dentists",
                              "Meet Your Lab in Person", "Lab Work Made in the USA"],
                             ["STEPBAE Dental Lab in Pineville, NC: handmade restorations for Charlotte-area dentists.",
                              "Local team, every scanner accepted, 10 business days. 15% off your first case."]),
    "08 Wax-ups & Planning": (["Diagnostic Wax-Ups", "Wax-Ups That Sell Cases", "Show Patients the Result",
                               "Smile Design by Ceramists", "Plan Cases Before You Prep", "Digital Wax-Ups",
                               "Treatment Acceptance Help", "Wax-Up to Final, One Lab"],
                              ["Diagnostic wax-ups that help patients say yes, then the final restorations to match.",
                               "Plan the result before you prep. Our ceramists design the wax-up and the final case."]),
}

SITELINKS = [("Veneers", "Handmade porcelain veneers", "Layered by master ceramists"),
             ("All-on-X", "Full-arch cases made easy", "We plan every case with you"),
             ("Send Your First Case", "15% off for new practices", "Open your account in 2 minutes"),
             ("Our Craftsmanship", "See our restorations", "Real cases from our bench")]
CALLOUTS = ["Every Scanner Accepted", "10 Business Days", "5-Year Warranty", "Handmade in NC",
            "ACH With No Fees", "No Physical Impressions", "15% Off First Case", "Master Ceramists"]


def camp(group):
    return LOCAL_CAMPAIGN if group.startswith("07") else CAMPAIGN


def match(kw):
    if kw.startswith("["):
        return kw[1:-1], "Exact"
    return kw.strip('"'), "Phrase"


def main():
    errors = []
    with open(HERE / "keywords.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Campaign", "Ad group", "Keyword", "Criterion Type", "Final URL", "Max CPC", "Tier"])
        for g, (tier, url, kws) in GROUPS.items():
            seen = set()
            for k in kws:
                text, mt = match(k)
                if (text, mt) in seen:
                    errors.append(f"duplicate {k} in {g}")
                seen.add((text, mt))
                bid = HEAD_TERM_CPC if text in ("dental lab", "dental laboratory") else ""
                w.writerow([camp(g), g, text, mt, url, bid, tier])
    with open(HERE / "adgroups.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Campaign", "Ad group", "Max CPC"])
        for g in GROUPS:
            w.writerow([camp(g), g, MAX_CPC[g]])
    with open(HERE / "negatives.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Campaign", "Ad group", "Keyword", "Criterion Type"])
        for n in NEGATIVES:
            w.writerow([CAMPAIGN, "", n, "Campaign Negative Phrase"])
            w.writerow([LOCAL_CAMPAIGN, "", n, "Campaign Negative Phrase"])
        for g, ns in GROUP_NEGATIVES.items():
            for n in ns:
                w.writerow([camp(g), g, n, "Negative Phrase"])
    with open(HERE / "ads.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Campaign", "Ad group", "Final URL", *[f"Headline {i}" for i in range(1, 16)],
                    *[f"Description {i}" for i in range(1, 5)]])
        for g, (hs, ds) in ADS.items():
            heads = (hs + SHARED_H)[:15]
            descs = (ds + SHARED_D)[:4]
            for h in heads:
                if len(h) > 30:
                    errors.append(f"headline too long ({len(h)}): {h}")
            for d in descs:
                if len(d) > 90:
                    errors.append(f"description too long ({len(d)}): {d}")
            if len(set(heads)) != 15:
                errors.append(f"{g}: needs 15 different headlines, has {len(set(heads))}")
            w.writerow([camp(g), g, GROUPS[g][1], *heads, *descs])
    for s in SITELINKS:
        if len(s[0]) > 25 or len(s[1]) > 35 or len(s[2]) > 35:
            errors.append(f"sitelink too long: {s}")
    for c in CALLOUTS:
        if len(c) > 25:
            errors.append(f"callout too long: {c}")
    n_kw = sum(len(v[2]) for v in GROUPS.values())
    print(f"{len(GROUPS)} ad groups, {n_kw} keywords, {len(NEGATIVES)} campaign negatives, {len(ADS)} ads")
    print("\n".join(errors) if errors else "all lengths OK")


if __name__ == "__main__":
    main()
