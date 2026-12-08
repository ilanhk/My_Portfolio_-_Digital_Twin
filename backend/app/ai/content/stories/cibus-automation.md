---
type: story
title: Automating a manual biweekly report at Cibus
company: Cibus
themes: [initiative, automation, problem solving, handling blockers, communication with manager, process improvement]
skills: [nodejs, nestjs, datadog, sql, stored procedures, automation, ai-assisted development]
---
# Automating the failed-login report at Cibus

Questions this answers: Tell me about a time you took initiative. Tell me
about a time you automated a manual process. Tell me about a time you hit a
blocker or lacked permissions. How do you handle obstacles? Have you worked
with Node.js and NestJS? Do you use AI tools when you code?

**Situation:** A coworker told me that every 2 weeks we had to send the back
office team a CSV of all failed login attempts by restaurants, so they could
call the restaurants and make sure they had no login problems. Producing it
was very manual: I had to check the database and the logs in Datadog and
build the CSV by hand.

**Task:** I decided to replace the manual process with an automation, a
Cibus Job.

**Action:** Cibus Jobs are written in Node.js with NestJS. I looked at how
the company structures a job and followed that structure, adapting it to
this task. I used Microsoft Copilot and Claude when I needed help. I built
most of the app, then ran into two problems. First, Cibus blocked me from
sending email through the app from my account. Second, accessing the logs
in Datadog required a special permission that I didn't have and wasn't
going to get. I explained both problems to my manager, who suggested that a
stored procedure would be a better way to do the task.

**Result:** A stored procedure was created, and it replaced the manual
process.

**What I learned:** When you hit blockers you can't remove, such as access
and permissions, the right move is to raise them early and be open to a
different solution rather than force the original plan. I also learned to
follow a company's existing patterns when building something new, and that
the goal was removing the manual work, not building my specific app.