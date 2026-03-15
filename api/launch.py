from http.server import BaseHTTPRequestHandler
import json
import sys
import os

sys.path.append(os.path.dirname(__file__))
from supabase_client import get_available_colabs, add_assignments, add_bots, update_colab_workers

bot_counter = 0

class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        global bot_counter
        
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode())
            
            meeting_id = data.get('meeting_id')
            passcode = data.get('passcode', '')
            bot_count = int(data.get('bot_count', 10))
            duration = int(data.get('duration', 60))
            
            # Find available colabs from Supabase
            available = get_available_colabs()
            
            response_data = {'status': 'launched', 'bot_count': 0, 'bots': []}
            
            if available:
                per_colab = bot_count // len(available)
                remainder = bot_count % len(available)
                
                all_assignments = []
                all_bots = []
                
                for i, colab in enumerate(available):
                    colab_id = colab['colab_id']
                    count = per_colab + (1 if i < remainder else 0)
                    current_busy = colab.get('busy_workers', 0)
                    
                    for j in range(count):
                        bot_counter += 1
                        bot_id = f"bot_{bot_counter}"
                        
                        all_assignments.append({
                            'colab_id': colab_id,
                            'bot_id': bot_id,
                            'meeting_id': meeting_id,
                            'passcode': passcode,
                            'duration': duration,
                            'picked_up': False
                        })
                        
                        all_bots.append({
                            'bot_id': bot_id,
                            'meeting_id': meeting_id,
                            'colab_id': colab_id,
                            'status': 'launching'
                        })
                        
                        response_data['bots'].append(bot_id)
                    
                    # Update busy workers count
                    update_colab_workers(colab_id, current_busy + count)
                
                # Save to Supabase
                if all_assignments:
                    add_assignments(colab_id, all_assignments)
                if all_bots:
                    add_bots(all_bots)
                
                response_data['bot_count'] = len(response_data['bots'])
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            self.wfile.write(json.dumps(response_data).encode())
            
        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({'error': str(e)}).encode())
        
        return
    
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
        return