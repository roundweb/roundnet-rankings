"""Daily market snapshot for R3PORT.
Pulls dynasty values from several sites, maps every player to his Sleeper id, and writes
  data/market/latest.json          today's values from every source that answered
  data/market/hist/YYYY-MM-DD.json the same, kept as history (top players only)
  data/market/index.json           list of saved dates
A source that fails is skipped; the rest still save. Values are each site's own scale.
Keys: a = 1QB dynasty, b = superflex dynasty, ra/rb = redraft 1QB/superflex (where offered)."""
import json, re, os, sys, csv, io, datetime, unicodedata, urllib.request
UA={'User-Agent':'Mozilla/5.0 (R3PORT market snapshot; github.com/roundweb/roundnet-rankings)'}
def get(url,raw=False):
    with urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=60) as r:
        b=r.read();return b.decode('utf-8','replace') if raw else json.loads(b)
def norm(n):
    n=unicodedata.normalize('NFKD',n).encode('ascii','ignore').decode().lower()
    n=re.sub(r"\b(jr|sr|ii|iii|iv|v)\b\.?","",n);return re.sub(r"[^a-z]","",n)
out={'date':datetime.date.today().isoformat(),'sources':{},'notes':{}}
# Sleeper players, for name matching
SP=get('https://api.sleeper.app/v1/players/nfl')
byname={}
for pid,p in SP.items():
    if p.get('position') not in ('QB','RB','WR','TE'):continue
    nm=norm((p.get('first_name') or '')+(p.get('last_name') or ''))
    byname.setdefault((nm,p['position']),[]).append((pid,p.get('team') or '',p.get('active')))
def match(name,pos,team=''):
    c=byname.get((norm(name),pos))
    if not c:return None
    if len(c)>1:
        t=[x for x in c if x[1]==team] or [x for x in c if x[2]] or c
        return t[0][0]
    return c[0][0]
def run(name,fn):
    try:
        r=fn();n=sum(len(v) for v in r.values())
        if n<50:raise Exception('only %d players'%n)
        out['sources'][name]=r;out['notes'][name]='ok %d'%n
    except Exception as e:
        out['notes'][name]='failed: %s'%e;print(name,'failed',e,file=sys.stderr)
def fantasycalc():
    r={}
    for k,q,dy in (('a',1,'true'),('b',2,'true'),('ra',1,'false'),('rb',2,'false')):
        arr=get(f'https://api.fantasycalc.com/values/current?isDynasty={dy}&numQbs={q}&numTeams=12&ppr=1')
        r[k]={str(x['player']['sleeperId']):int(x['value']) for x in arr if x.get('player',{}).get('sleeperId') and x.get('value')}
    return r
def ktc():
    r={'a':{},'b':{}}
    for page in range(0,10):
        html=get(f'https://keeptradecut.com/dynasty-rankings?page={page}&filters=QB|WR|RB|TE&format=2',raw=True)
        m=re.search(r'var playersArray = (\[.*?\]);',html,re.S)
        if not m:break
        arr=json.loads(m.group(1))
        if not arr:break
        for x in arr:
            sid=match(x.get('playerName',''),x.get('position',''),x.get('team',''))
            if not sid:continue
            v1=(x.get('oneQBValues') or {}).get('value');v2=(x.get('superflexValues') or {}).get('value')
            if v1:r['a'][sid]=int(v1)
            if v2:r['b'][sid]=int(v2)
        if len(arr)<50:break
    return r
def dynastyprocess():
    txt=get('https://raw.githubusercontent.com/dynastyprocess/data/master/files/values-players.csv',raw=True)
    ids=get('https://raw.githubusercontent.com/dynastyprocess/data/master/files/db_playerids.csv',raw=True)
    fp2sl={}
    for row in csv.DictReader(io.StringIO(ids)):
        if row.get('fantasypros_id') and row.get('sleeper_id') and row['sleeper_id'] not in ('','NA'):fp2sl[row['fantasypros_id']]=row['sleeper_id'].split('.')[0]
    r={'a':{},'b':{}}
    for row in csv.DictReader(io.StringIO(txt)):
        sid=fp2sl.get(row.get('fp_id','')) or match(row.get('player',''),row.get('pos',''),row.get('team',''))
        if not sid:continue
        try:
            r['a'][sid]=int(float(row['value_1qb']));r['b'][sid]=int(float(row['value_2qb']))
        except Exception:pass
    return r
def dynastydaddy():
    # Dynasty Daddy aggregates several sites; its public player list carries Sleeper ids
    arr=get('https://dynasty-daddy.com/api/v1/player/all/today?market=0')
    r={'a':{},'b':{}}
    for x in arr if isinstance(arr,list) else []:
        sid=str(x.get('sleeper_id') or '')
        if not sid:continue
        if x.get('trade_value'):r['a'][sid]=int(x['trade_value'])
        if x.get('sf_trade_value'):r['b'][sid]=int(x['sf_trade_value'])
    return r
run('FantasyCalc',fantasycalc);run('KeepTradeCut',ktc);run('DynastyProcess',dynastyprocess);run('DynastyDaddy',dynastydaddy)
# what people are doing right now on Sleeper: most added / dropped in the last 24 hours
try:
    out['trending']={'add':[[x['player_id'],x['count']] for x in get('https://api.sleeper.app/v1/players/nfl/trending/add?lookback_hours=24&limit=40')],
                     'drop':[[x['player_id'],x['count']] for x in get('https://api.sleeper.app/v1/players/nfl/trending/drop?lookback_hours=24&limit=40')]}
except Exception as e:out['notes']['trending']='failed: %s'%e
if not out['sources']:print('no source answered',file=sys.stderr);sys.exit(1)
os.makedirs('data/market/hist',exist_ok=True)
json.dump(out,open('data/market/latest.json','w'),separators=(',',':'))
# history: top 450 per list keeps files small
def top(d,n=450):return dict(sorted(d.items(),key=lambda kv:-kv[1])[:n])
hist={'date':out['date'],'sources':{s:{k:top(v) for k,v in d.items()} for s,d in out['sources'].items()}}
json.dump(hist,open(f"data/market/hist/{out['date']}.json",'w'),separators=(',',':'))
dates=sorted(f[:-5] for f in os.listdir('data/market/hist') if f.endswith('.json'))
json.dump({'dates':dates},open('data/market/index.json','w'))
print(json.dumps(out['notes']))
