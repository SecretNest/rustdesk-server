#!/usr/bin/env python3
"""Black-box check of the key exchange offer of a running hbbs.

Usage: check-key-exchange.py <tcp port of hbbs> <path to id_ed25519.pub>

Checks, against hbbs on 127.0.0.1:
- the first frame on a new TCP connection is a KeyExchange with one key,
  signed by the server key;
- a client that ignores the offer and sends a plain request still gets a
  plain answer (clients that are not logged in work this way);
- each connection gets its own ephemeral key.

Needs only the Python standard library and the openssl command.
"""
import socket, sys, base64, subprocess, tempfile, os
def frame(b):
    n=len(b); assert n < (1<<14)
    v=(n<<2)|1
    return bytes([v&0xff, v>>8])+b
def read_frame(s):
    h=s.recv(1); hl=(h[0]&3)+1
    while len(h)<hl: h+=s.recv(hl-len(h))
    n=int.from_bytes(h,'little')>>2
    b=b''
    while len(b)<n:
        c=s.recv(n-len(b)); assert c; b+=c
    return b
def varint(b,i):
    v=0;sh=0
    while True:
        x=b[i]; i+=1; v|=(x&0x7f)<<sh; sh+=7
        if not x&0x80: return v,i
def fields(b):
    i=0; out=[]
    while i<len(b):
        k,i=varint(b,i); f,w=k>>3,k&7
        if w==2:
            l,i=varint(b,i); out.append((f,b[i:i+l])); i+=l
        elif w==0:
            v,i=varint(b,i); out.append((f,v))
        else: raise Exception('wire %d'%w)
    return out
port=int(sys.argv[1]); pub=base64.b64decode(open(sys.argv[2]).read().strip())
eph=[]
for n in range(2):
    s=socket.create_connection(('127.0.0.1',port),timeout=5)
    top=fields(read_frame(s))
    assert top[0][0]==25, 'first frame is not KeyExchange: field %d'%top[0][0]
    keys=[v for f,v in fields(top[0][1]) if f==1]
    assert len(keys)==1 and len(keys[0])==96, 'unexpected keys %r'%[len(k) for k in keys]
    sig,msg=keys[0][:64],keys[0][64:]
    d=tempfile.mkdtemp()
    open(d+'/pub.der','wb').write(bytes.fromhex('302a300506032b6570032100')+pub)
    open(d+'/sig','wb').write(sig); open(d+'/msg','wb').write(msg)
    r=subprocess.run(['openssl','pkeyutl','-verify','-pubin','-keyform','DER','-inkey',d+'/pub.der','-rawin','-in',d+'/msg','-sigfile',d+'/sig'],capture_output=True,text=True)
    assert 'Verified Successfully' in r.stdout, r.stdout+r.stderr
    eph.append(msg)
    print('conn %d: first frame is KeyExchange, 1 key, signature verifies against id_ed25519.pub'%n)
    if n==0:
        # logged-out path: ignore the offer, send a plain TestNatRequest{serial=0}
        s.sendall(frame(b'\xa2\x01\x00'))
        resp=fields(read_frame(s))
        assert resp[0][0]==21, 'expected plain TestNatResponse, got field %d'%resp[0][0]
        print('conn 0: plain request without answering the offer -> plain TestNatResponse')
    s.close()
assert eph[0]!=eph[1]; print('ephemeral key differs per connection')
