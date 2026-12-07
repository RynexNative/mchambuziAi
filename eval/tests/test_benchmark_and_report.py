import json

import numpy as np

from embedding_benchmark.__main__ import main
from embedding_benchmark.benchmark import evaluate_model
from embedding_benchmark.embedders import ModelInfo
from embedding_benchmark.pairs import ReviewStatus, SentencePair
from embedding_benchmark.report import DatasetInfo, RunReport, to_json, to_markdown

PAIRS = tuple(
    SentencePair(f"p{i}", domain, en, sw, ReviewStatus.APPROVED, group, kind)
    for i, (domain, group, kind, en, sw) in enumerate(
        [
            ("elimu", "", "rahisi", "Teachers lack materials.", "Walimu hawana vifaa."),
            ("afya", "k1", "msingi", "Malaria affects children.", "Malaria huathiri watoto."),
            ("afya", "k1", "walengwa", "Malaria affects adults.", "Malaria huathiri watu wazima."),
        ]
    )
)


class FakeEmbedder:
    """Maps each sentence to a one-hot vector; `confuse` swaps two Kiswahili sentences."""

    def __init__(self, confuse: bool = False) -> None:
        self.confuse = confuse

    @property
    def info(self) -> ModelInfo:
        return ModelInfo(name="fake/model", revision="abc123", dimension=3, load_seconds=0.0)

    def encode(self, texts):
        order = {p.english: i for i, p in enumerate(PAIRS)} | {
            p.kiswahili: i for i, p in enumerate(PAIRS)
        }
        if self.confuse:
            order[PAIRS[1].kiswahili], order[PAIRS[2].kiswahili] = 2, 1
        return np.eye(3)[[order[t] for t in texts]]


def report_for(result, pending=0):
    dataset = DatasetInfo("eval/x.csv", "f" * 64, 3, 0, pending)
    return RunReport("2026-12-06T00:00:00Z", "cpu", dataset, (result,))


def test_perfect_model_has_no_misses():
    result = evaluate_model(FakeEmbedder(), PAIRS)
    assert result.metrics.en_to_sw.recall_at_1 == 1.0
    assert result.misses == ()
    assert result.recall_at_1_by_domain == {"afya": 1.0, "elimu": 1.0}


def test_confused_model_reports_misses_by_domain():
    result = evaluate_model(FakeEmbedder(confuse=True), PAIRS)
    assert {(m.pair_id, m.predicted_pair_id) for m in result.misses} == {("p1", "p2"), ("p2", "p1")}
    assert result.recall_at_1_by_domain == {"afya": 0.0, "elimu": 1.0}
    assert result.recall_at_1_by_difficulty == {"msingi": 0.0, "rahisi": 1.0, "walengwa": 0.0}
    assert all(m.same_group for m in result.misses)
    assert "2 confused a sentence with a near-identical one" in to_markdown(report_for(result))


def test_json_report_round_trips_and_keeps_kiswahili():
    data = json.loads(to_json(report_for(evaluate_model(FakeEmbedder(), PAIRS))))
    assert data["results"][0]["model"]["revision"] == "abc123"
    assert data["provisional"] is False
    assert "Malaria huathiri watoto." not in to_json(
        report_for(evaluate_model(FakeEmbedder(), PAIRS))
    )
    confused = to_json(report_for(evaluate_model(FakeEmbedder(confuse=True), PAIRS)))
    assert "Malaria huathiri watu wazima." in confused


def test_markdown_flags_provisional_runs():
    result = evaluate_model(FakeEmbedder(), PAIRS)
    assert "PROVISIONAL" in to_markdown(report_for(result, pending=3))
    assert "PROVISIONAL" not in to_markdown(report_for(result))
    assert "`fake/model`" in to_markdown(report_for(result))


def test_cli_refuses_unreviewed_pairs(tmp_path, capsys):
    path = tmp_path / "pairs.csv"
    path.write_text(
        "id,eneo,english,kiswahili_rasimu,kiswahili_iliyokaguliwa,hali,maoni\n"
        "p1,elimu,Hello.,Habari.,,inasubiri,\np2,elimu,Bye.,Kwaheri.,,sawa,\n",
        encoding="utf-8",
    )
    assert main(["--model", "x/y", "--pairs", str(path), "--out-dir", str(tmp_path)]) == 2
    assert "inasubiri" in capsys.readouterr().err


def test_cli_reports_bad_file(tmp_path, capsys):
    path = tmp_path / "pairs.csv"
    path.write_text("id,english\n", encoding="utf-8")
    assert main(["--model", "x/y", "--pairs", str(path)]) == 2
    assert "missing columns" in capsys.readouterr().err
