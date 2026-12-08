# Core (build these first)


# get_booking_link	read	Returns your Calendly or Cal.com link. A static URL is enough.

# Add next

# send_cv_email	write	Emails your CV link, LinkedIn, and GitHub to the logged-in user’s own email only, using a fixed server-side template.
# get_cv_link	read	Returns a link to your CV so the twin can share it in chat without email. Often makes send_cv_email unnecessary at first.
# request_callback	write	Records preferred times or a message and notifies you. It’s handy if you don’t want to expose a booking link.

# Later, if the need shows up
# get_availability_summary	read	Returns a static, hand-written line like “Available from January, open to remote or Tel Aviv.” Keep it as text you edit, not a calendar integration.
# summarize_conversation	internal	Not model-facing. Run it server-side when a conversation ends, to store a summary you feed into the next one.
# get_job_fit_notes	read	Returns your own notes on what roles you want and don’t want, if you find recruiters pitching irrelevant jobs.