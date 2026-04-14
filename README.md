# Job Autopilot v3

AI-native cold outreach pipeline. 7-stage system: scrape, guardrails, score, compose, resume gen, send, monitor. 2,500+ lines of python. zero manual steps from JD to personalized application.

## how it works

1. **scrape** — pull job descriptions from target sources (HN Who's Hiring, company pages, job boards)
2. **guardrails** — filter by location, seniority, domain fit. reject anything that doesn't match
3. **score** — AI scores each opportunity on relevance, company quality, and role alignment
4. **compose** — generates a personalized cold email using the JD, company context, and candidate profile
5. **resume gen** — builds a tailored resume for each application with domain-aware bullet reordering
6. **send** — dispatches the email with the tailored resume attached
7. **monitor** — tracks opens, replies, and follow-up timing

## what makes this different

most outreach tools stop at step 4. this one generates a different resume per application, reordering experience bullets based on what the specific JD cares about. the email isn't templated — it's composed from understanding the company and role.

## tech stack

- **Python** — core pipeline (99.4%)
- **Claude** — content generation, scoring, resume tailoring
- **Gmail API** — sending
- **HN API** — job scraping

built by [rishabh balabomma](https://github.com/balabommablock-cpu)
