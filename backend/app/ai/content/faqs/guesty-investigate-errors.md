---
type: faq
title: How I investigated and triaged support tickets at Guesty
company: Guesty
themes: [debugging, troubleshooting, triage, incident handling, communication, prioritization]
skills: [mongodb, postman, coralogix, kibana, mailgun, jenkins, fullstory, jira, slack]
---
# How I investigated errors and tickets at Guesty

Questions this answers: How do you debug a production issue? How do you
troubleshoot errors? What tools have you used for logs and monitoring? How
do you prioritize a large workload? How do you handle major incidents or
duplicate bug reports? What was your role at Guesty?

**Tools:** At Guesty I worked with MongoDB, Postman, Coralogix/Kibana,
Mailgun, Jenkins, FullStory, Jira, and Slack.

**My role:** Our team had hundreds of Jira tickets. I was in charge of all
communication tickets: anything involving the inbox, emails, SMS, and
automated messages with workflows. I usually investigated about 40 tickets a
day. When my own tickets were done, I picked up other tickets in the team,
starting with the most urgent ones and the ones I could resolve quickly.

**How I handled most tickets:**
1. I first checked that the Jira ticket had all the IDs needed to
   investigate. If not, I messaged the customer service agent who created it
   and asked for the missing information.
2. I looked up those IDs in MongoDB and Coralogix to see which errors showed
   up.
3. If the errors were unexpected, they needed a developer fix. I filtered
   down to the exact Coralogix/Kibana link for the error and sent the ticket
   to the responsible team.
4. If the errors were expected and uncommon, I messaged the customer support
   agent to explain what went wrong, based on the specific error.
5. If I couldn't find anything in the logs or database, I searched in
   FullStory and watched what the user did to see where things went wrong.

**Major incidents:** A major incident usually produced many duplicate
tickets. After a full investigation, I linked all the duplicates to one lead
ticket and shared it in the developers' Slack group so the problem could be
fixed.

**What I learned:** Good investigation starts with complete information,
and a ticket that includes the exact log link and the right IDs gets fixed
faster. I also learned that connecting duplicate reports into one
well-documented lead ticket gives developers a clear starting point during
major incidents, and that triaging by urgency and effort keeps a large queue
moving.