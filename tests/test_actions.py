from unittest.mock import patch

from brinco.actions import catalog, runner


def test_catalog_has_45_unique_actions():
    names = [a.name for a in catalog.ACTIONS]
    assert len(names) == 45 == len(set(names))
    assert len(catalog.SEARCH_SITES) == 16


def test_system_processes_are_never_closable():
    for name in catalog.CLOSABLE:
        assert catalog.BY_NAME[name].target not in ("explorer.exe", "rundll32.exe")
    assert runner.close("explorador") is False
    assert runner.close("bloquearPantalla") is False
    assert runner.close("youtube") is False


def test_search_url_is_encoded():
    url = runner.build_search_url("google", "tarta & café")
    assert url == "https://www.google.com/search?q=tarta%20%26%20caf%C3%A9"


def test_search_without_query_opens_home():
    assert runner.build_search_url("youtube", "") == "https://www.youtube.com"
    assert runner.build_search_url("clima", "") == "https://www.google.com/search?q=clima%20"


def test_run_unknown_action_does_nothing():
    with patch.object(runner, "_open_target") as opener:
        assert runner.run("formatear_disco") is False
        opener.assert_not_called()


def test_run_program_passes_static_args():
    with patch.object(runner, "_open_target") as opener:
        assert runner.run("papelera") is True
        opener.assert_called_once_with("explorer.exe", ["shell:RecycleBinFolder"])
