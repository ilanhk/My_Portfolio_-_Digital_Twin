---
type: story
title: Documenting Cibus login flows on Confluence
company: Cibus
themes: [documentation, learning legacy systems, knowledge sharing, communication, technical writing, investigation]
skills: [confluence, flow charts, system design, azure devops, logs, authentication, python legacy code, technical documentation]
---
# Documenting the login flows at Cibus

Questions this answers: Have you written technical documentation? How do you
learn a new or legacy system? Tell me about a time you made knowledge more
accessible to a team. Have you worked with legacy code? How do you
understand a complex system? Do you know how authentication or login flows
work?

**Situation:** Part of my job at Cibus was writing documentation on
Confluence about how different Cibus systems work, for the whole R&D team to
use. One example was documentation of the different login flows. Most of the
code was based on legacy Python with its own in-house framework, built long
before the frameworks commonly used today, so it was hard to navigate even
for experienced developers at the company. In addition, only my manager had
both the technical knowledge and the business logic.

**Task:** Document the login systems so that the R&D team could understand
them and troubleshoot problems without depending on one person.

**Action:** I started by talking with my manager about the overall system
design and architecture of Cibus, then about the login systems: login via
web, mobile, and third parties (for example Wolt). I tested each login flow
myself by logging in and following the logs to understand each step and
process, and from that I drew draft flow charts of every step in each flow.
I also downloaded the relevant applications from Azure DevOps and read the
code to get the full picture. I met with my manager a final time to check
that the flow charts were correct. Then I wrote down all the steps of each
flow, with example responses for success and failure. At the end of each
document, I listed the expected errors and the possible unexpected errors
for every step.

**Result:** The R&D team got documentation of the login flows. It also
helped me directly: writing it taught me each topic in depth, so I could
investigate tickets with more understanding, and when I came across an
error I could check the documentation I'd written and reach conclusions
faster.

**What I learned:** Learning a system by testing it, reading its code, and
then explaining it to others gives you a much deeper understanding than
reading alone. I also learned that writing down knowledge held by one person
makes the whole team faster, and that a documented list of expected and
unexpected errors speeds up troubleshooting.