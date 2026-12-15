import os,io
import json,time,random,threading,socket,secrets,webbrowser
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse,parse_qs
L=threading.RLock(); hostkey=os.environ.get("HOST_KEY") or secrets.token_urlsafe(16)
names=['HFT-фонд','Инвестиционный банк','Частные инвесторы']; stages=['Обычный рынок','Технологическая гонка','Экономическая новость','Flash Crash','Пакетный аукцион']; upgrades=[('Быстрый сервер',200,.8),('Прямой поток данных',350,.7),('Co-location',600,.4),('FPGA',800,.5)]
def fresh():
 return dict(stage=0,signal=0,phase='ready',duration=15,count=3,event=None,news=[],event_mode="auto",next_news=2,pending_event=None,used_events=[],paused_at=0,teams=[dict(name=n,delay=d,cost=c,region=["Великобритания","США","Германия"][names.index(n)],decision=None,event_delta=0,event_rate=0,event_ticks=0,event_choice_at=None,blocked=0,gross=0,wins=0,losses=0,owned=[],key=None,last=None) for n,d,c in zip(names,[1,15,100],[500,150,0])],log=[],quotes=None,start=0,end=0,arrivals=[],sent=[],settled=False,history=[],chart=[])
S=fresh()
def log(msg): S['log'].insert(0,msg); S['log']=S['log'][:30]
# title, region/team, local price shock, volume multiplier, latency multiplier, funding cost, risk
EVENTS=[
 ('Банковский кризис в Великобритании',0,-7.8,.55,1.5,120,.35),('Поддержка Банка Англии',0,2,.95,.8,-100,.04),('Сбой лондонского дата-центра',0,-.4,.8,3,50,.2),('Новые британские серверы',0,.2,1.1,.5,-50,.03),('Рост ставок в США',1,-2,.75,1.3,120,.2),('Снижение ставки ФРС',1,2,1.3,.85,-100,.03),('Сбой биржи Нью-Йорка',1,-.8,.5,2,50,.25),('Инвестиционный бум США',1,1.4,1.4,.8,-50,.04),('Промышленный спад Германии',2,-3,.65,1.4,120,.25),('Субсидии Германии',2,1,1.2,.7,-100,.03),('Сбой европейской сети',2,-.5,.8,2,50,.2),('Восстановление экономики Германии',2,2,1.3,.8,-50,.04),('Глобальная рецессия',-1,-3,.6,1.4,50,.25),('Мировой финансовый бум',-1,2,1.5,.85,-50,.04),('Повреждение кабеля связи',-1,-.3,.8,2,30,.18),('Новая международная сеть',-1,.2,1.2,.6,-30,.03),('Валютная нестабильность',-1,-1,.7,1.2,40,.2),('Восстановление ликвидности',-1,1,1.4,.9,-40,.03),('Дефицит финансирования в Лондоне',0,-1.5,.7,1.3,90,.18),('Рост британской ликвидности',0,1.3,1.3,.9,-90,.03),('Американский кредитный стресс',1,-1.5,.7,1.3,90,.18),('Рост ликвидности США',1,1.3,1.3,.9,-90,.03),('Кредитный стресс в Германии',2,-1.5,.7,1.3,90,.18),('Рост немецкой ликвидности',2,1.3,1.3,.9,-90,.03),('Повышение требований к риску',-1,-.2,.85,1.1,25,.08)]
MARKETS=['Нью-Йорк','Лондон','Франкфурт']
def affected(i):return S['event'] is not None and S['event']['target'] in (-1,i)
def delay(i):
 t=S['teams'][i];return t['delay']*(S['event']['latency'] if affected(i) and t['decision'] not in ('reserve','hedge','restructure') else 1)
def activate(j):
 S['used_events'].append(j)
 title,target,shock,volume,latency,cost,risk=EVENTS[j];S['event']=dict(id=len(S['news'])+1,title=title,target=target,shock=shock,volume=volume,latency=latency,cost=cost,risk=risk,remaining=3,interactive=True,trend=(random.choice([-6,4]) if shock<0 else random.choice([2,5])))
 for i,t in enumerate(S['teams']):
  t['decision']=None;t['event_delta']=0;t['event_rate']=0;t['event_ticks']=0;t['event_choice_at']=None;t['event_fee']=0
  if affected(i):t['cost']+=cost
 S['news'].insert(0,dict(S['event']));log('НОВОСТЬ: '+title)
