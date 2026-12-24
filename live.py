"""Loopback-only WNA-4 gateway with explicit operator controls."""
from pathlib import Path
import os, ipaddress, json, math, socket, struct
import secrets, threading, time, webbrowser, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
ROOT=Path(__file__).resolve().parent
from html import escape

def receive(stream,size):
    data=bytearray()
    while len(data)<size:
        block=stream.recv(size-len(data))
        if not block:
            raise ConnectionError('Short response')
        data.extend(block)
    return data


import commands
from bindings import VALIDATE, MEASURE, POINTS, VALUES, WRITABLE, MODES, PLC_COMMANDS, PLC_BITS, FLOW_PULSES, FLOW_INPUTS, destination

TAGS=json.loads((ROOT/'tag-map.json').read_text())
if getattr(sys,'frozen',False):
    config_dir=Path(os.environ['LOCALAPPDATA'])/'WNA4-SCADA'
    config_dir.mkdir(parents=True,exist_ok=True)
else:
    config_dir=ROOT
CFG=config_dir/'wna4-connections.json'
DEVICES={'analyser':('Gas analyser','prot2','1'),'plc':('WNA-4 PLC','prot1','1'),
         'flow':('Flow meter','prot6','1'),'server':('Modbus server','prot4','1')}
ORDERS=['','ABCD','BADC','CDAB','DCBA']
FEEDBACK=set(json.loads((ROOT/'read-tags.json').read_text()))
commands.check_mapping(TAGS)
for gas,register in [('N2O',1),('NO',3),('NO2',5)]:
    if TAGS['Analyser/'+gas+'_VALUE']!=dict(address=f'prot2://1?IREG?{300000+register}?float',access='READ'):
        raise ValueError('Check gas input register map')
if not FEEDBACK.issubset(TAGS):
    raise ValueError('Unknown polling tag')
for tag,coil in PLC_BITS.items():
    if TAGS[tag]['address']!=f'prot1://1?OUTP?{coil}?boolean':
        raise ValueError('Check PLC coil map')

def defaults():
    result={}
    for key,(name,_,_) in DEVICES.items():
        result[key]=dict(name=name,ip='127.0.0.1',port=502,unit=1,plain='',enabled=False)
    result['plc']['pulseMs']=None
    result['flow']['pulseMs']=None
    return result

def validate(data,active=False):
    result=defaults()
    for k,d in result.items():
        item=data.get(k,d)
        if k in ('plc','flow'):
            ms=item.get('pulseMs')
            if ms is not None and (type(ms)!=int or not 1<=ms<=5000):
                raise ValueError('Use a pulse duration of 1–5000 ms or leave blank.')
            d['pulseMs']=ms
        ip=ipaddress.IPv4Address(item['ip'])
        if ip.is_unspecified or ip.is_multicast or ip.is_reserved:
            raise ValueError('Invalid device IP')
        if type(item['port'])!=int or not 1<=item['port']<=65535:
            raise ValueError('Invalid port')
        if type(item['unit'])!=int or not 0<=item['unit']<=255:
            raise ValueError('Invalid unit ID')
        if item['plain'] not in ORDERS:
            raise ValueError('Invalid byte order')
        d.update(ip=str(ip),port=item['port'],unit=item['unit'],enabled=item['enabled'] is True,
                 plain=item['plain'])
    return result

def mapping(key):
    _,pid,node=DEVICES[key]
    for tag in sorted(FEEDBACK):
        parts=TAGS[tag]['address'].split('?')
        if parts[0]==pid+'://'+node:
            yield tag,parts[1:]

