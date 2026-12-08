import json

transcript_path = r"C:\Users\nikhi\.gemini\antigravity\brain\6ebbccda-2177-4f01-b743-8bde92c4bec4\.system_generated\logs\transcript.jsonl"
with open(transcript_path, 'r', encoding='utf-8') as f:
    for line_idx, line in enumerate(f):
        if line_idx == 1617:
            data = json.loads(line)
            print(data.get('content', ''))
        elif line_idx == 1618:
            data = json.loads(line)
            print("--- line 1618 ---")
            print(data.get('content', ''))
        elif line_idx == 1619:
            data = json.loads(line)
            print("--- line 1619 ---")
            print(data.get('content', ''))
