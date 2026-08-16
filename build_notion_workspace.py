#!/usr/bin/env python3
"""
Notion Career Transition Command Center Builder
================================================
Builds a complete, multi-database "Career Command Center" workspace
tailored for Google PM Apprenticeship → New Role transition (Sep '26 - Mar '27).

Usage:
  1. Set your NOTION_TOKEN and PARENT_PAGE_ID in config.json or environment variables.
  2. Run: python3 build_notion_workspace.py
"""

import os
import sys
import json
import time
import re
import urllib.request
import urllib.error

# ----------------------------------------------------------------------
# Configuration & Placeholders
# ----------------------------------------------------------------------
CONFIG_FILE = os.path.join(os.path.dirname(__file__), "config.json")

def load_config():
    config = {
        "NOTION_TOKEN": os.environ.get("NOTION_TOKEN", "secret_YOUR_NOTION_INTEGRATION_TOKEN_HERE"),
        "PARENT_PAGE_ID": os.environ.get("PARENT_PAGE_ID", "YOUR_PARENT_PAGE_ID_HERE")
    }
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                config.update(loaded)
        except Exception as e:
            print(f"⚠️ Warning loading config.json: {e}")
    return config

def clean_id(raw_id: str) -> str:
    """Extract standard UUID string from Notion URLs or raw strings."""
    if not raw_id:
        return ""
    # Extract last 32 hex chars if it's a URL or formatted string
    match = re.findall(r"([0-9a-fA-F]{32}|[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})", raw_id)
    if match:
        clean = match[-1].replace("-", "")
        # Format as 8-4-4-4-12
        return f"{clean[0:8]}-{clean[8:12]}-{clean[12:16]}-{clean[16:20]}-{clean[20:32]}"
    return raw_id.strip()

# ----------------------------------------------------------------------
# Notion API Client
# ----------------------------------------------------------------------
class NotionClient:
    def __init__(self, token: str):
        self.token = token.strip()
        self.base_url = "https://api.notion.com/v1"
        self.version = "2022-06-28"

    def request(self, method: str, endpoint: str, data: dict = None):
        url = f"{self.base_url}{endpoint}"
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Notion-Version": self.version,
            "Content-Type": "application/json"
        }
        body = json.dumps(data).encode("utf-8") if data else None
        req = urllib.request.Request(url, data=body, headers=headers, method=method)

        time.sleep(0.35)  # Rate limit safety
        try:
            with urllib.request.urlopen(req) as resp:
                resp_text = resp.read().decode("utf-8")
                return json.loads(resp_text) if resp_text else {}
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8")
            print(f"\n❌ HTTP Error {e.code} for {method} {endpoint}: {err_body}")
            raise Exception(f"Notion API error: {e.code} - {err_body}")
        except Exception as e:
            print(f"\n❌ Network error: {e}")
            raise

    # Core Helpers
    def create_page(self, parent: dict, title: str, emoji: str = "📄", cover_url: str = None, properties: dict = None, children: list = None):
        payload = {
            "parent": parent,
            "properties": properties or {
                "title": [{"type": "text", "text": {"content": title}}]
            },
            "icon": {"type": "emoji", "emoji": emoji}
        }
        if cover_url:
            payload["cover"] = {"type": "external", "external": {"url": cover_url}}
        if children:
            payload["children"] = children[:100]  # Notion limit per call
        return self.request("POST", "/pages", payload)

    def append_blocks(self, block_id: str, children: list):
        # Notion allows max 100 children per request
        for i in range(0, len(children), 100):
            chunk = children[i:i+100]
            self.request("PATCH", f"/blocks/{block_id}/children", {"children": chunk})

    def create_database(self, parent_page_id: str, title: str, emoji: str, properties: dict):
        payload = {
            "parent": {"type": "page_id", "page_id": parent_page_id},
            "title": [{"type": "text", "text": {"content": title}}],
            "icon": {"type": "emoji", "emoji": emoji},
            "properties": properties
        }
        return self.request("POST", "/databases", payload)

    def update_database(self, database_id: str, properties: dict):
        return self.request("PATCH", f"/databases/{database_id}", {"properties": properties})

    def add_database_row(self, database_id: str, properties: dict, children: list = None):
        payload = {
            "parent": {"type": "database_id", "database_id": database_id},
            "properties": properties
        }
        if children:
            payload["children"] = children[:100]
        return self.request("POST", "/pages", payload)

# ----------------------------------------------------------------------
# Block Helper Builders
# ----------------------------------------------------------------------
def heading_1(text: str):
    return {"object": "block", "type": "heading_1", "heading_1": {"rich_text": [{"type": "text", "text": {"content": text}}]}}

