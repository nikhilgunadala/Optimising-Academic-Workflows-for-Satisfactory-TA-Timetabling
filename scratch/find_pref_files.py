import os

for root, dirs, files in os.walk('backend'):
    for f in files:
        if f.endswith('.py'):
            p = os.path.join(root, f)
            with open(p, 'r', encoding='utf-8', errors='ignore') as fp:
                c = fp.read()
                if 'StudentPreference' in c or 'student_preferences' in c:
                    print(p)
