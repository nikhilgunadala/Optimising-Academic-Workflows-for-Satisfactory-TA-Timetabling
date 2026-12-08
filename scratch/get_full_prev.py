import json

transcript_path = r"C:\Users\nikhi\.gemini\antigravity\brain\6ebbccda-2177-4f01-b743-8bde92c4bec4\.system_generated\logs\transcript_full.jsonl"
with open(transcript_path, 'r', encoding='utf-8') as f:
    for line_idx, line in enumerate(f):
        if line_idx == 4979:
            data = json.loads(line)
            txt = data.get('content', '')
            with open("scratch/weekly_grid_full_prev.tsx", "w", encoding="utf-8") as out:
                out.write(txt)
            print("Wrote scratch/weekly_grid_full_prev.tsx from transcript_full.jsonl")
            break
