from pathlib import Path
import nbformat
from nbclient import NotebookClient

root=Path(__file__).resolve().parents[1]
path=root/'notebooks/01_verified_indian_traffic_eda.ipynb'
notebook=nbformat.read(path,as_version=4)
NotebookClient(notebook,timeout=180,kernel_name='roadsense',resources={'metadata':{'path':str(root)}}).execute()
nbformat.write(notebook,path)
print('Executed and saved all notebook cells.')
