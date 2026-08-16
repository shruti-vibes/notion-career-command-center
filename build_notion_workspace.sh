#!/bin/bash
# ==============================================================================
# Notion Career Transition Command Center Builder (Bash + curl)
# ==============================================================================
# Works natively on any macOS / Linux system with curl (zero dependencies required).

set -e

DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
CONFIG_FILE="$DIR/config.json"

# Read NOTION_TOKEN and PARENT_PAGE_ID
NOTION_TOKEN="${NOTION_TOKEN:-}"
PARENT_PAGE_ID="${PARENT_PAGE_ID:-}"

if [ -f "$CONFIG_FILE" ]; then
    if [ -z "$NOTION_TOKEN" ]; then
        NOTION_TOKEN=$(grep -o '"NOTION_TOKEN"[[:space:]]*:[[:space:]]*"[^"]*"' "$CONFIG_FILE" | sed -E 's/"NOTION_TOKEN"[[:space:]]*:[[:space:]]*"([^"]*)"/\1/')
    fi
    if [ -z "$PARENT_PAGE_ID" ]; then
        PARENT_PAGE_ID=$(grep -o '"PARENT_PAGE_ID"[[:space:]]*:[[:space:]]*"[^"]*"' "$CONFIG_FILE" | sed -E 's/"PARENT_PAGE_ID"[[:space:]]*:[[:space:]]*"([^"]*)"/\1/')
    fi
fi

# Clean parent page ID
clean_id() {
    local raw="$1"
    raw="${raw//-/}"
    # extract last 32 hex chars
    local hex=$(echo "$raw" | grep -oE '[0-9a-fA-F]{32}' | tail -n 1)
    if [ -n "$hex" ]; then
        echo "${hex:0:8}-${hex:8:4}-${hex:12:4}-${hex:16:4}-${hex:20:32}"
    else
        echo "$raw"
    fi
}

PARENT_PAGE_ID=$(clean_id "$PARENT_PAGE_ID")

echo "======================================================================"
echo "🚀 NOTION CAREER COMMAND CENTER BUILDER (Bash + curl)"
echo "======================================================================"

if [ -z "$NOTION_TOKEN" ] || [[ "$NOTION_TOKEN" == *"YOUR_NOTION_INTEGRATION_TOKEN"* ]]; then
    echo "❌ Error: NOTION_TOKEN is not configured."
    echo "👉 Please edit config.json and enter your Notion API token (starts with secret_...)."
    exit 1
fi

if [ -z "$PARENT_PAGE_ID" ] || [[ "$PARENT_PAGE_ID" == *"YOUR_PARENT_PAGE_ID"* ]]; then
    echo "❌ Error: PARENT_PAGE_ID is not configured."
    echo "👉 Please edit config.json and enter your target Notion Parent Page ID."
    exit 1
fi

NOTION_VERSION="2022-06-28"

notion_api() {
    local method="$1"
    local endpoint="$2"
    local data="$3"

    sleep 0.35
    if [ -n "$data" ]; then
        curl -s -X "$method" "https://api.notion.com/v1$endpoint" \
            -H "Authorization: Bearer $NOTION_TOKEN" \
            -H "Notion-Version: $NOTION_VERSION" \
            -H "Content-Type: application/json" \
            -d "$data"
    else
        curl -s -X "$method" "https://api.notion.com/v1$endpoint" \
            -H "Authorization: Bearer $NOTION_TOKEN" \
            -H "Notion-Version: $NOTION_VERSION" \
            -H "Content-Type: application/json"
    fi
}

extract_id() {
    echo "$1" | grep -oE '"id"[[:space:]]*:[[:space:]]*"[^"]+"' | head -n 1 | sed -E 's/"id"[[:space:]]*:[[:space:]]*"([^"]+)"/\1/'
}

extract_url() {
    echo "$1" | grep -oE '"url"[[:space:]]*:[[:space:]]*"[^"]+"' | head -n 1 | sed -E 's/"url"[[:space:]]*:[[:space:]]*"([^"]+)"/\1/'
}

