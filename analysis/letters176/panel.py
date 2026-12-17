"""Интерактивная иллюстрация к report.md. Выбор режима реализован в CSS."""
from pathlib import Path
import html,json
out=Path(__file__).resolve().parent
d=json.loads((out/'split.json').read_bytes())
s=json.loads((out/'test.json').read_bytes())
styles="""
blockquote{margin:20px 0;padding:.1rem 1.4rem;border-left:4px solid #137868;background:#e9f2ee;color:#153542}
h3{margin:36px 0 10px;font-size:1.26em}table:first-of-type td:nth-child(2){white-space:normal}
.demo{background:#0c182b;border-radius:14px;color:#ebf3ff;padding:24px;margin:32px 0}
.demo h3{margin:0 0 12px;color:#f1f5fe;font-size:1.3em}.demo p{font-size:.92em;color:#bbcadc;margin:12px 0 14px}
.demo input{opacity:0;position:absolute;pointer-events:none}
.demo label{display:inline-block;padding:8px 13px;border-radius:7px;line-height:1.4;font-size:16px;background:#1f3551;color:#e3ecf8;margin:4px 5px 4px 0;cursor:pointer}
.demo input:checked+label{background:#83ebd3;color:#0c182b;font-weight:650}
.demo input:focus-visible+label{outline:2px solid #ffcf7e;outline-offset:3px}
.demo .layer{display:none}.cells{display:grid;grid-template-columns:repeat(var(--n),1fr);gap:3px;font:18px Consolas,monospace;text-align:center}
.cells span{border-radius:4px;background:#1e3049;line-height:1.72}
.cells span.hit{background:#ffcf7e;color:#0c182b;font-weight:bold}
.cells small{display:block;color:#abc1db;line-height:1.25;font:12px/1.1 Consolas,monospace;padding-top:5px}
.cells span.hit small{color:#513b13}
.demo output{display:block;font:600 1.23em Consolas,monospace;letter-spacing:.115em;color:#ffcf7e;margin-top:16px}
.demo .layer p:last-child{font-size:15px;margin-bottom:0}
@media(max-width:720px){.demo{padding:16px}.demo label{font-size:15px}.cells{grid-template-columns:repeat(10,1fr);gap:3px;font-size:16px}.cells small{font-size:11px}}
@media(max-width:400px){.cells{grid-template-columns:repeat(8,1fr)}}
@media print{.demo{break-inside:avoid;print-color-adjust:exact}.cells{font-size:10pt}.cells small{font-size:8pt}}
"""
buttons=[]
layers=[]
def layer(key,title,src,indices,caption,cols):
    global styles
    assert len(indices)==11
    sel=''.join(src[i-1] for i in indices)
    buttons.append(f'<input type="radio" name="gridmode" id="r{key}"'+(' checked' if not buttons else '')+f'><label for="r{key}">{title}</label>')
    styles+=f'#r{key}:checked~#p{key}'+'{display:block}\n'
    tokens=[]
    for i,c in enumerate(src,1):
        chosen=' class="hit"' if i in indices else ''
        tokens.append(f'<span{chosen}><small>{i}</small>{html.escape(c)}</span>')
    layers.append(f'<div class="layer" id="p{key}"><p>{caption}</p><div class="cells" style="--n:{cols}">'+''.join(tokens)+
                  f'</div><output>{html.escape(sel)}</output><p>Золотым отмечены 11 позиций пробелов. Нумерация с единицы.</p></div>')
    return sel
for tag,episode in [('house',1),('six',6)]:
    sample=d['fragments'][tag]
    text='на доме' if episode==1 else 'в отрезке поздравления'
    for mode in ('spaces','space_bytes'):
        if mode=='spaces':
            sel=layer(tag+'a',f'№{episode} · 95 знаков',d['section2'],sample[mode],
                      'Считаем пробелы по номерам знаков '+text+'. Под ними читаем 95 букв от «ДАЛЬШЕ ШИФР».',19)
            assert sel==sample['right95']['spaces']
        else:
            sel=layer(tag+'b',f'№{episode} · 176 байт',d['section1']+d['section2'],sample[mode],
                      'Считаем пробелы по номерам байтов UTF-8 '+text+'. Под ними читаем все 176 русских букв финала.',16)
            if episode==1:assert sel==s['direct']['seven_left']
panel='<section class="demo" aria-label="Сравнение позиций пробелов"><h3>Какие буквы попадают под пробелы</h3><p>Выберите текст с пробелами и способ подсчёта. В сетке показаны буквы «конца».</p>'+''.join(buttons)+''.join(layers)+'</section>'
page = """<!doctype html>
<html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Крипер 2004 · Какие буквы попадают под пробелы</title>
<style>
body{margin:0 auto;width:min(94%,990px);background:#f8f8f4;font:18px/1.5 "Segoe UI",sans-serif}
@media(max-width:500px){body{font-size:16px}}
""" + styles + '</style></head><body><main>' + panel + '</main></body></html>\n'
(out/'panel.html').write_text(page,encoding='utf-8')
