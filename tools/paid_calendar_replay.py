
import ctypes as C, hashlib, sys, pathlib
if len(sys.argv)!=3:
 raise SystemExit('usage: python3 normal_paid_replay.py USER_ROM MGBA_CORE')
ROM,LIB=sys.argv[1:3]
assert hashlib.sha256(pathlib.Path(ROM).read_bytes()).hexdigest()=='44e5793ffd95dd1701e67b1401816637e7aeef8982d352d9c5c11dc6897d5853'
assert hashlib.sha256(pathlib.Path(LIB).read_bytes()).hexdigest()=='1ebfd9fe60ead75a5f949b617775a38febffd0cc13ac4f0eef14ab9cc1b6602f'
l=C.CDLL(LIB)
U=C.c_uint; Z=C.c_size_t; V=C.c_void_p; B=C.c_bool
class Info(C.Structure): _fields_=[('path',C.c_char_p),('data',V),('size',Z),('meta',C.c_char_p)]
class Sys(C.Structure): _fields_=[('library_name',C.c_char_p),('library_version',C.c_char_p),('valid_extensions',C.c_char_p),('need_fullpath',B),('block_extract',B)]
class Var(C.Structure): _fields_=[('key',C.c_char_p),('value',C.c_char_p)]
class Desc(C.Structure): _fields_=[('flags',C.c_uint64),('ptr',V),('offset',Z),('start',Z),('select',Z),('disconnect',Z),('len',Z),('addrspace',C.c_char_p)]
class Maps(C.Structure): _fields_=[('descriptors',C.POINTER(Desc)),('num_descriptors',U)]
Env=C.CFUNCTYPE(B,U,V)
Video=C.CFUNCTYPE(None,V,U,U,Z)
Sample=C.CFUNCTYPE(None,C.c_int16,C.c_int16)
Batch=C.CFUNCTYPE(Z,V,Z)
Poll=C.CFUNCTYPE(None)
Input=C.CFUNCTYPE(C.c_int16,U,U,U,U)
options={b'mgba_use_bios':b'OFF',b'mgba_skip_bios':b'ON',b'mgba_frameskip':b'0',b'mgba_idle_optimization':b"Don't Remove",b'mgba_allow_opposing_directions':b'no'}
pixel_fmt=0; frame=None; keys=set(); maps=[]; events={}
@Env
def env(cmd,data):
 global pixel_fmt,maps
 events[cmd]=events.get(cmd,0)+1
 if cmd==3: C.cast(data,C.POINTER(B))[0]=True; return True
 if cmd==10: pixel_fmt=C.cast(data,C.POINTER(U))[0]; return True
 if cmd==15:
  v=C.cast(data,C.POINTER(Var)).contents
  if v.key in options: v.value=options[v.key];return True
 if cmd==17: C.cast(data,C.POINTER(B))[0]=False; return True
 if cmd==52: C.cast(data,C.POINTER(U))[0]=0;return True
 if cmd==(36|0x10000):
  m=C.cast(data,C.POINTER(Maps)).contents
  maps=[tuple(getattr(m.descriptors[i],f) for f,_ in Desc._fields_) for i in range(m.num_descriptors)]
  return True
 if cmd in (11,16,18,37,53,54): return True
 return False
@Video
def video(ptr,w,h,pitch):
 global frame
 if ptr: frame=(C.string_at(ptr,h*pitch),w,h,pitch,pixel_fmt)
@Sample
def sample(l,r): pass
@Batch
def batch(ptr,n): return n
@Poll
def poll(): pass
@Input
def input_cb(port,device,index,id): return int(port==0 and device==1 and index==0 and id in keys)
for f,cb in [('environment',env),('video_refresh',video),('audio_sample',sample),('audio_sample_batch',batch),('input_poll',poll),('input_state',input_cb)]:
 fn=getattr(l,'retro_set_'+f);fn.argtypes=[type(cb)];fn.restype=None;fn(cb)
