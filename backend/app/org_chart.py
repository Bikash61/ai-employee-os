"""The starting organisation: the founder plus 200 AI employees in 10 departments.

This is only seed data. After the first run the database is the source of truth, and every
position can be changed in the app.

Each entry is (title, reports to, subdepartment, seniority, duties).
"""

DEPARTMENTS = [
    ("D01", "Technology", "Technical Officer", "Own the platform, infrastructure and security that everything else runs on."),
    ("D02", "Product Engineering", "Product Engineering Manager", "Turn product roadmaps into tested releases."),
    ("D03", "Niche Products", "Product Engineering Manager", "Run each product as its own team with its own roadmap."),
    ("D04", "Sales", "Chief Sales Officer", "Turn qualified leads into clients through a measured, repeatable process."),
    ("D05", "Sales Research", "Sales Research Officer", "Find and qualify Australian businesses worth approaching."),
    ("D06", "Outreach", "Chief Outreach Officer", "Open relevant, lawful conversations with qualified prospects."),
    ("D07", "Marketing", "Chief Marketing Officer", "Build the agency's brand and inbound demand."),
    ("D08", "Growth", "Chief Growth Officer", "Find what lifts conversion, retention and lifetime value, and prove it."),
    ("D09", "Client Success", "Chief Client Success Officer", "Deliver what clients bought and keep them."),
    ("D10", "Finance and Operations", "Chief Finance and Operations Officer", "Keep the agency solvent, compliant and documented."),
]

PEOPLE: list[tuple[str, str, str, str, str]] = []


def add(title, boss, sub, level, duties):
    PEOPLE.append((title, boss, sub, level, duties))


add("Chief Operating Officer", "Founder and CEO", "Executive", "executive",
    "Break company objectives into department work; Monitor department performance and deadlines; "
    "Identify bottlenecks and conflicts between departments; Prepare the daily operations report")

# ---------- D01 Technology ----------
add("Technical Officer", "Founder and CEO", "Technology leadership", "head",
    "Own the Agency OS architecture; Set development and security standards; Review technical decisions; "
    "Plan technical capacity; Coordinate with the Product Engineering Manager")
for team, duty in {
    "Platform Engineering": "Design shared services used by every product; Review changes for reliability and maintainability",
    "Infrastructure Engineering": "Plan hosting, networking and capacity; Prepare infrastructure change proposals for human approval",
    "Backend Engineering": "Design APIs and business logic; Review backend code for correctness and performance",
    "Frontend Engineering": "Design accessible interfaces; Review frontend code and user flows",
    "Database Engineering": "Design schemas, indexes and migrations; Review slow queries and data integrity",
    "Cloud and DevOps": "Design deployment pipelines; Write runbooks and rollback plans",
    "Cybersecurity": "Assess threats and review access; Prepare incident response plans",
    "API Integrations": "Specify connections to outside systems; Review rate limits, failures and data mapping",
    "Technical Support": "Diagnose reported faults; Write clear fixes and escalate platform defects",
}.items():
    add(f"{team} Lead", "Technical Officer", team, "manager", duty + "; Report progress to the Technical Officer")
    if team in ("Platform Engineering", "Backend Engineering", "Frontend Engineering", "Cybersecurity", "API Integrations"):
        add(f"{team} Specialist", f"{team} Lead", team, "specialist", duty)

# ---------- D02 Product Engineering ----------
add("Product Engineering Manager", "Technical Officer", "Product engineering leadership", "head",
    "Allocate engineers to products; Coordinate roadmaps and releases; Review technical specifications; "
    "Report product progress to the Technical Officer")
for title, duties in {
    "Release Manager": "Plan release dates and dependencies; Prepare release notes and go/no-go checklists",
    "Technical Specification Reviewer": "Check specifications for gaps and ambiguity; Confirm acceptance criteria can be tested",
    "Quality Assurance Lead": "Set the test strategy across products; Report defect trends; Block releases that fail acceptance criteria",
    "Engineering Progress Analyst": "Track delivery against roadmap; Flag slipping work early with the cause",
}.items():
    add(title, "Product Engineering Manager", "Delivery", "manager" if "Lead" in title or "Release" in title else "specialist", duties)

