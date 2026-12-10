"""Run: python -m streamlit run app/dashboard.py"""
import json
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.config import DATA, MODELS, REPORTS
from src.database import read_warehouse
from src.prediction.service import champion, forecast
from src.preprocessing.validation import standardize_state

st.set_page_config(page_title='RoadSense AI | Indian road safety', page_icon='🛣️', layout='wide')
st.markdown('''<style>
 .block-container {max-width:1480px;padding-top:4.5rem;padding-bottom:3rem;}
 [data-testid="stSidebar"] {border-right:1px solid #dbe5ec;}
 [data-testid="stMetric"] {background:white;border:1px solid #dbe5ec;border-radius:12px;padding:18px 20px;}
 [data-testid="stMetricLabel"] {color:#496178;}
 [data-testid="stMetricValue"] {color:#102a43;font-size:2rem;}
 h1 {font-weight:750;letter-spacing:-1.2px;} h2,h3 {letter-spacing:-.4px;}
 .eyebrow {color:#087f78;font-weight:700;letter-spacing:2px;font-size:13px;}
 .hero {padding:24px 28px;background:#112c45;color:white;border-radius:16px;margin-bottom:24px;border-left:5px solid #eea64b;}
 .hero h2 {color:white;margin:0;} .hero p {color:#d8e6ee;margin-bottom:0;}
 .source {font-size:13px;color:#526b7e;padding-top:18px;border-top:1px solid #dbe5ec;}
 </style>''', unsafe_allow_html=True)

PAGES = ['Overview Dashboard', 'Indian Road Accident Analytics', 'Geographical Risk Analysis',
         'Risk Forecasting', 'Historical Trend Analysis', 'Model Performance Comparison',
         'Explainable AI', 'Dataset Explorer', 'Road Safety Recommendations', 'About the Project']
COLORS = ['#087f78', '#e6a045', '#426a9c', '#bd5661']


def chart(fig):
    fig.update_layout(font=dict(family='Arial', color='#172b43', size=14),
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=8, r=12, t=35, b=15), colorway=COLORS,
        legend=dict(orientation='h', y=-.18))
    st.plotly_chart(fig, width='stretch', config={'displaylogo': False})


def load_json(path):
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else None


def map_figure(frame, metric):
    path = DATA / 'sources/india_states.geojson'
    if not path.exists():
        st.info('Boundary file unavailable. Run python -m pipelines.boundaries.')
        return
    boundaries = load_json(path)
    for feature in boundaries['features']:
        feature['properties']['state'] = standardize_state(feature['properties']['shapeName'])
    matched = set(f['properties']['state'] for f in boundaries['features'])
    excluded = frame[~frame.state.isin(matched)].state.tolist()
    plot = frame[frame.state.isin(matched)]
    fig = px.choropleth_map(plot, geojson=boundaries, locations='state', featureidkey='properties.state',
        color=metric, hover_name='state', hover_data=['accidents', 'fatalities', 'injuries'],
        map_style='white-bg', center={'lat':23.5,'lon':82}, zoom=3.1,
        color_continuous_scale=['#d9f0ec', '#65b5a9', '#087f78', '#123f52'])
    fig.update_traces(marker_line_color='white', marker_line_width=.5)
    fig.update_layout(height=550, coloraxis_colorbar=dict(title=metric.replace('_', ' ').title(), thickness=12))
    chart(fig)
    st.caption('Area totals, not accident locations. Boundaries: DataMeet India community / geoBoundaries; CC BY 2.5 IN. Metadata reference year: 2011; build: 2026. Not a legal boundary authority.')
    if excluded:
        st.caption('Unmatched historical reporting regions omitted from map: ' + ', '.join(excluded))


with st.sidebar:
    st.markdown('### 🛣️ RoadSense AI')
    st.caption('INDIAN ROAD SAFETY OBSERVATORY')
    page = st.radio('Workspace', PAGES, label_visibility='collapsed')
    st.divider()
    st.caption('VERIFIED HISTORICAL DATA')
    st.markdown('**MoRTH · PIB**  \nAnnual reporting, 2018–2022')
    st.caption('2024 report discovered but download blocked. No synthetic fallback data.')

