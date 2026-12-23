"""Exercise flow command gating on separate local settings and meter endpoints."""
import threading, time, socketserver
import live
from bindings import DRIFT, MODES
from mock_device import Device

class Meter(Device):
    inputs={}
    coils={}
    writes=[]

with socketserver.TCPServer(('127.0.0.1',0),Device) as settings, socketserver.TCPServer(('127.0.0.1',0),Meter) as meter:
    g=live.Gateway()
    g.config=live.defaults()
    for key,server in [('server',settings),('flow',meter)]:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        g.config[key].update(ip='127.0.0.1',port=server.server_address[1],unit=1,plain='ABCD',enabled=True)
    g.config['flow']['pulseMs']=10
    g.active=g.armed=True
    def refresh():
        for key in ('flow','server'):
            data,failed=live.modbus(key,g.config[key])
            assert not failed
            g.results[key]=(time.monotonic(),'ok',data)
    def execute(tag,allowed):
        req=dict(tag=tag,expected={tag:False},value=True,revision=g.revision,generation=g.generation)
        n=len(Meter.writes)
        try:
            g.write(req)
        except ValueError:
            assert not allowed and len(Meter.writes)==n
        else:
            assert allowed and len(Meter.writes)==n+2
    for tag,(coil,feedback,address) in DRIFT.items():
        Device.coils={0:True,1:False}
        Meter.inputs={address-100001:True}
        refresh()
        assert g.snapshot()['tags'][feedback]
        assert not set(DRIFT).intersection(g.snapshot()['writable'])
        execute(tag,False)
        Meter.inputs={}
        refresh()
        assert tag in g.snapshot()['writable']
        Device.coils[1]=True
        execute(tag,False)
        Device.coils[1]=False
        refresh()
        Meter.inputs={0:True}
        execute(tag,False)
        Meter.inputs={}
        refresh()
        execute(tag,True)
        assert Meter.writes[-2:]==[(15,coil-1,1)]*2 and Meter.coils[coil-1] is False
    refresh()
    g.results['server']=(0,'stale',g.results['server'][2])
    execute(tag,False)
    refresh()
    g.config['flow']['pulseMs']=None
    execute(tag,False)
    assert not Device.writes
    settings.shutdown()
    meter.shutdown()
    print('Four flow commands, feedback, release, stale and mode checks passed.')