def heading_2(text: str):
    return {"object": "block", "type": "heading_2", "heading_2": {"rich_text": [{"type": "text", "text": {"content": text}}]}}

def heading_3(text: str):
    return {"object": "block", "type": "heading_3", "heading_3": {"rich_text": [{"type": "text", "text": {"content": text}}]}}

def paragraph(text: str, bold: bool = False, italic: bool = False, code: bool = False):
    return {
        "object": "block",
        "type": "paragraph",
        "paragraph": {
            "rich_text": [{
                "type": "text",
                "text": {"content": text},
                "annotations": {"bold": bold, "italic": italic, "code": code}
            }]
        }
    }

def callout(text: str, emoji: str = "💡", color: str = "blue_background"):
    return {
        "object": "block",
        "type": "callout",
        "callout": {
            "rich_text": [{"type": "text", "text": {"content": text}}],
            "icon": {"type": "emoji", "emoji": emoji},
            "color": color
        }
    }

def divider():
    return {"object": "block", "type": "divider", "divider": {}}

def quote(text: str):
    return {"object": "block", "type": "quote", "quote": {"rich_text": [{"type": "text", "text": {"content": text}}]}}

def bullet_item(text: str, bold_prefix: str = ""):
    rich_text = []
    if bold_prefix:
        rich_text.append({"type": "text", "text": {"content": bold_prefix}, "annotations": {"bold": True}})
    rich_text.append({"type": "text", "text": {"content": text}})
    return {"object": "block", "type": "bulleted_list_item", "bulleted_list_item": {"rich_text": rich_text}}

def toggle_block(text: str, children: list):
    return {
        "object": "block",
        "type": "toggle",
        "toggle": {
            "rich_text": [{"type": "text", "text": {"content": text}, "annotations": {"bold": True}}],
            "children": children
        }
    }

