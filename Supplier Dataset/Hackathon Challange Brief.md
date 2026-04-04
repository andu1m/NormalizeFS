Hackathon Challenge Brief
From Internet Noise to Business Insight
Build an AI-enabled system that helps a company decide which suppliers (vendors) to trust
and collaborate with, using public information.
2
Business Use
3
Business Use
Contents
From Internet Noise to Business Insight ................................................................................................................. 1
Context .................................................................................................................................................................. 4
The Challenge ......................................................................................................................................................... 4
Rules & Structure ................................................................................................................................................... 4
Evaluation Criteria (what the judges will score) ..................................................................................................... 6
Sub-challenges - Quick Reference Summary ........................................................................................................... 6
1 · Signal vs Noise (What matters, what doesn't?) ............................................................................................. 7
2 · Facts vs Opinions ........................................................................................................................................... 9
3 · Supplier Risk Radar ..................................................................................................................................... 11
4 · Memory & Change Detection ...................................................................................................................... 13
5 · Dynamic Dashboard / Workspace ............................................................................................................... 15
What Does a Sourcing Buyer Do? ......................................................................................................................... 17
What Is a Supplier? .............................................................................................................................................. 18
Helpful terms explained ....................................................................................................................................... 20
4
Business Use
Context
Large global companies work with thousands of suppliers across many countries. Information about these companies
exists everywhere — news sites, financial reports, blogs, social media, public announcements. The challenge is not
finding data. The real challenge is:
• Deciding what information matters
• Understanding how trustworthy it is
• Detecting what changed
• Explaining why a decision should be made
The Challenge
Design and prototype an AI system (e.g. web app, dashboard, or agent) that analyzes public information about
companies and turns it into clear, explainable insights that could support real business decisions.
Rules & Structure
Item Detail
Requirements
for each team
Implement at least 3 of the 5 sub-challenges detailed in the following pages.
Note: Sub-challenge 5 (Dynamic Dashboard) is strongly encouraged for all teams.
Depth You choose how deep you go in each one of the challenges
Explainability All sub-challenges share one principle: every output must be explainable.
If your system flags something as important, risky, or changed — it must:
• Explain the reasoning in plain language
• Show supporting evidence (sources, data points)
• Be understandable to a non-technical user
This is not a separate sub-challenge. It is a quality standard that applies across the board. Outputs
without explanations will score lower in evaluation.
Demo
Requirements
During the final demo, present (PowerPoint or similar):
• The problem you chose to solve
• Which sub-challenges you implemented
• A 3–5 minute demo video attached to the presentation (or live demo — video copy
required for post-event review)
• Upload the code to the private repository provided by P&G mentors.
• Business value of the prototype (Optional)
5
Business Use
Data sources 1. Permitted Data Types
Only public, non-personal data may be used, such as:
• company financial data (e.g., revenue, filings, balance sheets)
• news articles and press releases
• official public registry information
• publicly available ratings or scores
NOT permitted:
• personal data (emails, phone numbers, individuals)
• social media profiles
2. Allowed Data Sources
Participants may use:
• official public websites (e.g., company registries)
• public or commercial APIs
• open data platforms
• reputable media sources
All sources must:
• comply with applicable Terms of Service
3. Web Scraping Guidelines
Web scraping is allowed only under the following conditions:
• compliance with robots.txt
• compliance with website Terms of Service
• no circumvention of security controls (e.g., CAPTCHA, login, paywalls)
• request rate limiting based on Terms of Service
• use of a clearly identifiable user-agent (e.g., “Company Hackathon Bot”)
4. Technical Constraints
To avoid impacting third-party systems:
• aggressive or distributed crawling is prohibited
• caching and reuse of data is encouraged
• use of pre-collected datasets or mock data is recommended
• solutions should operate at low volume (demo-scale only)
5. Legal & Compliance
All projects must comply with:
• GDPR → no collection or processing of personal data
• Copyright and database rights → no redistribution of protected content
• Applicable website’s Terms of Service
6. Usage Limitations
• all solutions are proof-of-concept only
• no production use without further legal review
• outputs are for internal demonstration purposes only
7. Recommended Architecture
Participants are encouraged to:
• prefer APIs over direct scraping
• implement a pipeline such as:
o ingestion → filtering → scoring → visualization
• apply simple scoring models (source credibility, recency, consistency)
8. Disclaimer
Participants are required to comply with all the above rules. Any violation may result in
disqualification.
6
Business Use
Evaluation Criteria (what the judges will score)
Criteria Weight Description
Technical Implementation & Innovation 30% How well-built, creative, and technically impressive is the solution?
Business Value & Impact 25% Does the solution solve the core problem in a meaningful and
potentially scalable way?
User Experience & Design 20% Is the solution intuitive, easy to use, and well-presented?
Code Quality & Documentation 15% Is the code clean, well-structured, and is there clear documentation
explaining how it works?
Final Presentation & Demo 10% How clearly and persuasively did the team present their project and its
value?
Sub-challenges - Quick Reference Summary
# Sub-Challenge Core Question Briefing
1 Signal vs Noise What matters, what doesn't? Filter and rank public info by relevance; show only
high-impact signals with explanations
2 Facts vs Opinions How reliable is the information? Classify items as Fact, Opinion, or Inference; cite
sources and assess trustworthiness
3 Supplier Risk Radar What could go wrong? Detect and categorize risks (financial, operational,
reputation, etc.) with severity levels
4 Memory & Change
Detection
What has changed since last
time?
Store previous findings, compare with current
data, highlight and explain differences
5 Dynamic Dashboard/
+ bonus CoWork Space
(similar to Claude)
Can you visualize it on demand? Build a query-driven visual interface that adapts
content to user questions
Implement at least 3 of the 5 sub-challenges.
Sub-challenge 5 (Dynamic Dashboard) is strongly encouraged for all teams.
Focus on reasoning, relevance, and explainability. Build something realistic — not perfect.
7
Business Use
Sub-Challenges
1 · Signal vs Noise (What matters, what doesn't?)
Problem
When looking up a company, you get a flood of articles, reports, announcements, and mentions — mixed together.
Some are important; most are irrelevant, outdated, or generic. Build a system that filters information and highlights
only what really matters.
What Your System Must Do
For a selected company from the provided list:
• Identify important signals
• Filter out irrelevant or low-value noise
• Rank remaining information by relevance (most → least)
• Explain why each selected item matters
Guidance: How to Decide "What Matters"
Use any logic you choose. Common approaches include:
Approach Example
Recency Recent events vs. old news
Specificity Company-specific events vs. generic industry articles
Patterns Repeated or escalating mentions vs. one-off references
Potential impact Information that could affect operations, reputation, or continuity
You do not need to implement all of these. We are giving you the freedom to choose criteria.
Concrete Example
Your system analyzes Company X and retrieves 50 mentions from various sources.
# Source Item Signal or Noise?
1 Reuters "Company X shuts down factory in Vietnam due to flooding" Signal — direct operational impact
2 Industry blog "Top 10 trends in supply chain for 2026" Noise — generic, not company-specific
3 Local news "Company X under investigation for labor violations" Signal — reputation and compliance risk
4 Company
website
"Company X sponsors local marathon" Noise — low business relevance
The system outputs only items 1 and 3, ranked by potential impact, with short explanations for each.
8
Business Use
What We Are NOT Expecting
• Perfect data coverage or recall of all possible sources
• Advanced ML/NLP models — rule-based or prompt-based logic is fine
• One "correct" ranking — we evaluate your reasoning, not your answer
Expected Output
• Company selection — user picks a company; analysis is clearly tied to it
• Ranked list of signals — only items considered relevant; noise filtered or shown separately
• Clear presentation — list, cards, table, timeline — any readable format
• Short explanation per item — each signal answers: "Why does this matter?"
Reduce information overload by showing only the few things that really matter — and explain why.
9
Business Use
2 · Facts vs Opinions
How reliable is the information?
Problem
Not all information is equally trustworthy. A verified financial filing is not the same as an anonymous blog post. A
Reuters report carries different weight than a Twitter thread. Your system must help users understand what they can
trust and what requires caution.
What Your System Must Do
For information retrieved about a company:
• Classify each item as Fact, Opinion, or Inference
• Show the source and its type (official report, news outlet, blog, social media, etc.)
• Optionally assign a confidence or trust score
Category Description Example Source
Fact Verifiable, backed by reputable sources or multiple
confirmations
SEC filings, Reuters, official press releases
Opinion Subjective interpretation, expert commentary,
editorial
Analyst blogs, opinion columns, social media
posts
Inference Logical conclusion drawn from facts, but not directly
confirmed
"Revenue drop + layoffs → possible financial
trouble"
Guidance: How to Assess Trust
You may use any approach. Common strategies include:
Approach Example
Source reputation Tier known outlets higher than anonymous blogs
Corroboration Same claim from multiple independent sources increases trust
Language analysis Factual language ("reported", "filed") vs. opinion language ("I believe", "seems like")
Recency & attribution Dated, attributed statements vs. undated, anonymous claims
10
Business Use
Concrete Example
Your system retrieves information about Company Y:
Item Classification Source Reason
"Company Y reports Q3
revenue of $4.2B"
Fact SEC filing Official regulatory
document
"Company Y is likely
heading for trouble"
Opinion Finance blog No evidence cited,
speculative language
"Three suppliers confirm
delayed payments from
Company Y"
Inference Industry forum + news Multiple sources, but not
officially confirmed
What We Are NOT Expecting
• A perfect fact-checking engine — reasonable classification logic is enough
• NLP sentiment analysis models — simple heuristics or prompt-based classification is fine
• Coverage of every possible source type
Expected Output
• Clear separation of facts vs. opinions for each piece of information
• Sources shown — where the information came from and what type of source it is
• Optional: confidence or trust score per item
Help the user know what's verified and what's speculation — and show the evidence.

11
Business Use
3 · Supplier Risk Radar
What could go wrong?
Problem
Companies need to know when a supplier might become a problem — before it becomes a crisis. Using public
information, detect potential risks related to a company and present them in a way that supports decision-making.
What Your System Must Do
For a selected company:
• Scan public information for risk indicators
• Categorize risks by type
• Highlight new or increasing risks
• Explain why each risk matters
Risk Categories (pick minimum 3)
Risk Type Examples
Financial Bankruptcy filings, revenue drops, credit downgrades,
delayed payments
Reputation Lawsuits, scandals, public backlash, regulatory fines
Operational Factory shutdowns, strikes, supply disruptions, key
personnel departures
Geographical War, sanctions, natural disasters, political instability in
operating regions
Cyber / Data Publicly reported breaches, data incidents, ransomware
attacks
You may focus on 3 or more of these categories.
Guidance: How to Detect Risk
You may use any approach. Common strategies include:
Approach Example
Keyword / topic matching Flag articles mentioning "lawsuit", "bankruptcy",
"shutdown"
Severity scoring Weight risks by potential business impact (high / medium
/ low)
Trend detection Multiple negative mentions in a short period suggest
escalation
Geographic correlation Map company operations to regions with known
instability
12
Business Use
Concrete Example
Your system analyzes Company Z and produces:
Risk Type Risk Severity Source Detail
Operational Factory shutdown in
Region A
High Local news, 2 sources Flooding caused 2-week
closure; supply delays
expected
Reputation Pending lawsuit —
environmental damage
Medium Court filing Filed last month; no
ruling yet
Financial Credit rating
downgraded from A to
BBB
High Rating agency report May affect financing
terms and partner
confidence
Cyber Data breach reported Low Tech blog (single source) Unconfirmed; monitor
for corroboration
What We Are NOT Expecting
• Comprehensive risk scoring models or quantitative risk frameworks
• Real-time monitoring — snapshot-based analysis is perfectly fine
• Coverage of all risk categories — pick what you can do well
Expected Output
• Risk overview per company — summarized view of detected risks by category
• Highlight new or increasing risks — flag what's escalating or emerging
• Severity indication — any form of prioritization (high/medium/low, color coding, ranking)
• Focus on the top 3–5 most impactful risks rather than listing everything — quality over quantity
Scan public information and surface early warning signs before they become real problems.
13
Business Use
4 · Memory & Change Detection
What has changed since last time?
Problem
Most AI systems answer as if every run is the first time. In reality, users don't want the same report repeated. They
want to know: "What is new, what changed, and why should I care?"
What "Memory" Means Here
Memory is simply: store what the system found last time and compare it with this time. It does not mean: training
a model, reinforcement learning, or complex ML pipelines. Think of it as: a saved JSON file, a database table, a
previous API response.
What Your System Must Do
Between two runs (or two points in time):
• Remember previous findings
• Compare them with new findings
• Highlight differences
• Explain why the difference matters
Concrete Example
Run 1 — Yesterday (stored):
• Financials: stable
• Reputation: no major issues
• News: "Company X expands operations in Germany"
• Risk level: Low
Run 2 — Today (new):
• New article: "Company X named in environmental investigation in Country Y"
• Old expansion news still exists
Note: For the purpose of the demo, you can validate the memory features of your app/agent/dashboard
by comparing news from 30 days ago to news from the past 7–14 days (as an example).
System Output:
Status Item Detail
New Environmental investigation Source: news site, today's date
Unchanged Financial performance Stable
Unchanged Market presence / expansion Still valid
Removed *(nothing removed)* —
Why it matters: Environmental investigations may lead to fines, shutdowns, or reputation damage — increasing
supplier risk compared to yesterday.
14
Business Use
Implementation Guidance
Any of these approaches are valid:
• Save yesterday's output as a JSON file
• Store previous results in a database
• Hard-code a "previous state" (mocked memory)
• Use two predefined datasets ("before" and "after")
Mocked memory is 100% acceptable, as long as you clearly explain what is "before" and "now", and show
the comparison logic.
Hint: RAG methods can help you confirm/extract certain words/phrasing (that can form
assumptions/facts) from a knowledge source.
What We Are NOT Expecting
• No online learning or model fine-tuning
• No complex state machines
• No real-time streaming — comparing two snapshots is enough
Expected Output
• Side-by-side comparison (Before vs. Now), OR
• New / Changed / Removed list, OR
• Timeline showing when changes happened
Don't start from zero every time — remember what you knew before and explain what changed.
15
Business Use
5 · Dynamic Dashboard / Workspace
Can you visualize it on demand?
Problem
Raw data and text-based reports are hard to act on quickly. Decision-makers need information presented visually, in
context, and ideally in response to the specific question they're asking for, not a one-size-fits-all static report.
What Your System Must Do
Create a dashboard or visual interface that is generated dynamically based on:
• A user question or query (e.g., "What changed for Company X in the last 30 days?")
• Available data from your other sub-challenges
The dashboard should adapt its content to the query — not show the same static view every time.
Alternatively, let users select which sub-challenge outputs to display (e.g., toggle Signals + Risks for a company) —
this is a valid approach.
Guidance: What to Visualize
You may use any visual format. Common approaches include:
Format Use Case
Tables Ranked lists, risk summaries, fact vs. opinion breakdowns
Charts Risk severity distribution, signal counts over time
Timelines Change detection results, event sequences
Cards / Panels Key highlights, alerts, summary insights
(Heat) Maps Geographical risk distribution (if applicable)
Concrete Example
A user asks: "Show me the risk overview for Company Z."
The dashboard dynamically generates:
• A risk summary card showing overall risk level (Medium)
• A table of detected risks by category with severity
• A timeline showing when each risk was first detected
• A change indicator highlighting that financial risk increased since last check
A different query — "What's new for Company X?" — generates a different layout focused on the Memory &
Change Detection output.
16
Business Use
Implementation Guidance
• The dashboard can be built with any framework (Streamlit, Dash, React, plain HTML, etc.)
• It can pull from outputs of your other sub-challenges
• Partial implementations count — even one dynamic view is valuable
• Mocked data behind the visualizations is acceptable
• If parts are not fully functional, explain how they would work with more time — judges value the vision
What We Are NOT Expecting
• A production-grade UI — but good design matters. Aim for a clean, intuitive interface that communicates
insights effectively
• Real-time live data feeds — pre-fetched or mocked data is fine
• Every possible visualization type — pick what serves your story best
Expected Output
• A dynamic interface that changes based on user input or query
• At least one visual element (table, chart, timeline, or card-based layout)
• Clear connection between the query and the displayed results
Turn your analysis into something a decision-maker can see, explore, and act on — dynamically.
17
Business Use
What Does a Sourcing Buyer Do?
In a big FMCG company (food, drinks, household products), a sourcing buyer makes sure the company buys the
right things, from the right suppliers, in a smart and reliable way.
In simple words
A sourcing buyer connects:
• Internal needs → what the company needs to run its business
• External solutions → what suppliers in the market can offer
They decide who the company buys from and how money is spent.
What do buyers buy?
Not just raw materials. Buyers source:
• Packaging (boxes, bottles, labels)
• Ingredients and materials
• Manufacturing and logistics services
• IT tools, software, and data
• Marketing, consulting, and engineering services
• Temporary labor and specialists
If money leaves the company to an external vendor, a
buyer is usually involved.
Key responsibilities
A sourcing buyer:
• Understands business needs (cost, quality, speed,
innovation)
• Finds and selects reliable suppliers
• Negotiates prices and contracts
• Makes sure suppliers are ethical and financially
stable
• Tracks risks like shortages, price increases, or
disruptions
• Stays up to date on market and world events that
may impact supply
They don’t just buy cheap — they make smart
trade‑offs.
A day in the life
A typical day may include:
• Talking with internal teams about upcoming
needs
• Comparing supplier proposals
• Negotiating with vendors
• Checking market news and risks
• Solving supply or cost issues
• Working with finance, legal, and sustainability
teams
Why this role matters
Sourcing buyers help companies:
• Avoid supply disruptions
• Control costs
• Choose trustworthy partners
• Respond quickly to changes in the world
In short: a sourcing buyer helps a company spend money wisely while keeping the business running
smoothly. To do so, they work with thousands of suppliers across many countries. Information about
these companies exists everywhere; the challenge is not finding data. The real challenge is deciding what
information matters, understanding how trustworthy it is, detecting what changed, and explaining why a
decision should be made.
18
Business Use
What Is a Supplier?
A supplier is an external company that provides goods or services to another company for payment.
In FMCG, suppliers are outside partners that help the business produce, distribute, sell, and improve products.
In simple words
A supplier:
• Provides something the company cannot (or should not) do itself
• Delivers value (products, services, skills, or capacity)
• Is paid under agreed contract terms
If a company pays an external party, that party is a supplier.
What can be a supplier?
Suppliers are not only factories or raw‑material vendors. They include:
Physical goods
• Packaging suppliers (boxes, bottles, labels)
• Ingredient and material suppliers
• Spare parts and equipment vendors
Services
• Logistics and transportation companies
• IT, software, and data providers
• Marketing, design, and media agencies
• Consulting and engineering firms
• Maintenance, cleaning, and facility services
People & skills
• Temporary labor providers
• Specialist contractors (IT, engineering, finance)
• Outsourced service providers
If the company depends on an external party to do the job, that party is a supplier.
Why suppliers matter
Suppliers help companies:
• Keep production running
• Scale up or down quickly
• Access expertise and innovation
• Control costs
• Respond to changes in demand or the world
Weak suppliers can disrupt the business; strong suppliers can create advantage.
19
Business Use
What makes a “good” supplier?
A “good” supplier delivers reliably today and is resilient enough to deliver tomorrow. That means managing risk —
not just price.
Three types of risk that matter
1) Internal to the supplier (company‑specific)
How healthy and well‑run the supplier is.
• Financial health → can survive shocks and cost increases
• Operational stability → consistent quality and delivery; retained know-how
• Governance & compliance → ethical, lawful, well managed
2) Inherent to the goods or services
Risks linked to what the supplier provides.
• Cyber & data risk → IT, software, cloud
• Safety & quality risk → food, chemicals, packaging, equipment
• Continuity risk → single sites; long lead times
• IP & confidentiality risk → R&D, consulting, design
3) Inherent to the environment or location
Risks linked to where the supplier operates.
• Macroeconomic → inflation, currency, energy
• Geopolitical → war, sanctions, trade barriers
• Regulatory → sudden law or policy changes
• Climate & environmental → floods, droughts, extremes
20
Business Use
Helpful terms explained
Firmographics
Basic company facts (e.g., size, industry, revenue, locations, ownership) used to quickly understand what kind of
supplier you’re dealing with.
Parent company / subsidiary / legal entity
• A parent company owns or controls other companies.
• A subsidiary is a company owned by a parent.
• A legal entity is a specific registered company that can sign contracts and issue invoices.
Contracts are usually signed with one specific legal entity, not the whole group.
Financial report
Shows financial health (revenue, profit, cash, debt) and helps assess whether a supplier can remain stable over
time.
ESG (Environmental, Social, Governance)
A way to assess how responsibly a supplier operates (environmental, social, and governance practices).
• Environmental → energy use, emissions, waste, water, climate impact
• Social → labor conditions, health & safety, human rights
• Governance → ethics, transparency, compliance, leadership
Supplier innovation
New ideas, products, or ways of working a supplier brings (e.g., new materials, digital tools, process or
sustainability improvements).
Spend
Total money paid to a supplier in a period (often yearly); higher spend usually means higher importance and risk.
Contract
Formal agreement defining deliverables, price, conditions, and remedies if issues occur.
Critical supplier
A supplier whose failure would significantly disrupt or stop production, sales, or essential operations.
Single‑source vs multi‑source
• Single‑source → only one supplier provides a good or service
• Multi‑source → multiple suppliers provide the same good or service to reduce risk
Supplier risk
The likelihood that a supplier could fail, disrupt operations, increase costs, or cause financial, operational, or
reputational damage.