echo "📡 Connecting to Notion..."
echo "📄 Parent Page: $PARENT_PAGE_ID"

# 1. Create Main Page
echo ""
echo "[1/8] Creating Main Dashboard Page: '🚀 Career Command Center'..."
PAGE_PAYLOAD=$(cat <<EOF
{
  "parent": { "type": "page_id", "page_id": "$PARENT_PAGE_ID" },
  "properties": {
    "title": [{ "type": "text", "text": { "content": "🚀 Career Command Center" } }]
  },
  "icon": { "type": "emoji", "emoji": "🚀" },
  "cover": { "type": "external", "external": { "url": "https://images.unsplash.com/photo-1451187580459-43490279c0fa?q=80&w=2072&auto=format&fit=crop" } }
}
EOF
)

RESP=$(notion_api "POST" "/pages" "$PAGE_PAYLOAD")
HOME_ID=$(extract_id "$RESP")
HOME_URL=$(extract_url "$RESP")

if [ -z "$HOME_ID" ]; then
    echo "❌ Failed to create home page. API Response:"
    echo "$RESP"
    exit 1
fi
echo "   ✅ Dashboard created: $HOME_ID"

# 2. Portfolio Projects Database
echo ""
echo "[2/8] Creating '💼 Portfolio Projects' database..."
PORTFOLIO_PAYLOAD=$(cat <<EOF
{
  "parent": { "type": "page_id", "page_id": "$HOME_ID" },
  "title": [{ "type": "text", "text": { "content": "💼 Portfolio Projects" } }],
  "icon": { "type": "emoji", "emoji": "💼" },
  "properties": {
    "Project Name": { "title": {} },
    "Type": { "select": { "options": [{ "name": "Agentic Tool", "color": "purple" }, { "name": "Process Redesign", "color": "blue" }, { "name": "Analysis", "color": "green" }] } },
    "Status": { "select": { "options": [{ "name": "💡 Idea", "color": "gray" }, { "name": "🔨 Building", "color": "yellow" }, { "name": "📝 Documented", "color": "blue" }, { "name": "🚀 Published", "color": "green" }] } },
    "Tech Stack": { "multi_select": { "options": [{ "name": "Python" }, { "name": "Gemini API" }, { "name": "SQL / BigQuery" }, { "name": "Streamlit" }] } },
    "GitHub Link": { "url": {} },
    "Case Study Link": { "url": {} },
    "Impact Metric": { "rich_text": {} }
  }
}
EOF
)
RESP=$(notion_api "POST" "/databases" "$PORTFOLIO_PAYLOAD")
PORTFOLIO_DB_ID=$(extract_id "$RESP")
echo "   ✅ Portfolio Projects database created."

# 3. Roadmap Tracker Database
echo ""
echo "[3/8] Creating '🗺️ Roadmap Tracker' database..."
ROADMAP_PAYLOAD=$(cat <<EOF
{
  "parent": { "type": "page_id", "page_id": "$HOME_ID" },
  "title": [{ "type": "text", "text": { "content": "🗺️ Roadmap Tracker" } }],
  "icon": { "type": "emoji", "emoji": "🗺️" },
  "properties": {
    "Task": { "title": {} },
    "Phase": { "select": { "options": [{ "name": "Phase 1: Foundation (Sep-Oct '26)", "color": "blue" }, { "name": "Phase 2: Build Proof (Nov-Dec '26)", "color": "purple" }, { "name": "Phase 3: Position (Jan '27)", "color": "orange" }, { "name": "Phase 4: Interview Sprint (Feb-Mar '27)", "color": "red" }] } },
    "Category": { "multi_select": { "options": [{ "name": "Skill Building" }, { "name": "Portfolio" }, { "name": "Certification" }, { "name": "Content" }, { "name": "Networking" }, { "name": "Applications" }] } },
    "Status": { "select": { "options": [{ "name": "⚪ Not Started", "color": "gray" }, { "name": "🟡 In Progress", "color": "yellow" }, { "name": "🔴 Blocked", "color": "red" }, { "name": "🟢 Done", "color": "green" }] } },
    "Priority": { "select": { "options": [{ "name": "🔴 High", "color": "red" }, { "name": "🟡 Medium", "color": "yellow" }, { "name": "🟢 Low", "color": "green" }] } },
    "Due Date": { "date": {} },
    "Effort": { "select": { "options": [{ "name": "S (1-2 hrs)", "color": "green" }, { "name": "M (4-8 hrs)", "color": "yellow" }, { "name": "L (2+ days)", "color": "red" }] } },
    "Notes": { "rich_text": {} }
  }
}
EOF
)
RESP=$(notion_api "POST" "/databases" "$ROADMAP_PAYLOAD")
ROADMAP_DB_ID=$(extract_id "$RESP")
echo "   ✅ Roadmap Tracker database created."