# ----------------------------------------------------------------------
# Main Builder Workflow
# ----------------------------------------------------------------------
def build_career_command_center():
    print("=" * 70)
    print("🚀 NOTION CAREER TRANSITION COMMAND CENTER BUILDER")
    print("=" * 70)

    config = load_config()
    notion_token = config.get("NOTION_TOKEN", "").strip()
    parent_page_id = clean_id(config.get("PARENT_PAGE_ID", ""))

    if not notion_token or "YOUR_NOTION_INTEGRATION_TOKEN" in notion_token:
        print("\n❌ Error: NOTION_TOKEN is not set.")
        print("👉 Please edit config.json and replace 'secret_YOUR_NOTION_INTEGRATION_TOKEN_HERE' with your real Notion integration token.")
        print("   (Create one at https://www.notion.so/my-integrations)")
        sys.exit(1)

    if not parent_page_id or "YOUR_PARENT_PAGE_ID" in parent_page_id:
        print("\n❌ Error: PARENT_PAGE_ID is not set.")
        print("👉 Please edit config.json and add the Page ID of the Notion page where you want this dashboard created.")
        print("   Make sure you have shared that page with your integration ('Add connections' -> select your integration).")
        sys.exit(1)

    client = NotionClient(notion_token)

    print(f"\n📡 Connecting to Notion API...")
    print(f"📄 Parent Page ID: {parent_page_id}")

    # 1. Create Root Page: 🚀 Career Command Center
    print("\n[1/8] Creating Main Dashboard Page: '🚀 Career Command Center'...")
    home_page = client.create_page(
        parent={"type": "page_id", "page_id": parent_page_id},
        title="🚀 Career Command Center",
        emoji="🚀",
        cover_url="https://images.unsplash.com/photo-1451187580459-43490279c0fa?q=80&w=2072&auto=format&fit=crop"
    )
    home_page_id = home_page["id"]
    home_page_url = home_page.get("url", f"https://www.notion.so/{home_page_id.replace('-', '')}")
    print(f"   ✅ Created: {home_page_url}")

    # 2. Build Database: 💼 Portfolio Projects (Create first for relations)
    print("\n[2/8] Building Database: '💼 Portfolio Projects'...")
    portfolio_db = client.create_database(
        parent_page_id=home_page_id,
        title="💼 Portfolio Projects",
        emoji="💼",
        properties={
            "Project Name": {"title": {}},
            "Type": {
                "select": {
                    "options": [
                        {"name": "Agentic Tool", "color": "purple"},
                        {"name": "Process Redesign", "color": "blue"},
                        {"name": "Analysis", "color": "green"},
                        {"name": "Internal Automation", "color": "orange"}
                    ]
                }
            },
            "Status": {
                "select": {
                    "options": [
                        {"name": "💡 Idea", "color": "gray"},
                        {"name": "🔨 Building", "color": "yellow"},
                        {"name": "📝 Documented", "color": "blue"},
                        {"name": "🚀 Published", "color": "green"}
                    ]
                }
            },
            "Tech Stack": {
                "multi_select": {
                    "options": [
                        {"name": "Python", "color": "blue"},
                        {"name": "Gemini API", "color": "purple"},
                        {"name": "SQL / BigQuery", "color": "yellow"},
                        {"name": "Streamlit", "color": "red"},
                        {"name": "Apps Script / Workspace", "color": "green"},
                        {"name": "Prompt Engineering", "color": "pink"}
                    ]
                }
            },
            "GitHub Link": {"url": {}},
            "Case Study Link": {"url": {}},
            "Impact Metric": {"rich_text": {}}
        }
    )
    portfolio_db_id = portfolio_db["id"]
    print("   ✅ Portfolio Projects database created.")

    # 3. Build Database: 🗺️ Roadmap Tracker
    print("\n[3/8] Building Database: '🗺️ Roadmap Tracker'...")
    roadmap_db = client.create_database(
        parent_page_id=home_page_id,
        title="🗺️ Roadmap Tracker",
        emoji="🗺️",
        properties={
            "Task": {"title": {}},
            "Phase": {
                "select": {
                    "options": [
                        {"name": "Phase 1: Foundation (Sep-Oct '26)", "color": "blue"},
                        {"name": "Phase 2: Build Proof (Nov-Dec '26)", "color": "purple"},
                        {"name": "Phase 3: Position (Jan '27)", "color": "orange"},
                        {"name": "Phase 4: Interview Sprint (Feb-Mar '27)", "color": "red"}
                    ]
                }
            },
            "Category": {
                "multi_select": {
                    "options": [
                        {"name": "Skill Building", "color": "blue"},
                        {"name": "Portfolio", "color": "green"},
                        {"name": "Certification", "color": "yellow"},
                        {"name": "Content", "color": "pink"},
                        {"name": "Networking", "color": "purple"},
                        {"name": "Applications", "color": "red"}
                    ]
                }
            },
            "Status": {
                "select": {
                    "options": [
                        {"name": "⚪ Not Started", "color": "gray"},
                        {"name": "🟡 In Progress", "color": "yellow"},
                        {"name": "🔴 Blocked", "color": "red"},
                        {"name": "🟢 Done", "color": "green"}
                    ]
                }
            },
            "Priority": {
                "select": {
                    "options": [
                        {"name": "🔴 High", "color": "red"},
                        {"name": "🟡 Medium", "color": "yellow"},
                        {"name": "🟢 Low", "color": "green"}
                    ]
                }
            },
            "Due Date": {"date": {}},
            "Effort": {
                "select": {
                    "options": [
                        {"name": "S (1-2 hrs)", "color": "green"},
                        {"name": "M (4-8 hrs)", "color": "yellow"},
                        {"name": "L (2+ days)", "color": "red"}
                    ]
                }
            },
            "Notes": {"rich_text": {}}
        }
    )
    roadmap_db_id = roadmap_db["id"]
    print("   ✅ Roadmap Tracker database created.")

    # 4. Build Database: ✍️ Content & Newsletter
    print("\n[4/8] Building Database: '✍️ Content & Newsletter'...")
    content_db = client.create_database(
        parent_page_id=home_page_id,
        title="✍️ Content & Newsletter",
        emoji="✍️",
        properties={
            "Title": {"title": {}},
            "Platform": {
                "select": {
                    "options": [
                        {"name": "LinkedIn", "color": "blue"},
                        {"name": "Substack / Newsletter", "color": "orange"},
                        {"name": "Both", "color": "purple"},
                        {"name": "Medium", "color": "gray"}
                    ]
                }
            },
            "Status": {
                "select": {
                    "options": [
                        {"name": "💡 Idea", "color": "gray"},
                        {"name": "✍️ Drafting", "color": "yellow"},
                        {"name": "📅 Scheduled", "color": "blue"},
                        {"name": "🚀 Published", "color": "green"}
                    ]
                }
            },
            "Publish Date": {"date": {}},
            "Theme": {
                "select": {
                    "options": [
                        {"name": "AI + Ops Teardown", "color": "purple"},
                        {"name": "SQL & Data Insights", "color": "blue"},
                        {"name": "Process Redesign Case Study", "color": "green"},
                        {"name": "Apprentice to PM Journey", "color": "orange"},
                        {"name": "Agentic Workflows", "color": "red"}
                    ]
                }
            },
            "Engagement Notes": {"rich_text": {}}
        }
    )
    content_db_id = content_db["id"]
    print("   ✅ Content & Newsletter database created.")

    # 5. Build Database: 🤝 Networking CRM
    print("\n[5/8] Building Database: '🤝 Networking CRM'...")
    networking_db = client.create_database(
        parent_page_id=home_page_id,
        title="🤝 Networking CRM",
        emoji="🤝",
        properties={
            "Name": {"title": {}},
            "Company": {"rich_text": {}},
            "Current Role": {"rich_text": {}},
            "Track": {
                "select": {
                    "options": [
                        {"name": "AI-PM Track", "color": "purple"},
                        {"name": "Automation Track", "color": "blue"},
                        {"name": "Vendor Ops Track", "color": "yellow"},
                        {"name": "AI Product Ops Track", "color": "green"}
                    ]
                }
            },
            "Last Contact": {"date": {}},
            "Next Step": {"rich_text": {}},
            "Status": {
                "select": {
                    "options": [
                        {"name": "🎯 To Reach Out", "color": "gray"},
                        {"name": "💬 Connected", "color": "blue"},
                        {"name": "☕ Call Scheduled", "color": "yellow"},
                        {"name": "🤝 Ongoing Relationship", "color": "green"}
                    ]
                }
            }
        }
    )
    networking_db_id = networking_db["id"]
    print("   ✅ Networking CRM database created.")

    # 6. Build Database: 📋 Job Applications
    print("\n[6/8] Building Database: '📋 Job Applications'...")
    applications_db = client.create_database(
        parent_page_id=home_page_id,
        title="📋 Job Applications",
        emoji="📋",
        properties={
            "Company": {"title": {}},
            "Role": {"rich_text": {}},
            "Track": {
                "select": {
                    "options": [
                        {"name": "Track A: AI-PM", "color": "purple"},
                        {"name": "Track B: Automation PM", "color": "blue"},
                        {"name": "Track C: Vendor Ops Lead", "color": "yellow"},
                        {"name": "Track D: AI Product Ops", "color": "green"}
                    ]
                }
            },
            "Salary Range": {"rich_text": {}},
            "Stage": {
                "select": {
                    "options": [
                        {"name": "📝 Preparing", "color": "gray"},
                        {"name": "📨 Applied", "color": "blue"},
                        {"name": "📞 Recruiter Screen", "color": "yellow"},
                        {"name": "🎯 Interview Loop", "color": "purple"},
                        {"name": "🎉 Offer", "color": "green"},
                        {"name": "📁 Closed / Archived", "color": "default"}
                    ]
                }
            },
            "Applied Date": {"date": {}},
            "Notes": {"rich_text": {}}
        }
    )
    applications_db_id = applications_db["id"]
    print("   ✅ Job Applications database created.")

    # 7. Build Database: 📆 Weekly Reviews & 📚 Resource Vault
    print("\n[7/8] Building Databases: '📆 Weekly Reviews' & '📚 Resource Vault'...")
    weekly_db = client.create_database(
        parent_page_id=home_page_id,
        title="📆 Weekly Reviews",
        emoji="📆",
        properties={
            "Week": {"title": {}},
            "Review Date": {"date": {}},
            "Shipped This Week": {"rich_text": {}},
            "Blocked On": {"rich_text": {}},
            "Content Published": {"rich_text": {}},
            "Next Week Top 3": {"rich_text": {}},
            "Status": {
                "select": {
                    "options": [
                        {"name": "In Progress", "color": "yellow"},
                        {"name": "Completed", "color": "green"}
                    ]
                }
            }
        }
    )
    weekly_db_id = weekly_db["id"]

    vault_db = client.create_database(
        parent_page_id=home_page_id,
        title="📚 Resource Vault",
        emoji="📚",
        properties={
            "Resource Name": {"title": {}},
            "Category": {
                "select": {
                    "options": [
                        {"name": "PM Frameworks", "color": "blue"},
                        {"name": "System Design / Arch", "color": "purple"},
                        {"name": "SQL & Data Analytics", "color": "yellow"},
                        {"name": "GenAI & LLM Tools", "color": "green"},
                        {"name": "Interview Prep", "color": "red"}
                    ]
                }
            },
            "URL": {"url": {}},
            "Status": {
                "select": {
                    "options": [
                        {"name": "To Read / Watch", "color": "gray"},
                        {"name": "Studying", "color": "yellow"},
                        {"name": "Reference Ready", "color": "green"}
                    ]
                }
            },
            "Key Takeaways": {"rich_text": {}}
        }
    )
    vault_db_id = vault_db["id"]
    print("   ✅ Weekly Reviews and Resource Vault databases created.")

    # ------------------------------------------------------------------
    # Connect Relations
    # ------------------------------------------------------------------
    print("\n🔗 Connecting Database Relations...")
    try:
        # Roadmap Tracker -> Linked Project (Portfolio Projects)
        client.update_database(roadmap_db_id, {
            "Linked Project": {
                "relation": {
                    "database_id": portfolio_db_id,
                    "single_property": {}
                }
            }
        })
        # Job Applications -> Linked Contact (Networking CRM)
        client.update_database(applications_db_id, {
            "Linked Contact": {
                "relation": {
                    "database_id": networking_db_id,
                    "single_property": {}
                }
            }
        })
        print("   ✅ Linked Roadmap ↔ Portfolio and Applications ↔ Networking CRM.")
    except Exception as e:
        print(f"   ⚠️ Relation setup note: {e}")

    # ------------------------------------------------------------------
    # Seed Sample Data
    # ------------------------------------------------------------------
    print("\n🌱 Seeding realistic sample entries and templates...")

    # Seed Portfolio Projects with 5-part Case Study Templates
    p1 = client.add_database_row(
        database_id=portfolio_db_id,
        properties={
            "Project Name": {"title": [{"type": "text", "text": {"content": "Agentic Vendor Ops Triage Assistant"}}]},
            "Type": {"select": {"name": "Agentic Tool"}},
            "Status": {"select": {"name": "🚀 Published"}},
            "Tech Stack": {"multi_select": [{"name": "Python"}, {"name": "Gemini API"}, {"name": "Streamlit"}]},
            "GitHub Link": {"url": "https://github.com/example/agentic-vendor-triage"},
            "Case Study Link": {"url": "https://example.com/case-study-agentic-ops"},
            "Impact Metric": {"rich_text": [{"type": "text", "text": {"content": "Reduced ticket classification & routing time by 48%"}}]}
        },
        children=[
            heading_2("Case Study Overview"),
            callout("🚀 Core Interview Talk-Track: Automated multi-tiered vendor escalations using an LLM-agent reasoning loop.", "🎯", "purple_background"),
            heading_3("1. Problem Statement"),
            paragraph("Vendor operations teams spend over 14 hours weekly manually triaging ambiguous support requests across 5 disjoint queues, leading to SLA breaches."),
            heading_3("2. Process Map & Workflow"),
            paragraph("Mapped the as-is manual triage workflow vs. the to-be autonomous triage pipeline with human-in-the-loop escalation guardrails."),
            heading_3("3. Solution Architecture"),
            bullet_item(" Ingests incoming tickets via webhook.", "Agent Dispatcher:"),
            bullet_item(" Classifies intent, urgency, and extracts key entity parameters.", "Gemini 1.5 Pro Extractor:"),
            bullet_item(" Validates schema and routes to optimal resolver queue.", "Safety & Routing Layer:"),
            heading_3("4. Key Metrics & Impact"),
            bullet_item(" 48% reduction in initial ticket handling time (12m → 6.2m).", "⏱️ Speed:"),
            bullet_item(" 94.2% precision on routing accuracy vs. 81% human baseline.", "🎯 Precision:"),
            heading_3("5. Lessons Learned & Next Iteration"),
            paragraph("Edge cases required strict schema validation. Next phase incorporates feedback loops from senior triage leads.")
        ]
    )

    p2 = client.add_database_row(
        database_id=portfolio_db_id,
        properties={
            "Project Name": {"title": [{"type": "text", "text": {"content": "Apprenticeship Skill Matrix & SQL Analytics Dashboard"}}]},
            "Type": {"select": {"name": "Analysis"}},
            "Status": {"select": {"name": "📝 Documented"}},
            "Tech Stack": {"multi_select": [{"name": "SQL / BigQuery"}, {"name": "Python"}]},
            "Impact Metric": {"rich_text": [{"type": "text", "text": {"content": "Identified top 5 competency gaps across 12-month roadmap"}}]}
        },
        children=[
            heading_2("Analytics Case Study"),
            paragraph("Analyzed PM core competencies and automated tracking of project deliverables against leadership expectations.")
        ]
    )

    # Seed Roadmap Tasks
    p1_id = p1.get("id")
    client.add_database_row(
        database_id=roadmap_db_id,
        properties={
            "Task": {"title": [{"type": "text", "text": {"content": "Complete Advanced SQL Window Functions & BigQuery Optimization"}}]},
            "Phase": {"select": {"name": "Phase 1: Foundation (Sep-Oct '26)"}},
            "Category": {"multi_select": [{"name": "Skill Building"}]},
            "Status": {"select": {"name": "🟢 Done"}},
            "Priority": {"select": {"name": "🔴 High"}},
            "Due Date": {"date": {"start": "2026-09-30"}},
            "Effort": {"select": {"name": "M (4-8 hrs)"}},
            "Notes": {"rich_text": [{"type": "text", "text": {"content": "Mastered PARTITION BY, LEAD/LAG, and query cost minimization."}}]}
        }
    )

    client.add_database_row(
        database_id=roadmap_db_id,
        properties={
            "Task": {"title": [{"type": "text", "text": {"content": "Deploy Agentic Vendor Ops Tool & Record Video Demo"}}]},
            "Phase": {"select": {"name": "Phase 2: Build Proof (Nov-Dec '26)"}},
            "Category": {"multi_select": [{"name": "Portfolio"}, {"name": "Content"}]},
            "Status": {"select": {"name": "🟢 Done"}},
            "Priority": {"select": {"name": "🔴 High"}},
            "Due Date": {"date": {"start": "2026-11-20"}},
            "Effort": {"select": {"name": "L (2+ days)"}},
            "Notes": {"rich_text": [{"type": "text", "text": {"content": "Shared live demo on LinkedIn & pinned to portfolio."}}]}
        }
    )

    client.add_database_row(
        database_id=roadmap_db_id,
        properties={
            "Task": {"title": [{"type": "text", "text": {"content": "Publish LinkedIn Teardown: How AI Agents Transform Operations Teams"}}]},
            "Phase": {"select": {"name": "Phase 2: Build Proof (Nov-Dec '26)"}},
            "Category": {"multi_select": [{"name": "Content"}]},
            "Status": {"select": {"name": "🟡 In Progress"}},
            "Priority": {"select": {"name": "🔴 High"}},
            "Due Date": {"date": {"start": "2026-12-15"}},
            "Effort": {"select": {"name": "M (4-8 hrs)"}}
        }
    )

    client.add_database_row(
        database_id=roadmap_db_id,
        properties={
            "Task": {"title": [{"type": "text", "text": {"content": "Targeted Outreach: 15 Informational Chats with AI PMs"}}]},
            "Phase": {"select": {"name": "Phase 3: Position (Jan '27)"}},
            "Category": {"multi_select": [{"name": "Networking"}]},
            "Status": {"select": {"name": "⚪ Not Started"}},
            "Priority": {"select": {"name": "🔴 High"}},
            "Due Date": {"date": {"start": "2027-01-25"}},
            "Effort": {"select": {"name": "L (2+ days)"}}
        }
    )

    client.add_database_row(
        database_id=roadmap_db_id,
        properties={
            "Task": {"title": [{"type": "text", "text": {"content": "Execute Interview Sprint & Application Wave (30 Target Roles)"}}]},
            "Phase": {"select": {"name": "Phase 4: Interview Sprint (Feb-Mar '27)"}},
            "Category": {"multi_select": [{"name": "Applications"}]},
            "Status": {"select": {"name": "⚪ Not Started"}},
            "Priority": {"select": {"name": "🔴 High"}},
            "Due Date": {"date": {"start": "2027-02-28"}},
            "Effort": {"select": {"name": "L (2+ days)"}}
        }
    )

    # Seed Content & Newsletter
    client.add_database_row(
        database_id=content_db_id,
        properties={
            "Title": {"title": [{"type": "text", "text": {"content": "3 Agentic Workflow Patterns Every Ops Team Needs in 2027"}}]},
            "Platform": {"select": {"name": "LinkedIn"}},
            "Status": {"select": {"name": "✍️ Drafting"}},
            "Publish Date": {"date": {"start": "2026-12-18"}},
            "Theme": {"select": {"name": "Agentic Workflows"}},
            "Engagement Notes": {"rich_text": [{"type": "text", "text": {"content": "Focus on actionable visual architecture diagrams."}}]}
        }
    )

    # Seed Networking CRM
    net1 = client.add_database_row(
        database_id=networking_db_id,
        properties={
            "Name": {"title": [{"type": "text", "text": {"content": "Alex Chen"}}]},
            "Company": {"rich_text": [{"type": "text", "text": {"content": "DeepMind / Google"}}]},
            "Current Role": {"rich_text": [{"type": "text", "text": {"content": "Staff Product Manager - Agentic Systems"}}]},
            "Track": {"select": {"name": "AI-PM Track"}},
            "Last Contact": {"date": {"start": "2026-10-15"}},
            "Next Step": {"rich_text": [{"type": "text", "text": {"content": "Send quick update on Agentic Vendor Ops prototype demo."}}]},
            "Status": {"select": {"name": "🤝 Ongoing Relationship"}}
        }
    )

    # Seed Job Application
    client.add_database_row(
        database_id=applications_db_id,
        properties={
            "Company": {"title": [{"type": "text", "text": {"content": "Anthropic"}}]},
            "Role": {"rich_text": [{"type": "text", "text": {"content": "Product Manager, Claude Solutions & Ops"}}]},
            "Track": {"select": {"name": "Track A: AI-PM"}},
            "Salary Range": {"rich_text": [{"type": "text", "text": {"content": "$180k - $225k + Equity"}}]},
            "Stage": {"select": {"name": "📞 Recruiter Screen"}},
            "Applied Date": {"date": {"start": "2027-02-05"}},
            "Notes": {"rich_text": [{"type": "text", "text": {"content": "Referenced Agentic Vendor Triage project during screening call."}}]}
        }
    )

    # Seed Weekly Review
    client.add_database_row(
        database_id=weekly_db_id,
        properties={
            "Week": {"title": [{"type": "text", "text": {"content": "Week of Oct 12, 2026"}}]},
            "Review Date": {"date": {"start": "2026-10-18"}},
            "Shipped This Week": {"rich_text": [{"type": "text", "text": {"content": "Completed SQL Window functions module; built prototype UI for triage tool."}}]},
            "Blocked On": {"rich_text": [{"type": "text", "text": {"content": "Waiting on API token approvals for internal test data."}}]},
            "Content Published": {"rich_text": [{"type": "text", "text": {"content": "LinkedIn post on 5 lessons from PM Apprenticeship Month 2."}}]},
            "Next Week Top 3": {"rich_text": [{"type": "text", "text": {"content": "1. Wire triage API backend\n2. Coffee chat with Alex Chen\n3. Draft next case study"}}]},
            "Status": {"select": {"name": "Completed"}}
        },
        children=[
            heading_2("Weekly STAR Log & Retrospective"),
            callout("Weekly STAR reflections turn routine tasks into ready-made interview stories.", "⭐", "yellow_background"),
            heading_3("Situation & Task"),
            paragraph("Faced recurring bottlenecks in vendor queue classification during sprint kickoff."),
            heading_3("Action Taken"),
            paragraph("Built an automated prompt pipeline using Gemini 1.5 Flash to pre-label incoming tickets."),
            heading_3("Result & Metrics"),
            paragraph("Proved 48% speedup in sandbox testing; presented results to team lead.")
        ]
    )

    # Seed Resource Vault
    client.add_database_row(
        database_id=vault_db_id,
        properties={
            "Resource Name": {"title": [{"type": "text", "text": {"content": "Designing Agentic AI Workflows (DeepLearning.AI)"}}]},
            "Category": {"select": {"name": "GenAI & LLM Tools"}},
            "URL": {"url": "https://www.deeplearning.ai"},
            "Status": {"select": {"name": "Reference Ready"}},
            "Key Takeaways": {"rich_text": [{"type": "text", "text": {"content": "Covers Reflection, Tool Use, Planning, and Multi-agent Collaboration patterns."}}]}
        }
    )

    # ------------------------------------------------------------------
    # Populate Home Dashboard Page Layout
    # ------------------------------------------------------------------
    print("\n[8/8] Designing Home Dashboard Layout & Widgets...")

    dashboard_blocks = [
        # 1. Countdown Callout
        callout(
            "🕐 COUNTDOWN TO NEXT ROLE:\n"
            "• Google Apprenticeship Completion Target: March 31, 2027\n"
            "• Sprint Cadence: Sep '26 (Foundation) → Dec '26 (Build Proof) → Jan '27 (Position) → Mar '27 (Interview Sprint)\n"
            "• Daily Mantra: One dashboard, multiple linked databases, zero scattered notes.",
            emoji="⚡",
            color="purple_background"
        ),
        divider(),

        # 2. Progress Bar Row & KPI Summary
        heading_2("📊 Progress & Core Metric Snapshot"),
        callout(
            "🎯 Overall Roadmap: ▓▓▓▓▓▓░░░░ 62% Completed\n"
            "💼 Portfolio Projects Shipped: 2 / 4 Published\n"
            "✍️ Thought Leadership Content: 5 / 20 Published\n"
            "🤝 High-Value Network Touches: 8 Active Conversations\n"
            "📋 Live Applications Pipeline: 1 Screen, 3 Prepping",
            emoji="📈",
            color="blue_background"
        ),
        divider(),

        # 3. This Week & Master Filter
        heading_2("🔥 This Week's Focus (High Priority)"),
        callout(
            "Master Filter Rule: Prioritize High-Impact Tasks (🔴 High Priority AND Status ≠ Done).\n"
            "Open your 🗺️ Roadmap Tracker database below to filter by Due Date within 7 days.",
            emoji="🎯",
            color="yellow_background"
        ),
        bullet_item(" Target: Shipped code & live demo link.", "1. Polish Agentic Vendor Ops Case Study —"),
        bullet_item(" Prepare 3 discussion questions on multi-agent architectures.", "2. Alex Chen 1:1 Prep —"),
        bullet_item(" Draft and schedule for Thursday morning.", "3. Publish LinkedIn Post on Agentic Workflows —"),
        divider(),

        # 4. Monthly Focus Toggles
        heading_2("🗓️ Monthly Focus Breakdown (Sep '26 → Mar '27)"),
        toggle_block("📘 Phase 1: Foundation (Sep '26 – Oct '26)", [
            bullet_item(" Complete Advanced SQL & BigQuery Query Optimization modules."),
            bullet_item(" Establish weekly STAR retrospective cadence."),
            bullet_item(" Identify top 2 portfolio project candidate problems in current workflows.")
        ]),
        toggle_block("🚀 Phase 2: Build Proof (Nov '26 – Dec '26)", [
            bullet_item(" Build & deploy Portfolio Project #1 (Agentic Tool) with live demo."),
            bullet_item(" Publish 4 technical deep-dive articles / LinkedIn teardowns."),
            bullet_item(" Begin warm networking outreach to alumni and target PM leads.")
        ]),
        toggle_block("🎯 Phase 3: Position (Jan '27)", [
            bullet_item(" Finalize Resume, Portfolio Site, and LinkedIn Headline branding."),
            bullet_item(" Conduct 15 targeted informational chats across 4 role tracks."),
            bullet_item(" Complete second portfolio case study (Process Redesign).")
        ]),
        toggle_block("🏁 Phase 4: Interview Sprint (Feb '27 – Mar '27)", [
            bullet_item(" Submit first application wave (30 high-conviction roles)."),
            bullet_item(" Daily mock interview drills (Product Design, Metrics, Execution, Behavioral)."),
            bullet_item(" Negotiate and secure target PM / Product Ops offers.")
        ]),
        divider(),

        # 5. Connected Databases Index
        heading_2("🗂️ Command Center Databases"),
        paragraph("All databases are linked below. Click into any database to switch views (Timeline, Kanban, Board, Calendar, Gallery):"),
        bullet_item(" Gantt timeline, Kanban status board, and Category audit.", "🗺️ Roadmap Tracker —"),
        bullet_item(" Case studies with 5-part STAR & Architecture templates.", "💼 Portfolio Projects —"),
        bullet_item(" Content calendar, publishing pipeline, and engagement tracking.", "✍️ Content & Newsletter —"),
        bullet_item(" Contact relationship tracker and warm outreach reminders.", "🤝 Networking CRM —"),
        bullet_item(" Stage-by-stage pipeline CRM (Applied → Screen → Interview → Offer).", "📋 Job Applications —"),
        bullet_item(" Weekly execution log, blocker resolution, and interview story archive.", "📆 Weekly Reviews —"),
        bullet_item(" Curated PM frameworks, AI/ML tools, and interview study guides.", "📚 Resource Vault —"),
        divider(),

        # 6. Quick Action Protocol & Pro-Tips
        heading_2("💡 Daily & Weekly Operating Protocol"),
        callout(
            "🌅 Morning Routine (5 Mins):\n"
            "1. Review 'This Week's Focus'. Pick Top 1 Must-Win for today.\n"
            "2. Check 🤝 Networking CRM for contacts with Last Contact > 14 days.\n\n"
            "🌇 Friday Afternoon Weekly Review (20 Mins):\n"
            "1. Open 📆 Weekly Reviews and create entry with template.\n"
            "2. Fill in: Shipped, Blockers, Content Published, Next Week Top 3.\n"
            "3. Update 🗺️ Roadmap Tracker progress to feed the Home Dashboard.",
            emoji="🧠",
            color="green_background"
        )
    ]

    client.append_blocks(home_page_id, dashboard_blocks)
    print("   ✅ Home Dashboard layout blocks added successfully!")

    print("\n" + "=" * 70)
    print("🎉 SUCCESS! Your Notion Career Command Center is completely built!")
    print(f"🔗 Dashboard URL: {home_page_url}")
    print("=" * 70)
    print("\nNext Steps:")
    print("1. Open the Dashboard link above in Notion.")
    print("2. Customize views (Timeline / Board / Calendar) according to your preferences.")
    print("3. Add your specific goals, contacts, and target roles!")
    print("=" * 70)

if __name__ == "__main__":
    build_career_command_center()