l.retro_get_system_info.argtypes=[C.POINTER(Sys)]
si=Sys();l.retro_get_system_info(C.byref(si));print('sys',si.library_name,si.library_version,si.valid_extensions,si.need_fullpath)
l.retro_init()
rom=open(ROM,'rb').read(); print('rom',len(rom),hashlib.sha256(rom).hexdigest())
buf=C.create_string_buffer(rom,len(rom)); info=Info(b'mushiking.gba',C.addressof(buf),len(rom),None)
l.retro_load_game.argtypes=[C.POINTER(Info)];l.retro_load_game.restype=B
assert l.retro_load_game(C.byref(info))
l.retro_get_memory_size.argtypes=[U];l.retro_get_memory_size.restype=Z
l.retro_get_memory_data.argtypes=[U];l.retro_get_memory_data.restype=V
print('private memory-only save capacity',l.retro_get_memory_size(0))
assert any(s==0x03000000 and n==0x8000 for f,p,o,s,sel,disc,n,a in maps)
frame_count=0
def run(n,buttons=()):
 global keys,frame_count
 keys=set(buttons)
 for _ in range(n):l.retro_run()
 frame_count+=n
def snap():
 assert frame is not None and frame[1:3]==(240,160)  # framebuffer captured but never saved or exported
run(1000);run(4,[3]);run(80);run(4,[8]);run(80);run(4,[8]);run(80);run(4,[8]);run(80);run(4,[8]);run(80);run(4,[8]);run(80);run(4,[8]);run(40);run(4,[3]);run(80);
for _ in range(5):
 run(4,[7]);run(16)
run(4,[8]);run(100)
run(4,[8]);run(250)
run(4,[8]);run(150);
run(4,[8]);run(150);
for i in range(30):
 run(4,[8]);run(60)

for i in range(8):
 run(4,[8]);run(96)
for i in range(12):
 run(4,[4,8]);run(60)
for i in range(60):
 run(4,[4,8]);run(60)
for i in range(120):
 run(4,[8]);run(60)

snap()

# Additional normal play from intro9 checkpoint, actual status menu.
for i in range(60): run(4,[8]);run(60)
run(4,[8]);run(100)
run(4,[7]);run(15)
run(55,[6]);run(1)
run(4,[8]);run(180)
run(4,[8]);run(180)
run(10,[7]);run(16)
run(4,[8]);run(120)
for i in range(50):run(4,[8]);run(60)
for i in range(80):run(4,[8]);run(60)
run(90)
run(65,[7]);run(14,[4]);run(12)
run(15,[6]);run(8)
run(4,[8]);run(120)
for i in range(40):run(4,[8,2]);run(30)
for i in range(40):run(4,[8,2]);run(30)
for i in range(100):run(4,[8,2]);run(30)
for i in range(200):run(4,[8,2]);run(30)
def ram(a,n):
 for f,p,o,s,sel,disc,z,space in maps:
  if s in (0x02000000,0x03000000) and s<=a and a+n<=s+z: return p+o+a-s
 raise ValueError(hex(a))
rd=lambda a,n:int.from_bytes(C.string_at(ram(a,n),n),'little')
wr=lambda a,n,v:C.memmove(ram(a,n),int(v).to_bytes(n,'little'),n)
print('NORMAL COIN',rd(0x030069dc,2),rd(0x02031858,2),'DATE', [rd(0x02031853+i,1) for i in range(4)],'loc',rd(0x0203185a,1),'opp',rd(0x020318b4,1),'drawflag',rd(0x020318b8,1))
snap()
# Diagnostic only: user requests coin edits. In-memory disposable save.
l.retro_serialize_size.restype=Z
l.retro_serialize.restype=B
l.retro_serialize.argtypes=[V,Z]
l.retro_unserialize.restype=B
l.retro_unserialize.argtypes=[V,Z]
ss=C.create_string_buffer(l.retro_serialize_size())
assert l.retro_serialize(ss,len(ss))
print('state',len(ss),hashlib.sha256(ss.raw).hexdigest())
wr(0x030069dc,2,500);wr(0x02031858,2,500);run(60)
run(4,[8]);run(90);run(4,[2]);run(90)
print('DIAGNOSTIC COIN',rd(0x030069dc,2),rd(0x02031858,2))
snap()


