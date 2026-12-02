import json
import sys
from enum import StrEnum
from typing import Any

import pytest
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import CallToolResult
from mcp.types import TextContent

from lymcp import api
from lymcp import server
from tests.fixtures import load_json_fixture

SAMPLE_RESPONSE = {"ok": True}
MEET_ID = "委員會-11-5-20-18"
SECTION_ID = f"{MEET_ID}|3|4"
SPEECH_ID = "1154904_00004-0141"
DOCUMENT_ID = "1154904_00004"
MEETING_FILTERS = {
    "meeting_attribute": "預算審查",
    "agency": "內政部",
    "data_splitter": api.MeetingSplitter.COMMITTEE_BUDGET_REVIEW,
    "has_ai_transcript": False,
    "has_gazette_speeches": True,
}


LIST_CONTRACT_CASES = [
    ("list_bills", "ListBillRequest", "bills_list.json", "bills"),
    ("list_gazettes", "ListGazettesRequest", "gazettes_list.json", "gazettes"),
    ("list_laws", "ListLawsRequest", "laws_list.json", "laws"),
    ("list_legislators", "ListLegislatorsRequest", "legislators_list.json", "legislators"),
    ("list_meets", "ListMeetsRequest", "meets_list.json", "meets"),
    ("list_votes", "ListVotesRequest", "votes_list.json", "votes"),
]


DETAIL_ERROR_CASES = [
    (
        "get_bill",
        "GetBillRequest",
        {"bill_no": "invalid_bill_number"},
        f"{api.BASE_URL}/bills/invalid_bill_number",
    ),
    (
        "get_law_version",
        "GetLawVersionRequest",
        {"law_version_id": "invalid_law_version"},
        f"{api.BASE_URL}/law_versions/invalid_law_version",
    ),
    (
        "get_vote",
        "GetVoteRequest",
        {"vote_id": "invalid_vote"},
        f"{api.BASE_URL}/votes/invalid_vote",
    ),
    (
        "get_speech",
        "GetSpeechRequest",
        {"speech_id": "invalid_speech"},
        f"{api.BASE_URL}/speeches/invalid_speech",
    ),
    (
        "get_meet_section",
        "GetMeetSectionRequest",
        {"section_id": "missing|3|4"},
        f"{api.BASE_URL}/meet_sections/missing%7C3%7C4",
    ),
    (
        "get_meet_section_speeches",
        "GetMeetSectionSpeechesRequest",
        {"section_id": "missing|3|4"},
        f"{api.BASE_URL}/meet_sections/missing%7C3%7C4/speeches",
    ),
]


SPEECH_SECTION_TOOL_CASES = [
    (
        "list_speeches",
        "ListSpeechesRequest",
        {
            "order": 0,
            "speaker": "林德福",
            "speaker_original": "林委員德福",
            "block_type": api.SpeechBlockType.SPEECH,
            "speaker_role": api.SpeakerRole.LEGISLATOR,
            "time_source": api.SpeechTimeSource.GAZETTE_CLOCK,
            "ivod_id": 17856,
            "page": 2,
            "limit": 2,
            "output_fields": ["發言編號", "影片.秒數"],
        },
        "speeches_list.json",
        None,
    ),
    ("get_speech", "GetSpeechRequest", {"speech_id": SPEECH_ID}, "speeches_list.json", "speeches"),
    (
        "get_speech_meets",
        "GetSpeechMeetsRequest",
        {"speech_id": SPEECH_ID, "meet_id": "2024102368", **MEETING_FILTERS},
        "meets_list.json",
        None,
    ),
    (
        "list_meet_sections",
        "ListMeetSectionsRequest",
        {
            "splitter": api.MeetingSplitter.COMMITTEE_BUDGET_REVIEW,
            "section_type": api.SectionType.PERSON,
            "speaker": "林委員德福",
            "limit": 1,
        },
        "meet_sections_list.json",
        None,
    ),
    (
        "get_meet_section",
        "GetMeetSectionRequest",
        {"section_id": SECTION_ID},
        "meet_sections_list.json",
        "meet_sections",
    ),
    (
        "get_meet_section_meets",
        "GetMeetSectionMeetsRequest",
        {"section_id": SECTION_ID, "meeting_code": MEET_ID, **MEETING_FILTERS},
        "meets_list.json",
        None,
    ),
    (
        "get_meet_section_speeches",
        "GetMeetSectionSpeechesRequest",
        {"section_id": SECTION_ID, "document_id": DOCUMENT_ID, "order": "141,213", "limit": 2},
        "speeches_list.json",
        None,
    ),
    (
        "get_meet_speeches",
        "GetMeetSpeechesRequest",
        {"meet_id": MEET_ID, "meeting_code": MEET_ID, "document_id": DOCUMENT_ID, "order": 141},
        "speeches_list.json",
        None,
    ),
    (
        "get_meet_sections",
        "GetMeetSectionsRequest",
        {"meet_id": MEET_ID, "meeting_code": MEET_ID, "unit_type": "qa", "unit_order": 3},
        "meet_sections_list.json",
        None,
    ),
    (
        "get_ivod_speeches",
        "GetIvodSpeechesRequest",
        {"ivod_id": "17856", "ivod_id_query": 17856, "time_source": api.SpeechTimeSource.GAZETTE_CLOCK},
        "speeches_list.json",
        None,
    ),
]


