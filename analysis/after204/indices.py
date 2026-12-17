"""Варианты регистра по 10, 5, 10. Для запроса метаданных видео нужен --online."""
import runpy,json,sys
from pathlib import Path
from datetime import datetime,timezone,timedelta
here=Path(__file__).resolve().parent
lib=runpy.run_path(str(here.parent/'number204'/'check.py'))
rows=lib['data_rows'](here.parents[1]/'evidence'/'rsa-end.txt')
first=''.join(row[0] for row in rows)
positions=json.loads((here/'sync.json').read_bytes())['yes_positions']
digits=json.loads((here/'digits.json').read_bytes())
seq=[digits[i-1]['number'] for i in positions]
assert seq==[10,5,10]
readings={}
for label,indices in [('both',set(seq)),('twice_cancels',{i for i in seq if seq.count(i)%2}),('clock',{10})]:
    for mode in ('selected','rest'):
        change=[(i in indices)==(mode=='selected') for i in range(1,12)]
        readings[label+'_'+mode+'_capital']=''.join(c.upper() if flag else c.lower() for c,flag in zip(first,change))
        readings[label+'_'+mode+'_swap']=''.join(c.swapcase() if flag else c for c,flag in zip(first,change))
print(readings)
if '--online' in sys.argv:
    results=lib['verify'](['mPEs-TdmdQk',*readings.values()])
    print([(r['id'],r.get('status',r.get('error'))) for r in results])
    if results[0].get('status')!=200 or any('error' in item for item in results):
        raise RuntimeError('Сетевая проверка не завершена.')
    (here/'indices.json').write_text(json.dumps(dict(checked=datetime.now(timezone(timedelta(hours=7))).date().isoformat(),
        sequence=seq,first=first,methods=readings,results=results),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
