#!/usr/bin/env python3
"""Direct native-selector CPU diagnostic. Not normal gameplay. No ROM/saves are modified."""
import argparse
import bisect
import collections
import ctypes as C
import csv
import hashlib
import json
import pathlib
import struct
import sys
import time

ROM_SHA = "44e5793ffd95dd1701e67b1401816637e7aeef8982d352d9c5c11dc6897d5853"
SO_SHA = "1ebfd9fe60ead75a5f949b617775a38febffd0cc13ac4f0eef14ab9cc1b6602f"
# Debian official amd64 libretro-mgba 0.10.5+dfsg-1: package SHA256
# 1d9453b2ca123f1ff56ab5a5ab0c3b41a402df83f37578c90843fe40042e720c
# ABI: mCore method table offset 0x2a0 for precisely SO_SHA, no wider compatibility claim.
P, U, B = C.c_void_p, C.c_uint32, C.c_bool

class MT:
    """Independent standard MT19937 reference model (not the game program)."""
    def __init__(self, seed):
        self.a, self.i = [seed], 624
        for i in range(1,624):
            self.a.append((1812433253*(self.a[-1]^(self.a[-1]>>30))+i)&0xffffffff)
    def next(self):
        a=self.a
        if self.i==624:
            for i in range(624):
                y=(a[i]&0x80000000)|(a[(i+1)%624]&0x7fffffff)
                a[i]=a[(i+397)%624]^(y>>1)^(0x9908b0df if y&1 else 0)
            self.i=0
        y=a[self.i]
        self.i+=1
        y^=y>>11
        y^=(y<<7)&0x9d2c5680
        y^=(y<<15)&0xefc60000
        y^=y>>18
        return y

