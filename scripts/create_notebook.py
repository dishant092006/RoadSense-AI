"""Build a maintainable notebook from actual data; execute separately for evidence."""
from pathlib import Path
import nbformat as nbf

ROOT=Path(__file__).resolve().parents[1]
nb=nbf.v4.new_notebook()
cells=[
('markdown', '''# RoadSense AI: verified Indian accident analytics

This study uses Ministry of Road Transport & Highways statistics published by PIB on 7 August 2024 (release 2042509). The unit is a reporting region in a calendar year, **not a crash**. The ingested period is 2018–2022. The more recent 2024 report was discovered but could not be downloaded in this execution environment.

Questions: How does reported burden vary by region and year? Can a small annual panel beat a persistence forecast? We make no causal claims and do not infer individual severity from aggregate deaths.

Source: https://www.pib.gov.in/PressReleasePage.aspx?PRID=2042509
Reuse policy: https://www.pib.gov.in/ContentPage.aspx?lang=2&menuid=630&reg=48
'''),
('code', '''from pathlib import Path
import sys, json
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px
ROOT=Path.cwd()
if not (ROOT/'src').exists(): ROOT=ROOT.parent
sys.path.insert(0,str(ROOT))
from src.features.annual import supervised
from src.preprocessing.validation import validate
df=validate(pd.read_csv(ROOT/'data/processed/state_year.csv'))
sns.set_theme(style='whitegrid',palette=['#087f78','#e6a045','#426a9c'])
(ROOT/'reports/figures').mkdir(exist_ok=True)
df.head()'''),
('markdown', '''## Provenance and quality

The ETL validates all fifteen national totals (five years × three measures) against the published annexures. Exact duplicate rows are removed; conflicting keys and missing, negative, fractional or nonfinite counts fail validation. Missing reporting units are never inserted as zero. Genuine high-burden regions are retained, even when an IQR rule flags them as outliers.'''),
('code', '''manifest=json.loads((ROOT/'data/sources/ingestion_manifest.json').read_text())
print('Rows:',len(df),'SHA-256:',manifest['processed_sha256'])
print('Eligible forecasting regions:',df[df.forecast_eligible].state.nunique())
display(df.isna().sum().to_frame('missing'))
annual=df.groupby('year')[['accidents','fatalities','injuries']].sum()
display(annual)
assert int(annual.loc[2022,'accidents'])==461312'''),
('markdown', '''## Year-wise patterns

Annual totals show a fall in 2020 and a subsequent rebound. COVID-era mobility changes are a plausible contextual factor, but this dataset does not measure exposure or permit causal attribution. A calendar-year trend is not a monthly or seasonal analysis.'''),
('code', '''fig,ax=plt.subplots(figsize=(10,4.5))
annual.plot(marker='o',ax=ax)
ax.set(title='Reported road accident burden in India, 2018–2022',ylabel='Count',xlabel='Year',xticks=annual.index)
fig.tight_layout()
fig.savefig(ROOT/'reports/figures/annual_trends.png',dpi=160)
plt.show()
display(annual.pct_change().mul(100).round(2).rename(columns=lambda c:c+'_change_pct'))'''),
('markdown', '''## Regional burden, fatalities and injuries

Compare absolute counts separately from the ratio of deaths to accidents. A ratio can exceed 100 because one crash can kill multiple people. Neither measure is a population- or distance-adjusted risk rate. Large states and differences in reporting can dominate absolute counts.'''),
('code', '''latest=df[df.year==df.year.max()]
fig,axes=plt.subplots(1,2,figsize=(13,5))
top=latest.nlargest(10,'accidents').sort_values('accidents')
axes[0].barh(top.state,top.accidents,color='#087f78')
axes[0].set(title='Top 10 regions by reported accidents (2022)',xlabel='Accidents')
sns.scatterplot(data=latest,x='accidents',y='fatalities',size='injuries',sizes=(30,300),ax=axes[1],legend=False)
axes[1].set(title='Aggregate counts; no causal inference')
fig.tight_layout()
fig.savefig(ROOT/'reports/figures/regional_burden.png',dpi=160)
plt.show()
display(latest.nlargest(10,'fatalities')[['state','accidents','fatalities','injuries','fatalities_per_100_accidents']])'''),
('code', '''fig,ax=plt.subplots(figsize=(6,4))
sns.heatmap(latest[['accidents','fatalities','injuries']].corr(),annot=True,cmap='crest',vmin=-1,vmax=1,ax=ax)
ax.set_title('Across-region correlation, 2022')
fig.tight_layout()
fig.savefig(ROOT/'reports/figures/correlation.png',dpi=160)
plt.show()'''),
('markdown', '''## Geographic interpretation

The dashboard joins validated region names to DataMeet/geoBoundaries state polygons. It renders area totals without crash markers. Historical composite regions that do not match current polygons are omitted with an explanation. Jammu and Kashmir includes Ladakh through 2020; the DNH/DD reporting series changes in 2020. All affected regions are excluded from this first forecasting study. We do not manufacture district statistics or coordinates.'''),
('code', '''display(df[~df.forecast_eligible][['state','year','accidents']])
panel=supervised(df)
display(panel.groupby('year').size().to_frame('forecast_examples'))
assert (panel.year-panel.lag_year).eq(1).all()'''),
('markdown', '''## Model design and temporal evaluation

Inputs are state and previous-year accident count. No current-year outcome is used. Expanding-window validation trains on 2019 to predict 2020, then on 2019–2020 to predict 2021. Hyperparameters are selected only by mean validation MAE. The selected candidate is evaluated once on 2022 after fitting through 2021. Its serving artifact is then refitted on all labeled years through 2022.

Persistence is compared with ordinary least squares, two ridge penalties, two random forest leaf-size settings and gradient boosting. This short panel does not justify seasonal ARIMA, Prophet, or a large boosting search. Rows from the same year never occur on opposite sides of a temporal split.'''),
('code', '''report=json.loads((ROOT/'reports/model_evaluation.json').read_text())
comparison=pd.DataFrame([{'model':name,'cv_mae':result['cv_mae']} for name,result in report['models'].items()]).sort_values('cv_mae')
display(comparison)
print('Selected:',report['selected_model'])
print('Held-out metrics:',report['test_metrics'])
print('Persistence held-out metrics:',report['persistence_test_metrics'])
fig,ax=plt.subplots(figsize=(10,4))
ax.barh(comparison.model,comparison.cv_mae,color='#087f78')
ax.set(xlabel='Validation MAE (accidents per region-year)',title='Measured model comparison')
fig.tight_layout()
fig.savefig(ROOT/'reports/figures/model_comparison.png',dpi=160)
plt.show()'''),
('markdown', '''## Error analysis and explainability

The observed winner is the persistence baseline. Complex models do not automatically improve a small, disrupted dataset. Permutation importance measures the held-out MAE change when an input is shuffled, with ten repeats. It describes model dependence, not causation. The illustrative error band uses the 80th percentile of pooled validation absolute errors divided by prior counts. It is not a calibrated probability interval.'''),
('code', '''pred=pd.read_csv(ROOT/'reports/test_predictions.csv')
pred['absolute_error']=(pred.accidents-pred.prediction).abs()
display(pred.nlargest(10,'absolute_error'))
display(pd.DataFrame(report['permutation_importance']))
print('Observed held-out error-band coverage:',report['test_error_band_coverage'])
print('Validation residual band fraction:',report['error_band_fraction'])'''),
('markdown', '''## Conclusions and limitations

The project demonstrates reproducible public-data analytics, temporal evaluation and guarded model lifecycle management. It does not demonstrate a high-accuracy accident severity classifier. The observed annual count model should be treated as an educational baseline.

Missing dimensions: individual severity, district, timestamp, coordinates, weather, road surface, vehicle type and crash cause. No monthly pattern, hotspot or causal risk factor can be inferred. Priorities are obtaining the latest accessible official annual series, reconciling reporting revisions, adding verified exposure denominators and acquiring legally reusable accident-level labels for a separate severity task.

See `DATASET_SOURCES.md`, `docs/MODEL_CARD.md`, `reports/model_evaluation.json` and `docs/INDUSTRIAL_TRAINING_REPORT.md` for detailed provenance and design decisions.''')]
nb.cells=[nbf.v4.new_markdown_cell(content) if kind=='markdown' else nbf.v4.new_code_cell(content) for kind,content in cells]
nb.metadata={'kernelspec':{'display_name':'RoadSense Python','language':'python','name':'roadsense'},
             'language_info':{'name':'python','version':'3.13'}}
(ROOT/'notebooks').mkdir(exist_ok=True)
nbf.write(nb,ROOT/'notebooks/01_verified_indian_traffic_eda.ipynb')
print('Created notebook; execute to produce real outputs.')
