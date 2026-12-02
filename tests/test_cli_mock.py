import json
from pathlib import Path
from typing import Any
from urllib.parse import quote

import httpx
import pytest
from rich.text import Text
from typer.testing import CliRunner

from lymcp import api
from lymcp import cli
from tests.fixtures import load_json_fixture

runner = CliRunner()
MEET_ID = "委員會-11-5-20-18"
SECTION_ID = f"{MEET_ID}|3|4"
SPEECH_ID = "1154904_00004-0141"


class StubRequest:
    def __init__(self, response: dict[str, Any]) -> None:
        self.response = response

    async def do(self) -> dict[str, Any]:
        return self.response


def recording_request(calls: list[dict[str, Any]], response: dict[str, Any] | None = None) -> type[StubRequest]:
    class RecordingRequest(StubRequest):
        def __init__(self, **kwargs: Any) -> None:
            calls.append(kwargs)
            super().__init__({"ok": True} if response is None else response)

    return RecordingRequest


def test_root_help_lists_agent_friendly_command_groups() -> None:
    result = runner.invoke(cli.app, ["--help"])

    assert result.exit_code == 0
    assert "bills" in result.stdout
    assert "laws" in result.stdout
    assert "meets" in result.stdout
    assert "legislators" in result.stdout
    assert "meet-sections" in result.stdout
    assert "speeches" in result.stdout
    assert "votes" in result.stdout


def test_command_inventory_matches_mcp_tool_coverage() -> None:
    assert len(set(cli.COMMAND_INVENTORY)) == len(cli.COMMAND_INVENTORY) == 52
    assert {
        ("stat",),
        ("bills", "list"),
        ("ivods", "speeches"),
        ("law-versions", "contents"),
        ("meets", "ivods"),
        ("meets", "meet-sections"),
        ("meets", "speeches"),
        ("meet-sections", "get"),
        ("meet-sections", "list"),
        ("meet-sections", "meets"),
        ("meet-sections", "speeches"),
        ("speeches", "get"),
        ("speeches", "list"),
        ("speeches", "meets"),
        ("votes", "list"),
        ("votes", "get"),
        ("votes", "meets"),
    }.issubset(cli.COMMAND_INVENTORY)


@pytest.mark.parametrize(
    ("command", "help_text"),
    [
        (["ivods", "speeches"], ["--ivod-id-query", "--fields"]),
        (["meet-sections", "speeches"], [f"'{SECTION_ID}'", "--order", "141,143"]),
        (
            ["votes", "meets"],
            ["--has-ai-transcript", "--no-ai-transcript", "--has-gazette-speeches", "--no-gazette-speeches"],
        ),
        (["interpellations", "list"], ["--meeting-code", "any publication", "--meeting-number", "first publication"]),
    ],
)
def test_command_help_describes_new_options(command: list[str], help_text: list[str]) -> None:
    result = runner.invoke(cli.app, [*command, "--help"], env={"COLUMNS": "160"})

    assert result.exit_code == 0
    stdout = Text.from_ansi(result.stdout).plain
    for text in help_text:
        assert text in stdout


def test_stat_outputs_fixture_json(monkeypatch: Any) -> None:
    expected_response = load_json_fixture("stat.json")

    monkeypatch.setattr(cli.api, "GetStatRequest", lambda: StubRequest(expected_response))

    result = runner.invoke(cli.app, ["stat"])

    assert result.exit_code == 0
    assert json.loads(result.stdout) == expected_response


def test_list_bills_passes_filters_and_fields(monkeypatch: Any) -> None:
    expected_response = load_json_fixture("bills_list.json")
    calls: list[dict[str, Any]] = []

    class StubListBillRequest(StubRequest):
        def __init__(self, **kwargs: Any) -> None:
            calls.append(kwargs)
            super().__init__(expected_response)

    monkeypatch.setattr(cli.api, "ListBillRequest", StubListBillRequest)

    result = runner.invoke(
        cli.app,
        [
            "bills",
            "list",
            "--term",
            "11",
            "--bill-type",
            "法律案",
            "--proposal-unit-or-member",
            "王世堅",
            "--fields",
            "議案編號,案由",
            "--limit",
            "1",
        ],
    )

    assert result.exit_code == 0
    assert json.loads(result.stdout) == expected_response
    assert calls == [
        {
            "term": 11,
            "session": None,
            "bill_flow_status": None,
            "bill_type": "法律案",
            "proposer": None,
            "co_proposer": None,
            "law_number": None,
            "bill_status": None,
            "meeting_code": None,
            "proposal_source": None,
            "bill_number": None,
            "proposal_number": None,
            "reference_number": None,
            "article_number": None,
            "proposal_date": None,
            "page": 1,
            "limit": 1,
            "output_fields": ["議案編號", "案由"],
            "proposal_unit_or_member": "王世堅",
        }
    ]


