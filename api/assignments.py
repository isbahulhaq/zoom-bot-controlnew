from http.server import BaseHTTPRequestHandler
import json
import sys
import os

sys.path.append(os.path.dirname(__file__))
from supabase_client import get_pending_assignments

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        # Extract colab_id from path or query string
        path = self.path
        
        if '?colab_id=' in path:
            colab_id = path.split('?colab_id=')[-1].split('&')[0]
        else:
            colab_id = path.split('/')[-1].split('?')[0]
        
        # Get pending assignments from Supabase
        pending = get_pending_assignments(colab_id)
        
        # Format assignments
        formatted = []
        for a in pending:
            formatted.append({
                'bot_id': a.get('bot_id', ''),
                'meeting_id': a.get('meeting_id', ''),
                'passcode': a.get('passcode', ''),
                'duration': a.get('duration', 60)
            })
        
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        
        response = {'assignments': formatted}
        self.wfile.write(json.dumps(response).encode())
        return
    
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
        return