def sha(data):
    return hashlib.sha256(data).hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("rom", type=pathlib.Path)
    p.add_argument("core", type=pathlib.Path)
    p.add_argument("--count",type=int,default=10000)
    p.add_argument("--aux-count",type=int,default=1000)
    p.add_argument("--seed",type=int,default=123456)
    p.add_argument("--csv",type=pathlib.Path,help="optional new CSV of only native selector results")
    args=p.parse_args()
    assert 0<args.count<=100000 and 0<args.aux_count<=args.count and 0<=args.seed<=0xffffffff
    rom=args.rom.read_bytes()
    assert len(rom)==33554432 and sha(rom)==ROM_SHA
    assert sha(args.core.read_bytes())==SO_SHA, "ABI mismatch: use exact official build"
    lib=C.CDLL(str(args.core.resolve()))
    lib.GBACoreCreate.restype=P
    core=lib.GBACoreCreate()
    def m(off,res,*a):
        return C.CFUNCTYPE(res,P,*a)(P.from_address(core+off).value)
    assert m(0x2a0,B)(core)
    lib.mCoreInitConfig.argtypes=[P,C.c_char_p]
    lib.mCoreInitConfig.restype=None
    lib.mCoreInitConfig(core,None)
    # Load ROM bytes into a borrowed read-only memory VFile. No save file or audio frontend.
    buf=C.create_string_buffer(rom)
    lib.VFileFromConstMemory.argtypes=[P,C.c_size_t]
    lib.VFileFromConstMemory.restype=P
    assert m(0x338,B,P)(core,lib.VFileFromConstMemory(buf,len(rom)))
    assert m(0x358,C.c_size_t)(core)==len(rom)
    m(0x380,None)(core)
    r=m(0x480,B,C.c_char_p,P)
    w=m(0x488,B,C.c_char_p,P)
    step=m(0x398,None)
    wb=m(0x420,None,U,C.c_uint8)
    rb=m(0x408,U,U)
    wh=m(0x428,None,U,C.c_uint16)
    rh=m(0x410,U,U)
    def rr(n):
        v=U()
        assert r(core,n.encode(),C.byref(v))
        return v.value
    def wr(n,v):
        x=U(v)
        assert w(core,n.encode(),C.byref(x))
    wr("cpsr",0xff)  # System + Thumb, IRQ/FIQ masked for function-level diagnostics.
    wr("sp",0x03007d00)
    cpu=P.from_address(core).value
    # Official ARMCore header begins with gprs[16]. Cross-check against public methods.
    pc=U.from_address(cpu+60)
    r0=U.from_address(cpu)
    assert pc.value==rr("pc") and r0.value==rr("r0")
    def call(addr,arg=None):
        if arg is not None:
            wr("r0",arg)
        wr("lr",0x08000101)  # sentinel (stop before executing its original instruction)
        wr("pc",addr)
        assert pc.value==addr+2
        for n in range(200000):
            if pc.value==0x08000102:
                assert rr("sp")==0x03007d00 and rr("cpsr")&0xff==0xff
                return r0.value,n
            step(core)
        raise RuntimeError(f"Native call timed out: 0x{pc.value:08x}")
    weights=[struct.unpack_from("<4I",rom,0x8aa6b4+16*i) for i in range(94)]
    cum=[[sum(weights[k][j] for k in range(i+1)) for i in range(94)] for j in range(3)]
    assert all(c[-1]==6000 for c in cum)
    rows=[]
    sequences={}
    summaries=[]
    groups={"gold":{1,2,19,29,34,40},"silver":{3,4,20,30,31,37},"160":{5,10,23,27,32,38},"ultimate":set(range(84,94))}
    # Fixture dates use actual calendar indices. Artificial address combinations test selector only.
    cases=[
        ("early",0,5,7,3,1,0,4,6,500,args.count),
        ("middle",1,5,10,2,14,0,4,6,500,args.count),
        ("late",2,6,1,1,27,0,4,6,500,args.count),
        ("area_7",2,6,1,1,27,0,7,6,500,args.aux_count),
        ("area_13",2,6,1,1,27,0,13,6,500,args.aux_count),
        ("area_14",2,6,1,1,27,0,14,6,500,args.aux_count),
        ("area_15",2,6,1,1,27,0,15,6,500,args.aux_count),
        ("area_16",2,6,1,1,27,0,16,6,500,args.aux_count),
        ("area_17",2,6,1,1,27,0,17,6,500,args.aux_count),
        ("opponent_33",2,6,1,1,27,0,4,33,500,args.aux_count),
        ("coin_zero",2,6,1,1,27,0,4,6,0,args.aux_count),
        ("coin_999",2,6,1,1,27,0,4,6,999,args.aux_count),
        ("mode1_early",2,5,7,3,1,1,4,6,500,args.aux_count),
    ]
    for case,col,y,mo,d,idx,mode,area,opp,coin,count in cases:
        _,seed_steps=call(0x08002920,args.seed)
        for a,v in ((0x02031853,idx),(0x02031854,y),(0x02031855,mo),(0x02031856,d),(0x030065D0,mode),(0x0203185A,area),(0x020318B4,opp),(0x030065D8,opp)):
            wb(core,a,v)
        wh(core,0x030069DC,coin)
        wh(core,0x02031858,coin)
        mt=MT(args.seed)
        start=time.time()
        ans=[]
        nc=0
        for i in range(count):
            v,n=call(0x080590d0)
            nc+=n
            roll=1+mt.next()%6000
            expected=bisect.bisect_left(cum[col],roll)
            assert v==expected and 1<=v<=93 and weights[v][col]>0, (case,i,v,expected)
            ans.append(v)
            rows.append(("diagnostic",case,i+1,2000+y,mo,d,mode,area,opp,coin,col+1,args.seed,roll,v,expected,n))
        assert [rb(core,0x02031854+j) for j in range(3)]==[y,mo,d]
        assert rb(core,0x0203185a)==area and rb(core,0x020318b4)==opp
        assert rb(core,0x030065D0)==mode and rh(core,0x030069dc)==coin and rh(core,0x02031858)==coin
        if col==2 and case!="late":
            assert ans==sequences["late"][:count]
        sequences[case]=ans
        categories={k:sum(v in ids for v in ans) for k,ids in groups.items()}
        summary={"case":case,"draws":len(ans),"categories":categories,"model_matches":len(ans),"cpu_steps":nc,"seed_steps":seed_steps,"elapsed_seconds":round(time.time()-start,3),"raw_id_sha256":sha(bytes(ans))}
        summaries.append(summary)
        print(json.dumps(summary,separators=(",",":")),flush=True)
    assert sha(args.rom.read_bytes())==ROM_SHA
    if args.csv:
        # Do not overwrite an existing measurement.
        with args.csv.open("x",encoding="utf-8",newline="") as f:
            c=csv.writer(f,lineterminator="\n")
            c.writerow(("kind","case","draw","year","month","day","mode","location_id","opponent_id","coin_injected","column","seed","model_roll","actual_card_id","model_card_id","cpu_steps"))
            c.writerows(rows)
    print(json.dumps({"diagnostic_draws":len(rows),"native_reference_matches":len(rows),"all_matched_late_aux_cases":len(cases)-3,"original_rom_unchanged":True,"source_rom_sha256":ROM_SHA,"mgba_core_sha256":SO_SHA}))

if __name__=="__main__":
    main()