run(4,[8]);run(100);run(150)
run(45,[6]);run(20,[5]);run(15)
run(20,[4]);run(8);run(4,[8]);run(120)
run(18,[6]);run(10);run(4,[8]);run(160)
run(4,[8]);run(160)
for i in range(60*3+100):run(4,[8]);run(30)
run(100);run(4,[8]);run(120)
run(40,[7]);run(20,[5]);run(40)
run(8,[4]);run(8);run(4,[8]);run(100)
run(18,[7]);run(5,[5]);run(20);run(4,[8]);run(100)
for i in range(30):run(4,[8]);run(30)
run(4,[7]);run(40);run(4,[8]);run(120);run(4,[8]);run(180);run(250)
print('NATURAL DATE',[rd(0x02031853+i,1) for i in range(4)]) # [2,5,7,10]
snap()
run(4,[8]);run(120);run(4,[8]);run(80);run(120)
print('NATURAL ALLOWANCE',rd(0x030069dc,2),rd(0x02031858,2)) # 503,503
snap()
run(4,[8]);run(80);run(120)
run(54,[6]);run(16,[4]);run(20);run(4,[8]);run(120)
for i in range(300):run(4,[8]);run(30)
run(4,[2]);run(120)
for i in range(80+120):run(6,[8]);run(12)
# Quiz at さかえや, choose bottom-right 研究所だよ with ordinary input
run(4,[7]);run(12);run(4,[5]);run(12);run(4,[8]);run(80)
for i in range(120+120+120):run(6,[8]);run(12)
for i in range(240):
 run(6,[8]);run(12)
 if rd(0x030069dc,2)!=503 or rd(0x020318b4,1)!=39:
  print('battle entry',i,rd(0x030069dc,2),rd(0x020318b4,1));break
# Observed i134 (135 pulses), coin503, opp33, drawflag0, loc14
run(150);snap() # real Black博士 faceoff
for i in range(30):run(6,[8]);run(12)
run(150);snap() # actual opponent health and countdown

def store_state():
    x=C.create_string_buffer(l.retro_serialize_size())
    assert l.retro_serialize(x,len(x))
    return x
def pulses(k, key=8, hold=4, wait=60):
    for i in range(k):
        run(hold,[key]); run(wait)

# 7/10 first round: four natural paper attack inputs (right).
battle0=store_state()
run(1,[7]);run(15,[7]);run(120,[7]);run(120);run(180);run(240);run(300);run(90)
b1=store_state()
run(120,[7]);run(300);run(90);run(400);run(120)
b2=store_state()
run(120,[7]);run(510);run(310);run(120)
b3=store_state()
run(120,[7]);run(600);run(330);run(90)
assert rd(0x030069dc,2)==503 and rd(0x020318b8,1)==0
# Screenshot カブトムシの勝ちだ! Free scripted battle.
# Continue the story's second fight: defeated by ギラファ. No paid card.
run(4,[8]);run(150);pulses(20)
run(180);run(800);run(240);pulses(50);pulses(80)

