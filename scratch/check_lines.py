import json

transcript_path = r"C:\Users\nikhi\OneDrive\문서\UROP\.gemini\antigravity\brain\6ebbccda-2177-4f01-b743-8bde92c4bec4\.system_generated\logs\transcript.jsonl"
# Fallback to the real transcript path:
transcript_path = r"C:\Users\nikhi\.gemini\antigravity\brain\6ebbccda-2177-4f01-b743-8bde92c4bec4\.system_generated\logs\transcript.jsonl"

with open(transcript_path, 'r', encoding='utf-8') as f:
    for line_idx, line in enumerate(f):
        if line_idx in [1500, 1501, 1502, 1503, 1504, 1505, 1510, 1514, 1518, 1599, 1600, 1607, 1615, 1616, 1617]:
            data = json.loads(line)
            role = data.get('role', '')
            content = str(data.get('content', ''))
            print(f"=== Line {line_idx} [{role}] ===")
            print(content[:300])
            print()
