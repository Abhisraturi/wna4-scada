"""Loopback test fixture for the WNA-4 application."""
import socketserver,struct
import live

class Device(socketserver.BaseRequestHandler):
    inputs={}
    registers={}
    coils={}
    writes=[]
    def handle(self):
        while True:
            try:
                req=live.receive(self.request,12)
            except ConnectionError:
                return
            seq,proto,size,unit,fn,address,count=struct.unpack('>HHHBBHH',req)
            assert unit==1 and proto==0
            if fn in (5,15,16):
                if fn==5:
                    assert address in (34,38,42,44,46,48)
                    self.coils[address]=count==0xff00
                else:
                    payload=live.receive(self.request,size-6)
                    if fn==16:
                        assert payload[0]==4 and count==2
                        self.registers[address]=payload[1:]
                    else:
                        assert (address,count) in [(0,2),(3,1)] or (0<=address<=3 and count==1)
                        for bit in range(count):
                            self.coils[address+bit]=bool(payload[1]&(1<<bit))
                self.writes.append((fn,address,count))
                self.request.sendall(struct.pack('>HHHBBHH',seq,0,6,unit,fn,address,count))
                continue
            if fn in (1,2):
                data=bytes([sum(int((self.inputs if fn==2 else self.coils).get(address+i,False))<<i for i in range(count))])
            elif fn==3:
                data=self.registers.get(address,struct.pack('>f',11.25))
            else:
                assert fn==4 and address in (0,2,4)
                data=struct.pack('>f',11.25+address)
            self.request.sendall(struct.pack('>HHHBBB',seq,0,3+len(data),unit,fn,len(data))+data)