def signal(now):

 if S['event']:
  S['event']['interactive']=False
  S['event']['remaining']-=1
  if S['event']['remaining']<=0:S['event']=None
 global_signal=S['stage']*S['count']+S['signal']+1
 if S['event'] is None and (S['pending_event'] is not None or (S['event_mode']!='manual' and global_signal>=S['next_news'])):
  pool=[j for j in range(len(EVENTS)) if j not in S['used_events']] or list(range(len(EVENTS)))
  activate(S['pending_event'] if S['pending_event'] is not None else random.choice(pool))
  S['pending_event']=None
  S['next_news']=global_signal+random.randint(3,5)
 S['signal']+=1; S['start']=now; S['end']=now+S['duration']*60/5/S['count']; S['sent']=[]; S['arrivals']=[]; S['settled']=False
 a=round(random.uniform(98,102),2); diff=random.choice([.05,-.08,.01,.09,.04] if S['stage']!=2 else [.15,-.12,.22,.01]); q=random.choice([5000,10000,15000]); 
 if S['stage']==3:
  idx=S['signal']-1; mid=S['count']//2; progress=idx/mid*.5 if idx<=mid else .5+.5*(idx-mid)/(S['count']-1-mid); a=round(100-9*max(0,1-abs(progress-.5)*2),2); q=max(500,round(q*(.12+.88*abs(progress-.5)*2))); diff=random.choice([.12,-.22,.35]);
 prices=[a,round(a+diff,2),round(a+random.choice([-.07,.03,.11,-.02]),2)]; fee=120
 if S['event']:
  e=S['event']; indices=range(3) if e['target']==-1 else [[1,0,2][e['target']]]
  for j in indices:prices[j]=round(prices[j]+e['shock']*.06,2)
  q=max(200,round(q*e['volume']));fee=round(120*(1.3 if e['risk']>.15 else .9))
 S['quotes']=prices+[q,fee]; S['chart'].append([S['stage'],S['signal']]+prices); log('Новый сигнал '+str(S['signal']))
def event_round():
 return bool(S['event'] and S['event']['interactive'])
def options(i):
 e=S['event'];hit=affected(i);bad=e['shock']<0 or e['risk']>.15
 if hit and bad:return [('restructure','Сократить позиции и расходы','Разовый расход $90; снижает скорость потерь на 80%.'),('reserve','Подключить резерв и хеджирование','Расход $150; снижает потери на 90%, задержку и риск следующих сделок.'),('double','Увеличить позиции в кризис','Без начальных затрат; ускоряет потери в 1,8 раза.' )]
 if hit:return [('expand','Расширить операции','Расход $80; повышенный доход при благоприятном рынке.'),('reserve','Инвестировать в устойчивость','Расход $150; умеренный доход и защита следующих сделок.'),('hold','Сохранить текущие позиции','Без дополнительных расходов; умеренный доход.')]
 return [('invest','Вложиться в рынок пострадавшей страны','Доход при восстановлении, убыток при продолжении спада.'),('hedge','Вложиться с защитой','Расход $70; меньший доход и меньший риск.'),('hold','Не инвестировать','Нет дополнительного дохода или убытка от инвестиции.')]
def base_rate(i):
 e=S['event'];return (-max(2,abs(e['shock'])*2) if e['shock']<0 or e['risk']>.15 else max(1,e['shock']*2)) if affected(i) else 0
def rate(i):
 t=S['teams'][i];e=S['event'];c=t['decision'];b=base_rate(i)
 if affected(i):
  return b*{'restructure':.2,'reserve':.1 if b<0 else .7,'double':1.8,'expand':2,'hold':1}.get(c,1)
 if c in ('invest','hedge'):
  # The same market trajectory applies to both foreign teams.
  trend=e['trend'];return trend*(.35 if c=='hedge' else 1)
 return 0
def accrue(now):
 if not event_round() or S['settled']:return
 elapsed=max(0,min(60,int(min(now,S['end'])-S['start'])))
 for i,t in enumerate(S['teams']):
  n=elapsed-t['event_ticks'];r=rate(i);t['event_rate']=r
  if n>0:
   delta=round(r*n,2);t['gross']=round(t['gross']+delta,2);t['event_delta']=round(t['event_delta']+delta,2);t['event_ticks']=elapsed
  # Show live rate even before first tick.