# Night map: choose own home, then calendar. Actual 7/17 new allowance.
run(4,[8]);run(120);run(40,[6]);run(60,[5]);run(4,[2]);run(90)
run(4,[8]);run(90);run(80,[5,6]);run(100,[6]);run(40,[7]);run(20)
run(28,[4]);run(8);run(35,[7]);run(4,[4]);run(8);run(5,[7]);run(5,[4]);run(8)
run(4,[8]);run(150);pulses(35)
run(4,[7]);run(12);run(4,[8]);run(120);run(240)
assert [rd(0x02031853+i,1) for i in range(4)]==[3,5,7,17]
pulses(20);run(120);pulses(8)
run(4,[8]);run(100);run(4,[8]);run(180)
# Natural 7/17 home exit, map selection of さかえや
run(34,[6]);run(5,[4]);run(10);run(30)
run(23,[6]);run(15,[4]);run(40);run(4,[8]);run(150)
assert rd(0x030069dc,2)==506 and rd(0x0203185a,1)==14
# Scripted encounter still free. Win first round.
pre=store_state()
pulses(25)
bf=store_state()
run(120,[7]);run(300);run(640)
run(120,[7]);run(900)
run(120,[7]);run(900)
run(120,[7]);run(1000)
# Screenshot カブトムシの勝ちだ!
run(4,[8]);run(180);run(4,[8]);run(180)
# Second round: opponent ギラファ uses scissors, rock wins.
g0=store_state()
run(120,[4]);run(300);run(270)
g1=store_state()
pulses(500, key=4, hold=4, wait=12)
# Screenshot パーフェクト！ Both rounds completed with genuine normal controls.
assert rd(0x030069dc,2)==506 and rd(0x020318b8,1)==0

# Post-story dialogue, map, reenter さかえや. Actual opponent select.
run(4,[8]);run(120);pulses(60)
run(4,[8]);run(120);run(100)
# First attempted selection exited before menu initialized; reenter.
run(4,[7]);run(30);run(4,[8]);run(120);run(150)
run(4,[8]);run(220);run(80);run(4,[7]);run(40)
# "バトルするあいてを、さがします" is highlighted.
beforepaid=store_state()
pre_iw=C.string_at(ram(0x030069b0,0x600),0x600)
pre_ew=C.string_at(ram(0x02031800,0x300),0x300)
# select opponent and answer yes
run(4,[8]);run(120)
run(4,[8]);run(120)
paid0=store_state()
assert rd(0x030069dc,2)==506 and rd(0x02031858,2)==506
assert rd(0x03006a6e,2)==0
assert rd(0x020318b8,1)==0
def inspect_date():
 return [rd(0x02031853+i,1) for i in range(4)], [rd(a,1) for a in (0x030069D1,0x030069D2,0x030069E0)]
def counts():
 return ([rd(0x030069ec+2*i,2) for i in range(1,48)]+[rd(0x03006a4e+2*i,2) for i in range(1,81)])
for label,index,year,month,day in [('early',3,5,7,17),('middle',14,5,10,2),('late',27,6,1,1)]:
 assert l.retro_unserialize(paid0,len(paid0))
 print('BASE',label,inspect_date(),rd(0x030069dc,2))
 if label!='early':
  for i,v in enumerate((index,year,month,day)):wr(0x02031853+i,1,v)
  wr(0x030069d1,1,month);wr(0x030069d2,1,day)
 print('PRE',label,inspect_date(),rd(0x030069dc,2),rd(0x02031858,2),rd(0x020318b8,1),rd(0x0203185a,1),rd(0x020318b4,1))
 before=counts()
 run(4,[8]);run(120)
 print('PAY',label,inspect_date(),[rd(a,n) for a,n in ((0x030069dc,2),(0x02031858,2),(0x020318b8,1))])
 run(120);run(4,[8]);run(60)
 after=counts()
 print('DRAW',label,inspect_date(),[rd(a,n) for a,n in ((0x030069dc,2),(0x02031858,2),(0x020318b8,1),(0x0203185a,1),(0x020318b4,1))],[(i+1,b,a) for i,(b,a) in enumerate(zip(before,after)) if a!=b])
 run(90);run(200);run(100)
 print('FINAL',label,inspect_date(),[(i+1,b,a) for i,(b,a) in enumerate(zip(before,counts())) if a!=b])
 snap()
l.retro_unload_game();l.retro_deinit()
assert hashlib.sha256(open(ROM,'rb').read()).hexdigest()=='44e5793ffd95dd1701e67b1401816637e7aeef8982d352d9c5c11dc6897d5853'