TOOL_RESPONSE_CASES = [
    ("get_bill_related_bills", "GetBillRelatedBillsRequest", {"bill_no": "202110213410000"}),
    (
        "get_bill_meets",
        "GetBillMeetsRequest",
        {
            "bill_no": "202110213410000",
            "term": 11,
            "meeting_code": "院會-11-2-6",
            "member": "陳秀寳",
            "committee_code": 23,
            "meet_id": "2024102368",
            "related_bill_no": "202110071090000",
            "law_number": "01177",
            "limit": 1,
            "output_fields": ["會議代碼"],
            **MEETING_FILTERS,
        },
    ),
    ("get_bill_doc_html", "GetBillDocHtmlRequest", {"bill_no": "202110213410000"}),
    ("list_committees", "ListCommitteesRequest", {"committee_type": 1, "comt_cd": 15, "limit": 1}),
    ("get_committee", "GetCommitteeRequest", {"comt_cd": "16"}),
    (
        "get_committee_meets",
        "GetCommitteeMeetsRequest",
        {"comt_cd": "16", "term": 11, "committee_code": 23, "limit": 1, **MEETING_FILTERS},
    ),
    ("list_gazettes", "ListGazettesRequest", {"limit": 1}),
    ("get_gazette", "GetGazetteRequest", {"gazette_id": "1137701"}),
    (
        "get_gazette_agendas",
        "GetGazetteAgendasRequest",
        {
            "gazette_id": "1137701",
            "gazette_number": "1137702",
            "issue": 77,
            "booklet": 1,
            "term": 11,
            "limit": 1,
        },
    ),
    (
        "list_gazette_agendas",
        "ListGazetteAgendasRequest",
        {"issue": 77, "booklet": 1, "term": 11, "limit": 1},
    ),
    ("get_gazette_agenda", "GetGazetteAgendaRequest", {"gazette_agenda_id": "1137701_00001"}),
    (
        "list_interpellations",
        "ListInterpellationsRequest",
        {"interpellation_member": "羅智強", "meeting_number": 1, "meeting_code": "院會-11-1-2", "limit": 1},
    ),
    ("get_interpellation", "GetInterpellationRequest", {"interpellation_id": "11-1-1"}),
    ("get_interpellation", "GetInterpellationRequest", {"interpellation_id": "11-1-1-1"}),
    (
        "get_legislator_interpellations",
        "GetLegislatorInterpellationsRequest",
        {"term": 11, "name": "韓國瑜", "term_query": 10, "meeting_number": 1, "limit": 1},
    ),
    ("list_ivods", "ListIvodsRequest", {"term": 11, "video_type": "Clip", "limit": 1}),
    ("get_ivod", "GetIvodRequest", {"ivod_id": "156045"}),
    ("get_meet_ivods", "GetMeetIvodsRequest", {"meet_id": "院會-11-2-3", "term": 11, "limit": 1}),
    ("list_laws", "ListLawsRequest", {"limit": 1}),
    ("get_law", "GetLawRequest", {"law_id": "09200015"}),
    ("get_law_progress", "GetLawProgressRequest", {"law_id": "09200015"}),
    (
        "get_law_bills",
        "GetLawBillsRequest",
        {"law_id": "09200015", "term": 11, "proposal_unit_or_member": "民進黨團", "limit": 1},
    ),
    ("get_law_versions", "GetLawVersionsRequest", {"law_id": "09200015", "limit": 1}),
    ("list_law_versions", "ListLawVersionsRequest", {"law_number": "90481", "limit": 1}),
    ("get_law_version", "GetLawVersionRequest", {"law_version_id": "90481:1944-02-29-制定"}),
    (
        "get_law_version_contents",
        "GetLawVersionContentsRequest",
        {"law_version_id": "90481:1944-02-29-制定", "law_number": "90481", "limit": 1},
    ),
    ("list_law_contents", "ListLawContentsRequest", {"law_number": "90481", "limit": 1}),
    ("get_law_content", "GetLawContentRequest", {"law_content_id": "90481:90481:1944-02-29-制定:0"}),
    ("list_legislators", "ListLegislatorsRequest", {"term": 11, "limit": 1}),
    ("get_legislator", "GetLegislatorRequest", {"term": 11, "name": "韓國瑜"}),
    (
        "get_legislator_propose_bills",
        "GetLegislatorProposeBillsRequest",
        {"term": 11, "name": "韓國瑜", "proposal_unit_or_member": "民進黨團", "limit": 1},
    ),
    (
        "get_legislator_cosign_bills",
        "GetLegislatorCosignBillsRequest",
        {"term": 11, "name": "韓國瑜", "proposal_unit_or_member": "民進黨團", "limit": 1},
    ),
    (
        "get_legislator_meets",
        "GetLegislatorMeetsRequest",
        {"term": 11, "name": "韓國瑜", "limit": 1, **MEETING_FILTERS},
    ),
    ("list_meets", "ListMeetsRequest", {"term": 11, "limit": 1, **MEETING_FILTERS}),
    ("get_meet", "GetMeetRequest", {"meet_id": "院會-11-2-3"}),
    (
        "get_meet_bills",
        "GetMeetBillsRequest",
        {"meet_id": "院會-11-2-3", "term": 11, "proposal_unit_or_member": "民進黨團", "limit": 1},
    ),
    (
        "get_meet_interpellations",
        "GetMeetInterpellationsRequest",
        {"meet_id": "院會-11-2-3", "term": 11, "meeting_number": 3, "limit": 1},
    ),
    ("list_votes", "ListVotesRequest", {"term": 11, "voting_member": "黃國昌", "limit": 1}),
    ("get_vote", "GetVoteRequest", {"vote_id": "1141921_00002_591"}),
    (
        "get_vote_meets",
        "GetVoteMeetsRequest",
        {"vote_id": "1141921_00002_591", "term": 11, "limit": 1, **MEETING_FILTERS},
    ),
]


