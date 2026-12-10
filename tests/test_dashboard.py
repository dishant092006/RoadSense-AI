from pathlib import Path
from streamlit.testing.v1 import AppTest


def test_all_pages_and_prediction():
    root=Path(__file__).resolve().parents[1]
    app=AppTest.from_file(str(root/'app/dashboard.py'),default_timeout=60).run()
    assert not app.exception
    for page in app.sidebar.radio[0].options:
        app.sidebar.radio[0].set_value(page).run()
        assert not app.exception, page
        if page == 'Risk Forecasting':
            app.button[0].click().run()
            assert not app.exception
            assert len(app.metric) == 3
