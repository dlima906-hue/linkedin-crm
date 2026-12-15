"""CRM routes: leads and outreach settings, served to the app's own web frontend."""

from fastapi import params

# No URL segment of its own: leads.py is /api/leads, settings.py is /api/settings.
segment = ""

# The app's only callers are its own signed-in web frontend; the gateway authenticates them before
# the request reaches the API, so these routes declare no additional FastAPI dependency.
dependencies: tuple[params.Depends, ...] = ()