OFFLINE_MOCK_TOOL_NAMES = (
    {"get_stat", "list_bills", "get_bill"}
    | {tool_name for tool_name, *_ in LIST_CONTRACT_CASES}
    | {tool_name for tool_name, *_ in DETAIL_ERROR_CASES}
    | {tool_name for tool_name, *_ in TOOL_RESPONSE_CASES}
    | {tool_name for tool_name, *_ in SPEECH_SECTION_TOOL_CASES}
)


EXPECTED_PROMPTS = {
    "latest_plenary_meeting_bills",
    "law_amendment_history",
    "legislator_proposal_record",
    "legislator_interpellations",
    "committee_meeting_lookup",
    "legislator_vote_record",
}


class StubRequest:
    def __init__(self, response: dict[str, Any]) -> None:
        self.response = response

    async def do(self) -> dict[str, Any]:
        return self.response


def patch_tool_request(
    monkeypatch: pytest.MonkeyPatch,
    tool_name: str,
    request_class_name: str,
    replacement: Any,
) -> None:
    tool_module = sys.modules[getattr(server, tool_name).__module__]
    monkeypatch.setattr(tool_module, request_class_name, replacement)


@pytest.mark.asyncio
async def test_registered_tools_have_offline_mock_coverage() -> None:
    tools = await server.mcp.list_tools()

    assert len(tools) == 52
    assert {tool.name for tool in tools} == OFFLINE_MOCK_TOOL_NAMES