def resolve_event(now):
 # Early completion settles the remaining simulated minute at the chosen rate.
 accrue(S['end']);e=S['event']
 for i,t in enumerate(S['teams']):
  if t['decision'] is None:t['decision']='hold'
  p=round(t['event_delta']-t.get('event_fee',0),2)
  reason='Итог события: '+e['title']+'; изменение результата с учётом стратегии'
  t['last']=dict(p=p,reason=reason);t['wins']+=p>0;t['losses']+=p<0
  S['history'].append([S['stage']+1,S['signal'],t['name'],p]);log(t['name']+': '+reason+' · '+str(p)+' $')
 S['settled']=True

def settle(entry):
 _,i,direction=entry
 S['settled']=True
 prices=S['quotes'][:3];q,f=S['quotes'][3:];a,b=[prices['ABC'.index(x)] for x in direction];p=round((b-a)*q-f)
 wrong=b<a
 reason='Неверное направление: покупка дороже продажи' if wrong else ('Комиссия превысила доход' if p<0 else 'Арбитраж исполнен')
 if S['stage']==3 and S['signal']%3==2 and not wrong:
  p=-round(q*.18+f);reason='Проскальзывание в условиях кризиса'
 t=S['teams'][i]
 if S['event'] and random.random()<S['event']['risk']*(1 if affected(i) else .5)*({'reserve':.25,'restructure':.5,'hedge':.5,'double':1.8,'expand':1.2}.get(t['decision'],1)):p-=round(q*.08);reason+=' · дополнительное проскальзывание из-за новости'
 t['gross']+=p;t['wins']+=p>0;t['losses']+=p<0;t['last']=dict(p=p,reason=reason);log(f"{t['name']}: {p:+} $ · {reason}");S['history'].append([S['stage']+1,S['signal'],t['name'],p])
 for j,other in enumerate(S['teams']):
  if j!=i and j in S['sent'] and any(x[1]==j for x in S['arrivals']):other['last']=dict(p=0,reason='Объём получил другой участник')
def can_advance():
 if S['phase']!='running':return False
 active=[i for i,t in enumerate(S['teams']) if t['key']]
 if not active:return False
 if event_round():return all(S['teams'][i]['decision'] is not None for i in active)
 return S['settled'] or all(i in S['sent'] or S['teams'][i]['blocked']>=S['stage']*S['count']+S['signal'] for i in active)
def advance(now):
 if event_round() and not S['settled']:resolve_event(now)
 if not S['settled']:
  eligible=sorted((x for x in S['arrivals'] if x[0]<=S['end']),key=lambda x:x[0])
  if eligible:settle(random.choice(eligible) if S['stage']==4 else eligible[0])
  else:log('Нет исполненных заявок')
 if S['signal']>=S['count']:
  log('Этап завершён')
  if S['stage']==4:S['phase']='finished'
  else:S['stage']+=1;S['signal']=0;signal(now)
 else:signal(now)
def tick():
 if S['phase']!='running':return
 now=time.monotonic(); accrue(now); eligible=sorted((x for x in S['arrivals'] if x[0]<=min(now,S['end'])),key=lambda x:x[0])
 if not event_round() and not S['settled'] and eligible and S['stage']!=4 and now>=S['start']+30:settle(eligible[0])
 if now>=S['end']:advance(S['end'])
def loop():
 while True:
  with L:tick()
  time.sleep(.025)
