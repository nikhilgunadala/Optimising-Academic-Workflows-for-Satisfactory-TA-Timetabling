import json

transcript_path = r"C:\Users\nikhi\.gemini\antigravity\brain\6ebbccda-2177-4f01-b743-8bde92c4bec4\.system_generated\logs\transcript.jsonl"
with open(transcript_path, 'r', encoding='utf-8') as f:
    for line_idx, line in enumerate(f):
        if line_idx == 4979:
            data = json.loads(line)
            with open("scratch/weekly_grid_prev.tsx", "w", encoding="utf-8") as out:
                out.write(data.get('content', ''))
            print("Wrote scratch/weekly_grid_prev.tsx")
        if line_idx in [5744, 5746, 5748]:
            data = json.loads(line)
            # print part of it
            print(f"Line {line_idx} length:", len(data.get('content', '')))
