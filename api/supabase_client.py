import json
import os
from urllib import request as urllib_request
from urllib.error import HTTPError

SUPABASE_URL = os.environ.get('SUPABASE_URL', 'https://ouplejunawvevjrondfo.supabase.co')
SUPABASE_KEY = os.environ.get('SUPABASE_KEY', 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im91cGxlanVuYXd2ZXZqcm9uZGZvIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NzI1Mjg0OTMsImV4cCI6MjA4ODEwNDQ5M30.Nav73pODfSC2SOA9_3H8KCT6LRCA70A0PfqKNDZlmb4')

def supabase_request(endpoint, method='GET', data=None, params=''):
    """Make a request to Supabase REST API"""
    url = f"{SUPABASE_URL}/rest/v1/{endpoint}"
    if params:
        url += f"?{params}"
    
    headers = {
        'apikey': SUPABASE_KEY,
        'Authorization': f'Bearer {SUPABASE_KEY}',
        'Content-Type': 'application/json',
        'Prefer': 'return=representation'
    }
    
    body = None
    if data is not None:
        body = json.dumps(data).encode('utf-8')
    
    req = urllib_request.Request(url, data=body, headers=headers, method=method)
    
    try:
        with urllib_request.urlopen(req) as response:
            result = response.read().decode('utf-8')
            if result:
                return json.loads(result)
            return []
    except HTTPError as e:
        error_body = e.read().decode('utf-8')
        print(f"Supabase error: {e.code} - {error_body}")
        return []
    except Exception as e:
        print(f"Request error: {e}")
        return []

def get_colabs():
    """Get all colabs"""
    return supabase_request('colabs', params='select=*')

def register_colab(colab_id, total_workers=10, ram='N/A'):
    """Register or update a colab"""
    data = {
        'colab_id': colab_id,
        'status': 'online',
        'busy_workers': 0,
        'total_workers': total_workers,
        'ram': ram
    }
    return supabase_request('colabs', method='POST', data=data, 
                           params='on_conflict=colab_id')

def update_heartbeat(colab_id):
    """Update last_seen for a colab"""
    data = {'last_seen': 'now()'}
    # Use RPC or direct update
    url = f"colabs?colab_id=eq.{colab_id}"
    headers_extra = 'return=representation'
    
    full_url = f"{SUPABASE_URL}/rest/v1/colabs?colab_id=eq.{colab_id}"
    headers = {
        'apikey': SUPABASE_KEY,
        'Authorization': f'Bearer {SUPABASE_KEY}',
        'Content-Type': 'application/json',
        'Prefer': 'return=representation'
    }
    body = json.dumps({'status': 'online'}).encode('utf-8')
    req = urllib_request.Request(full_url, data=body, headers=headers, method='PATCH')
    
    try:
        with urllib_request.urlopen(req) as response:
            return json.loads(response.read().decode('utf-8'))
    except Exception as e:
        print(f"Heartbeat error: {e}")
        return []

def get_available_colabs():
    """Get colabs with available slots"""
    return supabase_request('colabs', params='select=*&busy_workers=lt.10&status=eq.online')

def add_assignments(colab_id, bot_assignments):
    """Add bot assignments for a colab"""
    return supabase_request('assignments', method='POST', data=bot_assignments)

def get_pending_assignments(colab_id):
    """Get pending assignments for a colab"""
    results = supabase_request('assignments', 
                               params=f'select=*&colab_id=eq.{colab_id}&picked_up=eq.false')
    
    # Mark as picked up
    if results:
        mark_url = f"{SUPABASE_URL}/rest/v1/assignments?colab_id=eq.{colab_id}&picked_up=eq.false"
        headers = {
            'apikey': SUPABASE_KEY,
            'Authorization': f'Bearer {SUPABASE_KEY}',
            'Content-Type': 'application/json',
            'Prefer': 'return=minimal'
        }
        body = json.dumps({'picked_up': True}).encode('utf-8')
        req = urllib_request.Request(mark_url, data=body, headers=headers, method='PATCH')
        try:
            urllib_request.urlopen(req)
        except:
            pass
    
    return results

def update_colab_workers(colab_id, busy_count):
    """Update busy workers count"""
    full_url = f"{SUPABASE_URL}/rest/v1/colabs?colab_id=eq.{colab_id}"
    headers = {
        'apikey': SUPABASE_KEY,
        'Authorization': f'Bearer {SUPABASE_KEY}',
        'Content-Type': 'application/json',
        'Prefer': 'return=representation'
    }
    status = 'busy' if busy_count > 0 else 'online'
    body = json.dumps({'busy_workers': busy_count, 'status': status}).encode('utf-8')
    req = urllib_request.Request(full_url, data=body, headers=headers, method='PATCH')
    
    try:
        with urllib_request.urlopen(req) as response:
            return json.loads(response.read().decode('utf-8'))
    except Exception as e:
        print(f"Update workers error: {e}")
        return []

def add_bots(bot_list):
    """Add bots to tracking table"""
    return supabase_request('bots', method='POST', data=bot_list)

def get_all_bots():
    """Get all active bots"""
    return supabase_request('bots', params='select=*')

def get_status():
    """Get full status - colabs and bots"""
    colabs = get_colabs()
    bots = get_all_bots()
    
    # Convert to dict format for dashboard
    colabs_dict = {}
    for c in colabs:
        colabs_dict[c['colab_id']] = {
            'status': c.get('status', 'online'),
            'busy_workers': c.get('busy_workers', 0),
            'total_workers': c.get('total_workers', 10),
            'last_seen': c.get('last_seen', ''),
            'ram': c.get('ram', 'N/A')
        }
    
    bots_dict = {}
    for b in bots:
        bots_dict[b['bot_id']] = {
            'meeting_id': b.get('meeting_id', ''),
            'status': b.get('status', 'launching'),
            'colab_id': b.get('colab_id', '')
        }
    
    return {'colabs': colabs_dict, 'bots': bots_dict}
