"""Optional Airflow 3 DAG. Candidate retraining never promotes a model."""
from datetime import datetime, timedelta, timezone
import json
import os
import subprocess
from pathlib import Path
from airflow.sdk import DAG, task


def run_module(module, *arguments):
    executable = os.getenv('ROADSENSE_PYTHON', '/opt/roadsense-venv/bin/python')
    root = os.getenv('ROADSENSE_ROOT', '/opt/roadsense')
    subprocess.run([executable,'-m',module,*arguments],cwd=root,check=True,timeout=1800)


with DAG('roadsense_verified_pipeline', start_date=datetime(2026,12,7,tzinfo=timezone.utc),
         schedule='@monthly',catchup=False,max_active_runs=1,
         default_args={'retries':2,'retry_delay':timedelta(minutes=5)},
         tags=['roadsense','historical-data']) as dag:
    @task
    def ingest():
        run_module('pipelines.etl','--refresh')

    @task
    def monitor():
        run_module('src.monitoring.drift')

    @task
    def retrain_candidate():
        root = Path(os.getenv('ROADSENSE_ROOT','/opt/roadsense'))
        report = json.loads((root/'reports/monitoring.json').read_text())
        if os.getenv('RETRAIN_ENABLED','false').lower() == 'true' and report['retraining_suggested']:
            run_module('src.training.train')
        else:
            print('No candidate retraining requested by configuration and drift policy.')

    ingest() >> monitor() >> retrain_candidate()
