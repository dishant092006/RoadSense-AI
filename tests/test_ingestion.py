import json
import pandas as pd
import pytest
from src.ingestion.readers import read_table, download, read_api


@pytest.mark.parametrize('suffix',['.csv','.xlsx','.json'])
def test_table_formats(tmp_path,suffix):
    # Deliberately small unit fixture, never used as application data.
    expected=pd.DataFrame({'state':['Kerala'],'year':[2022],'accidents':[43910]})
    path=tmp_path/('table'+suffix)
    if suffix=='.csv': expected.to_csv(path,index=False)
    elif suffix=='.xlsx': expected.to_excel(path,index=False)
    else: path.write_text(expected.to_json(orient='records'))
    pd.testing.assert_frame_equal(read_table(path),expected)


def test_api_adapter_and_cache(tmp_path,monkeypatch):
    import src.ingestion.readers as readers
    path=tmp_path/'response.json'
    path.write_text(json.dumps({'records':[{'state':'Kerala','year':2022}]}))
    def no_network():
        raise AssertionError('Cached source should not contact network')
    monkeypatch.setattr(readers,'session',no_network)
    assert download('https://example.invalid',path)==path
    assert read_api('https://example.invalid',path).iloc[0].state=='Kerala'


def test_unknown_format_rejected(tmp_path):
    with pytest.raises(ValueError,match='Unsupported'):
        read_table(tmp_path/'table.exe')
