import json
from src.config import DATA
from src.ingestion.readers import download
from src.utils import digest, write_json, utcnow


def run():
    url = 'https://www.geoboundaries.org/api/current/gbOpen/IND/ADM1/'
    meta = download(url, DATA/'sources/boundaries_metadata.json')
    value = json.loads(meta.read_text())
    if value['boundaryLicense'] != 'Creative Commons Attribution 2.5 India (CC BY 2.5 IN)':
        raise ValueError('Boundary license changed; review before downloading')
    path = download(value['simplifiedGeometryGeoJSON'], DATA/'sources/india_states.geojson')
    geo = json.loads(path.read_text())
    if len(geo['features']) != 36:
        raise ValueError('Unexpected boundary feature count')
    write_json(DATA/'sources/boundaries_manifest.json', {'downloaded_at':utcnow(),
        'sha256':digest(path),'url':value['simplifiedGeometryGeoJSON'],
        'license':value['boundaryLicense'],'attribution':'DataMeet India community; geoBoundaries / William & Mary geoLab'})


if __name__ == '__main__':
    run()