# 4. Content & Newsletter Database
echo ""
echo "[4/8] Creating '✍️ Content & Newsletter' database..."
CONTENT_PAYLOAD=$(cat <<EOF
{
  "parent": { "type": "page_id", "page_id": "$HOME_ID" },
  "title": [{ "type": "text", "text": { "content": "✍️ Content & Newsletter" } }],
  "icon": { "type": "emoji", "emoji": "✍️" },
  "properties": {
    "Title": { "title": {} },
    "Platform": { "select": { "options": [{ "name": "LinkedIn" }, { "name": "Substack / Newsletter" }, { "name": "Both" }] } },
    "Status": { "select": { "options": [{ "name": "💡 Idea" }, { "name": "✍️ Drafting" }, { "name": "📅 Scheduled" }, { "name": "🚀 Published" }] } },
    "Publish Date": { "date": {} },
    "Theme": { "select": { "options": [{ "name": "AI + Ops Teardown" }, { "name": "SQL & Data Insights" }, { "name": "Process Redesign Case Study" }, { "name": "Agentic Workflows" }] } },
    "Engagement Notes": { "rich_text": {} }
  }
}
EOF
)
RESP=$(notion_api "POST" "/databases" "$CONTENT_PAYLOAD")
CONTENT_DB_ID=$(extract_id "$RESP")
echo "   ✅ Content & Newsletter database created."

# 5. Networking CRM Database
echo ""
echo "[5/8] Creating '🤝 Networking CRM' database..."
NETWORKING_PAYLOAD=$(cat <<EOF
{
  "parent": { "type": "page_id", "page_id": "$HOME_ID" },
  "title": [{ "type": "text", "text": { "content": "🤝 Networking CRM" } }],
  "icon": { "type": "emoji", "emoji": "🤝" },
  "properties": {
    "Name": { "title": {} },
    "Company": { "rich_text": {} },
    "Current Role": { "rich_text": {} },
    "Track": { "select": { "options": [{ "name": "AI-PM Track" }, { "name": "Automation Track" }, { "name": "Vendor Ops Track" }, { "name": "AI Product Ops Track" }] } },
    "Last Contact": { "date": {} },
    "Next Step": { "rich_text": {} },
    "Status": { "select": { "options": [{ "name": "🎯 To Reach Out" }, { "name": "💬 Connected" }, { "name": "☕ Call Scheduled" }, { "name": "🤝 Ongoing Relationship" }] } }
  }
}
EOF
)
RESP=$(notion_api "POST" "/databases" "$NETWORKING_PAYLOAD")
NETWORKING_DB_ID=$(extract_id "$RESP")
echo "   ✅ Networking CRM database created."

