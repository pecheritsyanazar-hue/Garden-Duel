import os,json,time,secrets,threading,random
from urllib.parse import urlsplit
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
rooms={}
lock=threading.Lock()
cost=[[100,50,75,175,200,125,50,150],[50,75,125,100,250,60,180,150]]
recharge=[[7.5,7.5,30,7.5,7.5,7.5,7.5,30],[5,8,12,10,30,8,20,15]]
hp=[[100,80,450,100,100,120,70,650],[100,200,400,100,850,120,550,300]]
def tick(s):
 now=time.monotonic()
 if not s['ready'] or s['winner']: return
 dt=min(now-s['last'],2);s['last']=now;s['elapsed']+=dt
 for i in range(2):
  s['money'][i]+=0
  s['cool'][i]=[max(0,c-dt) for c in s['cool'][i]]
 s['sunclock']-=dt
 if s['sunclock']<=0:
  s['sunclock']=5
  s['suns'].append(dict(id=secrets.token_hex(6),x=random.uniform(.3,8.5),row=random.randrange(5),age=0,fall=True))
 s['brainclock']-=dt
 if s['brainclock']<=0:
  s['brainclock']=5
  s['brains'].append(dict(id=secrets.token_hex(6),x=random.uniform(.3,8.5),row=random.randrange(5),age=0,fall=True))
 for brain in s['brains']:brain['age']+=dt
 s['brains']=[v for v in s['brains'] if v['age']<15]
 for p in s['p']:
  if p['k']==1:
   p['sunclock']=p.get('sunclock',8)-dt
   if p['sunclock']<=0:
    p['sunclock']=10
    s['suns'].append(dict(id=secrets.token_hex(6),x=p['x']+.25,row=p['row'],age=0,fall=False))
 for sun in s['suns']:sun['age']+=dt
 s['suns']=[sun for sun in s['suns'] if sun['age']<15]
 for z in s['z']: 
  targets=[p for p in s['p'] if p['row']==z['row'] and abs(p['x']-z['x'])<.55]
  if targets: targets[0]['hp']-=dt*25
  else: z['x']-=dt*([.18,.15,.12,.35,.08,.2,.12,.2][z['k']])
 for p in s['p']:
  p['shot']=max(0,p.get('shot',0)-dt)
  targets=[z for z in s['z'] if z['row']==p['row'] and z['x']>=p['x']-.4]
  damage=[18,0,0,16,12,22,10,0][p['k']]
  if targets and damage and p['shot']<=0:
   p['shot']=1.5
   for j in range(2 if p['k']==4 else 1):
    s['shots'].append(dict(x=p['x']+.3-j*.22,row=p['row'],k=p['k'],damage=damage))
 for q in s['shots'][:]:
  old=q['x'];q['x']+=dt*4
  targets=[z for z in s['z'] if z['row']==q['row'] and old-.2<=z['x']<=q['x']+.2]
  if targets:
   min(targets,key=lambda z:z['x'])['hp']-=q['damage'];s['shots'].remove(q)
  elif q['x']>9.5:s['shots'].remove(q)
 s['p']=[p for p in s['p'] if p['hp']>0];s['z']=[z for z in s['z'] if z['hp']>0]
 if any(z['x']<-.5 for z in s['z']):s['winner']='zombies'
 elif s['elapsed']>=600:s['winner']='plants'
def loop():
 while True:
  with lock:
   for s in rooms.values():tick(s)
  time.sleep(.1)
class H(BaseHTTPRequestHandler):
 def send(self,obj):
  b=json.dumps(obj).encode();self.send_response(200);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(b)
 def do_HEAD(self):
  if urlsplit(self.path).path!='/':self.send_error(404);return
  self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.end_headers()
 def do_GET(self):
  if urlsplit(self.path).path=='/characters.png':
   with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'file_00000000b51c820a9bfaa9c5c1d85d47.png'),'rb') as file:b=file.read()
   self.send_response(200);self.send_header('Content-Type','image/png');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b);return
  if urlsplit(self.path).path!='/':self.send_error(404);return
  self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.end_headers();self.wfile.write(open('index.html','rb').read())
 def do_POST(self):
  try:
   if urlsplit(self.path).path!='/api':self.send_error(404);return
   a=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
   with lock:
    action=a.get('action');code=a.get('code','').upper()
    if action=='create':
     code=secrets.token_hex(3).upper();token=secrets.token_hex(16)
     rooms[code]=dict(tokens=[token],ready=False,winner=None,money=[250,250],cool=[[0]*8,[0]*8],p=[],z=[],shots=[],suns=[],sunclock=2,brains=[],brainclock=2,elapsed=0,last=time.monotonic())
     return self.send(dict(code=code,side=0,token=token))
    s=rooms.get(code)
    if not s:return self.send({'error':'Комната не найдена'})
    if action=='join':
     if s['ready']:return self.send({'error':'Комната занята'})
     token=secrets.token_hex(16);s['tokens'].append(token);s['ready']=True;s['last']=time.monotonic()
     return self.send(dict(code=code,side=1,token=token))
    if a.get('token') not in s['tokens']:return self.send({'error':'Нет доступа'})
    side=s['tokens'].index(a['token'])
    if action=='collect' and side==0 and s['ready'] and not s['winner']:
     sun=next((v for v in s['suns'] if v['id']==a.get('id')),None)
     if sun:s['suns'].remove(sun);s['money'][0]+=25
    if action=='collect' and side==1 and s['ready'] and not s['winner']:
     brain=next((v for v in s['brains'] if v['id']==a.get('id')),None)
     if brain:s['brains'].remove(brain);s['money'][1]+=25
    if action=='place':
     k,x,row=map(int,[a['k'],a['x'],a['row']])
     if not s['ready'] or s['winner'] or not(0<=k<8 and 0<=x<9 and 0<=row<5):return self.send({'error':'Нельзя поставить'})
     if s['money'][side]<cost[side][k] or s['cool'][side][k]>0:return self.send({'error':'Недостаточно ресурсов или перезарядка'})
     if side==0 and any(p['x']==x and p['row']==row for p in s['p']):return self.send({'error':'Клетка занята'})
     s['money'][side]-=cost[side][k];s['cool'][side][k]=recharge[side][k]
     s['z' if side else 'p'].append(dict(k=k,x=8.8 if side else x,row=row,hp=hp[side][k]))
    return self.send(dict(ready=s['ready'],winner=s['winner'],money=list(map(int,s['money'])),cd=s['cool'][side],p=s['p'],z=s['z'],shots=s['shots'],suns=s['suns'],brains=s['brains'],time=int(s['elapsed'])))
  except Exception:self.send({'error':'Ошибка запроса'})
threading.Thread(target=loop,daemon=True).start()
ThreadingHTTPServer(('0.0.0.0',int(os.environ.get('PORT',10000))),H).serve_forever()
