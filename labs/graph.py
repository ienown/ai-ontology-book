"""第七章选做。只读随书 TTL，运行 SPARQL 和 SHACL，需要 rdflib、pyshacl。"""
from pathlib import Path

try:
    from rdflib import Graph, Namespace
    from pyshacl import validate
except ImportError:
    raise SystemExit("缺少图谱实验组件。请先按第七章选做步骤安装 pyshacl、rdflib，或直接使用离线互动。")

DIR = Path(__file__).resolve().parents[1] / 'ontology'
SH = Namespace("http://www.w3.org/ns/shacl#")
UP = """
PREFIX ex: <https://example.org/qh/>
SELECT DISTINCT ?site ?section
WHERE {
  VALUES ?section { ex:S01 ex:S02 }
  ?site a ex:Counter .
  ?site ex:onSection ?section .
  ?section ex:direction "上行" .
}
"""
STATIONS = """
PREFIX ex: <https://example.org/qh/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT DISTINCT ?site WHERE { ?site a/rdfs:subClassOf* ex:Station . }
ORDER BY ?site
"""


def short(v):
    return str(v).rsplit("/", 1)[-1].rsplit("#", 1)[-1]


def inspect(file):
    data = Graph().parse(DIR / file, format="turtle")
    rules = Graph().parse(DIR / "shapes.ttl", format="turtle")
    print(file, "共", len(data), "条显式三元组")
    sites = [short(r[0]) for r in data.query(STATIONS)]
    print("站点", "、".join(sites))
    pairs = [(short(s), short(seg)) for s, seg in data.query(UP)]
    print("上行交调站与路段", pairs or "无匹配")
    ok, report, _ = validate(data_graph=data, shacl_graph=rules, inference='none')
    problems = sorted((short(report.value(r, SH.focusNode)), short(report.value(r, SH.resultPath)),
                       short(report.value(r, SH.sourceConstraintComponent)))
                      for r in report.objects(None, SH.result))
    print("SHACL", "通过" if ok else f"发现 {len(problems)} 处问题")
    for obj, prop, rule in problems:
        print(f"  {obj} 的 {prop} 违反 {rule}")
    return ok, problems, pairs, sites


if __name__ == "__main__":
    valid = inspect('example.ttl')
    invalid = inspect('invalid.ttl')
    assert valid == (True, [], [('D01', 'S01')], ['D01','T01','W01'])
    assert not invalid[0] and not invalid[2]
    assert invalid[1] == [('D01', 'onSection', 'ClassConstraintComponent'),
                          ('S01', 'direction', 'MinCountConstraintComponent'),
                          ('S02', 'direction', 'InConstraintComponent')]
    print("两个样例与教材预期一致。")
