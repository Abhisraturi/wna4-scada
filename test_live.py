"""Isolated integration tests, using only loopback sockets and temporary settings."""
import socketserver,threading,struct,subprocess,tempfile,asyncio,json,socket
from pathlib import Path
import live

from mock_device import Device

def start(server):
    threading.Thread(target=server.serve_forever,daemon=True).start()
    return server.server_address[1]

class Meter(Device):
    inputs={}
    coils={}
    writes=[]

def web(root):
    live.CFG=root/'connections.json'
    with socketserver.TCPServer(('127.0.0.1',0),Device) as mock, socketserver.TCPServer(('127.0.0.1',0),Device) as plc, socketserver.TCPServer(('127.0.0.1',0),Device) as settings, socketserver.TCPServer(('127.0.0.1',0),Meter) as meter, live.ThreadingHTTPServer(('127.0.0.1',0),live.Handler) as server:
        port=start(mock)
        for k in ('plc','flow','server'):
            device=dict(ip='127.0.0.1',port=port,unit=1,plain='ABCD',swapped='CDAB')
            values,failed=live.modbus(k,device)
            assert not failed and all(type(v)==bool or v in (11.25,13.25,15.25) for v in values.values())
        server.gateway=live.Gateway(offline=True)
        server.gateway.config=live.defaults()
        server.gateway.active=True
        server.token='test'
        server.host='127.0.0.1:'+str(start(server))
        for device in ['analyser','plc','server','flow']:
            threading.Thread(target=server.gateway.worker,args=(device,),daemon=True).start()
        subprocess.run(['node','test.cjs','http://'+server.host+'/?project=wna4',str(port),str(start(settings)),str(start(meter)),str(start(plc))],check=True)
        restarted=live.Gateway()
        assert restarted.config['analyser']['port']==port and restarted.active and restarted.armed
        assert all(d['enabled'] for d in restarted.config.values())
        assert Device.writes==[(16,105,2),(15,3,1),(15,0,2),(15,0,2),(5,42,65280),(5,44,65280),(5,44,0),(5,34,65280),(5,34,0),(5,42,0)],Device.writes
        assert Meter.writes==[(15,3,1),(15,3,1)] and Meter.coils[3] is False
        settings.shutdown()
        meter.shutdown()
        plc.shutdown()
        mock.shutdown()
        server.shutdown()

with tempfile.TemporaryDirectory() as tmp:
    web(Path(tmp))
