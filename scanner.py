import pandas as pd, numpy as np
def rsi(c,n=14):
    delta=c.diff()
    def smooth(x):
        x=x.copy()
        x.iloc[n]=x.iloc[1:n+1].mean()
        return x.iloc[n:].ewm(alpha=1/n,adjust=False).mean()
    g,l=smooth(delta.clip(lower=0)),smooth((-delta).clip(lower=0))
    return (100*g/(g+l)).where(g+l>0,50).reindex(c.index)

def divergence(low,r,method):
    x=low.to_numpy(float)
    y=r.to_numpy(float)
    n=len(x)
    def pivots(z):
        pad=np.r_[np.inf,np.inf,z,np.inf,np.inf]
        mask=(z<pad[:n]) & (z<pad[1:n+1]) & (z<pad[3:n+3]) & (z<pad[4:n+4])
        return np.flatnonzero(mask & (np.arange(n)>=2)).tolist()
    prices=pivots(x)
    troughs=pivots(y)
    pool=set(troughs)
    pairs=[]
    last=-1
    for i in prices:
        candidates=[j for j in range(i-2,i+3) if j in pool and j>last]
        if candidates:
            last=min(candidates,key=lambda j:(abs(i-j),j))
            pairs.append((i,last))
    events=[]
    reason='No two paired troughs in range'
    for (a,b),(c,d) in zip(pairs,pairs[1:]):
        if n-1-c>=10 or max(a,b)+2>=n: continue
        if x[c]>=x[a]:
            reason='Price did not make a lower low'
            continue
        if y[d]<=y[b]:
            reason='RSI did not make a higher low'
            continue
        status='Confirmed' if max(c,d)+2<n else 'Developing'
        stamp=lambda k:str(low.index[k])
        events.append(dict(Stage=status,FirstBar=stamp(a),SecondBar=stamp(c),
            FirstLow=x[a],SecondLow=x[c],FirstRSIBar=stamp(b),SecondRSIBar=stamp(d),
            FirstRSI=y[b],SecondRSI=y[d],AgeBars=n-1-c,
            ConfirmedOn=stamp(max(c,d)+2) if status=='Confirmed' else '',
            LaterLowerLow=bool(np.any(x[c+1:]<x[c])),Positions=(a,b,c,d)))
    selected=[e for e in events if method in ('Both',e['Stage'])]
    return dict(Signal=bool(selected),Stage=selected[-1]['Stage'] if selected else 'None',
        Detail='Matched' if selected else 'Different timing selected' if events else reason,
        PricePivots=len(prices),PairedPivots=len(pairs),Events=events)

def evaluate(d,h,tf,now,closing,threshold=20,need_div=True,method="Developing",require_low=True,context=None):
    cutoff=now.normalize()+pd.Timedelta(minutes=closing)
    d=d.loc[d.index.normalize() <= now.normalize() - pd.Timedelta(days=int(now<cutoff))]
    if d.empty: raise ValueError('No completed daily data')
    if tf in ('15m','1h'):
        end=h.index+pd.Timedelta(minutes=15 if tf=='15m' else 60)
        bars=h.loc[(end<=now)|((h.index.normalize()+pd.Timedelta(minutes=closing))<=now)]
    elif tf=='1d': bars=d
    else:
        freq='W-FRI' if tf=='1wk' else 'M'
        group=d.index.to_period(freq)
        bars=d.groupby(group).agg({'Open':'first','High':'max','Low':'min','Close':'last','Volume':lambda z:z.sum(min_count=len(z))})
        bars=bars.loc[bars.index.end_time.normalize()+pd.Timedelta(minutes=closing)<=now]
        bars.index=bars.index.to_timestamp(how='end').normalize()
    minimum=15 if need_div or threshold else 1
    if len(bars)<minimum: raise ValueError(f'Need {minimum} completed bars')
    t=bars.index[-1]
    if (now-t).days > {'1mo':40,'1wk':12}.get(tf,6): raise ValueError('Stale prices')
    c=bars.Close.iloc[-1]
    hist=d.loc[(d.index>t.normalize()-pd.Timedelta(weeks=52)) & (d.index<=t.normalize())]
    if tf in ('15m','1h'):
        hist=pd.concat([hist[hist.index<t.normalize()],bars[bars.index.normalize()==t.normalize()]])
    covered=len(hist)>=210 and hist.index[0]<=t.normalize()-pd.Timedelta(weeks=52)+pd.Timedelta(days=8)
    if require_low and not covered:
        raise ValueError('Incomplete 52-week coverage')
    if tf in ('15m','1h','1d') and hist.index[-1]!=t: raise ValueError('Missing latest price')
    peak=hist.High.max() if covered else np.nan
    peakdate=hist.index[hist.High.eq(peak)][-1] if covered else ""
    floor=hist.Close.min() if covered else np.nan
    atlow=bool(c==floor) if covered else None
    r=rsi(bars.Close) if len(bars)>=15 else pd.Series(np.nan,index=bars.index)
    p=divergence(bars.Low,r,method) if need_div else dict(Signal=None,Stage='Off',Detail='Disabled')
    return dict(Bar=str(t),Close=c,RSI=r.iloc[-1],BelowThreshold=r.iloc[-1]<threshold if threshold is not None and len(bars)>=15 else None,
                High52=peak,HighBar=str(peakdate),LowestClose52W=floor,
                AtLow=atlow,Observations52W=len(hist),FromHighPct=100*(c/peak-1),**p)