def test_nested_bill_and_gazette_filters_reach_requests(monkeypatch: Any) -> None:
    cases = [
        (
            [
                "bills",
                "meets",
                "202110213410000",
                "--meeting-code",
                "院會-11-2-6",
                "--member",
                "陳秀寳",
                "--committee-code",
                "23",
                "--meet-id",
                "2024102368",
                "--related-bill-no",
                "202110071090000",
                "--law-number",
                "01177",
                "--fields",
                "會議代碼",
            ],
            "GetBillMeetsRequest",
            {
                "meeting_code": "院會-11-2-6",
                "member": "陳秀寳",
                "committee_code": 23,
                "meet_id": "2024102368",
                "related_bill_no": "202110071090000",
                "law_number": "01177",
                "output_fields": ["會議代碼"],
            },
        ),
        (
            ["laws", "bills", "09200015", "--proposal-unit-or-member", "民進黨團"],
            "GetLawBillsRequest",
            {"proposal_unit_or_member": "民進黨團"},
        ),
        (
            ["legislators", "propose-bills", "11", "韓國瑜", "--proposal-unit-or-member", "民進黨團"],
            "GetLegislatorProposeBillsRequest",
            {"proposal_unit_or_member": "民進黨團"},
        ),
        (
            ["legislators", "cosign-bills", "11", "韓國瑜", "--proposal-unit-or-member", "民進黨團"],
            "GetLegislatorCosignBillsRequest",
            {"proposal_unit_or_member": "民進黨團"},
        ),
        (
            ["meets", "bills", "院會-11-2-3", "--proposal-unit-or-member", "民進黨團"],
            "GetMeetBillsRequest",
            {"proposal_unit_or_member": "民進黨團"},
        ),
        (
            [
                "gazettes",
                "agendas",
                "1137701",
                "--gazette-number",
                "1137702",
                "--issue",
                "77",
                "--booklet",
                "1",
            ],
            "GetGazetteAgendasRequest",
            {"gazette_number": "1137702", "issue": 77, "booklet": 1},
        ),
        (
            ["gazette-agendas", "list", "--issue", "77", "--booklet", "1"],
            "ListGazetteAgendasRequest",
            {"issue": 77, "booklet": 1},
        ),
    ]

    for command, request_class_name, expected in cases:
        calls: list[dict[str, Any]] = []

        monkeypatch.setattr(cli.api, request_class_name, recording_request(calls))
        result = runner.invoke(cli.app, command)

        assert result.exit_code == 0, result.output
        assert len(calls) == 1
        for key, value in expected.items():
            assert calls[0][key] == value


def test_contract_aligned_cli_parameters(monkeypatch: Any) -> None:
    cases = [
        (
            ["committees", "list", "--committee-type", "1", "--comt-cd", "15"],
            "ListCommitteesRequest",
            {"committee_type": 1, "comt_cd": 15},
        ),
        (
            ["committees", "meets", "16", "--committee-code", "23"],
            "GetCommitteeMeetsRequest",
            {"committee_code": 23},
        ),
        (
            ["legislators", "interpellations", "11", "韓國瑜", "--term-query", "10"],
            "GetLegislatorInterpellationsRequest",
            {"term": 11, "term_query": 10},
        ),
    ]

    for command, request_class_name, expected in cases:
        calls: list[dict[str, Any]] = []
        monkeypatch.setattr(cli.api, request_class_name, recording_request(calls))

        result = runner.invoke(cli.app, command)

        assert result.exit_code == 0, result.output
        assert len(calls) == 1
        for key, value in expected.items():
            assert calls[0][key] == value

    related_help = runner.invoke(cli.app, ["bills", "related", "--help"])
    assert related_help.exit_code == 0
    assert "--page" not in related_help.stdout
    assert "--limit" not in related_help.stdout