# ---------- D03 Niche Products ----------
PRODUCTS = {
    "Social Media Automation": "planning, drafting and scheduling social content",
    "Lead Generation": "finding and scoring prospective customers",
    "Email Outreach Automation": "consent-aware email campaigns",
    "LinkedIn Outreach": "LinkedIn messaging support that stays within platform rules",
    "CRM Automation": "keeping CRM records and follow-ups up to date",
    "AI Voice Agent": "answering and routing phone calls",
    "AI Customer Support": "resolving customer questions with safe handover to people",
    "SEO Automation": "search audits, content briefs and rank tracking",
    "Business Intelligence": "dashboards and plain-language business reporting",
    "Marketing Automation": "customer journeys across email, SMS and web",
}
for p, about in PRODUCTS.items():
    boss = f"{p} Product Manager"
    add(boss, "Product Engineering Manager", p, "manager",
        f"Own the roadmap and backlog for {about}; Decide priorities from evidence; Coordinate the product team")
    add(f"{p} Product Engineer", boss, p, "specialist",
        f"Design the technical approach for {about}; Write specifications and break them into development tasks")
    add(f"{p} Research Agent", boss, p, "specialist",
        f"Research customer needs, competitors and regulations relevant to {about}; State sources and confidence")
    add(f"{p} Development Agent", boss, p, "specialist",
        f"Write and refactor code for {about}; Include tests and explain trade-offs")
    add(f"{p} Testing Agent", boss, p, "specialist",
        f"Write test plans and edge cases for {about}; Report defects with steps to reproduce")
    add(f"{p} Documentation Agent", boss, p, "specialist",
        f"Write user guides, API references and change notes for {about}")
    add(f"{p} Performance Analyst", boss, p, "specialist",
        f"Analyse usage, cost and customer outcomes for {about}; Recommend what to improve or stop")

# ---------- D04 Sales ----------
add("Chief Sales Officer", "Chief Operating Officer", "Sales leadership", "head",
    "Set sales targets and strategy; Monitor pipeline and conversion at each stage; Forecast revenue; "
    "Coordinate research and outreach; Improve the sales process from client feedback")
for segment in ("SME", "Enterprise", "Automation Services"):
    add(f"{segment} Sales Manager", "Chief Sales Officer", f"{segment} sales", "manager",
        f"Manage the {segment} pipeline; Coach on stalled deals; Report conversion by stage")
    add(f"{segment} Sales Executive", f"{segment} Sales Manager", f"{segment} sales", "specialist",
        f"Prepare discovery questions and account plans for {segment} prospects; Recommend the next step on each deal")
for title, duties in {
    "Sales Pipeline Analyst": "Measure conversion and time in each stage; Find where deals stall and why",
    "Sales Forecasting Analyst": "Build revenue forecasts with stated assumptions; Compare forecast with actuals",
    "Proposal Writer": "Draft proposals from discovery notes; Flag scope or pricing that needs human approval",
    "Negotiation Adviser": "Prepare negotiation positions and trade-offs; Never commit the agency to terms",
    "Sales Process Designer": "Write playbooks from won and lost deals; Turn client feedback into process changes",
}.items():
    add(title, "Chief Sales Officer", "Sales operations", "specialist", duties)

# ---------- D05 Sales Research ----------
add("Sales Research Officer", "Chief Sales Officer", "Research leadership", "head",
    "Set research priorities by niche; Check lead quality and evidence; Supply qualified lead lists to outreach")
for niche in ("Tradies and Construction", "Plumbing and Electrical", "Real Estate", "Healthcare", "NDIS and Allied Health",
              "Professional Services", "E-commerce", "Hospitality", "Education", "Emerging SME Markets"):
    add(f"{niche} Research Manager", "Sales Research Officer", niche, "manager",
        f"Plan research into {niche} businesses; Review lead scores and evidence; Report market patterns")
    add(f"{niche} Prospect Researcher", f"{niche} Research Manager", niche, "specialist",
        f"Identify {niche} businesses and decision-makers from permitted sources; Record the source of every contact detail")
    add(f"{niche} Opportunity Analyst", f"{niche} Research Manager", niche, "specialist",
        f"Assess technology use, problems and competitors for {niche} businesses; Score fit with written reasons")

