import streamlit as st
import scanner
import hashlib

st.set_page_config(page_title='RSI | Divergence scanner',page_icon='📈',layout='wide')
st.markdown("""<style>
.block-container{max-width:1160px;padding-top:3.2rem}
h1{letter-spacing:-.04em;font-weight:700}
.kicker{font:600 12px monospace;letter-spacing:.15em;color:#086851}
div[data-testid="stVerticalBlockBorderWrapper"]{background:white}
</style><div class="kicker">EQUITIES &nbsp; / &nbsp; RSI 14</div>""",unsafe_allow_html=True)
st.title('Bullish divergence scanner')
st.caption('Find lower price lows paired with higher RSI lows across the last 10 completed candles.')

@st.cache_data(ttl=21600,show_spinner=False)
def get_members(market):
    return scanner.universe(market)

markets={'Nifty LargeMidcap 250':'Nifty 500','S&P 500':'S&P 500','DAX 40':'DAX'}
frames={'15 minutes':'15m','1 hour':'1h','Daily':'1d','Weekly':'1wk','Monthly':'1mo'}
with st.container(border=True):
    a,b,c=st.columns([1.4,1,1.2])
    label=a.selectbox('Market',list(markets))
    period=b.selectbox('Timeframe',list(frames),index=2)
    low=c.radio('52-week closing low',['No','Yes'],horizontal=True,
                help='Yes restricts both lists to a new or tied 52-week closing low.')=='Yes'
    with st.expander('Alternative constituent list'):
        file=st.file_uploader('Use a current index CSV with a Symbol or Ticker column',type='csv',key=label)
    run=st.button('Scan market',type='primary',width='stretch')
market,tf=markets[label],frames[period]
raw=file.getvalue() if file is not None else None
key=(market,tf,low,hashlib.sha256(raw).hexdigest() if raw is not None else None)
if run:
    st.session_state.pop('last',None)
    bar=st.progress(0,text='Loading constituents…')
    try:
        members=scanner.uploaded(market,raw) if raw is not None else get_members(market)
        def tick(done,total):
            bar.progress(done/total,text=f'Checked {done} of {total} symbols')
        report=scanner.scan(market,tf,low,members,tick)
        st.session_state.last=(key,report)
    except Exception as exc:
        st.error(f'Scan could not finish. {str(exc)[:220]}')
        st.caption('Retry after a short wait. If the index list is unavailable, upload its current CSV above.')
    finally:
        bar.empty()
last=st.session_state.get('last')
if last and last[0]==key:
    result=last[1]
    a,b=st.columns([3,1])
    a.markdown(f"**{label} · {period}**")
    a.caption(f"Latest bar {result['latest']} · {result['zone']} · {result['aligned']} of {result['total']} aligned")
    b.download_button('Download Excel',result['book'],file_name=result['filename'],
        mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',width='stretch')
    if result['aligned']<result['total']:
        st.warning('Partial coverage. Symbols with missing, stale or insufficient history were excluded.')
    for col,(stage,frame) in zip(st.columns(2),result['tables'].items()):
        with col, st.container(border=True):
            st.subheader(f'{stage} · {len(frame)}')
            st.caption('Both troughs have two later candles.' if stage=='Confirmed' else 'Still forming. These signals can disappear.')
            if frame.empty: st.write('No matches')
            else: st.dataframe(frame,hide_index=True,width='stretch',
                column_config={'RSI':st.column_config.NumberColumn('RSI (14)',format='%.2f')})
elif not run:
    st.info('Choose Scan market to refresh both lists.' if last else 'Choose a market and timeframe, then select Scan market.')
st.caption('Yahoo Finance via yfinance · Prices may be delayed. The latest candle is estimated from regular market hours.')

st.markdown(
    '<div style="text-align:right;font-size:12px;color:#536B65;line-height:1.5;">'
    'Gagan Sodhi/HTW Berlin/ Germany</div>',
    unsafe_allow_html=True,
)
