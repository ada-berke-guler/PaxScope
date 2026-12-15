"""Entry point on Vercel, where the API shares a domain with the web app and lives under /api.

Vercel passes on the full path. With root_path set, /api/flights reaches the /flights route
and the docs at /api/docs link to the right addresses.
"""

from api.main import app

app.root_path = "/api"
