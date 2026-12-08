import sys
import os
import time
sys.path.insert(0, os.path.abspath('.'))

from backend.app.db.session import SyncSessionLocal
from backend.app.services.dataset_import_service import DatasetImportService
from backend.app.services.eligibility_service import EligibilityService
from backend.app.scheduler.engine import CPSATSchedulerEngine
from backend.app.schemas.scheduling import SchedulingParameters

# Load dataset into memory
excel_path = r'C:\Users\nikhi\.gemini\antigravity\brain\6ebbccda-2177-4f01-b743-8bde92c4bec4\.user_uploaded\media_1794674940429_4f8e1ac2.xlsx'

print("Starting profiling...")
# Let's inspect how fast engine solve is
