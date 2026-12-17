"""Варианты регистра первых знаков 11 строк на среднем экране."""
from pathlib import Path
import runpy,sys,json
from datetime import datetime,timezone,timedelta
here=Path(__file__).resolve().parent
lib=runpy.run_path(str(here.parent/'number204'/'check.py'))
rows=lib['data_rows'](here.parents[1]/'evidence'/'rsa-end.txt')
first=''.join(row[0] for row in rows)
positions=json.loads((here/'sync.json').read_bytes())['yes_positions']
positions2=json.loads((here/'reveal.json').read_bytes())['comparison']['indices']
matrix=dict(original=first)
for name,indices in [('voices',positions),('screenshot',positions2)]:
    for mode in ('selected','rest'):
        change=[(i in indices)==(mode=='selected') for i in range(1,12)]
        matrix[name+'_'+mode+'_capital']=''.join(c.upper() if flag else c.lower() for c,flag in zip(first,change))
        matrix[name+'_'+mode+'_swap']=''.join(c.swapcase() if flag else c for c,flag in zip(first,change))
print(matrix)
if '--online' in sys.argv:
    rows=lib['verify'](['mPEs-TdmdQk',*matrix.values()])
    if rows[0].get('status')==200 and all('status'in row for row in rows):
        data=dict(checked=datetime.now(timezone(timedelta(hours=7))).date().isoformat(),
                  voices=positions,screenshot=positions2,method=matrix,results=rows)
        (here/'case.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print([(row['id'],row['status']) for row in rows])