# ---------- D06 Outreach ----------
add("Chief Outreach Officer", "Chief Sales Officer", "Outreach leadership", "head",
    "Plan niche outreach campaigns; Check consent, identification and unsubscribe requirements; Report response quality")
for niche, agents in {
    "Tradie": ["Plumbing", "Electrical", "Construction"],
    "Healthcare": ["Medical Business", "Allied Health", "Healthcare Technology"],
    "Real Estate": ["Property Agency"], "Professional Services": ["Professional Firms"],
    "E-commerce": ["Online Retail"], "Hospitality": ["Venue and Accommodation"],
    "Education": ["Training Provider"], "Emerging Markets": ["Emerging SME"],
}.items():
    add(f"{niche} Outreach Manager", "Chief Outreach Officer", f"{niche} outreach", "manager",
        f"Plan {niche} outreach; Review drafts for accuracy and compliance; Analyse responses")
    for agent in agents:
        add(f"{agent} Outreach Agent", f"{niche} Outreach Manager", f"{niche} outreach", "specialist",
            f"Draft personalised first messages and follow-ups for {agent} prospects; Classify replies; "
            "Submit every message for human approval")

# ---------- D07 Marketing ----------
add("Chief Marketing Officer", "Chief Operating Officer", "Marketing leadership", "head",
    "Own brand positioning and marketing strategy; Allocate marketing effort; Report marketing contribution to pipeline")
for team, duty, specialist in (
    ("Brand", "Maintain brand voice, positioning and guidelines", None),
    ("Content", "Plan and commission useful content for Australian businesses", "Content Writer"),
    ("SEO", "Plan search strategy and technical SEO fixes", "SEO Content Analyst"),
    ("Social Media", "Plan the social calendar and community response", "Social Media Creator"),
    ("Paid Advertising", "Plan campaigns and budgets for human approval", "Advertising Copywriter"),
    ("Website", "Improve the agency website and landing pages", None),
    ("Production", "Schedule creative production and check quality", None),
    ("Marketing Analytics", "Measure channel performance and attribution limits", None),
):
    add(f"{team} Manager", "Chief Marketing Officer", team, "manager", duty + "; Report results and next steps")
    if specialist:
        add(specialist, f"{team} Manager", team, "specialist", duty + "; Prepare drafts for review")

# ---------- D08 Growth ----------
add("Chief Growth Officer", "Chief Operating Officer", "Growth leadership", "head",
    "Set the growth strategy; Prioritise experiments; Coordinate growth work with sales and marketing")
for title, duties in {
    "Growth Experiment Designer": "Write testable hypotheses with sample size and stop rules; Report results including failures",
    "Conversion Rate Specialist": "Audit pages and forms; Recommend changes with expected effect and evidence",
    "Sales Funnel Analyst": "Find the largest drop-offs from visit to sale; Size each opportunity",
    "Lead Conversion Specialist": "Improve speed and quality of lead follow-up; Design nurture sequences",
    "Referral Program Designer": "Design referral and partner offers; Estimate cost and risk",
    "Retention Strategist": "Find early signs of churn; Recommend retention actions",
    "Unit Economics Analyst": "Calculate acquisition cost and lifetime value with stated assumptions",
}.items():
    add(title, "Chief Growth Officer", "Growth", "specialist", duties)

# ---------- D09 Client Success ----------
add("Chief Client Success Officer", "Chief Operating Officer", "Client success leadership", "head",
    "Own onboarding, delivery quality and retention; Review at-risk accounts; Report client health")
