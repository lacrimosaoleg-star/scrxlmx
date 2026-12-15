import os,io
import json,time,random,threading,socket,secrets,webbrowser
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse,parse_qs
L=threading.RLock(); hostkey=os.environ.get("HOST_KEY") or secrets.token_urlsafe(16)
names=['HFT-фонд','Инвестиционный банк','Частные инвесторы']; stages=['Обычный рынок','Технологическая гонка','Экономическая новость','Flash Crash','Пакетный аукцион']; upgrades=[('Быстрый сервер',200,.8),('Прямой поток данных',350,.7),('Co-location',600,.4),('FPGA',800,.5)]
def fresh():
 return dict(stage=0,signal=0,phase='ready',duration=20,count=6,paused_at=0,teams=[dict(name=n,delay=d,cost=c,gross=0,wins=0,losses=0,owned=[],key=None,last=None) for n,d,c in zip(names,[1,15,100],[500,150,0])],log=[],quotes=None,start=0,end=0,arrivals=[],sent=[],settled=False,history=[],chart=[])
S=fresh()
def log(msg): S['log'].insert(0,msg); S['log']=S['log'][:30]
def signal(now):
 S['signal']+=1; S['start']=now; S['end']=now+S['duration']*60/5/S['count']; S['sent']=[]; S['arrivals']=[]; S['settled']=False
 for t in S['teams']:t['last']=None
 a=round(random.uniform(98,102),2); diff=random.choice([.05,-.08,.01,.09,.04] if S['stage']!=2 else [.15,-.12,.22,.01]); q=random.choice([5000,10000,15000]); 
 if S['stage']==3:
  idx=S['signal']-1; mid=S['count']//2; progress=idx/mid*.5 if idx<=mid else .5+.5*(idx-mid)/(S['count']-1-mid); a=round(100-9*max(0,1-abs(progress-.5)*2),2); q=max(500,round(q*(.12+.88*abs(progress-.5)*2))); diff=random.choice([.12,-.22,.35]);
 S['quotes']=[a,round(a+diff,2),q,120]; S['chart'].append([S['stage'],S['signal'],a,round(a+diff,2)]); log('Новый сигнал '+str(S['signal']))
def settle(entry):
 _,i,direction=entry
 S['settled']=True
 a,b,q,f=S['quotes']; p=round((b-a if direction=='AB' else a-b)*q-f)
 wrong=(direction!='AB' if b>a else direction!='BA')
 reason='Неверное направление: покупка дороже продажи' if wrong else ('Комиссия превысила доход' if p<0 else 'Арбитраж исполнен')
 if S['stage']==3 and S['signal']%3==2 and not wrong:
  p=-round(q*.18+f);reason='Проскальзывание в условиях кризиса'
 t=S['teams'][i];t['gross']+=p;t['wins']+=p>0;t['losses']+=p<0;t['last']=dict(p=p,reason=reason);log(f"{t['name']}: {p:+} $ · {reason}");S['history'].append([S['stage']+1,S['signal'],t['name'],p])
 for j,other in enumerate(S['teams']):
  if j!=i and j in S['sent'] and other['last'] is None:other['last']=dict(p=0,reason='Объём получил другой участник')
def tick():
 if S['phase']!='running':return
 now=time.monotonic(); eligible=sorted((x for x in S['arrivals'] if x[0]<=min(now,S['end'])),key=lambda x:x[0])
 if not S['settled'] and eligible and S['stage']!=4:settle(eligible[0])
 if now>=S['end']:
  if not S['settled'] and eligible: settle(random.choice(eligible))
  if not S['settled']:log('Нет исполненных заявок')
  if S['signal']>=S['count']:S['phase']='finished' if S['stage']==4 else 'break';log('Этап завершён')
  else:signal(now)
def loop():
 while True:
  with L:tick()
  time.sleep(.025)
