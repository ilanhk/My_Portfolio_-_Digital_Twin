---
type: project
title: Customizable business website platform (in progress)
status: in progress
repo: https://github.com/ilanhk/MyBuisness-Template
themes: [full stack development, system design, architecture, side project, learning, initiative]
skills: [typescript, nodejs, nestjs, expressjs, react, redux, mongodb, postgresql, redis, docker, aws s3, 2fa, system design, modular architecture]
---
# Customizable business website platform (in progress)

Questions this answers: What are you building right now? Do you have side
projects? Do you have code I can look at? Do you have a GitHub project to
review? Have you built a full stack app with TypeScript? Have you used
NestJS, PostgreSQL, MongoDB, or Redis? How do you think about system design?
Why did you choose PostgreSQL over MongoDB for part of a system? Have you
worked with AWS?

**Status:** This project is still in progress and is not finished.

**Code:** The repository is public on GitHub:
https://github.com/ilanhk/MyBuisness-Template

**The idea:** A fully customizable website with modern tools that can be
adapted to many different businesses. I came up with it because my parents
needed a new website that could change with their business needs. I'm also
building it for some family friends and for myself if needed.

**First version:** I started it as a MERN project (TypeScript, Node.js,
Express.js, MongoDB, React, and Redux), because MERN was popular at the
time.

**Other tools:** I use Redis with Docker for caching, an AWS S3 bucket for
static files from uploads, and Google Authenticator for two-factor
authentication, which is cheaper than sending emails and SMS messages for
now.

**Architecture change:** I paused the project to learn system design and
architecture more thoroughly, then moved to a more modular design with
NestJS so it can be split into microservices in the future. I also realized
that most of my data is relational and may need ACID guarantees, so I use
PostgreSQL for the sections with relational, sensitive data and MongoDB for
the sections with non-relational data.

**What I learned:** Stepping back to learn system design before building
further led to a better architecture than the one I started with. I also
learned to choose the database based on the shape of the data and its
consistency needs, rather than using one database for everything, and to
build in a modular way so the system can grow and be more scalable.