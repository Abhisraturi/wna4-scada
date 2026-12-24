"""Bounded Modbus transactions for the WNA-4 settings server only."""
import math
import socket
import struct
from bindings import VALUES, COILS, MODES, WRITABLE

def check_mapping(tags):
    for tag,(coil,feedback,register) in DRIFT.items():
        if (tags[tag] != dict(address=f'prot6://1?OUTP?{coil}?boolean',access='READ-WRITE')
                or tags[feedback]['address']!=f'prot6://1?INP?{register}?boolean'):
            raise ValueError('Check flow command or feedback mapping for '+tag)
    for tag, reg in WRITABLE.items():
        address = f'prot4://1?HREG?{reg}?float' if tag in VALUES else f'prot4://1?OUTP?{reg}?boolean'
        if tags[tag] != {'address': address, 'access': 'READ-WRITE'}:
            raise ValueError('Review settings map for '+tag)

def transaction(stream, receive, seq, unit, request, length):
    stream.sendall(struct.pack('>HHHB',seq,0,len(request)+1,unit)+request)
    header = struct.unpack('>HHHB', receive(stream,7))
    if header != (seq,0,length+1,unit):
        raise ValueError('Unexpected Modbus response')
    body = receive(stream,length)
    if body[0] != request[0]:
        raise ValueError('Unexpected Modbus function')
    return body

def apply(device, tag, expected, value, receive):
    if tag not in WRITABLE or device['unit']==0:
        raise ValueError('Write target unavailable')
    unit=device['unit']
    if tag in VALUES:
        if type(value) not in (int,float) or not -2147480000 <= value <= 2147480000 or round(value,2)!=value:
            raise ValueError('Enter a finite value with up to two decimal places')
        # All four supported byte permutations are their own inverse.
        def encode(n):
            raw=struct.pack('>f',n)
            return bytes(raw['ABCD'.index(c)] for c in device['plain'])
        if round(struct.unpack('>f',struct.pack('>f',value))[0],2)!=value:
            raise ValueError('Value cannot be represented at display precision')
        start,count,read,write=VALUES[tag]-400001,2,3,16
        before,after=encode(expected[tag]),encode(value)
    else:
        if type(value)!=bool:
            raise ValueError('Expected an on/off selection')
        keys=MODES if tag in MODES else (tag,)
        start,count,read,write=COILS[keys[0]]-1,len(keys),1,15
        before=bytes([sum(int(expected[k]) << i for i,k in enumerate(keys))])
        after=bytes([(1 << keys.index(tag)) if value else 0])
    if before==after:
        raise ValueError('Already set')
    read_pdu=struct.pack('>BHH',read,start,count)
    write_header=struct.pack('>BHH',write,start,count)
    def read_raw(seq):
        reply=transaction(stream,receive,seq,unit,read_pdu,len(before)+2)
        if reply[1]!=len(before):
            raise ValueError('Unexpected register length')
        return reply[2:] if read==3 else bytes([reply[2]&((1<<count)-1)])
    with socket.create_connection((device['ip'],device['port']),timeout=2) as stream:
        if read_raw(1)!=before:
            raise ValueError('Device changed. Refresh and review before writing.')
        try:
            reply=transaction(stream,receive,2,unit,write_header+bytes([len(after)])+after,5)
            if reply!=write_header or read_raw(3)!=after:
                raise ValueError('Readback mismatch')
        except (OSError,ValueError) as exc:
            raise ValueError('Write unconfirmed. Check device state before retrying.') from exc


from bindings import PULSES, FLOW_PULSES, DRIFT, PLC_COMMANDS, VALIDATE, POINTS
import time

def validation_state(stream,unit,receive,seq):
    pdu=struct.pack('>BHH',1,PLC_COMMANDS[VALIDATE]-1,1)
    reply=transaction(stream,receive,seq,unit,pdu,3)
    if reply[1]!=1:
        raise ValueError('Invalid validation readback')
    return bool(reply[2]&1)

def set_validation(device,on,receive):
    unit=device['unit']
    if not unit:
        raise ValueError('Invalid unit')
    with socket.create_connection((device['ip'],device['port']),timeout=2) as stream:
        if validation_state(stream,unit,receive,1)==on:
            return
        request=struct.pack('>BHH',5,PLC_COMMANDS[VALIDATE]-1,0xff00 if on else 0)
        if (transaction(stream,receive,2,unit,request,5)!=request or
                validation_state(stream,unit,receive,3)!=on):
            raise ValueError('Validation coil 43 write unconfirmed')

def pulse(device,tag,duration,receive):
    flow=tag in FLOW_PULSES
    commands=FLOW_PULSES if flow else PULSES
    if tag not in commands or not device['unit'] or not 0 < duration <= 5000:
        raise ValueError('Invalid momentary command')
    unit=device['unit']
    address=commands[tag]-1
    def connect():
        return socket.create_connection((device['ip'],device['port']),timeout=2)
    def state(stream,seq):
        pdu=struct.pack('>BHH',1,address,1)
        response=transaction(stream,receive,seq,unit,pdu,3)
        if response[1]!=1:
            raise ValueError('Invalid command readback')
        return bool(response[2]&1)
    def send(stream,seq,on):
        if flow:
            header=struct.pack('>BHH',15,address,1)
            request=header+bytes([1,int(on)])
            if transaction(stream,receive,seq,unit,request,5)!=header:
                raise ValueError('Flow command response mismatch')
            return
        request=struct.pack('>BHH',5,address,0xff00 if on else 0)
        if transaction(stream,receive,seq,unit,request,5)!=request:
            raise ValueError('Command response mismatch')
    with connect() as stream:
        if flow:
            for function in (1,2):
                request=struct.pack('>BHH',function,0,4)
                reply=transaction(stream,receive,10+function,unit,request,3)
                if reply[1]!=1 or reply[2]&15:
                    raise ValueError('A flow command or cycle is already active')
        if state(stream,1):
            raise ValueError('Command is already active')
        if tag in POINTS and not validation_state(stream,unit,receive,9):
            raise ValueError('PLC validation is off')
        try:
            start=time.monotonic()
            send(stream,2,True)
            time.sleep(max(0,duration/1000-(time.monotonic()-start)))
        finally:
            try:
                send(stream,3,False)
                if state(stream,4):
                    raise ValueError('Still active')
            except (OSError,ValueError):
                try:
                    with connect() as recovery:
                        send(recovery,5,False)
                        if state(recovery,6):
                            raise ValueError('Still active')
                except (OSError,ValueError) as error:
                    raise ValueError('Release unconfirmed. Check the device command immediately.') from error


def verify_flow_mode(device,receive):
    with socket.create_connection((device['ip'],device['port']),timeout=2) as stream:
        reply=transaction(stream,receive,1,device['unit'],struct.pack('>BHH',1,0,2),3)
        if reply[1]!=1 or reply[2]&3!=1:
            raise ValueError('Flow validation must be on and measurement off')
