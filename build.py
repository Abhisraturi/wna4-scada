from pathlib import Path
import xml.etree.ElementTree as ET
import json
from plant import skyline
from bindings import value_tag, VALIDATION, PLC_BITS
root=Path(__file__).parent
src=root/'SCADA'/'analyser_k8_03_02_2'
def screen(name):
    page=ET.parse(src/(name+'.jmx')).getroot()[0]
    labels={t.get('id'):t.get('L1') for t in page.iter('MLText')}
    items=[]
    def walk(parent,left=0,top=0):
        for obj in parent.findall('object'):
            s=obj[0].attrib
            x=left+float(s['x'])
            y=top+float(s['y'])
            item=dict(x=x,y=y,w=float(s['width']),h=float(s['height']))
            if y>=1000: continue
            if obj.get('class')=='NumericWgt' and y<1000:
                link=obj.find('dataLinks/dataLink')
                items.append(dict(item,tag=value_tag(obj),digits=int(s['decimalDigits']),
                    edit=link.get('readWrite')=='R/W',size=int(s['font-sizepx']),
                    low=float(s['min']),high=float(s['max']),color=s['frameFill']))
            if obj.get('class')!='GroupWgt':continue
            button=obj.find('object[@class="ButtonWgt"]')
            if button is None:
                walk(obj,x,y)
                continue
            label=obj.find('object[@class="LabelWgt"]')
            text=labels[label.find('links/lang').get('textid')].strip()
            links={d.get('attribute'):d.get('tag') for d in obj.iter('dataLink')}
            if name=='validation' and obj.get('id') in VALIDATION:
                cmd,_,flag,_=VALIDATION[obj.get('id')]
                links={'value':cmd,'upColor':flag or cmd}
            palette=obj.find('.//xForm')
            action=button.find('links/action')
            if action is not None:
                item.update(action=action.get('class'),target=action.get('pageName','').removesuffix('.jmx'))
            items.append(dict(item,links=links,label=text,size=int(label[0].get('font-sizepx')),
                colors=['#004688','#008842'] if name=='validation' else palette.get('ColorPaletteCustom').split(';') if palette is not None else ['#004688','#00aa00'],
                maintained=button[0].get('type')=='maintained',rounded='round' in button[0].get('releasePath').lower()))
    walk(page)
    return dict(items=items)

snapshot=root/'screens.json'
if (src/'main menu.jmx').is_file():
    pages={n:screen(n) for n in ['main menu','values','validation','drift validation']}
    channels=['Analyser/N2O_VALUE','Analyser/NO_VALUE','Analyser/NO2_VALUE','flow']
    for widget in pages['main menu']['items']:
        if widget.get('tag','').startswith('PLC/'):
            widget['tag']=widget['tag'].replace('PLC/','Analyser/')
    model=dict(pages=pages,channels=channels)
    snapshot.write_text(json.dumps(model,indent=2),encoding='utf8')
    tags={t.findtext('name'):dict(address=t.findtext('resourceLocator'),access=t.findtext('accessMode')) for t in ET.parse(src/'config/tags.xml').getroot()}
    for name,address in zip(channels[:3],(1,3,5)):
        tags.pop(name.replace('Analyser/','PLC/'),None)
        tags[name]=dict(address=f'prot2://1?IREG?{300000+address}?float',access='READ')
    for name,coil in PLC_BITS.items():
        tags[name]=dict(address=f'prot1://1?OUTP?{coil}?boolean',access='READ-WRITE' if any(name==v[0] for v in VALIDATION.values()) else 'READ')
    (root/'tag-map.json').write_text(json.dumps(tags,indent=2))
else:
    model=json.loads(snapshot.read_text(encoding='utf8'))
html=(root/'template.html').read_text(encoding='utf-8-sig')
from live import defaults
html=html.replace('/*STYLES*/',(root/'styles.css').read_text(encoding='utf-8-sig')).replace('aria-hidden="true"></div>', 'aria-hidden="true">'+skyline()+'</div>')
html=html.replace('/*CONNECTIONS*/',(root/'connections.html').read_text(encoding='utf-8-sig'))
runtime=(root/'runtime.js').read_text(encoding='utf-8-sig')+(root/'operator.js').read_text(encoding='utf-8-sig')+(root/'connections.js').read_text(encoding='utf-8-sig')
html=html.replace('/*RUNTIME*/',runtime).replace('/*DEFAULTS*/',json.dumps(defaults()))
(root/'Analyser.html').write_text(html.replace('/*MODEL*/',json.dumps(model).replace('</',r'<\/')),encoding='utf8')
