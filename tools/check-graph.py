"""Author's optional standard check, downloads wheels only to a disposable directory."""
from pathlib import Path
import subprocess
import os
import sys
import tempfile
import runpy
import re

BASE = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix='qh-rdf-check-') as sandbox:
    subprocess.run([sys.executable, '-B', '-m', 'pip', 'install', '--disable-pip-version-check',
                    '--no-cache-dir', '--only-binary=:all:', '--no-compile',
                    '--index-url', 'https://pypi.org/simple', '--retries', '1', '--timeout', '12',
                    '--target', sandbox, 'pyshacl==0.30.1', 'rdflib==7.2.1'], check=True)
    sys.path.insert(0,sandbox)
    runpy.run_path(str(BASE/'labs'/'graph.py'),run_name='__main__')
    from rdflib import Graph
    g = Graph().parse(BASE/'ontology/example.ttl',format='turtle')
    for q in re.findall(r'~~~sparql\n(.*?)~~~',(BASE/'chapters'/'07.md').read_text(encoding='utf-8'), re.S):
        print('SPARQL',list(g.query(q)))
