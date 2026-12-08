import json

transcript_path = r"C:\Users\nikhi\.gemini\antigravity\brain\6ebbccda-2177-4f01-b743-8bde92c4bec4\.system_generated\logs\transcript.jsonl"
with open(transcript_path, 'r', encoding='utf-8') as f:
    for line_idx, line in enumerate(f):
        if line_idx == 4979:
            data = json.loads(line)
            txt = data.get('content', '')
            lines = txt.split('\n')
            for i in range(40, 110):
                if i < len(lines):
                    print(lines[i])
