"""Snapshot only the local synthetic contract. No network, credentials or customer data."""
import json
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'field'))
from wall import sample
cases=['right','left','aligned','rotated','image','scale','old']
data={k:sample(('a','norte'),'R4',k) for k in cases}
(here/'samples.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