threading.Thread(target=loop,daemon=True).start()
def view(role):
 now=S['paused_at'] if S['phase']=='paused' else time.monotonic(); public=[{k:v for k,v in t.items() if k!='key'}|{'connected':bool(t['key'])} for t in S['teams']]; q=None
 if S['phase'] in ('running','paused') and (role==-1 or (role>=0 and now>=S['start']+S['teams'][role]['delay']*.02)):q=S['quotes']
 return dict(chart=[x for x in S['chart'] if x[0]==S['stage'] and (x[1]<S['signal'] or q is not None)] if role!=-2 else [],stage=S['stage'],stageName=stages[S['stage']],signal=S['signal'],count=S['count'],phase=S['phase'],teams=public,quotes=q,left=max(0,S['end']-now) if S['phase'] in ('running','paused') else 0,settled=S['settled'],sent=role in S['sent'],log=S['log'] if role==-1 else [],role=role,duration=S['duration'],upgrades=upgrades,history=S['history'] if role==-1 else ([x for x in S['history'] if x[2]==names[role]][-10:] if role>=0 else []))
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def out(self,obj,status=200):
  b=json.dumps(obj,ensure_ascii=False).encode();self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(b)
 def role(self,key):return -1 if key==hostkey else next((i for i,t in enumerate(S['teams']) if key and t['key']==key),-2)
 def do_GET(self):
  u=urlparse(self.path)
  if u.path=='/state':
   with L:tick();self.out(view(self.role(parse_qs(u.query).get('key',[''])[0])))
  elif u.path=='/qr':
   import qrcode
   target=parse_qs(u.query).get('url',[''])[0];
   if not target.startswith(('http://','https://')) or len(target)>512:return self.send_error(400)
   buf=io.BytesIO();qrcode.make(target).save(buf,format='PNG');self.send_response(200);self.send_header('Content-Type','image/png');self.end_headers();self.wfile.write(buf.getvalue())
  elif u.path=='/':
   b=Path(__file__).with_name('index.html').read_bytes();self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.end_headers();self.wfile.write(b)
  else:self.send_error(404)
 def do_POST(self):
  try:
   d=json.loads(self.rfile.read(min(8192,int(self.headers['Content-Length']))));a=d['action']
   with L:
    tick();r=self.role(d.get('key')); now=time.monotonic()
    if a=='join':
     i=int(d['team']);assert 0<=i<3 and not S['teams'][i]['key'],'Команда занята';key=secrets.token_urlsafe(16);S['teams'][i]['key']=key;return self.out({'key':key})
    if a=='start':
     assert r==-1 and S['phase'] in ('ready','break'),'Недоступно';
     if S['phase']=='ready':S['duration']=max(5,min(60,int(d.get('duration',15))));S['count']=max(3,min(15,int(d.get('count',6))))
     else:S['stage']+=1
     S['phase']='running';S['signal']=0;signal(now)
    elif a=='pause':
     assert r==-1 and S['phase']=='running','Недоступно';S['paused_at']=now;S['phase']='paused';log('Ведущий приостановил торги')
    elif a=='resume':
     assert r==-1 and S['phase']=='paused','Недоступно';delta=now-S['paused_at'];S['start']+=delta;S['end']+=delta;S['arrivals']=[(at+delta,i,direction) for at,i,direction in S['arrivals']];S['phase']='running';log('Торги продолжены')
    elif a=='skip':
     assert r>=0 and S['phase']=='running' and not S['settled'] and r not in S['sent'],'Недоступно';assert d.get('stage')==S['stage'] and d.get('signal')==S['signal'],'Сигнал устарел';assert now>=S['start']+S['teams'][r]['delay']*.02,'Котировки ещё не получены';S['sent'].append(r);S['teams'][r]['last']=dict(p=0,reason='Вы пропустили сделку')
    elif a=='reset':
     assert r==-1;keys=[t['key'] for t in S['teams']];S.update(fresh());
     for t,k in zip(S['teams'],keys):t['key']=k
    elif a=='release':
     assert r==-1 and S['phase'] in ('ready','break','finished');S['teams'][int(d['team'])]['key']=None
    elif a=='buy':
     assert r>=0 and S['phase'] in ('ready','break');j=int(d['upgrade']);t=S['teams'][r];assert 0<=j<len(upgrades) and j not in t['owned'];n,c,m=upgrades[j];t['owned'].append(j);t['cost']+=c;t['delay']*=m;log(t['name']+' приобрёл '+n)
    elif a=='trade':
     assert r>=0 and S['phase']=='running' and not S['settled'] and r not in S['sent'],'Заявка недоступна';assert d.get('stage')==S['stage'] and d.get('signal')==S['signal'],'Сигнал устарел';assert now>=S['start']+S['teams'][r]['delay']*.02,'Котировки ещё не получены';a1,b,q,f=S['quotes'];assert d.get('direction') in ('AB','BA'),'Неизвестное направление';S['sent'].append(r);S['arrivals'].append((now+S['teams'][r]['delay']*.02,r,d['direction']))
    else:raise ValueError('Неизвестная команда')
    self.out({'ok':True})
  except Exception as e:self.out({'error':str(e) or 'Действие недоступно'},400)
if __name__=='__main__':
 s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
 try:s.connect(('192.0.2.1',80));ip=s.getsockname()[0]
 except OSError:ip='127.0.0.1'
 s.close();port=int(os.environ.get('PORT','8765'));url=f'http://127.0.0.1:{port}/#'+hostkey;print('Игровой сервер запущен на порту',port,flush=True);server=ThreadingHTTPServer(('0.0.0.0',port),Handler);
 if not os.environ.get('PORT'):webbrowser.open(f'http://{ip}:{port}/#'+hostkey)
 server.serve_forever()
