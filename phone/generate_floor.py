from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'field'))
from floor import example

cases='level left right limit unscaled tilted occluded unstable noisy'.split()
Path(__file__).with_name('floors.json').write_text(json.dumps(
    {key:example(key) for key in cases},indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8')
