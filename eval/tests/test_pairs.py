from collections import Counter
from pathlib import Path

import pytest

from embedding_benchmark.pairs import PairFileError, ReviewStatus, parse_rows, read_pairs

HEADER = "id,eneo,english,kiswahili_rasimu,kiswahili_iliyokaguliwa,hali,maoni"
REAL_FILE = Path(__file__).resolve().parent.parent / "benchmark" / "jozi_za_sentensi.csv"


def row(pair_id="p001", status="sawa", reviewed="", english="Data were collected."):
    return {
        "id": pair_id,
        "eneo": "mbinu",
        "english": english,
        "kiswahili_rasimu": "Data zilikusanywa.",
        "kiswahili_iliyokaguliwa": reviewed,
        "hali": status,
    }


def test_approved_pair_uses_draft():
    pair_set = parse_rows([row()])
    assert pair_set.pairs[0].kiswahili == "Data zilikusanywa."
    assert pair_set.is_fully_reviewed


def test_corrected_pair_uses_reviewed_text():
    pair_set = parse_rows([row(status="imerekebishwa", reviewed="Takwimu zilikusanywa.")])
    assert pair_set.pairs[0].kiswahili == "Takwimu zilikusanywa."


def test_rejected_pairs_are_dropped_and_counted():
    pair_set = parse_rows([row("p001"), row("p002", status="ikataliwe")])
    assert [p.pair_id for p in pair_set.pairs] == ["p001"]
    assert pair_set.rejected == 1


def test_pending_pairs_are_kept_but_counted():
    pair_set = parse_rows([row(status="inasubiri")])
    assert pair_set.pending == 1
    assert not pair_set.is_fully_reviewed


def test_status_is_case_and_space_insensitive():
    assert parse_rows([row(status="  Sawa ")]).pairs[0].status is ReviewStatus.APPROVED


def test_unknown_status_names_the_line():
    with pytest.raises(PairFileError, match="line 3"):
        parse_rows([row("p001"), row("p002", status="ok")])


def test_corrected_without_text_is_an_error():
    with pytest.raises(PairFileError, match="kiswahili_iliyokaguliwa"):
        parse_rows([row(status="imerekebishwa")])


def test_duplicate_ids_are_an_error():
    with pytest.raises(PairFileError, match="duplicate"):
        parse_rows([row("p001"), row("p001")])


def test_missing_english_is_an_error():
    with pytest.raises(PairFileError, match="missing"):
        parse_rows([row(english="")])


def test_reads_semicolon_csv_with_bom_and_kiswahili(tmp_path):
    path = tmp_path / "pairs.csv"
    body = HEADER.replace(",", ";") + "\np001;elimu;Proverbs teach.;Methali hufundisha.;;sawa;\n"
    path.write_text(body, encoding="utf-8-sig")
    assert read_pairs(path).pairs[0].kiswahili == "Methali hufundisha."


def test_rejects_non_utf8_file(tmp_path):
    path = tmp_path / "pairs.csv"
    path.write_bytes((HEADER + "\np001,elimu,Caf\xe9,x,,sawa,\n").encode("latin-1"))
    with pytest.raises(PairFileError, match="UTF-8"):
        read_pairs(path)


def test_missing_columns_are_reported(tmp_path):
    path = tmp_path / "pairs.csv"
    path.write_text("id,english\np001,Hello\n", encoding="utf-8")
    with pytest.raises(PairFileError, match="hali"):
        read_pairs(path)


def test_group_and_difficulty_default_when_columns_absent():
    pair = parse_rows([row()]).pairs[0]
    assert (pair.group, pair.difficulty) == ("", "rahisi")


def test_real_pairs_file_is_valid():
    pair_set = read_pairs(REAL_FILE)
    assert len(pair_set.pairs) + pair_set.rejected == 600
    assert len({p.domain for p in pair_set.pairs}) == 10
    groups = Counter(p.group for p in pair_set.pairs if p.group)
    assert len(groups) == 100
    assert set(groups.values()) <= {1, 2, 3, 4, 5}  # rejected pairs may shrink a group
    assert len({p.english for p in pair_set.pairs}) == len(pair_set.pairs)
    assert len({p.kiswahili for p in pair_set.pairs}) == len(pair_set.pairs)