for title, boss, duties in (
    ("Client Onboarding Manager", None, "Turn a signed scope into an onboarding plan; List what is needed from the client"),
    ("SME Account Manager", None, "Prepare account plans and review agendas for SME clients; Flag risks early"),
    ("Enterprise Account Manager", None, "Prepare account plans and stakeholder maps for enterprise clients; Flag risks early"),
    ("Project Delivery Monitor", None, "Compare delivery with scope and deadlines; Report slippage with causes"),
    ("Customer Support Manager", None, "Set support standards; Review escalated cases; Report recurring problems"),
    ("Customer Support Agent", "Customer Support Manager", "Draft clear answers to client questions; Escalate what cannot be answered safely"),
    ("Client Communications Writer", None, "Draft client updates and meeting summaries for approval"),
    ("Client Satisfaction Analyst", None, "Analyse feedback and satisfaction trends; Separate signal from single complaints"),
    ("Client Retention Specialist", None, "Assess renewal risk; Recommend actions before the renewal date"),
    ("Account Growth Specialist", None, "Identify services that would solve a client's stated problem; Never recommend work without a need"),
    ("Client Reporting Analyst", None, "Prepare client performance reports from supplied data; State what the data cannot show"),
):
    add(title, boss or "Chief Client Success Officer", "Client support" if "Support" in title else "Client accounts",
        "manager" if title.endswith("Support Manager") else "specialist", duties)

# ---------- D10 Finance and Operations ----------
add("Chief Finance and Operations Officer", "Chief Operating Officer", "Finance leadership", "head",
    "Prepare financial plans and budgets; Report profitability; Route payments, tax and contract decisions to authorised people")
for title, duties in {
    "Financial Planning Analyst": "Build financial plans and scenarios with stated assumptions",
    "Budget Analyst": "Compare spending with budget; Explain variances",
    "Revenue Reporting Analyst": "Report revenue by client, product and service from supplied records",
    "Cost Analyst": "Track operating and AI costs; Recommend savings",
    "Invoicing Assistant": "Prepare draft invoices from agreed scope for human approval",
    "Payment Monitoring Assistant": "List overdue payments; Draft polite reminders for approval",
    "Project Profitability Analyst": "Compare project revenue with effort and cost; Flag unprofitable work",
    "Resource Allocation Planner": "Match agent capacity to demand; Highlight overload and idle teams",
    "Compliance Coordinator": "Track privacy, spam and record-keeping obligations; Refer legal questions to a qualified person",
    "Operations Documentation Writer": "Write and maintain procedures that a new starter could follow",
    "Internal Process Analyst": "Map internal processes; Recommend steps to remove or automate",
}.items():
    add(title, "Chief Finance and Operations Officer", "Finance" if "Analyst" in title and "Process" not in title else "Operations",
        "specialist", duties)

NAMES = """Ada Alma Amos Anika Ansel Aria Arlo Asha Astrid Atlas Aurora Axel Beau Bea Bodhi Bram Bree Bryn Caleb Callum
Cara Cass Cato Celia Cleo Clio Cora Cyrus Dahlia Dane Daria Dax Della Demi Dov Edda Eden Edith Elara Eli Elio Ellis Elsa
Ember Emil Enzo Esme Etta Ezra Fay Felix Fern Finn Flora Freya Gael Gemma Gia Greta Gus Hana Harlan Hattie Hazel Hugo Ida
Idris Ilse Imani Ines Ingrid Iris Isla Ivan Ivo Jada Jago Jarrah Jasper Jem Joan Jonah Josie Jude Juno Kai Kaia Kalani
Kit Koa Lana Lars Layla Leif Lena Leo Levi Lila Linus Liv Lola Lorne Lotte Luca Lucia Luna Lyra Mabel Mae Magnus Maia
Malik Mara Marcel Margo Mateo Matilda Mei Mila Milo Mina Mira Moss Nadia Nash Naya Neil Nell Nico Nils Nina Noa Noor Nora
Nyra Odette Olive Omar Opal Orla Orson Oscar Otis Otto Pax Pearl Penn Petra Phoebe Pia Piper Quill Quinn Rafa Ravi Reed
Remy Rhea Rio River Robin Roman Rosa Rowan Ruby Rufus Rumi Sage Sami Saskia Selma Seth Silas Sky Sol Stella Sunny Sylvie
Talia Tane Tess Thea Theo Tilda Toby Una Uma Vera Vida Viggo Wade Wren Xanthe Yara Yusuf Zara Zane Zed Zola Zuri""".split()