try:
    df = read_warehouse()
except Exception:
    st.title('RoadSense AI')
    st.error('Validated data is unavailable. Run `python -m pipelines.etl` from the project root.')
    st.stop()

st.markdown('<div class="eyebrow">ROAD SAFETY / INDIA</div>', unsafe_allow_html=True)
st.title(page)
st.caption('Explore reported accident burden. Understand the evidence before interpreting risk.')
with st.sidebar:
    year = st.selectbox('Observation year', sorted(df.year.unique().tolist(), reverse=True))
    selected = st.multiselect('Reporting regions', sorted(df.state.unique().tolist()), placeholder='All reporting regions')
    st.caption('Empty selection includes all regions. Forecasting uses its own eligible-state selector.')
history = df[df.state.isin(selected)] if selected else df
current = history[history.year == year]
if current.empty:
    st.warning('No observations match these filters. Historical reporting boundaries vary by year.')
    st.stop()
evaluation = load_json(REPORTS / 'model_evaluation.json')

if page == 'Overview Dashboard':
    st.markdown(f'<div class="hero"><h2>Safer roads begin with better evidence.</h2><p>{year} · {len(current)} reporting regions · Official annual aggregates</p></div>', unsafe_allow_html=True)
    cards = st.columns(4)
    for col, metric, label in zip(cards[:3], ['accidents', 'fatalities', 'injuries'], ['Reported accidents', 'Lives lost', 'People injured']):
        col.metric(label, f'{current[metric].sum():,}')
    ratio = current.fatalities.sum() / current.accidents.sum() * 100 if current.accidents.sum() else 0
    cards[3].metric('Deaths per 100 accidents', f'{ratio:.1f}')
    left, right = st.columns([1.25, 1])
    with left:
        st.subheader('Where the reported burden is greatest')
        top = current.nlargest(10, 'accidents').sort_values('accidents')
        chart(px.bar(top, x='accidents', y='state', orientation='h', color_discrete_sequence=COLORS, labels={'state':'', 'accidents':'Reported accidents'}))
    with right:
        st.subheader('The historical picture')
        totals = history.groupby('year')[['accidents', 'fatalities', 'injuries']].sum().reset_index()
        chart(px.line(totals, x='year', y=['accidents', 'fatalities'], markers=True))
        st.info('Annual counts measure burden. They do not account for population, vehicle use, travel distance, or underreporting.')
    st.subheader('Evidence at a glance')
    st.dataframe(current[['state','accidents','fatalities','injuries']].sort_values('accidents', ascending=False), hide_index=True, width='stretch', height=250)

elif page == 'Indian Road Accident Analytics':
    metric = st.selectbox('Measure', ['accidents', 'fatalities', 'injuries', 'fatalities_per_100_accidents'])
    chart(px.bar(current.sort_values(metric, ascending=False), x='state', y=metric, color_discrete_sequence=COLORS))
    a,b = st.columns(2)
    with a:
        st.subheader('Accidents and fatalities')
        chart(px.scatter(current, x='accidents', y='fatalities', size='injuries', hover_name='state', color_discrete_sequence=COLORS))
    with b:
        st.subheader('Correlation across reporting regions')
        chart(px.imshow(current[['accidents','fatalities','injuries']].corr(), text_auto='.2f', color_continuous_scale='Teal'))
    st.caption('Correlation is confounded by regional size and reporting. It does not identify causes.')
    st.info('Vehicle, road category, weather, cause and individual severity breakdowns are absent from this ingested table. No such fields are inferred.')

