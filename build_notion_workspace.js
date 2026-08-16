#!/usr/bin/env node
/**
 * Notion Career Transition Command Center Builder (Node.js)
 * =========================================================
 * Builds the complete multi-database Career Command Center in Notion
 * using standard Node.js fetch (Node 18+).
 */

const fs = require('fs');
const path = require('path');

// 1. Load config
const configPath = path.join(__dirname, 'config.json');
let config = {
  NOTION_TOKEN: process.env.NOTION_TOKEN || 'secret_YOUR_NOTION_INTEGRATION_TOKEN_HERE',
  PARENT_PAGE_ID: process.env.PARENT_PAGE_ID || 'YOUR_PARENT_PAGE_ID_HERE'
};

if (fs.existsSync(configPath)) {
  try {
    const loaded = JSON.parse(fs.readFileSync(configPath, 'utf8'));
    config = { ...config, ...loaded };
  } catch (err) {
    console.warn('⚠️ Warning reading config.json:', err.message);
  }
}

function cleanId(rawId) {
  if (!rawId) return '';
  const match = rawId.match(/([0-9a-fA-F]{32}|[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})/);
  if (match) {
    const clean = match[0].replace(/-/g, '');
    return `${clean.slice(0,8)}-${clean.slice(8,12)}-${clean.slice(12,16)}-${clean.slice(16,20)}-${clean.slice(20,32)}`;
  }
  return rawId.trim();
}

const notionToken = config.NOTION_TOKEN.trim();
const parentPageId = cleanId(config.PARENT_PAGE_ID);

if (!notionToken || notionToken.includes('YOUR_NOTION_INTEGRATION_TOKEN')) {
  console.error('\n❌ Error: NOTION_TOKEN is not set.');
  console.error('👉 Edit config.json and replace secret_YOUR_NOTION_INTEGRATION_TOKEN_HERE with your Notion token.\n');
  process.exit(1);
}

if (!parentPageId || parentPageId.includes('YOUR_PARENT_PAGE_ID')) {
  console.error('\n❌ Error: PARENT_PAGE_ID is not set.');
  console.error('👉 Edit config.json and specify the target Parent Page ID in Notion.\n');
  process.exit(1);
}

async function notionRequest(method, endpoint, body) {
  await new Promise(r => setTimeout(r, 350)); // rate limiting
  const res = await fetch(`https://api.notion.com/v1${endpoint}`, {
    method,
    headers: {
      'Authorization': `Bearer ${notionToken}`,
      'Notion-Version': '2022-06-28',
      'Content-Type': 'application/json'
    },
    body: body ? JSON.stringify(body) : undefined
  });

  const json = await res.json();
  if (!res.ok) {
    throw new Error(`Notion API [${res.status}]: ${JSON.stringify(json)}`);
  }
  return json;
}

// Helpers
const heading2 = text => ({ object: 'block', type: 'heading_2', heading_2: { rich_text: [{ type: 'text', text: { content: text } }] } });
const heading3 = text => ({ object: 'block', type: 'heading_3', heading_3: { rich_text: [{ type: 'text', text: { content: text } }] } });
const paragraph = text => ({ object: 'block', type: 'paragraph', paragraph: { rich_text: [{ type: 'text', text: { content: text } }] } });
const callout = (text, emoji = '💡', color = 'blue_background') => ({
  object: 'block',
  type: 'callout',
  callout: {
    rich_text: [{ type: 'text', text: { content: text } }],
    icon: { type: 'emoji', emoji },
    color
  }
});
const divider = () => ({ object: 'block', type: 'divider', divider: {} });
const bullet = (text, prefix = '') => {
  const rich_text = [];
  if (prefix) rich_text.push({ type: 'text', text: { content: prefix }, annotations: { bold: true } });
  rich_text.push({ type: 'text', text: { content: text } });
  return { object: 'block', type: 'bulleted_list_item', bulleted_list_item: { rich_text } };
};
const toggle = (text, children) => ({
  object: 'block',
  type: 'toggle',
  toggle: {
    rich_text: [{ type: 'text', text: { content: text }, annotations: { bold: true } }],
    children
  }
});