@pytest.mark.asyncio
async def test_aligned_query_parameters_are_exposed_in_tool_schemas() -> None:
    tools = {tool.name: tool for tool in await server.mcp.list_tools()}

    assert set(tools["get_bill_meets"].input_schema["properties"]) >= {
        "meeting_code",
        "member",
        "committee_code",
        "meet_id",
        "related_bill_no",
        "law_number",
        "output_fields",
    }
    assert "gazette_number" in tools["get_gazette_agendas"].input_schema["properties"]
    assert tools["list_committees"].input_schema["properties"]["committee_type"]["anyOf"][0]["type"] == "integer"
    assert tools["list_committees"].input_schema["properties"]["comt_cd"]["anyOf"][0]["type"] == "integer"
    assert tools["get_committee_meets"].input_schema["properties"]["committee_code"]["anyOf"][0]["type"] == "integer"
    assert "term_query" in tools["get_legislator_interpellations"].input_schema["properties"]
    assert "page" not in tools["get_bill_related_bills"].input_schema["properties"]
    assert "limit" not in tools["get_bill_related_bills"].input_schema["properties"]

    for name in (
        "list_meets",
        "get_bill_meets",
        "get_committee_meets",
        "get_legislator_meets",
        "get_vote_meets",
        "get_speech_meets",
        "get_meet_section_meets",
    ):
        properties = tools[name].input_schema["properties"]
        assert properties.keys() >= MEETING_FILTERS.keys()
        for key in ("has_ai_transcript", "has_gazette_speeches"):
            assert properties[key]["anyOf"] == [{"type": "boolean"}, {"type": "null"}]
            assert properties[key]["default"] is None

    for name in ("list_interpellations", "get_legislator_interpellations", "get_meet_interpellations"):
        properties = tools[name].input_schema["properties"]
        assert properties["meeting_number"]["anyOf"] == [{"type": "integer"}, {"type": "null"}]

    ivod_schema = tools["get_ivod_speeches"].input_schema
    assert ivod_schema["required"] == ["ivod_id"]
    assert ivod_schema["properties"]["ivod_id"]["type"] == "string"
    assert ivod_schema["properties"]["ivod_id_query"]["anyOf"] == [{"type": "integer"}, {"type": "null"}]

    for name in ("list_speeches", "get_meet_speeches", "get_meet_section_speeches", "get_ivod_speeches"):
        order_options = tools[name].input_schema["properties"]["order"]["anyOf"]
        assert {option["type"] for option in order_options} == {"integer", "string", "null"}


@pytest.mark.asyncio
async def test_discovery_prompts_are_registered() -> None:
    prompts = await server.mcp.list_prompts()

    assert {prompt.name for prompt in prompts} >= EXPECTED_PROMPTS


@pytest.mark.asyncio
async def test_discovery_resources_are_registered_and_readable() -> None:
    resources = await server.mcp.list_resources()

    assert {str(resource.uri) for resource in resources} >= {
        "lymcp://query-semantics",
        "lymcp://workflow-reference",
    }

    query_semantics = list(await server.mcp.read_resource("lymcp://query-semantics"))
    workflow_reference = list(await server.mcp.read_resource("lymcp://workflow-reference"))
    assert not isinstance(query_semantics[0], tuple)
    assert not isinstance(workflow_reference[0], tuple)
    query_semantics_text = query_semantics[0].content
    workflow_reference_text = workflow_reference[0].content

    assert isinstance(query_semantics_text, str)
    assert isinstance(workflow_reference_text, str)
    assert "latest occurred" in query_semantics_text
    assert "next scheduled" in query_semantics_text
    assert "Latest Plenary Meeting Bills" in workflow_reference_text
    assert "Law Amendment History" in workflow_reference_text
    assert "list_votes" in workflow_reference_text
    assert 'order="141,213"' in workflow_reference_text
    assert "full document, not just the section" in workflow_reference_text
    assert "影片.秒數" in workflow_reference_text
    assert "meeting_number" in workflow_reference_text


@pytest.mark.asyncio
async def test_get_stat_returns_fixture_json(monkeypatch: pytest.MonkeyPatch) -> None:
    expected_response = load_json_fixture("stat.json")

    patch_tool_request(monkeypatch, "get_stat", "GetStatRequest", lambda: StubRequest(expected_response))

    response_text = await server.get_stat()

    assert json.loads(response_text) == expected_response