import requests, io, time



def get(url):
    z=requests.get(url,headers={'User-Agent':'Mozilla/5.0 (compatible; EquityResearchNotebook/1.0)'},timeout=8)
    z.raise_for_status()
    return z.content

def universe(m):
    if m=='Nifty 500':
        def symbols(name,count):
            for root in ['nsearchives.nseindia.com/content/indices','www.niftyindices.com/IndexConstituent','archives.nseindia.com/content/indices','www.niftyindices.com/content/indices']:
                try:
                    raw=get(f'https://{root}/ind_{name}list.csv')
                    df=pd.read_csv(io.BytesIO(raw),encoding='utf-8-sig',keep_default_na=False)
                    df.columns=df.columns.str.strip().str.lower()
                    syms=set(df['symbol'].str.strip().str.upper())-{''}
                    if len(syms)!=count: raise ValueError(f'Expected {count}, received {len(syms)}')

                    return syms
                except Exception as e: print(root,name,str(e)[:100])
            raise RuntimeError('Unavailable or inconsistent list for '+name)
        try:
            group=symbols('niftylargemidcap250',250)
            return {x+'.NS':'Large or Mid' for x in sorted(group)}
        except RuntimeError:
            print('Trying Nifty 100 and Midcap 150 separately')
            large=symbols('nifty100',100)
            mid=symbols('niftymidcap150',150)
            if large & mid: raise ValueError('Overlapping constituent lists')
            return {x+'.NS':('Large' if x in large else 'Mid') for x in sorted(large | mid)}
    us=m=='S&P 500'
    page='List_of_S%26P_500_companies' if us else 'DAX'
    key='Symbol' if us else 'Ticker'
    tables=pd.read_html(io.BytesIO(get('https://en.wikipedia.org/wiki/'+page)))
    table=next(a for a in tables if key in a and len(a)>=(490 if us else 40))
    ticks=table[key].dropna().astype(str).str.replace(r'\[.*?\]','',regex=True).str.strip()
    out={(s.replace('.','-') if us else s.split('.')[0]+'.DE'):'Index proxy' for s in ticks}
    if not ((490<=len(out)<=515) if us else len(out)==40): raise ValueError('Check constituent table')
    return out

def prices(names,interval,period,zone):
    import yfinance as yf
    result={}
    for attempt in range(2):
        todo=[s for s in names if s not in result]
        if not todo: break
        if attempt: time.sleep(3)
        try:
            frame=yf.download(todo,interval=interval,period=period,group_by='ticker',
                auto_adjust=False,threads=4,progress=False,ignore_tz=(interval=='1d'),
                multi_level_index=True,timeout=20)
            for s in todo:
                if s not in frame.columns.levels[0]: continue
                a=frame[s][['Open','High','Low','Close','Volume']].dropna(subset=['High','Low','Close']).sort_index()
                if a.empty: continue
                if a.index.tz is not None: a.index=a.index.tz_convert(zone).tz_localize(None)
                result[s]=a[~a.index.duplicated(keep='last')]
        except Exception as e: print('Download warning',str(e)[:130])
    return result