def test_vote_commands_pass_filters_and_identifiers(monkeypatch: Any) -> None:
    cases = [
        (
            ["votes", "list", "--term", "11", "--voting-member", "黃國昌", "--fields", "表決代碼"],
            "ListVotesRequest",
            {"term": 11, "voting_member": "黃國昌", "output_fields": ["表決代碼"]},
        ),
        (
            ["votes", "get", "1141921_00002_591"],
            "GetVoteRequest",
            {"vote_id": "1141921_00002_591"},
        ),
        (
            ["votes", "meets", "1141921_00002_591", "--term", "11", "--session", "2"],
            "GetVoteMeetsRequest",
            {"vote_id": "1141921_00002_591", "term": 11, "session": 2},
        ),
    ]

    for command, request_class_name, expected in cases:
        calls: list[dict[str, Any]] = []

        monkeypatch.setattr(cli.api, request_class_name, recording_request(calls))
        result = runner.invoke(cli.app, command)

        assert result.exit_code == 0, result.output
        assert len(calls) == 1
        for key, value in expected.items():
            assert calls[0][key] == value


@pytest.mark.parametrize(
    ("command", "request_name", "path_values"),
    [
        (["speeches", "list"], "ListSpeechesRequest", {}),
        (["meets", "speeches", MEET_ID], "GetMeetSpeechesRequest", {"meet_id": MEET_ID}),
        (["meet-sections", "speeches", SECTION_ID], "GetMeetSectionSpeechesRequest", {"section_id": SECTION_ID}),
        (["ivods", "speeches", "17856"], "GetIvodSpeechesRequest", {"ivod_id": "17856"}),
    ],
)
def test_speech_lists_forward_filters_and_output_json(
    monkeypatch: pytest.MonkeyPatch, command: list[str], request_name: str, path_values: dict[str, str]
) -> None:
    ivod_filter = "ivod_id_query" if "ivod_id" in path_values else "ivod_id"
    response = load_json_fixture("speeches_list.json")
    calls: list[dict[str, Any]] = []
    monkeypatch.setattr(api, request_name, recording_request(calls, response))

    result = runner.invoke(
        cli.app,
        [
            *command,
            "--meeting-code",
            MEET_ID,
            "--document-id",
            "1154904_00004",
            "--order",
            "0",
            "--block-type",
            "發言",
            "--speaker",
            "林德福",
            "--speaker-role",
            "委員",
            "--speaker-original",
            "林委員德福",
            "--time-source",
            "gazette-clock",
            f"--{ivod_filter.replace('_', '-')}",
            "17857",
            "--page",
            "2",
            "--limit",
            "1",
            "--fields",
            "發言編號, 影片",
        ],
    )

    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout) == response
    assert len(calls) == 1
    expected = {
        **path_values,
        "meeting_code": MEET_ID,
        "document_id": "1154904_00004",
        "order": 0,
        "block_type": api.SpeechBlockType.SPEECH,
        "speaker": "林德福",
        "speaker_role": api.SpeakerRole.LEGISLATOR,
        "speaker_original": "林委員德福",
        "time_source": api.SpeechTimeSource.GAZETTE_CLOCK,
        ivod_filter: 17857,
        "page": 2,
        "limit": 1,
        "output_fields": ["發言編號", "影片"],
    }
    assert {key: calls[0][key] for key in expected} == expected


def test_section_speech_range_sends_a_bare_query_token(monkeypatch: pytest.MonkeyPatch) -> None:
    response = load_json_fixture("speeches_list.json")
    requests: list[httpx.Request] = []

    def respond(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=response)

    async_client = httpx.AsyncClient
    monkeypatch.setattr(api.httpx, "AsyncClient", lambda **kwargs: async_client(transport=httpx.MockTransport(respond)))

    result = runner.invoke(
        cli.app,
        ["meet-sections", "speeches", SECTION_ID, "--order", "141,143", "--limit", "2", "--fields", "順序"],
    )

    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout) == response
    (request,) = requests
    assert request.method == "GET"
    raw_path, _, query = request.url.raw_path.partition(b"?")
    assert raw_path.decode() == f"/v2/meet_sections/{quote(SECTION_ID, safe='')}/speeches"
    assert set(query.decode().split("&")) == {
        "page=1",
        "limit=2",
        f"output_fields={quote('順序')}",
        f"{quote('順序')}:141,143",
    }


