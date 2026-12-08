import os
import shutil

src = r"c:\Users\nikhi\OneDrive\문서\UROP\app.db"
dst = r"c:\Users\nikhi\OneDrive\문서\UROP\frontend\app.db"
try:
    with open(dst, 'a') as f:
        pass
    print("frontend/app.db is WRITABLE!")
except Exception as e:
    print(f"frontend/app.db error: {e}")