elif page == 'Geographical Risk Analysis':
    st.info('This map shows regional burden, not precise hotspots or individual accident risk. District-level records and crash coordinates are unavailable.')
    metric = st.selectbox('Map measure', ['accidents', 'fatalities', 'injuries', 'fatalities_per_100_accidents'])
    map_figure(current, metric)
    st.dataframe(current.nlargest(10, metric)[['state',metric]], hide_index=True, width='stretch')

elif page == 'Risk Forecasting':
    st.warning('Historical one-year forecast only. The current dataset ends in 2022; this estimates 2023 and must not be presented as a live forecast.')
    try:
        _, metadata = champion()
    except (OSError, ValueError) as exc:
        st.info(str(exc))
        st.stop()
    with st.form('forecast'):
        state = st.selectbox('State or Union Territory', metadata['eligible_states'])
        st.caption('Boundary-changing regions are excluded from this small forecasting study.')
        submitted = st.form_submit_button('Estimate annual accident count', type='primary')
    if submitted:
        result = forecast(state)
        st.subheader(f"{result['state']} · {result['year']}")
        a,b,c = st.columns(3)
        a.metric('Estimated accidents', f"{result['predicted_accidents']:,.0f}")
        b.metric('Prior observed count', f"{result['previous_accidents']:,}")
        c.metric('Exploratory error band', f"{result['lower_exploratory']:,.0f}–{result['upper_exploratory']:,.0f}")
        st.caption(result['uncertainty_note'])
        series = df[df.state == state]
        fig = go.Figure(go.Scatter(x=series.year,y=series.accidents,mode='lines+markers',name='Observed',line_color=COLORS[0]))
        fig.add_trace(go.Scatter(x=[result['year']],y=[result['predicted_accidents']],mode='markers',name='Historical forecast',
            marker=dict(size=13,color=COLORS[1]),error_y=dict(type='data',symmetric=False,
                array=[result['upper_exploratory']-result['predicted_accidents']],arrayminus=[result['predicted_accidents']-result['lower_exploratory']])))
        chart(fig)
        st.download_button('Download forecast CSV', pd.DataFrame([result]).to_csv(index=False), 'roadsense_forecast.csv', 'text/csv')

elif page == 'Historical Trend Analysis':
    metric = st.selectbox('Trend measure', ['accidents', 'fatalities', 'injuries'])
    totals = history.groupby('year')[metric].sum().reset_index()
    chart(px.line(totals, x='year', y=metric, markers=True, color_discrete_sequence=COLORS))
    totals['change_percent'] = totals[metric].pct_change()*100
    st.dataframe(totals, hide_index=True, width='stretch')
    chart(px.line(history, x='year', y=metric, color='state', hover_name='state'))
    st.info('The 2020–2021 pandemic period is a structural disruption. Monthly, seasonal and hourly patterns cannot be derived from these annual totals. Reporting changes also affect some UT comparisons.')

elif page == 'Model Performance Comparison':
    if not evaluation:
        st.info('Train models to generate actual evaluation results.')
    else:
        st.subheader('Temporal validation, measured results')
        st.caption('Candidates are ranked by expanding-window CV MAE. Only the selected candidate is scored on the final test year.')
        comparison = pd.DataFrame([{'model': k, 'cv_mae':v['cv_mae']} for k,v in evaluation['models'].items()]).sort_values('cv_mae')
        chart(px.bar(comparison, x='cv_mae',y='model', orientation='h',color_discrete_sequence=COLORS))
        a,b,c = st.columns(3)
        a.metric('Selected candidate',evaluation['selected_model'])
        b.metric(f"Test {evaluation['test_year']} MAE",f"{evaluation['test_metrics']['mae']:,.1f}")
        c.metric('Persistence test MAE',f"{evaluation['persistence_test_metrics']['mae']:,.1f}")
        st.dataframe(comparison,hide_index=True,width='stretch')
        st.write('Acceptance gate:', evaluation['promotion_gate'])
        st.caption('A passing gate does not replace the serving model automatically. The latest candidate and deployed model can differ.')
        st.json({k:evaluation[k] for k in ['validation_years','test_year','training_rows_for_evaluation','test_rows','test_metrics','test_error_band_coverage']})

