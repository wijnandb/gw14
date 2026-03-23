#!/usr/bin/env python3
"""GW14 Verbouwing Tracker — Mini API Server

Start: python3 server.py [port]
Default port: 8234

Endpoints:
  GET  /api/taken          — Returns all data (gebieden + contacten)
  POST /api/taken           — Add a task: {"roomId": "0.2", "omschrijving": "...", "tags": ["..."]}
  PATCH /api/taken          — Update task status: {"roomId": "0.2", "taskIdx": 0, "status": "done"}
  DELETE /api/taken         — Delete a task: {"roomId": "0.2", "taskIdx": 0}
  GET  /*                   — Serves static files (index.html, etc.)
"""

import json
import os
import sys
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'taken.json')

def load_data():
    with open(DATA_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def find_room(data, room_id):
    for g in data['gebieden']:
        for r in g['ruimtes']:
            if r['id'] == room_id:
                return r
    return None

class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=os.path.dirname(os.path.abspath(__file__)), **kwargs)

    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PATCH, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.end_headers()

    def _json_response(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', len(body))
        self.end_headers()
        self.wfile.write(body)

    def _read_body(self):
        length = int(self.headers.get('Content-Length', 0))
        return json.loads(self.rfile.read(length)) if length > 0 else {}

    def do_GET(self):
        path = urlparse(self.path).path
        if path == '/api/taken':
            self._json_response(200, load_data())
        else:
            super().do_GET()

    def do_POST(self):
        if urlparse(self.path).path != '/api/taken':
            self.send_error(404)
            return
        body = self._read_body()
        room_id = body.get('roomId')
        omschrijving = body.get('omschrijving', '').strip()
        tags = body.get('tags', [])

        if not room_id or not omschrijving or not tags:
            self._json_response(400, {'error': 'roomId, omschrijving en tags zijn verplicht'})
            return

        data = load_data()
        room = find_room(data, room_id)
        if not room:
            self._json_response(404, {'error': f'Ruimte {room_id} niet gevonden'})
            return

        room['taken'].append({
            'omschrijving': omschrijving,
            'tags': [t.lower().strip() for t in tags if t.strip()],
            'status': 'open'
        })
        save_data(data)
        self._json_response(201, data)

    def do_PATCH(self):
        if urlparse(self.path).path != '/api/taken':
            self.send_error(404)
            return
        body = self._read_body()
        room_id = body.get('roomId')
        task_idx = body.get('taskIdx')

        if room_id is None or task_idx is None:
            self._json_response(400, {'error': 'roomId en taskIdx zijn verplicht'})
            return

        data = load_data()
        room = find_room(data, room_id)
        if not room or task_idx < 0 or task_idx >= len(room['taken']):
            self._json_response(404, {'error': 'Taak niet gevonden'})
            return

        task = room['taken'][task_idx]
        if 'status' in body:
            task['status'] = body['status']
        if 'omschrijving' in body:
            task['omschrijving'] = body['omschrijving'].strip()
        if 'tags' in body:
            task['tags'] = [t.lower().strip() for t in body['tags'] if t.strip()]

        save_data(data)
        self._json_response(200, data)

    def do_DELETE(self):
        if urlparse(self.path).path != '/api/taken':
            self.send_error(404)
            return
        body = self._read_body()
        room_id = body.get('roomId')
        task_idx = body.get('taskIdx')

        if room_id is None or task_idx is None:
            self._json_response(400, {'error': 'roomId en taskIdx zijn verplicht'})
            return

        data = load_data()
        room = find_room(data, room_id)
        if not room or task_idx < 0 or task_idx >= len(room['taken']):
            self._json_response(404, {'error': 'Taak niet gevonden'})
            return

        room['taken'].pop(task_idx)
        save_data(data)
        self._json_response(200, data)

    def log_message(self, format, *args):
        if '/api/' in (args[0] if args else ''):
            super().log_message(format, *args)

if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8234
    server = HTTPServer(('0.0.0.0', port), Handler)
    print(f'GW14 server draait op http://localhost:{port}')
    print(f'Data: {DATA_FILE}')
    print('Ctrl+C om te stoppen')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\nServer gestopt.')