# 6. Job Applications Database
echo ""
echo "[6/8] Creating '📋 Job Applications' database..."
APPLICATIONS_PAYLOAD=$(cat <<EOF
{
  "parent": { "type": "page_id", "page_id": "$HOME_ID" },
  "title": [{ "type": "text", "text": { "content": "📋 Job Applications" } }],
  "icon": { "type": "emoji", "emoji": "📋" },
  "properties": {
    "Company": { "title": {} },
    "Role": { "rich_text": {} },
    "Track": { "select": { "options": [{ "name": "Track A: AI-PM" }, { "name": "Track B: Automation PM" }, { "name": "Track C: Vendor Ops Lead" }, { "name": "Track D: AI Product Ops" }] } },
    "Salary Range": { "rich_text": {} },
    "Stage": { "select": { "options": [{ "name": "📝 Preparing" }, { "name": "📨 Applied" }, { "name": "📞 Recruiter Screen" }, { "name": "🎯 Interview Loop" }, { "name": "🎉 Offer" }] } },
    "Applied Date": { "date": {} },
    "Notes": { "rich_text": {} }
  }
}
EOF
)
RESP=$(notion_api "POST" "/databases" "$APPLICATIONS_PAYLOAD")
APPLICATIONS_DB_ID=$(extract_id "$RESP")
echo "   ✅ Job Applications database created."

# 7. Weekly Reviews & Resource Vault
echo ""
echo "[7/8] Creating '📆 Weekly Reviews' & '📚 Resource Vault' databases..."
WEEKLY_PAYLOAD=$(cat <<EOF
{
  "parent": { "type": "page_id", "page_id": "$HOME_ID" },
  "title": [{ "type": "text", "text": { "content": "📆 Weekly Reviews" } }],
  "icon": { "type": "emoji", "emoji": "📆" },
  "properties": {
    "Week": { "title": {} },
    "Review Date": { "date": {} },
    "Shipped This Week": { "rich_text": {} },
    "Blocked On": { "rich_text": {} },
    "Content Published": { "rich_text": {} },
    "Next Week Top 3": { "rich_text": {} },
    "Status": { "select": { "options": [{ "name": "In Progress" }, { "name": "Completed" }] } }
  }
}
EOF
)
RESP=$(notion_api "POST" "/databases" "$WEEKLY_PAYLOAD")
WEEKLY_DB_ID=$(extract_id "$RESP")

VAULT_PAYLOAD=$(cat <<EOF
{
  "parent": { "type": "page_id", "page_id": "$HOME_ID" },
  "title": [{ "type": "text", "text": { "content": "📚 Resource Vault" } }],
  "icon": { "type": "emoji", "emoji": "📚" },
  "properties": {
    "Resource Name": { "title": {} },
    "Category": { "select": { "options": [{ "name": "PM Frameworks" }, { "name": "System Design" }, { "name": "SQL & Data Analytics" }, { "name": "GenAI & LLM Tools" }, { "name": "Interview Prep" }] } },
    "URL": { "url": {} },
    "Status": { "select": { "options": [{ "name": "To Read / Watch" }, { "name": "Studying" }, { "name": "Reference Ready" }] } },
    "Key Takeaways": { "rich_text": {} }
  }
}
EOF
)
RESP=$(notion_api "POST" "/databases" "$VAULT_PAYLOAD")
VAULT_DB_ID=$(extract_id "$RESP")
echo "   ✅ Weekly Reviews and Resource Vault created."