def uploaded(market,raw):
    target=market
    df=pd.read_csv(io.BytesIO(raw))
    col=next((k for k in df if k.strip().lower() in ('symbol','ticker')),None)
    if col is None: raise ValueError('CSV needs a Symbol or Ticker column')
    def clean(s):
        s=s.strip().upper()
        if market=='Nifty 500': return s.removesuffix('.NS')+'.NS'
        if market=='DAX': return s.split('.')[0]+'.DE'
        return s.replace('.','-')
    data={clean(s):'Uploaded '+target for s in df[col].dropna().astype(str) if s.strip()}
    lo,hi={'Nifty 500':(248,255),'DAX':(40,40),'S&P 500':(490,515)}[market]
    if not lo<=len(data)<=hi: raise ValueError('Unexpected symbol count for '+target)
    return data

def scan(market,tf,require_low,members,progress):
    zone,closing={'S&P 500':('America/New_York',960),'Nifty 500':('Asia/Kolkata',930),'DAX':('Europe/Berlin',1050)}[market]
    names=[s for s,v in members.items() if v!='Excluded']


    now=pd.Timestamp.now(tz=zone).tz_localize(None)
    evidence={}
    rows=[dict(Symbol=s,Size=v,Status='Excluded by size') for s,v in members.items() if v=='Excluded']
    for i in range(0,len(names),25):
        batch=names[i:i+25]
        daily=prices(batch,'1d',{'1mo':'10y','1wk':'5y'}.get(tf,'2y'),zone)
        intra=prices(batch,tf,'1mo',zone) if tf in ('15m','1h') else {}
        for s in batch:
            row=dict(Symbol=s,Size=members[s])
            try:
                if s not in daily: raise ValueError('Daily download failed')
                if tf in ('15m','1h') and s not in intra: raise ValueError('Intraday download failed')
                row.update(evaluate(daily[s],intra.get(s),tf,now,closing,None,True,'Both',require_low))
                evidence[s]=row.pop('Events',[])
                row['Status']='OK'
            except Exception as e: row['Status']=str(e)[:120]
            rows.append(row)
        progress(min(i+25,len(names)),len(names))
        if i+25<len(names): time.sleep(1)
    good=[r for r in rows if r['Status']=='OK']
    if not good:
        raise RuntimeError('No usable prices. '+str(pd.Series([r['Status'] for r in rows]).value_counts().to_dict()))
    latest=max(r['Bar'] for r in good)
    aligned=[r for r in good if r['Bar']==latest]
    filename=market.replace(' ','_')+'_'+tf+('_Low52W_' if require_low else '_Divergence_')+now.strftime('%Y%m%d_%H%M%S')+'.xlsx'
    output=io.BytesIO()
    tables={}
    with pd.ExcelWriter(output,engine='xlsxwriter',engine_kwargs={'options':{'strings_to_formulas':False,'strings_to_urls':False}}) as writer:
        for stage,color in [('Confirmed','#12644E'),('Developing','#95500E')]:
            data=[(r['Symbol'],r['RSI']) for r in aligned if (not require_low or r['AtLow']) and any(e['Stage']==stage for e in evidence[r['Symbol']])]
            frame=pd.DataFrame(data,columns=['Symbol','RSI']).sort_values(['RSI','Symbol']).reset_index(drop=True)
            tables[stage]=frame
            frame.to_excel(writer,sheet_name=stage,index=False)
            ws=writer.sheets[stage]
            ws.set_tab_color(color)
            ws.freeze_panes(1,0)
            ws.set_column('A:A',24)
            ws.set_column('B:B',14,writer.book.add_format({'num_format':'0.00'}))
            ws.write_row(0,0,['Symbol','RSI'],writer.book.add_format({'bg_color':color,'font_color':'white','bold':True}))
            ws.autofilter(0,0,len(frame),1)
    return dict(tables=tables,book=output.getvalue(),filename=filename,latest=latest,
                zone=zone,aligned=len(aligned),total=len(names))
