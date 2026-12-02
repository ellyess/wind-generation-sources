import datetime as dt
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker

from wgs.catalogue import SOURCES_DIR, check_entry, load_catalogue, load_schema, parse_entry

TODAY = dt.date(2026, 11, 6)
VALIDATOR = Draft202012Validator(load_schema(), format_checker=FormatChecker())

MINIMAL = """\
id: no-example-source
name: Example source
publisher: Example publisher
countries: [NO, ON]
level: farm
technology: onshore
measure: metered-energy
resolution: hourly
coverage:
  start: 2015
  update: daily
capacity: included
coordinates: none
conventions:
  timezone: UTC
  timestamp: period-start
  unit: MW
  value: period-mean
  evidence: https://example.org/docs
access:
  method: api
  url: https://example.org/
  key_required: false
licence:
  name: Example licence
  redistribution: unclear
  verified: false
status: active
last_checked: 2026-11-01
"""


def check(text: str, name: str = "no-example-source.yaml") -> list[str]:
    return [p.message for p in check_entry(Path(name), parse_entry(text), VALIDATOR, TODAY)]


def test_minimal_entry_is_valid():
    assert check(MINIMAL) == []


def test_conventions_are_required():
    text = MINIMAL.replace(MINIMAL[MINIMAL.index("conventions:"):MINIMAL.index("access:")], "")
    assert any("conventions" in m for m in check(text))


def test_timezone_must_be_utc_an_offset_or_an_iana_zone():
    for good in ("UTC", "UTC+01:00", "Europe/Madrid", "America/Argentina/Buenos_Aires",
                 "not-applicable"):
        assert check(MINIMAL.replace("timezone: UTC", f"timezone: {good}")) == []
    for bad in ("CET", "local", "GMT+1"):
        assert check(MINIMAL.replace("timezone: UTC", f"timezone: {bad}"))


def test_norway_is_a_country_code_not_false():
    # YAML 1.1 reads NO and ON as booleans; the loader must not.
    assert parse_entry(MINIMAL)["countries"] == ["NO", "ON"]
    assert parse_entry("a: false\nb: true\n") == {"a": False, "b": True}


def test_dates_stay_strings():
    assert parse_entry(MINIMAL)["last_checked"] == "2026-11-01"


def test_redistribution_cannot_be_allowed_before_the_licence_is_read():
    text = MINIMAL.replace("redistribution: unclear", "redistribution: allowed")
    assert any("verified" in m for m in check(text))


def test_verified_licence_needs_a_url():
    text = MINIMAL.replace("verified: false", "verified: true")
    assert any("no url" in m for m in check(text))


def test_id_must_match_file_name():
    assert any("does not match" in m for m in check(MINIMAL, "other-name.yaml"))


def test_coverage_end_before_start_is_refused():
    text = MINIMAL.replace("  start: 2015\n", "  start: 2015\n  end: 2010\n")
    assert any("before start" in m for m in check(text))


def test_discontinued_needs_an_end():
    text = MINIMAL.replace("status: active", "status: discontinued")
    assert any("coverage end" in m for m in check(text))


def test_fixed_release_needs_an_end():
    text = MINIMAL.replace("status: active", "status: fixed-release")
    assert any("coverage end" in m for m in check(text))


def test_future_check_date_is_refused():
    assert any("future" in m for m in check(MINIMAL.replace("2026-11-01", "2027-01-01")))


def test_stale_entry_is_a_warning_not_an_error():
    problems = check_entry(Path("no-example-source.yaml"),
                           parse_entry(MINIMAL.replace("2026-11-01", "2024-01-01")),
                           VALIDATOR, TODAY)
    assert problems and not any(p.fatal for p in problems)


def test_trap_without_evidence_is_refused():
    text = MINIMAL + "traps:\n  - summary: Something goes wrong here.\n"
    assert check(text)


