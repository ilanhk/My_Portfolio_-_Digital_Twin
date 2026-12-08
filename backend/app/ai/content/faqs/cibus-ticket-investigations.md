---
type: faq
title: How I investigated and triaged support tickets at Cibus
company: Cibus
themes: [debugging, troubleshooting, triage, investigation, communication, sql]
skills: [mssql, datadog, jira, servicenow, postman, sql, logs]
---
# How I investigated tickets at Cibus

Questions this answers: How do you debug a production issue? How do you
troubleshoot errors? How did you work with customer support? What kinds of
problems did you investigate? How do you decide what to send to developers?

**How I handled most tickets:** Most of the tickets I investigated were
expected errors. First I checked that the ticket had everything needed to
investigate, such as user IDs. If something was missing, I asked the agent
who created the ticket to send it. Then I checked the database and Datadog
to see what happened. Once I found the specific error, I took the right
link from Datadog and, where useful, the SQL queries that helped the
investigation, saved them in the ticket's internal notes, and explained to
the customer service agent what went wrong and what the solution was.

**Common example:** Many of these tickets were login failures. Some users
couldn't log in on their phones because their phone didn't support Google
reCAPTCHA, which was an integral part of the mobile login flow.

**Bugs sent to developers:** The tickets I sent to the developer teams were
bugs, most of them frontend bugs. Typically I'd see a screenshot or video of
the problem, such as a blank screen or a page that keeps loading. I first
checked in the logs whether the backend was working. If it was, I created a
Jira ticket with screenshots and links to the problem and told the agent who
opened the ticket that the developer teams were handling it.

**What I learned:** Most problems turn out to be known cases, so having
complete information and saving the exact log link and query in the ticket
lets the next person understand the issue quickly. I also learned to rule
out the backend before blaming the frontend, so developers get a ticket with
evidence instead of a guess.