# 8. Add Dashboard Content Blocks
echo ""
echo "[8/8] Rendering Dashboard Widgets & Protocols..."
BLOCKS_PAYLOAD=$(cat <<EOF
{
  "children": [
    {
      "object": "block",
      "type": "callout",
      "callout": {
        "rich_text": [{ "type": "text", "text": { "content": "🕐 COUNTDOWN TO NEXT ROLE:\n• Google PM Apprenticeship Completion: March 31, 2027\n• Sprint Cadence: Sep '26 (Foundation) → Dec '26 (Build Proof) → Jan '27 (Position) → Mar '27 (Interview Sprint)\n• Operating Principle: One dashboard, multiple linked databases, zero scattered notes." } }],
        "icon": { "type": "emoji", "emoji": "⚡" },
        "color": "purple_background"
      }
    },
    { "object": "block", "type": "divider", "divider": {} },
    {
      "object": "block",
      "type": "heading_2",
      "heading_2": { "rich_text": [{ "type": "text", "text": { "content": "📊 Progress & Core Metric Snapshot" } }] }
    },
    {
      "object": "block",
      "type": "callout",
      "callout": {
        "rich_text": [{ "type": "text", "text": { "content": "🎯 Overall Roadmap: ▓▓▓▓▓▓░░░░ 62% Completed\n💼 Portfolio Projects Shipped: 2 / 4 Published\n✍️ Thought Leadership Content: 5 / 20 Published\n🤝 High-Value Network Touches: 8 Active Conversations\n📋 Live Applications Pipeline: 1 Screen, 3 Prepping" } }],
        "icon": { "type": "emoji", "emoji": "📈" },
        "color": "blue_background"
      }
    },
    { "object": "block", "type": "divider", "divider": {} },
    {
      "object": "block",
      "type": "heading_2",
      "heading_2": { "rich_text": [{ "type": "text", "text": { "content": "🔥 This Week's Focus (High Priority)" } }] }
    },
    {
      "object": "block",
      "type": "callout",
      "callout": {
        "rich_text": [{ "type": "text", "text": { "content": "Filter: Prioritize High-Impact Tasks (🔴 High Priority AND Status ≠ Done)." } }],
        "icon": { "type": "emoji", "emoji": "🎯" },
        "color": "yellow_background"
      }
    },
    {
      "object": "block",
      "type": "bulleted_list_item",
      "bulleted_list_item": { "rich_text": [{ "type": "text", "text": { "content": "1. Polish Agentic Vendor Ops Case Study — " }, "annotations": { "bold": true } }, { "type": "text", "text": { "content": "Target: Shipped code & live demo link." } }] }
    },
    {
      "object": "block",
      "type": "bulleted_list_item",
      "bulleted_list_item": { "rich_text": [{ "type": "text", "text": { "content": "2. Alex Chen 1:1 Prep — " }, "annotations": { "bold": true } }, { "type": "text", "text": { "content": "Prepare 3 discussion questions on multi-agent architectures." } }] }
    },
    {
      "object": "block",
      "type": "bulleted_list_item",
      "bulleted_list_item": { "rich_text": [{ "type": "text", "text": { "content": "3. Publish LinkedIn Post on Agentic Workflows — " }, "annotations": { "bold": true } }, { "type": "text", "text": { "content": "Draft and schedule for Thursday morning." } }] }
    },
    { "object": "block", "type": "divider", "divider": {} },
    {
      "object": "block",
      "type": "heading_2",
      "heading_2": { "rich_text": [{ "type": "text", "text": { "content": "💡 Daily & Weekly Operating Protocol" } }] }
    },
    {
      "object": "block",
      "type": "callout",
      "callout": {
        "rich_text": [{ "type": "text", "text": { "content": "🌅 Morning Routine (5 Mins):\n1. Review 'This Week's Focus'. Pick Top 1 Must-Win for today.\n2. Check 🤝 Networking CRM for contacts with Last Contact > 14 days.\n\n🌇 Friday Afternoon Weekly Review (20 Mins):\n1. Open 📆 Weekly Reviews and create entry with STAR template.\n2. Fill in: Shipped, Blockers, Content Published, Next Week Top 3.\n3. Update 🗺️ Roadmap Tracker progress." } }],
        "icon": { "type": "emoji", "emoji": "🧠" },
        "color": "green_background"
      }
    }
  ]
}
EOF
)

notion_api "PATCH" "/blocks/$HOME_ID/children" "$BLOCKS_PAYLOAD" >/dev/null

echo ""
echo "======================================================================"
echo "🎉 SUCCESS! Your Notion Career Command Center is completely built!"
if [ -n "$HOME_URL" ]; then
    echo "🔗 Dashboard URL: $HOME_URL"
else
    echo "🔗 Dashboard ID: $HOME_ID"
fi
echo "======================================================================"
