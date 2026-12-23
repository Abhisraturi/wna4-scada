"""Verify all enabled command paths with loopback only."""
import socketserver
import threading
import time
import struct
from mock_device import Device
import live
from bindings import VALUES, WRITABLE, MODES, MAINTENANCE, PULSES

with socketserver.TCPServer(('127.0.0.1',0),Device) as mock:
    threading.Thread(target=mock.serve_forever,daemon=True).start()
    g=live.Gateway()
    g.config=live.defaults()
    for key in ('plc','server'):
        g.config[key].update(ip='127.0.0.1',port=mock.server_address[1],enabled=True,plain='ABCD')
    g.config['plc']['pulseMs']=10
    def refresh(key):
        values,failed=live.modbus(key,g.config[key])
        assert not failed
        g.results[key]=(time.monotonic(),'ok',values)
        return values
    def op(tag,value):
        key='plc' if tag in PULSES else 'server'
        return dict(generation=g.generation,revision=g.revision,tag=tag,value=value,expected=refresh(key))
    def reject(action):
        count=len(Device.writes)
        try:
            g.write(action)
        except ValueError:
            assert count==len(Device.writes)
        else:
            raise AssertionError('Invalid request accepted')
    g.active=True
    reject(op(MAINTENANCE,True))
    g.armed=True
    for invalid in ['START_AUTO_CAL_A-1','START_AUTO_CAL_A-2','CAL_MODE_BIT','SPAN_CAL_HMI','ZERO_CAL_ON','PRB1_MEAS','Maintaince_1','flow']:
        reject(op(invalid,True))
    stale=op(MAINTENANCE,True)
    stale['expected']=dict(stale['expected'],Maintaince_2=True)
    reject(stale)
    for n in [float('nan'),float('inf'),1.234,True]:
        reject(op('NO_MAX_VALUE_A-1',n))
    for order in live.ORDERS[1:]:
        Device.registers.clear()
        g.config['server']['plain']=order
        for i,(tag,register) in enumerate(VALUES.items()):
            value=i+21.25
            g.write(op(tag,value))
            assert Device.writes[-1]==(16,register-400001,2)
            assert refresh('server')[tag]==value
    for key in (MAINTENANCE,*MODES):
        g.write(op(key,True))
        assert refresh('server')[key]
    assert not refresh('server')[MODES[0]]
    for tag,coil in PULSES.items():
        g.write(op(tag,True))
        assert Device.writes[-2:]==[(5,coil-1,65280),(5,coil-1,0)]
        assert not refresh('plc')[tag]
    g.config['plc']['pulseMs']=None
    reject(op('VALIDATION_MODE_BIT',True))
    mock.shutdown()
    print('All 12 settings with four byte orders, 3 mode coils, 6 pulses and rejection tests passed.')


