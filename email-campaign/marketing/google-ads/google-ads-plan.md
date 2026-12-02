# STEPBAE Google Ads plan: win the dentist searches

_Started Nov 24, 2026. The data lives in `build_ads.py`. Run it after any change, then import the CSVs into Google Ads Editor._

## The goal

**Leads are dentists who fill in the partnership form.** Since Nov 24, every finished partnership or consultation form sends a `generate_lead` event to Google Analytics (G-V5YHX4Q309), and Google Ads imports that event as its conversion. Nothing else counts as success: not clicks, and not traffic.

## Search intent: who is typing what

| Intent | Who | Example search | What we do |
|---|---|---|---|
| **Hiring a lab (transactional)** | A dentist ready to send cases | "dental lab for dentists", "all on x lab", "itero dental lab" | **Bid. This is the budget.** |
| **Fixing a problem (commercial)** | A dentist unhappy with their lab | "switch dental labs", "crowns open contacts" | **Bid.** These are the warmest leads. |
| **Researching a restoration** | A dentist comparing options | "full contour zirconia crowns", "feldspathic veneers" | Bid lightly (P2). The Insights articles cover this for free in Google search results. |
| **Patient** | A member of the public | "veneers cost", "all on 4 near me" | **Block.** They can't send cases. |
| **Job or school** | A technician or student | "dental lab jobs", "dental technician school" | **Block.** |
| **Equipment** | Lab owners shopping | "dental lab furnace", "milling machine" | **Block.** |

## Primary and secondary keywords

- **P1 (primary):** 6 ad groups, where the budget goes first.
  - Dental Lab | Core
  - Switching Labs
  - Digital & Scanners
  - Veneers & Cosmetic
  - Implant & All-on-X
  - Carolinas | Local (P2, but give it a +20% bid boost in NC and SC)
- **P2 (secondary):** Zirconia & Posterior, and Wax-ups & Planning. These get lower bids, and a lot of their searches are research.
- **Match types:** exact `[ ]` and phrase `" "` only. Broad match waits until there are about 30 conversions, so Google's AI has data to learn from.
- **Negatives:** 87 campaign-wide (patients, jobs, school, equipment, "what is"), plus "near me" and "cost" blocked inside the veneer, implant and zirconia groups. "Dental lab near me" stays on in the Local group, because dentists search it too.

All 111 keywords are in `keywords.csv`, grouped by ad group, with each one's tier.

## What Keyword Planner showed (Nov 24, 2026)

Google returned 1,961 keywords. Volumes come as ranges because the account hasn't spent anything yet: 50 means 10–100 searches a month, 500 means 100–1K, 5,000 means 1K–10K, and 50,000 means 10K–100K.

| Keyword | Searches/mo | Top-of-page bid | Verdict |
|---|---|---|---|
| dental lab services / dental laboratory services | 1K–10K | $3.42–10.67 | **Best find.** Big, cheap, and the searcher is buying a service |
| digital dental lab / laboratory | 1K–10K | $4.73–44.60 | P1: our scanner story |
| full service, best, cosmetic, esthetic, ceramic, custom, restorative, prosthetic, US/American dental lab | 100–1K each | $3–46 | P1 core |
| implant dental lab / implant lab | 100–1K | $5.28–37.45 | P1 |
| dental crown lab, zirconia dental lab, CAD/CAM, digital design lab | 100–1K | $3–53 | P2 |
| dental lab / dental laboratory | 10K–100K | $4.80–18.52 | Exact match only, at a $5 cap. It's mostly patients, job seekers and people looking up a named lab |
| dental lab(s) near me | 1K–10K, up 900% in 3 months | $2.70–17.27 | Mostly patients (denture repair). Run it **only within 60 miles of Pineville**, in its own campaign |
| all on x lab, zirconia crown lab | too few searches | – | Kept. Google pauses them if nobody searches |

**Three lessons:**
1. **Most searches are for a lab by name** (Glidewell 10K–100K, Dandy 1K–10K, JS Dental, Arklign and others). Our phrase keywords would match "glidewell dental lab", so those names are now negatives.
2. **Dentures, orthodontic appliances, aligners and night guards** are a large share of lab searches. STEPBAE doesn't make them, so they're negatives too.
3. **The website-based run came back with patient terms** ("dentist", "tooth doctor"). Google reads partnership.html as a dentist's page, not a lab's. More lab vocabulary on that page (dental lab services, digital dental lab, implant lab) will help both ads and SEO.