def modbus(key,d):
    values={}
    failed=[]
    with socket.create_connection((d['ip'],d['port']),timeout=2) as stream:
        for seq,(tag,(kind,reg,fmt)) in enumerate(mapping(key),1):
            fn,base={'IREG':(4,300001),'HREG':(3,400001),'INP':(2,100001),'OUTP':(1,1)}[kind]
            count=1 if fn<3 else 2
            stream.sendall(struct.pack('>HHHBBHH',seq,0,6,d['unit'],fn,int(reg)-base,count))
            ident,proto,length,unit=struct.unpack('>HHHB',receive(stream,7))
            if (ident,proto,unit)!=(seq,0,d['unit']) or length not in (3,4,7):
                raise ValueError('Invalid Modbus header')
            body=receive(stream,length-1)
            if body[0]==fn+128 and len(body)==2:
                failed.append(tag)
                continue
            size=1 if fn<3 else 4
            if len(body)!=size+2 or body[:2]!=bytes((fn,size)):
                raise ValueError('Invalid Modbus reply')
            if fn<3:
                values[tag]=bool(body[2]&1)
            else:
                if fmt!='float': raise ValueError('Unsupported register format')
                order=d['plain']
                if not order:
                    failed.append(tag)
                    continue
                value=struct.unpack('>f',bytes(body[2+'ABCD'.index(c)] for c in order))[0]
                if math.isfinite(value):
                    values[tag]=value
                else:
                    failed.append(tag)
    return values,failed

