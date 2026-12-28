# DEFLOCK NWA — ALPR Surveillance Tracker

[![Website](https://img.shields.io/badge/Website-deflocknwa.org-10b981?style=flat-square)](https://deflocknwa.org/)
[![License: Unlicense](https://img.shields.io/badge/License-Unlicense-green?style=flat-square)](LICENSE)
[![Nightly Intelligence](https://github.com/Steve-Madden-Commits/deflock-nwa/actions/workflows/nightly-curator.yml/badge.svg)](https://github.com/Steve-Madden-Commits/deflock-nwa/actions/workflows/nightly-curator.yml)
[![Stack](https://img.shields.io/badge/Stack-Static%20HTML%20%7C%20Vanilla%20JS%20%7C%20Python-informational?style=flat-square)](#tech-stack)

**Automated License Plate Reader (ALPR) surveillance accountability for Northwest Arkansas.**

Tracking Flock Safety camera deployments across Benton and Washington counties. Over 120+ warrantless vehicular surveillance cameras monitor daily travel across Fayetteville, Springdale, Rogers, Bentonville, and surrounding municipalities. No public referendum was held. No warrant is required.

Visit the live production site at **[deflocknwa.org](https://deflocknwa.org/)**.

---

## Key Features

- **Curated Intelligence & News Feed**: Tracks national and local ALPR reporting, categorizing stories into community victories (`win`) and documented abuses/misuses (`flag`). Served statically from `data/news.json` with a zero-dependency RSS 2.0 feed at [`feed.xml`](feed.xml).
- **Documented Abuse Counter**: Displays the nightly-synced Institute for Justice ALPR abuse case count from `data/stats.json` (with a static fallback embedded in `index.html`).
- **Nightly Curator Pipeline**: Headless Python script (`scripts/curate_news.py`) running daily via GitHub Actions to ingest RSS feeds, filter out off-topic and pre-2025 articles, score relevance/authority/locality using word-boundary regex matching, and update `data/news.json`, `data/stats.json`, `feed.xml`, and the `index.html` fallback count.
- **Arkansas FOIA Request Generator**: Interactive generator calibrated for Arkansas Freedom of Information Act (A.C.A. § 25-19-101 et seq.) requests with 3-day turnaround notices and 1-click clipboard copying (with `execCommand` fallback). Includes presets for:
  - City of Rogers
  - City of Fayetteville
  - City of Bentonville
  - City of Springdale
  - Benton County Sheriff's Office
  - Washington County Sheriff's Office
- **Direct Municipal Action**: Meeting schedules, locations, and public comment details for Benton and Washington county councils and quorum courts.
- **Technical Dossier & Dispatches**: Editorial breakdowns of Flock vehicle-capture data fields, Fourth Amendment implications, cross-jurisdiction sharing, and local council debriefs.
- **Privacy-Preserving Support**: Direct cryptocurrency donation addresses (Monero prioritized for financial privacy) to support FOIA filings and infrastructure.
- **Zero-Telemetry Commitment**: Static frontend with no cookies, analytics SDKs, tracking pixels, fingerprinting, or visitor logging proxies.

---

## Project Structure

```
deflock-nwa/
├── .github/
│   └── workflows/
│       └── nightly-curator.yml  # SHA-pinned nightly ingestion & sync workflow
├── .well-known/
│   └── security.txt             # RFC 9116 vulnerability disclosure policy
├── assets/
│   ├── css/
│   │   └── custom.css           # Legacy stylesheet (not loaded by current index.html)
│   ├── js/
│   │   ├── app.js               # Legacy client script (archived; zero-proxy hardened)
│   │   └── map-data.js          # ALPR camera coordinate dataset (pending map re-enable)
│   ├── favicon.svg              # Site vector icon
│   └── og-image.png             # 1200×630 Open Graph / social preview card
├── data/
│   ├── news.json                # Curated, scored, and categorized news dataset
│   └── stats.json               # Nightly-synced IJ ALPR abuse case count
├── scripts/
│   └── curate_news.py           # Zero-dependency RSS ingest, filter, scorer & feed generator
├── AGENTS.md                    # Operational, privacy, and schema rules
├── CNAME                        # Custom domain pointer (deflocknwa.org)
├── feed.xml                     # Generated RSS 2.0 feed for privacy-friendly readers
├── index.html                   # Production single-page application (inline CSS/JS & SEO)
├── LICENSE                      # Public domain dedication (The Unlicense)
├── README.md                    # Project documentation & maintainer guide
├── robots.txt                   # Search crawler and content-signal directives
├── security.txt                 # Root mirror of .well-known/security.txt
└── sitemap.xml                  # Canonical search sitemap
```

> **Note:** The interactive Leaflet map and legacy assets (`assets/js/app.js`, `assets/js/map-data.js`, `assets/css/custom.css`) are currently retained in the repository for archival/future use and are **not** loaded by `index.html` pending a privacy-friendly tile source.

---

## Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| **Frontend** | Static HTML5 + Tailwind CSS + inline vanilla JS | Zero-build single-page site (`index.html`) |
| **Typography** | `Outfit`, `Inter`, `JetBrains Mono` | Display, editorial copy, and monospace data readouts |
| **News Automation** | Python 3 stdlib (`urllib`, `xml.etree`, `json`, `re`) | Zero-dependency RSS ingestion, filtering, scoring, and `feed.xml` generation |
| **CI/CD** | GitHub Actions (`nightly-curator.yml`) | SHA-pinned nightly cron with job-scoped write permissions |
| **Hosting** | GitHub Pages | Static hosting with custom domain (`deflocknwa.org`) and enforced HTTPS |

---

## Quick Start (Local Preview)

The site is 100% static and requires no compilation, bundler, or package manager.

### 1. Serve the Website Locally

```bash
# Clone the repository
git clone https://github.com/Steve-Madden-Commits/deflock-nwa.git
cd deflock-nwa

# Serve with Python 3
python3 -m http.server 8080
```

Open `http://localhost:8080` in your browser.

### 2. Run the News Ingestion Pipeline

```bash
python3 scripts/curate_news.py
```

The script:
1. Refreshes `data/stats.json` (and syncs the fallback `#ij-abuse-count` in `index.html`). Accepts an optional `ABUSE_CASES` environment variable override.
2. Queries Google News RSS for Flock Safety and Arkansas ALPR reporting.
3. Filters out pre-2025 articles and off-topic noise via word-boundary regexes and exclusion patterns.
4. Scores candidates (0–100) by locality, source authority, and win/flag signal.
5. Preserves all manually pinned (`"pinned": true`) entries, writes `data/news.json`, and regenerates `feed.xml`.

---

## Automation & Security

- **Schedule**: [`.github/workflows/nightly-curator.yml`](.github/workflows/nightly-curator.yml) runs daily at **06:00 UTC (1:00 AM CST)** with `timeout-minutes: 5`.
- **Supply-Chain Hardening**: Workflow actions (`actions/checkout`, `actions/setup-python`) are pinned to full commit SHAs, top-level permissions default to `{}`, and `contents: write` is scoped solely to the `curate-and-rank` job.
- **Vulnerability Disclosure**: See [`.well-known/security.txt`](.well-known/security.txt) (canonical) or contact `deflocknwa@proton.me`.

---

## Privacy, OpSec & Store Policy

- **Zero Telemetry on the Main Site**: No cookies, analytics SDKs, tracking pixels, remote logging scripts, or third-party RSS proxies.
- **PII Protection**:
  - Public contact uses only `deflocknwa@proton.me`.
  - Git author and committer emails must use `deflocknwa@proton.me` (do not commit personal names, emails, or local OS paths).
  - FOIA templates use bracketed placeholders (`[YOUR NAME]`, `[YOUR EMAIL]`, `[YOUR MAILING ADDRESS]`).
- **Store / Merch Separation (Planned)**: Any future store or checkout flow should be isolated on a separate subdomain or external processor—never embed third-party cart/analytics widgets directly inside `index.html`. Do not expose personal return addresses on fulfillment shipments.

---

## Data Sources & Contributing

Camera observations and intelligence updates rely on public records and open-source reporting:

- **Physical Observations**: Volunteer field verification across Benton and Washington counties.
- **OpenStreetMap & DeFlock**: Upstream submissions to [deflock.org](https://deflock.org).
- **Public Disclosures & FOIA**: City council minutes, purchasing requisitions, contracts, and responsive records under the Arkansas FOIA.

### Camera Node Schema (`assets/js/map-data.js`)

All markers in `NWA_ALPR_MARKERS` must follow the schema defined in [`AGENTS.md`](AGENTS.md):

```javascript
{
  id: "NWA-XXX",                 // Unique sequential ID
  lat: 36.XXXX,                  // Latitude (float)
  lng: -94.XXXX,                 // Longitude (float)
  agency: "Rogers Police Dept",  // Responsible public entity
  operator: "Municipal PD",      // Operator category
  vendor: "Flock Safety",        // Hardware/service provider
  location: "Intersection description",
  corridor: "Travel corridor / arterial",
  status: "active",              // active | inactive | removed
  notes: "Contextual surveillance field notes"
}
```

---

## Resources & Coalitions

- [DeFlock.org](https://deflock.org) — Global open-source map of ALPR cameras.
- [EFF Atlas of Surveillance](https://atlasofsurveillance.org/) — Documenting police surveillance technology.
- [ACLU of Arkansas](https://www.acluarkansas.org/) — Defending civil liberties and privacy rights statewide.
- [Institute for Justice (IJ)](https://ij.org/) — Challenging warrantless dragnet surveillance nationwide.
- [404 Media](https://www.404media.co/) — Investigative coverage of surveillance tech and data brokering.

---

## License

Dedicated to the public domain under the [Unlicense](LICENSE). Share, mirror, fork, and adapt freely.