**Budget:**
- Starting max CPC by ad group: Digital, Veneers and Implant $10; Core, Switching and Crowns $8; Local $7; Wax-ups $6; the head term $5. They're in `adgroups.csv`.
- **The full plan:** 20 clicks a day × about $9 ≈ **$180/day**.
- **Recommended start: $50/day** (about $1,500 a month) for 3 weeks. That's enough to learn the real cost per click and lead rate before scaling.

## Mastering Keyword Planner

The keyword list above is built from how dentists search. **Keyword Planner tells us which of those searches actually happen, and what a click costs.** Do this once now, then once a month.

1. Go to **ads.google.com → Tools → Planning → Keyword Planner**. If you don't have a Google Ads account, create one. When it pushes you to "create a campaign", choose **Switch to Expert Mode**, then **Create an account without a campaign**.
2. Click **Discover new keywords** and set:
   - **Location:** United States
   - **Language:** English
   - **Network:** Google
   - **Date range:** last 12 months
3. **Run 1.** Paste these 10 seeds: `dental lab, dental laboratory, digital dental lab, veneer lab, all on x lab, zirconia crown lab, implant dental lab, cosmetic dental lab, itero lab, full service dental lab`
4. **Run 2.** Choose **Start with a website** and enter `https://www.stepbae.com/partnership.html`.
5. **Run 3.** Choose **Get search volume and forecasts → Upload file**, and upload `keywords.csv` to get numbers for every keyword in the plan.
6. In each run, click **Download keyword ideas → .csv**, and send me the 3 files.

**Then I will:**
- Drop keywords with no searches.
- Add every strong idea Google found that we missed.
- Sort them by intent and set a starting bid for each from the "top of page bid (high)" column.
- Set the daily budget with this formula: **budget = 20 clicks a day × the average top-of-page bid for P1 keywords.**

**Reading the columns:**
- **Avg. monthly searches:** how many people search it.
- **Top of page bid (low/high):** what a click in the top spots costs. The high end is the real price for B2B.
- **Competition:** how many advertisers bid on it. It's not how hard the keyword is to win.

## Campaign settings (one Search campaign)

- **Networks:** Search only. **Untick** Search Partners and Display: they bring cheap, unqualified clicks.
- **Locations:** United States. Choose **"Presence: people in or regularly in"**, not "interest". Add a +20% bid boost for North Carolina and South Carolina.
- **Schedule:** Mon–Fri, 7 am–9 pm Eastern, and Sat 8 am–1 pm. Dentists search before patients arrive, at lunch and in the evening.
- **Bidding:** start with **Maximize clicks**, capped at the Keyword Planner high bid. After 15–30 leads, switch to **Maximize conversions**, then **Target CPA**.
- **Ads:** one responsive search ad per ad group (15 headlines, 4 descriptions) in `ads.csv`. Pin "STEPBAE Dental Lab" to headline position 1 in the Core group only.
- **Assets:**
  - Sitelinks: Veneers, All-on-X, Send Your First Case, Our Craftsmanship.
  - Callouts: Every Scanner Accepted, 10 Business Days, 5-Year Warranty, Handmade in NC, ACH With No Fees, No Physical Impressions, 15% Off First Case, Master Ceramists.
  - Add the logo and business name.
- **Conversion:** in Google Analytics, mark `generate_lead` as a **key event**. Link Analytics to Google Ads (Admin → Product links), then import it as the **primary** conversion. Turn on **auto-tagging**.

## Before launch (order matters)

1. **Push the site.** Google Analytics, lead tracking and the terms page are all still on hold. Without the push, Ads can't see a single lead. **Don't spend a dollar before this.**
2. Run Keyword Planner and send me the 3 CSVs. I finalize keywords, bids and budget.
3. Import into **Google Ads Editor**: `keywords.csv`, `negatives.csv`, `ads.csv`.
4. Send one test lead through the partnership form and confirm it shows in Analytics under **Realtime → Key events**.
5. Launch.

## The weekly routine (15 minutes)

1. **Search terms report:** add every patient, job or off-topic search as a negative. This is how you become king of keywords: every week, the list gets cleaner and cheaper.
2. **Keywords with spend over 2× your target cost per lead and no leads:** pause them.
3. **Searches that brought leads:** add them as exact-match keywords.
4. **Ads:** after 2 weeks, replace the weakest headlines (rated "Low" in asset performance).

## Later phases

- **Landing pages per theme** (veneers, All-on-X, digital). A dentist searching "all on x lab" converts better on an All-on-X page than on the general partnership page.
- **Remarketing:** show ads to dentists who visited but didn't sign up. It needs the push plus a Google Ads tag.
- **Competitor names:** only bid on them if the basics are profitable, and never put a competitor's name in the ad text.