class Gateway:
    def __init__(self,offline=False):
        self.lock=threading.Lock()
        self.write_lock=threading.Lock()

        self.revision=0
        profile=Path(sys.executable).parent/'site-defaults.json' if getattr(sys,'frozen',False) else ROOT/'site-defaults.json'
        saved=json.loads(CFG.read_text(encoding='utf-8-sig')) if CFG.exists() else {}
        self.site_header=b''
        if profile.exists():
            site=json.loads(profile.read_text(encoding='utf-8-sig'))
            if site.get('end_user') and site.get('commissioned_by'):
                def logo(key,mime):
                    data=site.get(key)
                    return f'<img alt="" src="data:image/{mime};base64,{escape(data)}">' if data else ''
                self.site_header=('<div class="siteBand"><div class="wrap">'
                    f'<div class="party">{logo("end_logo","png")}<div><small>End user</small>{escape(site["end_user"])}</div></div>'
                    '<div>WNA-4 · Stack analyser &amp; flow<small>N₂O · NO · NO₂ · Stack flow</small></div>'
                    f'<div class="party"><div><small>Developed and commissioned by</small>{escape(site["commissioned_by"])}</div>{logo("vendor_logo","svg+xml")}</div>'
                    '</div></div>').encode()
            for key,device in defaults().items():
                if key not in saved and key+'_ip' in site:
                    device.update(ip=site[key+'_ip'],enabled=True)
                    saved[key]=device
        self.config=validate(saved)
        self.active=not offline
        self.armed=self.active and self.distinct(self.config)
        self.refresh={key:threading.Event() for key in DEVICES}
        self.generation=0
        self.results={}
        self.last_maintenance=None

    @staticmethod
    def distinct(config):
        endpoints=[(d['ip'],d['port'],d['unit']) for d in config.values() if d['enabled']]
        return len(endpoints)==len(set(endpoints))

    def change(self,data):
        config=validate(data)
        if not any(d['enabled'] for d in config.values()):
            raise ValueError('Select at least one device.')
        if not self.distinct(config):
            raise ValueError('Use distinct Modbus endpoints or unit IDs for writes.')
        with self.write_lock,self.lock:
            tmp=CFG.with_suffix('.tmp')
            tmp.write_text(json.dumps(config,indent=2))
            tmp.replace(CFG)
            self.armed=self.active
            if any(self.config['server'][k]!=config['server'][k] for k in ('ip','port','unit')):
                self.last_maintenance=None
            self.config=config
            self.generation+=1
            self.results.clear()
            for event in self.refresh.values():
                event.set()

    def flow_ready(self):
        if not self.config['server']['enabled'] or not self.config['server']['unit']:
            return False
        ts,_,modes=self.results.get('server',(0,'',{}))
        stamp,_,flow=self.results.get('flow',(0,'',{}))
        return (time.monotonic()-min(ts,stamp)<=6 and modes.get(MODES[0]) is True
                and modes.get(MODES[1]) is False
                and all(flow.get(t) is False for t in (*FLOW_PULSES,*FLOW_INPUTS)))

    def write(self,request):
        tag=request['tag']
        if tag not in WRITABLE and tag not in PLC_COMMANDS and tag not in FLOW_PULSES:
            raise ValueError('Command not allowed')
        key=destination(tag)
        if not self.write_lock.acquire(blocking=False):
            raise ValueError('Another operation is in progress')
        try:
            with self.lock:
                device=self.config[key]
                if not (self.armed and self.active and device['enabled'] and device['unit']
                        and request['generation']==self.generation and request['revision']==self.revision):
                    raise ValueError('Writes locked or configuration changed')
                ts,_,values=self.results.get(key,(0,'',{}))
                keys=MODES if tag in MODES else (tag,)
                if time.monotonic()-ts>6 or any(k not in values or request['expected'].get(k)!=values[k] for k in keys):
                    raise ValueError('Stale or changed reading. Review again.')
                if tag in POINTS and values.get(VALIDATE) is not True:
                    raise ValueError('Select validation first')
                if tag in MODES and request['value'] is not True:
                    raise ValueError('Select the other mode to switch')
                if key!='server' and (not device['pulseMs'] or values[tag] or request['value'] is not True):
                    raise ValueError('Check command state and configured pulse time')
                if key=='flow' and not self.flow_ready():
                    raise ValueError('Check validation mode and live flow feedback')
                self.revision+=1
            try:
                if key=='flow':
                    commands.verify_flow_mode(self.config['server'],receive)
                if tag==VALIDATE:
                    commands.set_validation(device,True,receive)
                elif key!='server':
                    commands.pulse(device,tag,device['pulseMs'],receive)
                    if tag==MEASURE:
                        try:
                            commands.set_validation(device,False,receive)
                        except (OSError,ValueError) as exc:
                            raise ValueError('Measure pulse sent. Check validation coil 43 immediately, reset unconfirmed.') from exc
                else:
                    commands.apply(device,tag,values,request['value'],receive)
            finally:
                with self.lock:
                    self.revision+=1
                    self.results.pop(key,None)
                    self.refresh[key].set()
        finally:
            self.write_lock.release()

    def worker(self,key):
        while True:
            self.refresh[key].clear()
            with self.lock:
                config=self.config[key]
                generation=self.generation
                revision=self.revision
                enabled=self.active and config['enabled']
            if not enabled:
                self.refresh[key].wait(2)
                continue
            start=time.monotonic()
            try:
                values,failed=modbus(key,config)
                status=f'{len(values)} read'+(f', {len(failed)} unavailable' if failed else '')
                if key!='plc' and not config['plain']:
                    status='Set float order'
            except Exception as e:
                values={}
                status=('Timeout' if isinstance(e,TimeoutError) else
                        'Connection refused' if isinstance(e,ConnectionRefusedError) else
                        'Unreachable' if isinstance(e,OSError) else 'Invalid response')
            with self.lock:
                if generation==self.generation and revision==self.revision:
                    self.results[key]=(start,status,values)
                    if 'Maintaince_2' in values:
                        self.last_maintenance=values['Maintaince_2']
            self.refresh[key].wait(2)

    def snapshot(self):
        with self.lock:
            states={}
            tags={}
            for k,d in self.config.items():
                if not d['enabled']:
                    states[k]='Disabled'
                elif not self.active:
                    states[k]='Stopped'
                elif k not in self.results:
                    states[k]='Connecting'
                else:
                    ts,status,values=self.results[k]
                    if time.monotonic()-ts>12:
                        states[k]='Stale'
                    else:
                        states[k]=status
                        tags.update(values)
            writable={}
            if self.armed and self.revision%2==0:
                for tag,reg in {**WRITABLE,**PLC_COMMANDS,**FLOW_PULSES}.items():
                    key=destination(tag)
                    d=self.config[key]
                    if tag not in tags or not d['unit'] or time.monotonic()-self.results[key][0]>6:
                        continue
                    if key!='server' and (not d['pulseMs'] or tags[tag]):
                        continue
                    if tag in POINTS and tags.get(VALIDATE) is not True:
                        continue
                    if tag in MODES and tags[tag] and not all(tags.get(m) for m in MODES):
                        continue
                    if key=='flow' and not self.flow_ready():
                        continue
                    if tag in MODES and not all(m in tags for m in MODES):
                        continue
                    writable[tag]=dict(device=key,address=reg,kind='latch' if tag==VALIDATE else 'pulse' if key!='server' else 'number' if tag in VALUES else 'mode' if tag in MODES else 'toggle')
            return dict(lastMaintenance=self.last_maintenance,writable=writable,revision=self.revision,armed=self.armed,total=len(FEEDBACK),states=states,tags=tags,active=self.active,generation=self.generation,config=self.config)

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def reply(self,obj):
        content=json.dumps(obj).encode() if isinstance(obj,dict) else obj
        self.send_response(200)
        self.send_header('Content-Type','application/json' if isinstance(obj,dict) else 'text/html; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Length',str(len(content)))
        self.end_headers()
        try:
            self.wfile.write(content)
        except ConnectionError:
            pass
    def do_GET(self):
        if self.headers.get('Host')!=self.server.host:
            return self.send_error(403)
        if self.path=='/health':
            return self.reply({'app':'wna4'})
        if self.path.split('?')[0] in ('/','/Analyser.html','/index.html'):
            page=(ROOT/'Analyser.html').read_bytes().replace(b'__GATEWAY_TOKEN__',self.server.token.encode())
            return self.reply(page.replace(b'<!--SITE-->',self.server.gateway.site_header))
        if self.path=='/state' and self.headers.get('X-K8')==self.server.token:
            return self.reply(self.server.gateway.snapshot())
        self.send_error(404)
    def do_POST(self):
        if (self.path not in ('/config','/write') or self.headers.get('Host')!=self.server.host or
            self.headers.get('Origin')!='http://'+self.server.host or self.headers.get('X-K8')!=self.server.token):
            return self.send_error(403)
        try:
            size=int(self.headers['Content-Length'])
            if not 0<size<10000: raise ValueError('Invalid length')
            data=json.loads(self.rfile.read(size))
            if self.path=='/write':
                self.server.gateway.write(data)
                return self.reply({'ok':True})
            self.server.gateway.change(data['config'])
            self.reply(self.server.gateway.snapshot())
        except OSError:
            self.reply(dict(error='Communication failed. Check device state before retrying.'))
        except (ValueError,TypeError,KeyError,AttributeError) as e:
            self.reply(dict(error=str(e)))

