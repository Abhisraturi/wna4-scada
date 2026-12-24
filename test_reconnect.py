"""Check polling and recovery without making a connection outside loopback."""
import json
import socketserver
import tempfile
import threading
import time
from pathlib import Path
from mock_device import Device
import live

def wait_for(condition):
    deadline=time.monotonic()+9
    while not condition():
        if time.monotonic()>deadline:
            raise AssertionError('Polling did not recover')
        time.sleep(0.05)

class Meter(Device):
    broken=False
    def handle(self):
        if not self.broken:
            super().handle()

with tempfile.TemporaryDirectory() as temp, socketserver.TCPServer(('127.0.0.1',0),Meter) as server:
    live.CFG=Path(temp)/'saved.json'
    settings=live.defaults()
    settings['server'].update(ip='127.0.0.1',port=server.server_address[1],plain='ABCD',enabled=True)
    live.CFG.write_text(json.dumps(settings))
    gateway=live.Gateway()
    assert gateway.active and not gateway.armed
    Meter.coils[3]=True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    threading.Thread(target=gateway.worker,args=('server',),daemon=True).start()
    wait_for(lambda:gateway.snapshot()['tags'].get('Maintaince_2') is True)
    Meter.broken=True
    wait_for(lambda:'Maintaince_2' not in gateway.snapshot()['tags'])
    assert gateway.snapshot()['lastMaintenance'] is True
    Meter.broken=False
    Meter.coils[3]=False
    wait_for(lambda:gateway.snapshot()['tags'].get('Maintaince_2') is False)
    assert not gateway.snapshot()['lastMaintenance'] and not Meter.writes
    server.shutdown()
    print('Automatic startup, disconnect, retry and recovery passed.')