threading.Thread(target=loop,daemon=True).start()
def view(role):
 now=S['paused_at'] if S['phase']=='paused' else time.monotonic(); public=[{k:v for k,v in t.items() if k!='key'}|{'connected':bool(t['key']),'effectiveDelay':delay(i)} for i,t in enumerate(S['teams'])]; q=None
 if S['phase'] in ('running','paused') and (role==-1 or (role>=0 and now>=S['start']+delay(role)*.02)):q=S['quotes']
 return dict(eventOptions=options(role) if role>=0 and event_round() else [],canAdvance=role==-1 and can_advance(),event=S['event'],news=S['news'],events=[e[0] for e in EVENTS] if role==-1 else [],event_mode=S['event_mode'],chart=[x for x in S['chart'] if x[0]==S['stage'] and (x[1]<S['signal'] or q is not None)] if role!=-2 else [],stage=S['stage'],stageName=stages[S['stage']],signal=S['signal'],count=S['count'],phase=S['phase'],teams=public,quotes=q,left=max(0,S['end']-now) if S['phase'] in ('running','paused') else 0,discussion=max(0,S['start']+30-now) if S['phase'] in ('running','paused') else 0,settled=S['settled'],sent=role in S['sent'],log=S['log'] if role==-1 else [],role=role,duration=S['duration'],upgrades=upgrades,history=S['history'] if role==-1 else ([x for x in S['history'] if x[2]==names[role]][-10:] if role>=0 else []))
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
   b=Path(__file__).with_name('index.html').read_bytes();self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(b)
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
     if S['phase']=='ready':S['duration']=15;S['count']=3;S['event_mode']=d.get('event_mode','auto');assert S['event_mode'] in ('auto','manual','mixed')
     else:S['stage']+=1
     S['phase']='running';S['signal']=0;signal(now)
    elif a=='event':
     assert r==-1 and S['phase']=='running' and S['event_mode']!='auto' and not S['event'] and S['stage']*S['count']+S['signal']>=1,'Событие уже действует или ручной запуск отключён';j=int(d['event']);assert 0<=j<len(EVENTS);assert S['pending_event'] is None,'Новость уже запланирована';assert S['stage']*S['count']+S['signal']<15,'Последний сигнал';S['pending_event']=j;log('Событие запланировано на следующий сигнал')
    elif a=='decision':
     assert r>=0 and S['phase']=='running' and event_round() and not S['settled'],'Нет активного события';t=S['teams'][r];assert t['decision'] is None and d.get('event_id')==S['event']['id'],'Решение уже принято или новость устарела';choice=d.get('choice');assert choice in [o[0] for o in options(r)],'Недоступная стратегия';accrue(now);t['decision']=choice;t['event_fee']={'reserve':150,'restructure':90,'expand':80,'hedge':70}.get(choice,0);t['cost']+=t['event_fee'];t['event_rate']=rate(r)
     log(t['name']+' принял решение по событию')
    elif a=='advance':
     assert r==-1 and can_advance(),'Не все команды завершили сигнал';assert d.get('stage')==S['stage'] and d.get('signal')==S['signal'],'Сигнал устарел';log('Ведущий досрочно завершил сигнал');advance(now)
    elif a=='pause':
     assert r==-1 and S['phase']=='running','Недоступно';S['paused_at']=now;S['phase']='paused';log('Ведущий приостановил торги')
    elif a=='resume':
     assert r==-1 and S['phase']=='paused','Недоступно';delta=now-S['paused_at'];S['start']+=delta;S['end']+=delta;S['arrivals']=[(at+delta,i,direction) for at,i,direction in S['arrivals']];S['phase']='running';log('Торги продолжены')
    elif a=='skip':
     assert r>=0 and S['phase']=='running' and not event_round() and not S['settled'] and r not in S['sent'],'Недоступно';assert d.get('stage')==S['stage'] and d.get('signal')==S['signal'],'Сигнал устарел';assert now>=S['start']+delay(r)*.02,'Котировки ещё не получены';S['sent'].append(r);S['teams'][r]['last']=dict(p=0,reason='Вы пропустили сделку')
    elif a=='reset':
     assert r==-1;keys=[t['key'] for t in S['teams']];S.update(fresh());
     for t,k in zip(S['teams'],keys):t['key']=k
    elif a=='release':
     assert r==-1 and S['phase'] in ('ready','break','finished');S['teams'][int(d['team'])]['key']=None
    elif a=='buy':
     assert r>=0 and S['phase'] in ('ready','running') and (S['phase']=='ready' or (S['stage']==1 and not event_round()));j=int(d['upgrade']);t=S['teams'][r];assert 0<=j<len(upgrades) and j not in t['owned'];n,c,m=upgrades[j];t['owned'].append(j);t['cost']+=c;t['delay']*=m;log(t['name']+' приобрёл '+n)
    elif a=='trade':
     assert r>=0 and S['phase']=='running' and not event_round() and not S['settled'] and r not in S['sent'],'Заявка недоступна';assert d.get('stage')==S['stage'] and d.get('signal')==S['signal'],'Сигнал устарел';assert now>=S['start']+delay(r)*.02,'Котировки ещё не получены';assert S['teams'][r]['blocked']<S['stage']*S['count']+S['signal'],'Команда временно вне рынка';assert d.get('direction') in ('AB','AC','BA','BC','CA','CB'),'Неизвестное направление';S['sent'].append(r);S['arrivals'].append((max(now,S['start']+30)+delay(r)*.02,r,d['direction']))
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