class LocalServer(ThreadingHTTPServer):
    allow_reuse_address = sys.platform != 'win32'
    allow_reuse_port = False

    def server_bind(self):
        if hasattr(socket,'SO_EXCLUSIVEADDRUSE'):
            self.socket.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        super().server_bind()

if __name__=='__main__':
    if '--self-test' in sys.argv:
        import http.client
        with LocalServer(('127.0.0.1',0),Handler) as test:
            test.host='127.0.0.1:'+str(test.server_port)
            test.token=secrets.token_hex(24)
            test.gateway=Gateway(offline=True)
            threading.Thread(target=test.serve_forever,daemon=True).start()
            client=http.client.HTTPConnection(test.host,timeout=5)
            client.request('GET','/?project=wna4')
            page=client.getresponse().read()
            assert b'Stack overview' in page and test.token.encode() in page
            client.request('GET','/state',headers={'X-K8':test.token})
            state=json.loads(client.getresponse().read())
            assert not state['active'] and not state['armed'] and not state['writable']
            test.shutdown()
        print('WNA-4 self-test passed. No device connections opened.')
        sys.exit(0)
    try:
        server=LocalServer(('127.0.0.1',8765),Handler)
    except OSError:
        from http.client import HTTPConnection
        conn=HTTPConnection('127.0.0.1',8765,timeout=2)
        conn.request('GET','/health')
        response=conn.getresponse()
        if response.status!=200 or json.loads(response.read(100)).get('app')!='wna4':
            raise
        print('WNA-4 gateway is already running.')
        if '--no-browser' not in sys.argv:
            webbrowser.open('http://127.0.0.1:8765/')
        sys.exit(0)
    server.host='127.0.0.1:8765'
    server.gateway=Gateway()
    server.token=secrets.token_hex(24)
    for k in DEVICES:
        threading.Thread(target=server.gateway.worker,args=(k,),daemon=True).start()
    print('Open http://'+server.host+' • Press Ctrl+C to stop',flush=True)
    if '--no-browser' not in sys.argv:
        webbrowser.open('http://'+server.host)
    server.serve_forever()

