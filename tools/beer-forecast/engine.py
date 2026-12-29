"""Reference implementation of the index (mirrored 1:1 by the page's JavaScript)."""
import json,math,datetime
MLEN=[31,28,31,30,31,30,31,31,30,31,30,31]
MSTART=[0]
for L in MLEN[:-1]: MSTART.append(MSTART[-1]+L)
def pos(m,d):
    if m==2 and d==29: return 59.0
    return MSTART[m-1]+d-0.5
def third_sunday_june(y):
    d=datetime.date(y,6,1); n=0
    while True:
        if d.weekday()==6:
            n+=1
            if n==3: return d
        d+=datetime.timedelta(1)
class Engine:
    def __init__(self,P):
        self.P=P; self.hol=set(P['holidays'])
    def is_hol(self,dt): return dt.isoformat() in self.hol
    def base(self,kind,dt):
        k=self.P[kind]; kn=self.P['knots']; hv=k['base']; p=pos(dt.month,dt.day); n=len(kn)
        # periodic linear interpolation
        if p<kn[0]: a,b,va,vb=kn[-1]-365,kn[0],hv[-1],hv[0]
        elif p>=kn[-1]: a,b,va,vb=kn[-1],kn[0]+365,hv[-1],hv[0]
        else:
            j=max(i for i in range(n) if kn[i]<=p); a,b,va,vb=kn[j],kn[j+1],hv[j],hv[j+1]
        w=(p-a)/(b-a); return va*(1-w)+vb*w
    def cal(self,kind,dt):
        k=self.P[kind]; wd=dt.weekday(); e=k['dow'][wd]
        h=self.is_hol(dt)
        if h and wd<5: e+=k['hol_wd']
        if (not h) and wd<4 and self.is_hol(dt+datetime.timedelta(1)): e+=k['prehol']
        mmdd=dt.month*100+dt.day
        e+=k['special'].get(str(mmdd),0.0)
        f=third_sunday_june(dt.year)
        if dt==f: e+=k['fathers_sun']
        elif dt==f-datetime.timedelta(1): e+=k['fathers_sat']
        ing=False
        for g,(a,b) in self.P['groups'].items():
            if a<=mmdd<=b:
                ing=True
                if wd>=5: e+=k['group'][g][0]
                elif wd==4: e+=k['group'][g][1]
        # 3連休（月曜が祝日）の金・土・日。行事の期間は、日付ごとの効果に入っているので足さない
        if wd>=4 and not ing and not (wd==4 and h) and self.is_hol(dt+datetime.timedelta(7-wd)): e+=k['ren'][wd-4]
        e+=k['dom'][dt.day-1]
        return e
    def f(self,kind,T):
        k=self.P[kind]; return k['bT']*T+k['bT26']*max(0.0,T-self.P['knotT'])
    def tnat(self,dt): return self.P['tnat'][dt.month-1][dt.day-1]
    def weather(self,kind,dt,T=None,pr=None):
        k=self.P[kind]; e=0.0
        if T is not None: e+=self.f(kind,T)-self.f(kind,self.tnat(dt))
        if pr is not None: e+=k['rho']*(pr-self.P['rnat'][dt.month-1])
        return e
    def index(self,kind,dt,T=None,pr=None):
        return 100.0*math.exp(self.base(kind,dt)+self.cal(kind,dt)+self.weather(kind,dt,T,pr)-self.P[kind]['norm'])
    def clim(self,kind,dt,pref):
        s=self.P['pref'][pref]
        return self.index(kind,dt,s['tx'][dt.month-1][dt.day-1],s['rain'][dt.month-1])