@pytest.mark.parametrize("order", ["invalid", "143,141", "-1", "141,143,145"])
def test_speech_list_rejects_invalid_order_before_api_call(monkeypatch: pytest.MonkeyPatch, order: str) -> None:
    calls: list[dict[str, Any]] = []
    monkeypatch.setattr(api, "ListSpeechesRequest", recording_request(calls))

    result = runner.invoke(cli.app, ["speeches", "list", "--order", order])

    assert result.exit_code == 2
    stderr = Text.from_ansi(result.stderr).plain
    assert "--order" in stderr
    assert "inclusive range" in stderr
    assert calls == []


@pytest.mark.parametrize(
    ("command", "request_name"),
    [
        (["meet-sections", "list"], "ListMeetSectionsRequest"),
        (["meets", "meet-sections", MEET_ID], "GetMeetSectionsRequest"),
    ],
)
def test_section_lists_forward_filters_and_output_json(
    monkeypatch: pytest.MonkeyPatch, command: list[str], request_name: str
) -> None:
    response = load_json_fixture("meet_sections_list.json")
    calls: list[dict[str, Any]] = []
    monkeypatch.setattr(api, request_name, recording_request(calls, response))

    result = runner.invoke(
        cli.app,
        [
            *command,
            "--meeting-code",
            MEET_ID,
            "--splitter",
            "委員會預算審查",
            "--unit-order",
            "3",
            "--section-type",
            "person",
            "--speaker",
            "林委員德福",
            "--limit",
            "1",
            "--fields",
            "段落編號",
        ],
    )

    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout) == response
    assert len(calls) == 1
    assert calls[0].get("meet_id") == (MEET_ID if command[0] == "meets" else None)
    expected = {
        "meeting_code": MEET_ID,
        "splitter": api.MeetingSplitter.COMMITTEE_BUDGET_REVIEW,
        "unit_order": 3,
        "section_type": api.SectionType.PERSON,
        "speaker": "林委員德福",
        "limit": 1,
        "output_fields": ["段落編號"],
    }
    assert {key: calls[0][key] for key in expected} == expected


@pytest.mark.parametrize(
    ("command", "request_name", "path_values"),
    [
        (["meet-sections", "get", SECTION_ID], "GetMeetSectionRequest", {"section_id": SECTION_ID}),
        (["speeches", "get", SPEECH_ID], "GetSpeechRequest", {"speech_id": SPEECH_ID}),
        (["interpellations", "get", "11-1-1"], "GetInterpellationRequest", {"interpellation_id": "11-1-1"}),
        (["interpellations", "get", "11-1-1-1"], "GetInterpellationRequest", {"interpellation_id": "11-1-1-1"}),
    ],
)
def test_gazette_and_interpellation_detail_commands_preserve_string_ids(
    monkeypatch: pytest.MonkeyPatch, command: list[str], request_name: str, path_values: dict[str, str]
) -> None:
    response = {"data": path_values}
    calls: list[dict[str, Any]] = []
    monkeypatch.setattr(api, request_name, recording_request(calls, response))

    result = runner.invoke(cli.app, command)

    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout) == response
    assert calls == [path_values]


@pytest.mark.parametrize(
    ("command", "request_name"),
    [
        (["meets", "list"], "ListMeetsRequest"),
        (["bills", "meets", "202110213410000"], "GetBillMeetsRequest"),
        (["committees", "meets", "20"], "GetCommitteeMeetsRequest"),
        (["legislators", "meets", "11", "林德福"], "GetLegislatorMeetsRequest"),
        (["votes", "meets", "1141921_00002_591"], "GetVoteMeetsRequest"),
        (["speeches", "meets", SPEECH_ID], "GetSpeechMeetsRequest"),
        (["meet-sections", "meets", SECTION_ID], "GetMeetSectionMeetsRequest"),
    ],
)
@pytest.mark.parametrize(
    ("flags", "has_ai_transcript", "has_gazette_speeches"),
    [
        ([], None, None),
        (["--has-ai-transcript", "--no-gazette-speeches"], True, False),
        (["--no-ai-transcript", "--has-gazette-speeches"], False, True),
    ],
)
def test_meeting_filters_preserve_omitted_and_explicit_boolean_values(
    monkeypatch: pytest.MonkeyPatch,
    command: list[str],
    request_name: str,
    flags: list[str],
    has_ai_transcript: bool | None,
    has_gazette_speeches: bool | None,
) -> None:
    calls: list[dict[str, Any]] = []
    monkeypatch.setattr(api, request_name, recording_request(calls))

    result = runner.invoke(
        cli.app,
        [
            *command,
            "--meeting-code",
            MEET_ID,
            "--meeting-attribute",
            "預算審查",
            "--agency",
            "內政部",
            "--data-splitter",
            "委員會預算審查",
            "--fields",
            "會議代碼",
            *flags,
        ],
    )

    assert result.exit_code == 0, result.output
    assert len(calls) == 1
    if command[0] == "speeches":
        assert calls[0]["speech_id"] == SPEECH_ID
    if command[0] == "meet-sections":
        assert calls[0]["section_id"] == SECTION_ID
    expected = {
        "meeting_code": MEET_ID,
        "meeting_attribute": "預算審查",
        "agency": "內政部",
        "data_splitter": api.MeetingSplitter.COMMITTEE_BUDGET_REVIEW,
        "output_fields": ["會議代碼"],
    }
    assert {key: calls[0][key] for key in expected} == expected
    assert calls[0]["has_ai_transcript"] is has_ai_transcript
    assert calls[0]["has_gazette_speeches"] is has_gazette_speeches