@pytest.mark.asyncio
async def test_list_bills_returns_fixture_json(monkeypatch: pytest.MonkeyPatch) -> None:
    expected_response = load_json_fixture("bills_list.json")
    calls: list[dict[str, Any]] = []

    class StubListBillRequest(StubRequest):
        def __init__(self, **kwargs: Any) -> None:
            calls.append(kwargs)
            super().__init__(expected_response)

    patch_tool_request(monkeypatch, "list_bills", "ListBillRequest", StubListBillRequest)

    response_text = await server.list_bills(
        term=11,
        bill_type="法律案",
        proposal_unit_or_member="王世堅",
        limit=1,
    )

    assert json.loads(response_text) == expected_response
    assert calls == [
        {
            "session": None,
            "term": 11,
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
            "proposal_unit_or_member": "王世堅",
            "page": 1,
            "limit": 1,
            "output_fields": [],
        }
    ]


@pytest.mark.asyncio
async def test_get_bill_returns_fixture_json(monkeypatch: pytest.MonkeyPatch) -> None:
    expected_response = load_json_fixture("bill_detail.json")
    calls: list[dict[str, Any]] = []

    class StubGetBillRequest(StubRequest):
        def __init__(self, **kwargs: Any) -> None:
            calls.append(kwargs)
            super().__init__(expected_response)

    patch_tool_request(monkeypatch, "get_bill", "GetBillRequest", StubGetBillRequest)

    response_text = await server.get_bill("202110213410000")

    assert json.loads(response_text) == expected_response
    assert calls == [{"bill_no": "202110213410000"}]


@pytest.mark.asyncio
@pytest.mark.parametrize(("tool_name", "request_class_name", "call_kwargs", "url"), DETAIL_ERROR_CASES)
async def test_detail_tool_returns_structured_http_status_error(
    monkeypatch: pytest.MonkeyPatch,
    tool_name: str,
    request_class_name: str,
    call_kwargs: dict[str, Any],
    url: str,
) -> None:
    class StubErrorRequest:
        def __init__(self, **kwargs: Any) -> None:
            self.kwargs = kwargs

        async def do(self) -> dict[str, Any]:
            raise api.LymcpApiError(
                "http_status",
                f"Upstream API returned HTTP 404 for {url}",
                url=url,
                status_code=404,
                response_excerpt="not found",
            )

    patch_tool_request(monkeypatch, tool_name, request_class_name, StubErrorRequest)

    response_text = await getattr(server, tool_name)(**call_kwargs)
    response = json.loads(response_text)

    assert response["ok"] is False
    assert response["error"] == {
        "type": "http_status",
        "message": f"Upstream API returned HTTP 404 for {url}",
        "url": url,
        "status_code": 404,
        "response_excerpt": "not found",
    }


@pytest.mark.asyncio
@pytest.mark.parametrize(("tool_name", "request_class_name", "fixture_name", "collection_key"), LIST_CONTRACT_CASES)
async def test_list_tool_returns_collection_contract(
    monkeypatch: pytest.MonkeyPatch,
    tool_name: str,
    request_class_name: str,
    fixture_name: str,
    collection_key: str,
) -> None:
    expected_response = load_json_fixture(fixture_name)

    patch_tool_request(
        monkeypatch,
        tool_name,
        request_class_name,
        lambda **_: StubRequest(expected_response),
    )

    response_text = await getattr(server, tool_name)(limit=1)
    response = json.loads(response_text)

    assert isinstance(response["total"], int)
    assert isinstance(response["total_page"], int)
    assert response["page"] == 1
    assert response["limit"] == 1
    assert isinstance(response["filter"], dict)
    assert isinstance(response["id_fields"], list)
    assert isinstance(response[collection_key], list)
    assert response[collection_key]
    assert isinstance(response["supported_filter_fields"], list)
    assert response["supported_filter_fields"]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("tool_name", "request_class_name", "fixture_name", "call_kwargs"),
    [
        ("get_vote", "GetVoteRequest", "vote_detail.json", {"vote_id": "1141921_00002_591"}),
        (
            "get_vote_meets",
            "GetVoteMeetsRequest",
            "vote_meets.json",
            {"vote_id": "1141921_00002_591", "limit": 1},
        ),
    ],
)
async def test_vote_tools_return_fixture_contracts(
    monkeypatch: pytest.MonkeyPatch,
    tool_name: str,
    request_class_name: str,
    fixture_name: str,
    call_kwargs: dict[str, Any],
) -> None:
    expected_response = load_json_fixture(fixture_name)
    patch_tool_request(
        monkeypatch,
        tool_name,
        request_class_name,
        lambda **_: StubRequest(expected_response),
    )

    response = json.loads(await getattr(server, tool_name)(**call_kwargs))

    assert response == expected_response


