import json

transcript_path = r"C:\Users\nikhi\.gemini\antigravity\brain\6ebbccda-2177-4f01-b743-8bde92c4bec4\.system_generated\logs\transcript.jsonl"
with open(transcript_path, 'r', encoding='utf-8') as f:
    for line_idx, line in enumerate(f):
        if line_idx in [1620, 1621, 1622, 1623]:
            data = json.loads(line)
            print(f"=== {line_idx} ===")
            print(data.get('content', ''))