@pytest.mark.parametrize("bad", ["countries: [no]", "countries: [NOR]", "countries: []"])
def test_country_codes_are_two_upper_case_letters(bad):
    assert check(MINIMAL.replace("countries: [NO, ON]", bad))


def test_every_published_entry_is_valid():
    entries, problems = load_catalogue(SOURCES_DIR)
    fatal = [str(p) for p in problems if p.fatal]
    assert fatal == []
    assert len(entries) >= 15


def test_active_open_ended_source_without_update_is_warned():
    text = MINIMAL.replace("  update: daily\n", "")
    found = check_entry(Path("no-example-source.yaml"), parse_entry(text), VALIDATOR, TODAY)
    assert [p.fatal for p in found] == [False] and "coverage.update" in found[0].message


def test_correction_dated_after_last_checked_is_warned():
    note = "notes: Corrected 2026-11-03, after a re-read.\n"
    text = MINIMAL.replace("last_checked: 2026-11-01\n", note + "last_checked: 2026-11-01\n")
    found = check_entry(Path("no-example-source.yaml"), parse_entry(text), VALIDATOR, TODAY)
    assert [p.fatal for p in found] == [False] and "2026-11-03" in found[0].message


TRAP = ("traps:\n  - summary: Something goes wrong here.\n"
        "    detail: Found by a pass; not yet reviewed by a person.\n"
        "    evidence: https://example.org/x\n")


def test_unreviewed_trap_in_a_reviewed_entry_must_say_so():
    assert any("trap 1" in m for m in check(MINIMAL + TRAP))
    assert check(MINIMAL + TRAP + "    reviewed: false\n") == []


def test_unreviewed_conventions_in_a_reviewed_entry_must_say_so():
    text = MINIMAL.replace("  evidence: https://example.org/docs\n",
                           "  evidence: https://example.org/docs\n"
                           "  note: Read by a pass; not yet reviewed.\n")
    assert any("conventions" in m for m in check(text))
    fixed = text.replace("not yet reviewed.\n", "not yet reviewed.\n  reviewed: false\n")
    assert check(fixed) == []


def test_part_review_flag_in_an_unreviewed_entry_is_only_a_warning():
    text = MINIMAL + TRAP + "    reviewed: false\nreviewed: false\n"
    found = check_entry(Path("no-example-source.yaml"), parse_entry(text), VALIDATOR, TODAY)
    assert found and all(not p.fatal for p in found)


def test_observed_time_zone_only_when_the_publisher_states_none():
    observed = "  observed:\n    timezone: Europe/Oslo\n    evidence: https://example.org/data\n"
    text = MINIMAL.replace("  evidence: https://example.org/docs\n",
                           "  evidence: https://example.org/docs\n" + observed)
    assert any("observed" in m for m in check(text))
    assert check(text.replace("  timezone: UTC\n", "  timezone: unknown\n")) == []


def test_licence_read_date_needs_a_verified_licence_read_before_last_checked():
    read = "  verified: false\n  read: 2026-10-30\n"
    assert any("not verified" in m for m in check(MINIMAL.replace("  verified: false\n", read)))
    ok = MINIMAL.replace("  verified: false\n",
                         "  url: https://example.org/terms\n  verified: true\n  read: 2026-10-30\n")
    assert check(ok) == []
    later = ok.replace("read: 2026-10-30", "read: 2026-11-02")
    assert any("after last_checked" in m for m in check(later))


def test_coordinates_cannot_be_none_when_units_are_placed_from_the_publisher(tmp_path):
    from wgs.catalogue import coordinate_problems
    (tmp_path / "no-example-source.csv").write_text(
        "entry,unit_id,location_source\nno-example-source,A,publisher\n", encoding="utf-8")
    entry = parse_entry(MINIMAL)
    assert coordinate_problems([entry], tmp_path)
    entry["coordinates"] = "separate-dataset"
    assert coordinate_problems([entry], tmp_path) == []
