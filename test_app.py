from unittest.mock import patch
import io,zipfile
import pandas as pd
import numpy as np
from streamlit.testing.v1 import AppTest
import scanner

def test_app():
    end=pd.Timestamp.now(tz='Asia/Kolkata').tz_localize(None).normalize()-pd.Timedelta(days=1)
    idx=pd.bdate_range(end=end,periods=480)
    for seed in range(5000):
        c=200+np.random.default_rng(seed).normal(size=len(idx)).cumsum()
        df=pd.DataFrame(dict(Open=c,Volume=100.,Close=c,High=c+1,Low=c-1),index=idx)
        if len({e['Stage'] for e in scanner.divergence(df.Low,scanner.rsi(df.Close),'Both')['Events']})==2 and c[-1]>min(c[-220:]): break
    with patch('scanner.universe',return_value={'DEMO.NS':'Large'}),patch('scanner.prices',return_value={'DEMO.NS':df}):
        at=AppTest.from_file('app.py',default_timeout=20).run()
        at.button[0].click().run()
        assert not at.exception and not at.error and len(at.dataframe)==2
        result=at.session_state['last'][1]
        with zipfile.ZipFile(io.BytesIO(result['book'])) as z:
            xml=z.read('xl/workbook.xml')
            assert xml.count(b'<sheet ')==2 and b'Confirmed' in xml and b'Developing' in xml
        at.radio[0].set_value('Yes').run()
        assert not at.dataframe
        at.button[0].click().run()
        assert not at.exception and not at.error and not at.dataframe
        assert all(f.empty for f in at.session_state['last'][1]['tables'].values())
if __name__=='__main__':
    test_app()
    print('Passed')