@pytest.mark.parametrize(
    ("command", "request_name"),
    [
        (["interpellations", "list"], "ListInterpellationsRequest"),
        (["legislators", "interpellations", "11", "林德福"], "GetLegislatorInterpellationsRequest"),
        (["meets", "interpellations", "院會-11-1-1"], "GetMeetInterpellationsRequest"),
    ],
)
def test_interpellation_lists_keep_meeting_code_and_number_separate(
    monkeypatch: pytest.MonkeyPatch, command: list[str], request_name: str
) -> None:
    calls: list[dict[str, Any]] = []
    monkeypatch.setattr(api, request_name, recording_request(calls))

    result = runner.invoke(cli.app, [*command, "--meeting-code", "院會-11-1-3", "--meeting-number", "1"])

    assert result.exit_code == 0, result.output
    assert len(calls) == 1
    assert calls[0]["meeting_code"] == "院會-11-1-3"
    assert calls[0]["meeting_number"] == 1


def test_get_bill_outputs_compact_json(monkeypatch: Any) -> None:
    expected_response = load_json_fixture("bill_detail.json")

    def stub_get_bill_request(**kwargs: Any) -> StubRequest:
        return StubRequest({"kwargs": kwargs, **expected_response})

    monkeypatch.setattr(cli.api, "GetBillRequest", stub_get_bill_request)

    result = runner.invoke(cli.app, ["--compact", "bills", "get", "202110213410000"])

    assert result.exit_code == 0
    assert "\n" not in result.stdout.strip()
    assert json.loads(result.stdout)["kwargs"] == {"bill_no": "202110213410000"}


def test_output_writes_successful_json_to_file(monkeypatch: Any, tmp_path: Path) -> None:
    output_path = tmp_path / "stat.json"
    expected_response = load_json_fixture("stat.json")

    monkeypatch.setattr(cli.api, "GetStatRequest", lambda: StubRequest(expected_response))

    result = runner.invoke(cli.app, ["--output", str(output_path), "stat"])

    assert result.exit_code == 0
    assert result.stdout == ""
    assert json.loads(output_path.read_text(encoding="utf-8")) == expected_response


@pytest.mark.parametrize(
    ("command", "request_name", "upstream_path"),
    [
        (["bills", "get"], "GetBillRequest", "/bills/invalid"),
        (["speeches", "get"], "GetSpeechRequest", "/speeches/invalid"),
        (["meet-sections", "get"], "GetMeetSectionRequest", "/meet_sections/invalid"),
    ],
)
def test_api_error_outputs_json_to_stderr(
    monkeypatch: pytest.MonkeyPatch, command: list[str], request_name: str, upstream_path: str
) -> None:
    class StubErrorRequest:
        async def do(self) -> dict[str, Any]:
            raise api.LymcpApiError(
                "http_status",
                "Upstream API returned HTTP 404",
                url=f"{api.BASE_URL}{upstream_path}",
                status_code=404,
                response_excerpt="not found",
            )

    monkeypatch.setattr(api, request_name, lambda **kwargs: StubErrorRequest())

    result = runner.invoke(cli.app, [*command, "invalid"])

    assert result.exit_code == 1
    assert result.stdout == ""
    payload = json.loads(result.stderr)
    assert payload["ok"] is False
    assert payload["error"]["type"] == "http_status"
    assert payload["error"]["status_code"] == 404


def test_required_argument_failure_exits_before_api_call() -> None:
    result = runner.invoke(cli.app, ["bills", "get"])

    assert result.exit_code != 0
    assert "Missing argument" in result.stderr
