# 🚀 Notion Career Transition Command Center Builder

> **Blueprint Target:** Google PM Apprenticeship → New Role (Sep '26 – Mar '27)  
> **Architecture:** 1 Master Dashboard + 7 Relational Databases + STAR Review Template + 5-Part Case Study CMS

This package automates the generation of your complete Notion Career Command Center directly in your Notion workspace via the Notion API.

---

## 🏗️ Architecture & Layout

```
🚀 Career Command Center (Home/Dashboard)
├── 🗺️ Roadmap Tracker (Database: Timeline, Kanban, Category views)
├── 💼 Portfolio Projects (Database: 5-part Case Study subpage templates)
├── ✍️ Content & Newsletter (Database: Content calendar & post themes)
├── 🤝 Networking CRM (Database: Touchpoint cadences & track alignment)
├── 📋 Job Applications (Database: Live pipeline board & linked contacts)
├── 📆 Weekly Reviews (Database: STAR format retro logs)
└── 📚 Resource Vault (Database: PM frameworks & reference library)
```

---

## ⚡ Quick Setup (Under 2 Minutes)

### Step 1: Create a Notion Internal Integration
1. Go to [notion.so/my-integrations](https://www.notion.so/my-integrations) (or Settings & Members → Connections → Develop integrations).
2. Click **"+ New integration"**.
3. Name it (e.g., `Career Command Center Builder`), associate it with your workspace, and click **Submit**.
4. Copy the **"Internal Integration Secret"** (starts with `secret_...`).

### Step 2: Share a Notion Page with Your Integration
1. In your Notion workspace, open an existing page or create a new empty page (e.g., "Home" or "Career").
2. Click the **`...`** (three dots) in the top-right corner of the page.
3. Scroll down and click **"Connections"** → **"Connect to"** (or "Add connections").
4. Select your integration name (`Career Command Center Builder`).
5. Copy the **Page ID** from your browser URL:
   - For `https://www.notion.so/workspace/Career-1a2b3c4d5e6f7g8h9i0j...`, the Page ID is `1a2b3c4d5e6f7g8h9i0j...` (or the 32-character string at the end).

### Step 3: Add Credentials to `config.json`
Open [`config.json`](file:///Users/shrutidutta/.gemini/antigravity-ide/scratch/notion-career-command-center/config.json) and replace the placeholders:

```json
{
  "NOTION_TOKEN": "secret_YOUR_NOTION_INTEGRATION_TOKEN_HERE",
  "PARENT_PAGE_ID": "YOUR_PARENT_PAGE_ID_HERE"
}
```

*(Alternatively, you can export `NOTION_TOKEN` and `PARENT_PAGE_ID` as environment variables).*

### Step 4: Run the Builder
Run the Python builder script:

```bash
python3 build_notion_workspace.py
```

*Or if you prefer Node.js (v18+):*

```bash
node build_notion_workspace.js
```

---

## 📦 What the Builder Creates Automatically

1. **🚀 Master Dashboard (Home):**
   - **Countdown & Sprint Callout:** Visual countdown to March 31, 2027 completion target and operating principles.
   - **KPI Summary Row:** Roadmap completion progress, portfolio projects shipped, published articles, and active networking touchpoints.
   - **This Week's Focus:** Master filter list for high-priority tasks (🔴 High Priority & Status ≠ Done).
   - **Monthly Focus Toggles:** Pre-structured focus areas from Sep '26 to Mar '27 across all 4 phases (Foundation, Build Proof, Position, Interview Sprint).
   - **Operating Protocol:** Morning routine (5 min) and Friday weekly review checklist (20 min).

2. **💼 Portfolio Projects Database:**
   - Preloaded with sample agentic PM tools and analytics case studies.
   - Includes the 5-part subpage structure: `1. Problem` → `2. Process Map` → `3. Solution Architecture` → `4. Key Metrics` → `5. Lessons Learned`.

3. **🗺️ Roadmap Tracker Database:**
   - 4 Transition Phases, Effort sizing (S/M/L), Priorities (🔴/🟡/🟢), and bi-directional relation to Portfolio Projects.
   - Pre-seeded with key milestones across skill building, portfolio creation, networking, and application sprints.

4. **✍️ Content & Newsletter Database:**
   - Preloaded with content themes (AI+Ops, SQL tips, Process teardowns, Agentic workflows).

5. **🤝 Networking CRM Database:**
   - 4 Career Tracks: AI-PM, Automation, Vendor Ops, AI Product Ops.
   - Last Contact tracking to prevent relationships from going cold.

6. **📋 Job Applications Database:**
   - Stage-by-stage pipeline CRM (Preparing → Applied → Recruiter Screen → Interview Loop → Offer).
   - Connected relation to Networking CRM for quick interview prep.

7. **📆 Weekly Reviews Database:**
   - Preloaded with weekly entries and STAR reflection prompts (Situation, Task, Action, Result) for interview stories.

8. **📚 Resource Vault Database:**
   - Curated PM frameworks, AI/ML tools, and interview study guides.