@pytest.mark.asyncio
@pytest.mark.parametrize(("tool_name", "request_class_name", "call_kwargs"), TOOL_RESPONSE_CASES)
async def test_tool_returns_request_response(
    monkeypatch: pytest.MonkeyPatch,
    tool_name: str,
    request_class_name: str,
    call_kwargs: dict[str, Any],
) -> None:
    calls: list[dict[str, Any]] = []

    class StubToolRequest(StubRequest):
        def __init__(self, **kwargs: Any) -> None:
            calls.append(kwargs)
            super().__init__(SAMPLE_RESPONSE)

    patch_tool_request(monkeypatch, tool_name, request_class_name, StubToolRequest)

    response_text = await getattr(server, tool_name)(**call_kwargs)

    assert json.loads(response_text) == SAMPLE_RESPONSE
    assert len(calls) == 1
    for key, value in call_kwargs.items():
        expected_key = "co_proposer" if tool_name == "get_meet_bills" and key == "co_proposer" else key
        assert calls[0][expected_key] == value


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("tool_name", "request_class_name", "call_kwargs", "fixture_name", "detail_key"), SPEECH_SECTION_TOOL_CASES
)
async def test_speech_and_section_tools_forward_filters_and_return_fixture_json(
    monkeypatch: pytest.MonkeyPatch,
    tool_name: str,
    request_class_name: str,
    call_kwargs: dict[str, Any],
    fixture_name: str,
    detail_key: str | None,
) -> None:
    fixture = load_json_fixture(fixture_name)
    expected_response = {"data": fixture[detail_key][0]} if detail_key else fixture
    calls: list[dict[str, Any]] = []

    class StubToolRequest(StubRequest):
        def __init__(self, **kwargs: Any) -> None:
            calls.append(kwargs)
            super().__init__(expected_response)

    patch_tool_request(monkeypatch, tool_name, request_class_name, StubToolRequest)

    arguments = {key: value.value if isinstance(value, StrEnum) else value for key, value in call_kwargs.items()}
    result = await server.mcp.call_tool(tool_name, arguments)

    assert isinstance(result, CallToolResult)
    assert not result.is_error
    assert len(result.content) == 1
    assert isinstance(result.content[0], TextContent)
    assert json.loads(result.content[0].text) == expected_response
    assert len(calls) == 1
    for key, value in call_kwargs.items():
        assert type(calls[0][key]) is type(value)
        assert calls[0][key] == value


@pytest.mark.asyncio
@pytest.mark.parametrize("filters", [{"block_type": "unknown"}, {"order": "141:143"}, {"order": "143,141"}])
async def test_speech_tool_rejects_invalid_filter_values(
    monkeypatch: pytest.MonkeyPatch, filters: dict[str, str]
) -> None:
    def unexpected_request(**_: Any) -> StubRequest:
        pytest.fail("Invalid arguments reached the API request")

    patch_tool_request(monkeypatch, "list_speeches", "ListSpeechesRequest", unexpected_request)

    with pytest.raises(ToolError, match=next(iter(filters))):
        await server.mcp.call_tool("list_speeches", filters)


@pytest.mark.asyncio
@pytest.mark.parametrize("filters", [{}, {"has_ai_transcript": False, "has_gazette_speeches": True}])
async def test_meeting_status_filters_preserve_omitted_and_explicit_values(
    monkeypatch: pytest.MonkeyPatch, filters: dict[str, bool]
) -> None:
    calls: list[dict[str, Any]] = []

    class StubListMeetsRequest(StubRequest):
        def __init__(self, **kwargs: Any) -> None:
            calls.append(kwargs)
            super().__init__(SAMPLE_RESPONSE)

    patch_tool_request(monkeypatch, "list_meets", "ListMeetsRequest", StubListMeetsRequest)

    await server.mcp.call_tool("list_meets", filters)

    assert len(calls) == 1
    assert calls[0]["has_ai_transcript"] is filters.get("has_ai_transcript")
    assert calls[0]["has_gazette_speeches"] is filters.get("has_gazette_speeches")
