import json

transcript_path = r"C:\Users\nikhi\.gemini\antigravity\brain\6ebbccda-2177-4f01-b743-8bde92c4bec4\.system_generated\logs\transcript.jsonl"
with open(transcript_path, 'r', encoding='utf-8') as f:
    for line_idx, line in enumerate(f):
        data = json.loads(line)
        # Check text in data
        txt = json.dumps(data)
        if any(w in txt.lower() for w in ['appearance', 'timetable', 'master timetable', 'viewing']):
            # Print brief summary
            role = data.get('role', '')
            content = str(data.get('content', ''))[:200]
            if 'appearance' in txt.lower() or 'master timetable' in txt.lower() or 'grid' in txt.lower():
                print(f"Line {line_idx} [{role}]: {content}...\n")