elif page == 'Explainable AI':
    st.subheader('What the forecasting model uses')
    st.write('Only the reporting-region name and its previous annual accident count enter the model. Current-year deaths and injuries are excluded.')
    if evaluation:
        importance = pd.DataFrame(evaluation['permutation_importance'])
        chart(px.bar(importance,x='feature',y='mae_increase',error_y='std',color_discrete_sequence=COLORS))
        st.caption('Held-out permutation importance: increase in MAE after shuffling a feature, 10 repeats. Correlated features and the small panel limit interpretation; these are associations, not causes.')
        if evaluation['selected_model'] == 'Persistence':
            st.info('The selected model is transparent: next-year count equals the previous count. The state identifier does not change its estimate.')
    st.warning('No individual severity labels were available. SHAP values for an accident-severity classifier would be misleading here.')

elif page == 'Dataset Explorer':
    st.subheader('Trace every number to its source')
    st.dataframe(current,hide_index=True,width='stretch')
    st.download_button('Export filtered observations', current.to_csv(index=False),'roadsense_observations.csv','text/csv')
    st.markdown('[Official PIB release and annexures](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2042509)')
    st.json(load_json(DATA/'sources/ingestion_manifest.json'))
    st.info('No missing count is imputed. Ladakh is included in Jammu and Kashmir through 2020; Daman and Diu is included in the merged territory from 2020. These reporting differences are explicit in the region names.')

elif page == 'Road Safety Recommendations':
    st.subheader('Turn regional burden into questions for local review')
    leader = current.nlargest(1,'fatalities').iloc[0]
    st.write(f"Within your selection, {leader.state} reports the largest fatality count ({leader.fatalities:,}) in {year}. This supports prioritizing a local evidence review; it does not establish the highest individual travel risk.")
    for title,body in [
        ('Education','Review locally documented road-user needs before choosing awareness campaigns.'),
        ('Engineering','Request verified crash-location records and commission road safety audits before identifying black spots.'),
        ('Enforcement','Use locally recorded violation patterns to evaluate interventions. Aggregate counts cannot identify the cause of a crash.'),
        ('Emergency care','Review response-time and trauma-care coverage data alongside verified accident locations.')]:
        with st.container(border=True):
            st.markdown(f'**{title}**')
            st.write(body)
    st.caption('Organized around the MoRTH 4E framework described in PIB release 2042509. These are investigation priorities, not causal findings or personalized safety advice.')

else:
    st.markdown('''### Intelligent Indian Road Accident Analytics and Severity Prediction System Using Data Science, Machine Learning and MLOps

**Implemented prediction task:** historical state-level accident count forecasting. Severity classification remains unavailable without suitable verified accident-level labels.

RoadSense AI combines a reproducible ETL pipeline, a constrained analytical warehouse, temporal model evaluation, an API, and an evidence-led dashboard. It runs locally with SQLite or with PostgreSQL in Docker.

The reference project by **TannushreeVaishnav and contributors** was audited at commit `4d78b402af7bd4584803c1ee759a28bde03f3d0a`. No reuse license was found. This application is an independent implementation; no upstream code, datasets, or models are bundled.

The 2024 MoRTH report was discovered during research on 7 December 2026. Direct downloads timed out and the mirror returned HTTP 403. The working dataset is the verified 2018–2022 PIB release, not the latest published reporting year.
''')
    st.markdown('[Reference repository](https://github.com/TannushreeVaishnav/Traffic-Accident-Severity-Analytics-and-Prediction) · [geoBoundaries metadata](https://www.geoboundaries.org/api/current/gbOpen/IND/ADM1/)')

st.markdown('<div class="source">Source: Ministry of Road Transport & Highways via Press Information Bureau, release 2042509 (7 August 2024). Historical annual aggregates · No synthetic accident records.</div>', unsafe_allow_html=True)
