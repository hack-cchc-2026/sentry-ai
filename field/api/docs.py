"""Private-route skeleton. Default deployment exposes no records."""
from http.server import BaseHTTPRequestHandler
import json
import os
from private_config import validate, ConfigurationError

def resolve_session(request):
    return None  # replace with verified identity and scoped data service

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            validate(os.environ)
        except ConfigurationError:
            self.send_error(503)
            return
        session=resolve_session(self)
        if session is None:
            self.send_error(401)
            return
        result=session.authorized_documents()
        self.send_response(200)
        self.send_header('Cache-Control','private, no-store')
        self.send_header('Content-Type','application/json')
        self.end_headers()
        self.wfile.write(json.dumps(result).encode())