async function main() {
  console.log('='.repeat(70));
  console.log('🚀 NOTION CAREER TRANSITION COMMAND CENTER BUILDER (Node.js)');
  console.log('='.repeat(70));
  console.log(`Connecting to Notion with Parent Page: ${parentPageId} ...\n`);

  // 1. Root Page
  console.log('[1/8] Creating Main Dashboard Page...');
  const home = await notionRequest('POST', '/pages', {
    parent: { type: 'page_id', page_id: parentPageId },
    properties: { title: [{ type: 'text', text: { content: '🚀 Career Command Center' } }] },
    icon: { type: 'emoji', emoji: '🚀' },
    cover: { type: 'external', external: { url: 'https://images.unsplash.com/photo-1451187580459-43490279c0fa?q=80&w=2072&auto=format&fit=crop' } }
  });
  const homeId = home.id;
  console.log(`   ✅ Dashboard Page Created (${home.url || homeId})`);

  // 2. Portfolio DB
  console.log('[2/8] Creating Portfolio Projects Database...');
  const portfolioDb = await notionRequest('POST', '/databases', {
    parent: { type: 'page_id', page_id: homeId },
    title: [{ type: 'text', text: { content: '💼 Portfolio Projects' } }],
    icon: { type: 'emoji', emoji: '💼' },
    properties: {
      'Project Name': { title: {} },
      'Type': { select: { options: [{ name: 'Agentic Tool', color: 'purple' }, { name: 'Process Redesign', color: 'blue' }, { name: 'Analysis', color: 'green' }] } },
      'Status': { select: { options: [{ name: '💡 Idea', color: 'gray' }, { name: '🔨 Building', color: 'yellow' }, { name: '📝 Documented', color: 'blue' }, { name: '🚀 Published', color: 'green' }] } },
      'Tech Stack': { multi_select: { options: [{ name: 'Python' }, { name: 'Gemini API' }, { name: 'SQL / BigQuery' }, { name: 'Streamlit' }] } },
      'GitHub Link': { url: {} },
      'Case Study Link': { url: {} },
      'Impact Metric': { rich_text: {} }
    }
  });

  // 3. Roadmap Tracker DB
  console.log('[3/8] Creating Roadmap Tracker Database...');
  const roadmapDb = await notionRequest('POST', '/databases', {
    parent: { type: 'page_id', page_id: homeId },
    title: [{ type: 'text', text: { content: '🗺️ Roadmap Tracker' } }],
    icon: { type: 'emoji', emoji: '🗺️' },
    properties: {
      'Task': { title: {} },
      'Phase': { select: { options: [{ name: 'Phase 1: Foundation (Sep-Oct \'26)', color: 'blue' }, { name: 'Phase 2: Build Proof (Nov-Dec \'26)', color: 'purple' }, { name: 'Phase 3: Position (Jan \'27)', color: 'orange' }, { name: 'Phase 4: Interview Sprint (Feb-Mar \'27)', color: 'red' }] } },
      'Category': { multi_select: { options: [{ name: 'Skill Building' }, { name: 'Portfolio' }, { name: 'Certification' }, { name: 'Content' }, { name: 'Networking' }, { name: 'Applications' }] } },
      'Status': { select: { options: [{ name: '⚪ Not Started', color: 'gray' }, { name: '🟡 In Progress', color: 'yellow' }, { name: '🔴 Blocked', color: 'red' }, { name: '🟢 Done', color: 'green' }] } },
      'Priority': { select: { options: [{ name: '🔴 High', color: 'red' }, { name: '🟡 Medium', color: 'yellow' }, { name: '🟢 Low', color: 'green' }] } },
      'Due Date': { date: {} },
      'Effort': { select: { options: [{ name: 'S (1-2 hrs)', color: 'green' }, { name: 'M (4-8 hrs)', color: 'yellow' }, { name: 'L (2+ days)', color: 'red' }] } },
      'Notes': { rich_text: {} }
    }
  });

  // 4. Content & Newsletter DB
  console.log('[4/8] Creating Content & Newsletter Database...');
  const contentDb = await notionRequest('POST', '/databases', {
    parent: { type: 'page_id', page_id: homeId },
    title: [{ type: 'text', text: { content: '✍️ Content & Newsletter' } }],
    icon: { type: 'emoji', emoji: '✍️' },
    properties: {
      'Title': { title: {} },
      'Platform': { select: { options: [{ name: 'LinkedIn' }, { name: 'Substack / Newsletter' }, { name: 'Both' }] } },
      'Status': { select: { options: [{ name: '💡 Idea' }, { name: '✍️ Drafting' }, { name: '📅 Scheduled' }, { name: '🚀 Published' }] } },
      'Publish Date': { date: {} },
      'Theme': { select: { options: [{ name: 'AI + Ops Teardown' }, { name: 'SQL & Data Insights' }, { name: 'Process Redesign Case Study' }, { name: 'Agentic Workflows' }] } },
      'Engagement Notes': { rich_text: {} }
    }
  });

  // 5. Networking CRM DB
  console.log('[5/8] Creating Networking CRM Database...');
  const networkingDb = await notionRequest('POST', '/databases', {
    parent: { type: 'page_id', page_id: homeId },
    title: [{ type: 'text', text: { content: '🤝 Networking CRM' } }],
    icon: { type: 'emoji', emoji: '🤝' },
    properties: {
      'Name': { title: {} },
      'Company': { rich_text: {} },
      'Current Role': { rich_text: {} },
      'Track': { select: { options: [{ name: 'AI-PM Track' }, { name: 'Automation Track' }, { name: 'Vendor Ops Track' }, { name: 'AI Product Ops Track' }] } },
      'Last Contact': { date: {} },
      'Next Step': { rich_text: {} },
      'Status': { select: { options: [{ name: '🎯 To Reach Out' }, { name: '💬 Connected' }, { name: '☕ Call Scheduled' }, { name: '🤝 Ongoing Relationship' }] } }
    }
  });

  // 6. Job Applications DB
  console.log('[6/8] Creating Job Applications Database...');
  const applicationsDb = await notionRequest('POST', '/databases', {
    parent: { type: 'page_id', page_id: homeId },
    title: [{ type: 'text', text: { content: '📋 Job Applications' } }],
    icon: { type: 'emoji', emoji: '📋' },
    properties: {
      'Company': { title: {} },
      'Role': { rich_text: {} },
      'Track': { select: { options: [{ name: 'Track A: AI-PM' }, { name: 'Track B: Automation PM' }, { name: 'Track C: Vendor Ops Lead' }, { name: 'Track D: AI Product Ops' }] } },
      'Salary Range': { rich_text: {} },
      'Stage': { select: { options: [{ name: '📝 Preparing' }, { name: '📨 Applied' }, { name: '📞 Recruiter Screen' }, { name: '🎯 Interview Loop' }, { name: '🎉 Offer' }] } },
      'Applied Date': { date: {} },
      'Notes': { rich_text: {} }
    }
  });

  // 7. Weekly Reviews & Resource Vault DBs
  console.log('[7/8] Creating Weekly Reviews & Resource Vault Databases...');
  const weeklyDb = await notionRequest('POST', '/databases', {
    parent: { type: 'page_id', page_id: homeId },
    title: [{ type: 'text', text: { content: '📆 Weekly Reviews' } }],
    icon: { type: 'emoji', emoji: '📆' },
    properties: {
      'Week': { title: {} },
      'Review Date': { date: {} },
      'Shipped This Week': { rich_text: {} },
      'Blocked On': { rich_text: {} },
      'Content Published': { rich_text: {} },
      'Next Week Top 3': { rich_text: {} },
      'Status': { select: { options: [{ name: 'In Progress' }, { name: 'Completed' }] } }
    }
  });

  const vaultDb = await notionRequest('POST', '/databases', {
    parent: { type: 'page_id', page_id: homeId },
    title: [{ type: 'text', text: { content: '📚 Resource Vault' } }],
    icon: { type: 'emoji', emoji: '📚' },
    properties: {
      'Resource Name': { title: {} },
      'Category': { select: { options: [{ name: 'PM Frameworks' }, { name: 'System Design' }, { name: 'SQL & Data Analytics' }, { name: 'GenAI & LLM Tools' }, { name: 'Interview Prep' }] } },
      'URL': { url: {} },
      'Status': { select: { options: [{ name: 'To Read / Watch' }, { name: 'Studying' }, { name: 'Reference Ready' }] } },
      'Key Takeaways': { rich_text: {} }
    }
  });

  // Relations
  console.log('🔗 Wiring Database Relations...');
  try {
    await notionRequest('PATCH', `/databases/${roadmapDb.id}`, {
      properties: { 'Linked Project': { relation: { database_id: portfolioDb.id, single_property: {} } } }
    });
    await notionRequest('PATCH', `/databases/${applicationsDb.id}`, {
      properties: { 'Linked Contact': { relation: { database_id: networkingDb.id, single_property: {} } } }
    });
  } catch (e) {
    console.warn('   ⚠️ Relations setup note:', e.message);
  }

  // 8. Add Dashboard Widgets & Content
  console.log('[8/8] Rendering Home Dashboard Sections & Protocol...');
  const blocks = [
    callout(
      "🕐 COUNTDOWN TO NEXT ROLE:\n" +
      "• Google PM Apprenticeship Completion: March 31, 2027\n" +
      "• Sprint Cadence: Sep '26 (Foundation) → Dec '26 (Build Proof) → Jan '27 (Position) → Mar '27 (Interview Sprint)\n" +
      "• Operating Principle: One dashboard, multiple linked databases, zero scattered notes.",
      "⚡",
      "purple_background"
    ),
    divider(),
    heading2("📊 Progress & Core Metric Snapshot"),
    callout(
      "🎯 Overall Roadmap: ▓▓▓▓▓▓░░░░ 62% Completed\n" +
      "💼 Portfolio Projects Shipped: 2 / 4 Published\n" +
      "✍️ Thought Leadership Content: 5 / 20 Published\n" +
      "🤝 High-Value Network Touches: 8 Active Conversations\n" +
      "📋 Live Applications Pipeline: 1 Screen, 3 Prepping",
      "📈",
      "blue_background"
    ),
    divider(),
    heading2("🔥 This Week's Focus (High Priority)"),
    callout("Filter: Prioritize High-Impact Tasks (🔴 High Priority AND Status ≠ Done).", "🎯", "yellow_background"),
    bullet(" Target: Shipped code & live demo link.", "1. Polish Agentic Vendor Ops Case Study —"),
    bullet(" Prepare 3 discussion questions on multi-agent architectures.", "2. Alex Chen 1:1 Prep —"),
    bullet(" Draft and schedule for Thursday morning.", "3. Publish LinkedIn Post on Agentic Workflows —"),
    divider(),
    heading2("🗓️ Monthly Focus Breakdown (Sep '26 → Mar '27)"),
    toggle("📘 Phase 1: Foundation (Sep '26 – Oct '26)", [
      bullet(" Complete Advanced SQL & BigQuery Query Optimization modules."),
      bullet(" Establish weekly STAR retrospective cadence."),
      bullet(" Identify top 2 portfolio project candidate problems in current workflows.")
    ]),
    toggle("🚀 Phase 2: Build Proof (Nov '26 – Dec '26)", [
      bullet(" Build & deploy Portfolio Project #1 (Agentic Tool) with live demo."),
      bullet(" Publish 4 technical deep-dive articles / LinkedIn teardowns."),
      bullet(" Begin warm networking outreach to alumni and target PM leads.")
    ]),
    toggle("🎯 Phase 3: Position (Jan '27)", [
      bullet(" Finalize Resume, Portfolio Site, and LinkedIn Headline branding."),
      bullet(" Conduct 15 targeted informational chats across 4 role tracks."),
      bullet(" Complete second portfolio case study (Process Redesign).")
    ]),
    toggle("🏁 Phase 4: Interview Sprint (Feb '27 – Mar '27)", [
      bullet(" Submit first application wave (30 high-conviction roles)."),
      bullet(" Daily mock interview drills (Product Design, Metrics, Execution, Behavioral)."),
      bullet(" Negotiate and secure target PM / Product Ops offers.")
    ]),
    divider(),
    heading2("💡 Daily & Weekly Operating Protocol"),
    callout(
      "🌅 Morning Routine (5 Mins):\n" +
      "1. Review 'This Week's Focus'. Pick Top 1 Must-Win for today.\n" +
      "2. Check 🤝 Networking CRM for contacts with Last Contact > 14 days.\n\n" +
      "🌇 Friday Afternoon Weekly Review (20 Mins):\n" +
      "1. Open 📆 Weekly Reviews and create entry with STAR template.\n" +
      "2. Fill in: Shipped, Blockers, Content Published, Next Week Top 3.\n" +
      "3. Update 🗺️ Roadmap Tracker progress.",
      "🧠",
      "green_background"
    )
  ];

  await notionRequest('PATCH', `/blocks/${homeId}/children`, { children: blocks });

  console.log('\n' + '='.repeat(70));
  console.log('🎉 SUCCESS! Your Notion Career Command Center is completely built!');
  console.log(`🔗 Dashboard URL: ${home.url || `https://www.notion.so/${homeId.replace(/-/g, '')}`}`);
  console.log('='.repeat(70));
}

main().catch(err => {
  console.error('\n❌ Script failed:', err);
  process.exit(1);
});
