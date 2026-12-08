import json

transcript_path = r"C:\Users\nikhi\.gemini\antigravity\brain\6ebbccda-2177-4f01-b743-8bde92c4bec4\.system_generated\logs\transcript.jsonl"
with open(transcript_path, 'r', encoding='utf-8') as f:
    for line_idx, line in enumerate(f):
        if "WeeklyTimetableGrid" in line:
            data = json.loads(line)
            role = data.get('role', '')
            txt = str(data.get('content', ''))
            print(f"Line {line_idx} [{role}]: {txt[:200]}...\n")
