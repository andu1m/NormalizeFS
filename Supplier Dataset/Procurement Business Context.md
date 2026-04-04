# Procurement Business Context

## Why This Matters

Large global companies work with thousands of suppliers across many countries. Before entering a business relationship — or while managing an existing one — procurement teams need to understand who they're dealing with. This is called **supplier due diligence**.

The goal is not just to find information, but to answer business questions that help decision-makers assess trust, risk, and reliability.

---

## What Procurement Teams Care About

When evaluating a supplier, buyers typically need to understand the following areas:

### Identity & Legal Standing
- Is this company who they say they are?
- Are they legally registered? Where? Under what name?
- Is the brand name the same as the legal entity name?
- Do they have standard identifiers (tax IDs, registration numbers)?

### Ownership & Structure
- Is this company independent, or part of a larger group?
- Who owns them? Is it publicly traded, privately held, or government-owned?
- Who is the ultimate parent company?
- How long have they been in business?

### Financial Health
- Are they financially stable?
- Is revenue growing or declining?
- Are there signs of financial distress (e.g., credit downgrades, delayed payments)?
- Can you access their financial filings?

### Compliance & Risk
- Are they on any sanctions lists (e.g., EU, UN, OFAC)?
- Have they been involved in lawsuits, regulatory actions, or scandals?
- Are there signs of insolvency or bankruptcy?
- Are there environmental or labor violations?

### Operations & Workforce
- How big are they (employees, locations)?
- What industry do they operate in?
- Where do they operate geographically?
- Have there been operational disruptions (factory closures, strikes)?

### Reputation & ESG
- Do they have environmental, social, and governance (ESG) commitments?
- Have there been public controversies or data breaches?
- What does the public narrative around this company look like?

---

## Ongoing Monitoring: Signals, Noise, and Developing Risks

Supplier evaluation is not a one-time activity. Procurement teams need to continuously monitor their suppliers for **developing risks** — situations that could affect the business relationship if left unaddressed.

The problem is that information about a company comes from everywhere: news articles, blog posts, social media, regulatory announcements, financial reports, press releases. Most of it is irrelevant noise. A small fraction contains **signals** — early indicators that something meaningful is happening or about to happen.

### What procurement teams need from a monitoring system:
- **Filter out the noise** — generic industry news, marketing content, and low-relevance mentions should not clutter the picture
- **Surface the signals that matter** — events or developments that could impact a supplier's ability to deliver, their financial stability, their reputation, or compliance standing
- **Explain why a signal matters** — a flag without context is not actionable; the user needs to understand the potential impact
- **Show where the signal came from** — the source of the information matters; users need to see who reported it, when, and what type of source it is (official filing, news outlet, blog, social media, etc.)
- **Track how risks develop over time** — a single mention might be noise, but repeated or escalating signals about the same issue could indicate a growing risk

### Types of risks to watch for

Supplier risks come in many forms. For a detailed list of risk categories relevant to procurement (financial, operational, reputational, geographical, cyber, and others), **refer to page 19 of the hackathon challenge brief you received**.

Your system should be able to detect and communicate at least some of these risk types based on publicly available information.

---

## Where This Information Lives

Company information is scattered across many types of public sources. Some examples:

- **Government business registries** — where companies are legally registered (every country has its own)
- **Financial regulators** — where public/listed companies file reports
- **Sanctions databases** — maintained by governments and international bodies
- **Court systems** — where lawsuits, bankruptcies, and insolvency proceedings are filed
- **News outlets** — from major wire services to local press
- **Company websites** — investor relations, legal notices, press releases
- **Industry sources** — trade publications, analyst commentary, forums
- **Social media & blogs** — commentary, opinions, unverified claims

The quality, accessibility, and language of these sources varies greatly by country. Some registries are free and open; others are paywalled or require local language navigation. Some countries have centralized systems; others split information across regional or state-level offices.

---

## The Challenge for You

Your job is to figure out:

1. **What information** to collect and how to structure it
2. **Where** to find it (which sources to use and why)
3. **How trustworthy** each piece of information is
4. **What has changed** over time
5. **How to present** it so a non-technical business user can act on it

The Country Source Packs provided with this dataset give you a starting point: a list of public registries and data sources that exist in each country. They tell you *what's available out there* — not how to use it or how much to trust it. That part is for you to design.

---

## A Note on Data Quality

Not all information is created equal. A filing submitted to a government regulator is different from an anonymous blog post. A news report from a major wire service carries different weight than a social media thread. Part of the challenge is deciding how to handle this — how do you help a user distinguish between what's reliable and what's not?

There is no single right answer. The best solutions will be the ones that make their reasoning transparent and explainable.
