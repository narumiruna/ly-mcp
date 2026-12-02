from collections.abc import Callable
from typing import Any
from urllib.parse import quote

import httpx
import pytest
from pydantic import ValidationError

from lymcp import api
from tests.fixtures import load_json_fixture

RequestFactory = Callable[[], Any]
SAMPLE_RESPONSE = {"ok": True}
MEET_ID = "委員會-11-5-20-18"
SECTION_ID = f"{MEET_ID}|3|4"
SECTION_WIRE_PATH = "/meet_sections/%E5%A7%94%E5%93%A1%E6%9C%83-11-5-20-18%7C3%7C4"
SPEECH_ID = "1154904_00004-0141"


class FakeAsyncClient:
    def __init__(
        self,
        *,
        response: httpx.Response | None = None,
        error: Exception | None = None,
        timeout: float | None = None,
    ) -> None:
        self.response = response
        self.error = error
        self.timeout = timeout

    async def __aenter__(self) -> "FakeAsyncClient":
        return self

    async def __aexit__(self, *args: object) -> None:
        return None

    async def get(self, url: str, params: dict[str, Any] | None = None) -> httpx.Response:
        if self.error is not None:
            raise self.error
        assert self.response is not None
        return self.response


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("factory", "fixture_name", "expected_url", "expected_params"),
    [
        (
            api.GetStatRequest,
            "stat.json",
            f"{api.BASE_URL}/stat",
            None,
        ),
        (
            lambda: api.ListBillRequest(
                term=11,
                bill_type="法律案",
                proposal_unit_or_member="王世堅",
                limit=1,
            ),
            "bills_list.json",
            f"{api.BASE_URL}/bills",
            {
                "屆": 11,
                "議案類別": "法律案",
                "提案單位/提案委員": "王世堅",
                "page": 1,
                "limit": 1,
                "output_fields": [],
            },
        ),
        (
            lambda: api.GetBillRequest(bill_no="202110213410000"),
            "bill_detail.json",
            f"{api.BASE_URL}/bills/202110213410000",
            None,
        ),
        (
            lambda: api.ListGazettesRequest(limit=1),
            "gazettes_list.json",
            f"{api.BASE_URL}/gazettes",
            {"page": 1, "limit": 1, "output_fields": []},
        ),
        (
            lambda: api.GetGazetteRequest(gazette_id="1137701"),
            "gazette_detail.json",
            f"{api.BASE_URL}/gazettes/1137701",
            None,
        ),
        (
            lambda: api.ListLawsRequest(category="母法", law_status="現行", authority="司法院", limit=1),
            "laws_list.json",
            f"{api.BASE_URL}/laws",
            {
                "類別": "母法",
                "法律狀態": "現行",
                "主管機關": "司法院",
                "page": 1,
                "limit": 1,
                "output_fields": [],
            },
        ),
        (
            lambda: api.GetLawRequest(law_id="09200015"),
            "law_detail.json",
            f"{api.BASE_URL}/laws/09200015",
            None,
        ),
        (
            lambda: api.ListLegislatorsRequest(
                term=11,
                party="台灣民眾黨",
                district_name="全國不分區及僑居國外國民",
                legislator_name="吳春城",
                limit=1,
            ),
            "legislators_list.json",
            f"{api.BASE_URL}/legislators",
            {
                "屆": 11,
                "黨籍": "台灣民眾黨",
                "選區名稱": "全國不分區及僑居國外國民",
                "委員姓名": "吳春城",
                "page": 1,
                "limit": 1,
                "output_fields": [],
            },
        ),
        (
            lambda: api.GetLegislatorRequest(term=11, name="韓國瑜"),
            "legislator_detail.json",
            f"{api.BASE_URL}/legislators/11/韓國瑜",
            None,
        ),
        (
            lambda: api.ListMeetsRequest(
                term=11,
                session=5,
                meeting_type="委員會",
                date="2026-05-18",
                committee_code=35,
                limit=1,
            ),
            "meets_list.json",
            f"{api.BASE_URL}/meets",
            {
                "屆": 11,
                "會期": 5,
                "會議種類": "委員會",
                "日期": "2026-05-18",
                "委員會代號": 35,
                "page": 1,
                "limit": 1,
                "output_fields": [],
            },
        ),
        (
            lambda: api.GetMeetRequest(meet_id="院會-11-2-3"),
            "meet_detail.json",
            f"{api.BASE_URL}/meets/院會-11-2-3",
            None,
        ),
    ],
)
async def test_request_uses_expected_endpoint_and_returns_fixture(
    monkeypatch: pytest.MonkeyPatch,
    factory: RequestFactory,
    fixture_name: str,
    expected_url: str,
    expected_params: dict[str, Any] | None,
) -> None:
    expected_response = load_json_fixture(fixture_name)
    calls: list[dict[str, Any]] = []

    async def fake_make_api_request(
        url: str,
        method: str = "GET",
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        calls.append({"url": url, "method": method, "params": params})
        return expected_response

    monkeypatch.setattr(api, "make_api_request", fake_make_api_request)

    response = await factory().do()

    assert response == expected_response
    assert calls == [{"url": expected_url, "method": "GET", "params": expected_params}]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("factory", "expected_url", "expected_params"),
    [
        (
            lambda: api.GetBillMeetsRequest(
                bill_no="202110213410000",
                term=11,
                meeting_code="院會-11-2-6",
                member="陳秀寳",
                committee_code=23,
                meet_id="2024102368",
                related_bill_no="202110071090000",
                law_number="01177",
                limit=1,
                output_fields=["會議代碼"],
            ),
            f"{api.BASE_URL}/bills/202110213410000/meets",
            {
                "屆": 11,
                "會議代碼": "院會-11-2-6",
                "會議資料.出席委員": "陳秀寳",
                "委員會代號": 23,
                "會議資料.會議編號": "2024102368",
                "議事網資料.關係文書.議案.議案編號": "202110071090000",
                "議事網資料.關係文書.議案.法律編號": "01177",
                "page": 1,
                "limit": 1,
                "output_fields": ["會議代碼"],
            },
        ),
        (
            lambda: api.GetBillRelatedBillsRequest(bill_no="202110213410000"),
            f"{api.BASE_URL}/bills/202110213410000/related_bills",
            None,
        ),
        (
            lambda: api.GetBillDocHtmlRequest(bill_no="202110213410000"),
            f"{api.BASE_URL}/bills/202110213410000/doc_html",
            None,
        ),
        (
            lambda: api.ListCommitteesRequest(committee_type=1, comt_cd=15, limit=1),
            f"{api.BASE_URL}/committees",
            {"委員會類別": 1, "委員會代號": 15, "page": 1, "limit": 1, "output_fields": []},
        ),
        (
            lambda: api.GetCommitteeRequest(comt_cd="16"),
            f"{api.BASE_URL}/committees/16",
            None,
        ),
        (
            lambda: api.GetCommitteeMeetsRequest(comt_cd="16", term=11, committee_code=23, limit=1),
            f"{api.BASE_URL}/committees/16/meets",
            {"屆": 11, "委員會代號": 23, "page": 1, "limit": 1, "output_fields": []},
        ),
        (
            lambda: api.GetGazetteAgendasRequest(
                gazette_id="1137701",
                gazette_number="1137702",
                issue=77,
                booklet=1,
                term=11,
                limit=1,
            ),
            f"{api.BASE_URL}/gazettes/1137701/agendas",
            {"公報編號": "1137702", "期": 77, "冊別": 1, "屆": 11, "page": 1, "limit": 1, "output_fields": []},
        ),
        (
            lambda: api.ListGazetteAgendasRequest(issue=77, booklet=1, term=11, limit=1),
            f"{api.BASE_URL}/gazette_agendas",
            {"期": 77, "冊別": 1, "屆": 11, "page": 1, "limit": 1, "output_fields": []},
        ),
        (
            lambda: api.GetGazetteAgendaRequest(gazette_agenda_id="1137701_00001"),
            f"{api.BASE_URL}/gazette_agendas/1137701_00001",
            None,
        ),
        (
            lambda: api.ListInterpellationsRequest(interpellation_member="羅智強", limit=1),
            f"{api.BASE_URL}/interpellations",
            {"質詢委員": "羅智強", "page": 1, "limit": 1, "output_fields": []},
        ),
        (
            lambda: api.GetInterpellationRequest(interpellation_id="11-1-1-1"),
            f"{api.BASE_URL}/interpellations/11-1-1-1",
            None,
        ),
        (
            lambda: api.GetLegislatorInterpellationsRequest(term=11, name="韓國瑜", term_query=10, limit=1),
            f"{api.BASE_URL}/legislators/11/韓國瑜/interpellations",
            {"屆": 10, "page": 1, "limit": 1, "output_fields": []},
        ),
        (
            lambda: api.ListIvodsRequest(term=11, video_type="Clip", limit=1),
            f"{api.BASE_URL}/ivods",
            {"屆": 11, "影片種類": "Clip", "page": 1, "limit": 1, "output_fields": []},
        ),
        (
            lambda: api.GetIvodRequest(ivod_id="156045"),
            f"{api.BASE_URL}/ivods/156045",
            None,
        ),
        (
            lambda: api.GetMeetIvodsRequest(meet_id="院會-11-2-3", term=11, limit=1),
            f"{api.BASE_URL}/meets/院會-11-2-3/ivods",
            {"屆": 11, "page": 1, "limit": 1, "output_fields": []},
        ),
        (
            lambda: api.GetLawProgressRequest(law_id="09200015"),
            f"{api.BASE_URL}/laws/09200015/progress",
            None,
        ),
        (
            lambda: api.GetLawBillsRequest(law_id="09200015", term=11, proposal_unit_or_member="民進黨團", limit=1),
            f"{api.BASE_URL}/laws/09200015/bills",
            {"屆": 11, "提案單位/提案委員": "民進黨團", "page": 1, "limit": 1, "output_fields": []},
        ),
        (
            lambda: api.GetLawVersionsRequest(law_id="09200015", limit=1),
            f"{api.BASE_URL}/laws/09200015/versions",
            {"page": 1, "limit": 1, "output_fields": []},
        ),
        (
            lambda: api.ListLawVersionsRequest(law_number="90481", current_version="非現行", limit=1),
            f"{api.BASE_URL}/law_versions",
            {"法律編號": "90481", "現行版本": "非現行", "page": 1, "limit": 1, "output_fields": []},
        ),
        (
            lambda: api.GetLawVersionRequest(law_version_id="90481:1944-02-29-制定"),
            f"{api.BASE_URL}/law_versions/90481:1944-02-29-制定",
            None,
        ),
        (
            lambda: api.GetLawVersionContentsRequest(
                law_version_id="90481:1944-02-29-制定",
                law_number="90481",
                limit=1,
            ),
            f"{api.BASE_URL}/law_versions/90481:1944-02-29-制定/contents",
            {"法律編號": "90481", "page": 1, "limit": 1, "output_fields": []},
        ),
        (
            lambda: api.ListLawContentsRequest(law_number="90481", limit=1),
            f"{api.BASE_URL}/law_contents",
            {"法律編號": "90481", "page": 1, "limit": 1, "output_fields": []},
        ),
        (
            lambda: api.GetLawContentRequest(law_content_id="90481:90481:1944-02-29-制定:0"),
            f"{api.BASE_URL}/law_contents/90481:90481:1944-02-29-制定:0",
            None,
        ),
        (
            lambda: api.GetLegislatorProposeBillsRequest(
                term=11, name="韓國瑜", proposal_unit_or_member="民進黨團", limit=1
            ),
            f"{api.BASE_URL}/legislators/11/韓國瑜/propose_bills",
            {"提案單位/提案委員": "民進黨團", "page": 1, "limit": 1, "output_fields": []},
        ),
        (
            lambda: api.GetLegislatorCosignBillsRequest(
                term=11, name="韓國瑜", proposal_unit_or_member="民進黨團", limit=1
            ),
            f"{api.BASE_URL}/legislators/11/韓國瑜/cosign_bills",
            {"提案單位/提案委員": "民進黨團", "page": 1, "limit": 1, "output_fields": []},
        ),
        (
            lambda: api.GetLegislatorMeetsRequest(term=11, name="韓國瑜", limit=1),
            f"{api.BASE_URL}/legislators/11/韓國瑜/meets",
            {"page": 1, "limit": 1, "output_fields": []},
        ),
        (
            lambda: api.GetMeetBillsRequest(
                meet_id="院會-11-2-3", term=11, proposal_unit_or_member="民進黨團", limit=1
            ),
            f"{api.BASE_URL}/meets/院會-11-2-3/bills",
            {"屆": 11, "提案單位/提案委員": "民進黨團", "page": 1, "limit": 1, "output_fields": []},
        ),
        (
            lambda: api.GetMeetInterpellationsRequest(meet_id="院會-11-2-3", term=11, limit=1),
            f"{api.BASE_URL}/meets/院會-11-2-3/interpellations",
            {"屆": 11, "page": 1, "limit": 1, "output_fields": []},
        ),
        (
            lambda: api.ListVotesRequest(
                term=11,
                meeting_code="院會-11-4-14",
                vote_type="記名表決",
                vote_time="中華民國114年12月19日 上午10時42分02秒",
                voting_member="黃國昌",
                agreeing_member="黃國昌",
                opposing_member="黃國昌",
                abstaining_member="黃國昌",
                gazette_document_id="1150101_00002",
                limit=1,
            ),
            f"{api.BASE_URL}/votes",
            {
                "屆": 11,
                "會議代碼": "院會-11-4-14",
                "表決型態": "記名表決",
                "表決時間": "中華民國114年12月19日 上午10時42分02秒",
                "投票委員": "黃國昌",
                "贊成": "黃國昌",
                "反對": "黃國昌",
                "棄權": "黃國昌",
                "公報文件代碼": "1150101_00002",
                "page": 1,
                "limit": 1,
                "output_fields": [],
            },
        ),
        (
            lambda: api.GetVoteRequest(vote_id="1150101_00002_55"),
            f"{api.BASE_URL}/votes/1150101_00002_55",
            None,
        ),
        (
            lambda: api.GetVoteMeetsRequest(
                vote_id="1150101_00002_55",
                term=11,
                meeting_code="院會-11-2-6",
                session=2,
                meeting_type="院會",
                member="陳秀寳",
                date="2024-10-25",
                committee_code=23,
                meet_id="2024102368",
                bill_no="202110071090000",
                law_number="01177",
                limit=1,
            ),
            f"{api.BASE_URL}/votes/1150101_00002_55/meets",
            {
                "屆": 11,
                "會議代碼": "院會-11-2-6",
                "會期": 2,
                "會議種類": "院會",
                "會議資料.出席委員": "陳秀寳",
                "日期": "2024-10-25",
                "委員會代號": 23,
                "會議資料.會議編號": "2024102368",
                "議事網資料.關係文書.議案.議案編號": "202110071090000",
                "議事網資料.關係文書.議案.法律編號": "01177",
                "page": 1,
                "limit": 1,
                "output_fields": [],
            },
        ),
    ],
)
async def test_remaining_requests_use_expected_endpoint(
    monkeypatch: pytest.MonkeyPatch,
    factory: RequestFactory,
    expected_url: str,
    expected_params: dict[str, Any] | None,
) -> None:
    calls: list[dict[str, Any]] = []

    async def fake_make_api_request(
        url: str,
        method: str = "GET",
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        calls.append({"url": url, "method": method, "params": params})
        return SAMPLE_RESPONSE

    monkeypatch.setattr(api, "make_api_request", fake_make_api_request)

    response = await factory().do()

    assert response == SAMPLE_RESPONSE
    assert calls == [{"url": expected_url, "method": "GET", "params": expected_params}]


def capture_wire_requests(
    monkeypatch: pytest.MonkeyPatch,
    payload: dict[str, Any],
    *,
    status_code: int = 200,
) -> list[httpx.Request]:
    requests: list[httpx.Request] = []

    def respond(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(status_code, json=payload)

    client = httpx.AsyncClient
    transport = httpx.MockTransport(respond)
    monkeypatch.setattr(api.httpx, "AsyncClient", lambda **kwargs: client(transport=transport, **kwargs))
    return requests


def assert_wire_request(
    requests: list[httpx.Request],
    path: str,
    params: dict[str, Any] | None = None,
    *,
    raw_query_token: bytes | None = None,
) -> None:
    (request,) = requests
    assert request.method == "GET"
    assert request.url.host == "ly.govapi.tw"
    assert request.url.raw_path.partition(b"?")[0] == f"/v2{path}".encode()
    tokens = request.url.query.split(b"&")
    if raw_query_token is not None:
        assert tokens.count(raw_query_token) == 1
        tokens.remove(raw_query_token)
    assert httpx.QueryParams(b"&".join(tokens).decode()) == httpx.QueryParams(params)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("model", "path_args", "wire_path", "ivod_filter"),
    [
        ("ListSpeechesRequest", {}, "/speeches", "ivod_id"),
        ("GetMeetSpeechesRequest", {"meet_id": MEET_ID}, f"/meets/{quote(MEET_ID)}/speeches", "ivod_id"),
        ("GetMeetSectionSpeechesRequest", {"section_id": SECTION_ID}, f"{SECTION_WIRE_PATH}/speeches", "ivod_id"),
        ("GetIvodSpeechesRequest", {"ivod_id": "17856"}, "/ivods/17856/speeches", "ivod_id_query"),
    ],
)
async def test_speech_lists_serialize_filters(
    monkeypatch: pytest.MonkeyPatch,
    model: str,
    path_args: dict[str, str],
    wire_path: str,
    ivod_filter: str,
) -> None:
    payload = load_json_fixture("speeches_list.json")
    requests = capture_wire_requests(monkeypatch, payload)
    request = getattr(api, model)(
        **path_args,
        **{ivod_filter: 17504},
        meeting_code="委員會-11-5-20-19",
        document_id="1154904_00004",
        order=0,
        block_type=api.SpeechBlockType("發言"),
        speaker="林德福",
        speaker_role=api.SpeakerRole("委員"),
        speaker_original="林委員德福",
        questioning_member="林德福",
        time_source=api.SpeechTimeSource("gazette-clock"),
        page=2,
        limit=7,
        output_fields=["發言編號", "影片"],
    )

    assert await request.do() == payload
    assert_wire_request(
        requests,
        wire_path,
        {
            "會議代碼": "委員會-11-5-20-19",
            "文件編號": "1154904_00004",
            "順序": "0",
            "區塊種類": "發言",
            "發言者": "林德福",
            "發言者身分": "委員",
            "發言者原文": "林委員德福",
            "質詢輪次委員": "林德福",
            "時間來源": "gazette-clock",
            "IVOD_ID": "17504",
            "page": "2",
            "limit": "7",
            "output_fields": ["發言編號", "影片"],
        },
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("model", "path_args", "wire_path"),
    [
        ("ListSpeechesRequest", {}, "/speeches"),
        ("GetMeetSectionSpeechesRequest", {"section_id": SECTION_ID}, f"{SECTION_WIRE_PATH}/speeches"),
    ],
)
async def test_speech_range_uses_bare_query_token(
    monkeypatch: pytest.MonkeyPatch, model: str, path_args: dict[str, str], wire_path: str
) -> None:
    payload = load_json_fixture("speeches_list.json")
    requests = capture_wire_requests(monkeypatch, payload)
    request = getattr(api, model)(
        **path_args,
        order="141,143",
        document_id="1154904_00004",
        page=2,
        limit=7,
        output_fields=["發言編號", "順序"],
    )

    assert await request.do() == payload
    assert_wire_request(
        requests,
        wire_path,
        {"文件編號": "1154904_00004", "page": "2", "limit": "7", "output_fields": ["發言編號", "順序"]},
        raw_query_token=b"%E9%A0%86%E5%BA%8F:141,143",
    )


@pytest.mark.parametrize("order", [-1, "143,141", "141,143,145", "not-an-order"])
def test_invalid_speech_order_is_rejected(order: int | str) -> None:
    with pytest.raises(ValidationError, match="order"):
        api.ListSpeechesRequest(order=order)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("model", "path_args", "wire_path"),
    [
        ("ListMeetSectionsRequest", {}, "/meet_sections"),
        ("GetMeetSectionsRequest", {"meet_id": MEET_ID}, f"/meets/{quote(MEET_ID)}/meet_sections"),
    ],
)
async def test_section_lists_serialize_filters(
    monkeypatch: pytest.MonkeyPatch, model: str, path_args: dict[str, str], wire_path: str
) -> None:
    payload = load_json_fixture("meet_sections_list.json")
    requests = capture_wire_requests(monkeypatch, payload)
    request = getattr(api, model)(
        **path_args,
        meeting_code="委員會-11-5-20-19",
        document_id="1154904_00004",
        splitter=api.MeetingSplitter("委員會預算審查"),
        unit_order=3,
        unit_type="qa",
        section_type=api.SectionType("person"),
        label="逐條討論",
        speaker="林委員德福",
        limit=1,
        output_fields=["段落編號"],
    )

    assert await request.do() == payload
    assert_wire_request(
        requests,
        wire_path,
        {
            "會議代碼": "委員會-11-5-20-19",
            "文件編號": "1154904_00004",
            "切分器": "委員會預算審查",
            "單元序": "3",
            "單元種類": "qa",
            "段種類": "person",
            "標籤": "逐條討論",
            "發言者": "林委員德福",
            "page": "1",
            "limit": "1",
            "output_fields": "段落編號",
        },
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("model", "path_args", "wire_path", "payload_key", "fixture_name"),
    [
        ("GetSpeechRequest", {"speech_id": SPEECH_ID}, f"/speeches/{SPEECH_ID}", "speeches", "speeches_list.json"),
        (
            "GetMeetSectionRequest",
            {"section_id": SECTION_ID},
            SECTION_WIRE_PATH,
            "meet_sections",
            "meet_sections_list.json",
        ),
    ],
)
async def test_speech_and_section_details_have_no_query(
    monkeypatch: pytest.MonkeyPatch,
    model: str,
    path_args: dict[str, str],
    wire_path: str,
    payload_key: str,
    fixture_name: str,
) -> None:
    payload = {"error": False, "id": list(path_args.values()), "data": load_json_fixture(fixture_name)[payload_key][0]}
    requests = capture_wire_requests(monkeypatch, payload)

    assert await getattr(api, model)(**path_args).do() == payload
    assert_wire_request(requests, wire_path)


@pytest.mark.asyncio
async def test_section_detail_wraps_404(monkeypatch: pytest.MonkeyPatch) -> None:
    requests = capture_wire_requests(monkeypatch, {"error": True, "message": "not found"}, status_code=404)

    with pytest.raises(api.LymcpApiError) as exc_info:
        await api.GetMeetSectionRequest(section_id="missing|1|2").do()

    assert_wire_request(requests, "/meet_sections/missing%7C1%7C2")
    error = exc_info.value.to_dict()
    assert error["type"] == "http_status"
    assert error["status_code"] == 404
    assert error["url"] == f"{api.BASE_URL}/meet_sections/missing%7C1%7C2"
    assert "not found" in str(error["response_excerpt"])


@pytest.mark.asyncio
async def test_speech_detail_preserves_upstream_error_payload_with_status_200(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = {"error": True, "message": "找不到資料"}
    requests = capture_wire_requests(monkeypatch, payload)

    assert await api.GetSpeechRequest(speech_id="missing-lymcp-record").do() == payload
    assert_wire_request(requests, "/speeches/missing-lymcp-record")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("model", "path_args", "wire_path"),
    [
        ("ListMeetsRequest", {}, "/meets"),
        ("GetBillMeetsRequest", {"bill_no": "202110213410000"}, "/bills/202110213410000/meets"),
        ("GetCommitteeMeetsRequest", {"comt_cd": "16"}, "/committees/16/meets"),
        ("GetLegislatorMeetsRequest", {"term": 11, "name": "韓國瑜"}, f"/legislators/11/{quote('韓國瑜')}/meets"),
        ("GetVoteMeetsRequest", {"vote_id": "1150101_00002_55"}, "/votes/1150101_00002_55/meets"),
        ("GetSpeechMeetsRequest", {"speech_id": SPEECH_ID}, f"/speeches/{SPEECH_ID}/meets"),
        ("GetMeetSectionMeetsRequest", {"section_id": SECTION_ID}, f"{SECTION_WIRE_PATH}/meets"),
    ],
)
@pytest.mark.parametrize(("has_ai_transcript", "has_gazette_speeches"), [(False, True), (True, False), (None, None)])
async def test_meeting_lists_serialize_data_status_filters(
    monkeypatch: pytest.MonkeyPatch,
    model: str,
    path_args: dict[str, Any],
    wire_path: str,
    has_ai_transcript: bool | None,
    has_gazette_speeches: bool | None,
) -> None:
    payload = load_json_fixture("meets_list.json")
    requests = capture_wire_requests(monkeypatch, payload)
    request = getattr(api, model)(
        **path_args,
        meeting_code=MEET_ID,
        meeting_attribute="預算審查",
        agency="內政部",
        data_splitter=api.MeetingSplitter("委員會預算審查"),
        has_ai_transcript=has_ai_transcript,
        has_gazette_speeches=has_gazette_speeches,
        limit=1,
    )
    expected = {
        "會議代碼": MEET_ID,
        "會議屬性": "預算審查",
        "機關": "內政部",
        "資料狀態.切分器": "委員會預算審查",
        "page": "1",
        "limit": "1",
    }
    if has_ai_transcript is not None:
        expected["資料狀態.有AI逐字稿"] = str(has_ai_transcript).lower()
    if has_gazette_speeches is not None:
        expected["資料狀態.有公報發言"] = str(has_gazette_speeches).lower()

    assert await request.do() == payload
    assert_wire_request(requests, wire_path, expected)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("model", "path_args", "wire_path"),
    [
        ("ListInterpellationsRequest", {"term": 11}, "/interpellations"),
        (
            "GetLegislatorInterpellationsRequest",
            {"term": 10, "name": "羅智強", "term_query": 11},
            f"/legislators/10/{quote('羅智強')}/interpellations",
        ),
        (
            "GetMeetInterpellationsRequest",
            {"meet_id": "院會-11-2-3", "term": 11},
            f"/meets/{quote('院會-11-2-3')}/interpellations",
        ),
    ],
)
async def test_interpellation_lists_serialize_meeting_number_and_code(
    monkeypatch: pytest.MonkeyPatch, model: str, path_args: dict[str, Any], wire_path: str
) -> None:
    requests = capture_wire_requests(monkeypatch, SAMPLE_RESPONSE)
    request = getattr(api, model)(**path_args, meeting_code="院會-11-2-6", meeting_number=1, limit=1)

    assert await request.do() == SAMPLE_RESPONSE
    assert_wire_request(
        requests, wire_path, {"屆": "11", "會次": "1", "會議代碼": "院會-11-2-6", "page": "1", "limit": "1"}
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("interpellation_id", ["11-1-1", "11-1-1-1", "custom-id"])
async def test_interpellation_detail_forwards_opaque_id(
    monkeypatch: pytest.MonkeyPatch, interpellation_id: str
) -> None:
    requests = capture_wire_requests(monkeypatch, SAMPLE_RESPONSE)

    assert await api.GetInterpellationRequest(interpellation_id=interpellation_id).do() == SAMPLE_RESPONSE
    assert_wire_request(requests, f"/interpellations/{interpellation_id}")


@pytest.mark.asyncio
async def test_make_api_request_rejects_unsupported_method() -> None:
    with pytest.raises(ValueError, match="Unsupported HTTP method"):
        await api.make_api_request(f"{api.BASE_URL}/stat", method="POST")


@pytest.mark.asyncio
async def test_make_api_request_wraps_http_status_error(monkeypatch: pytest.MonkeyPatch) -> None:
    url = f"{api.BASE_URL}/bills/invalid_bill_number"
    response = httpx.Response(
        404,
        request=httpx.Request("GET", url),
        text="not found",
    )

    monkeypatch.setattr(api.httpx, "AsyncClient", lambda **kwargs: FakeAsyncClient(response=response, **kwargs))

    with pytest.raises(api.LymcpApiError) as exc_info:
        await api.make_api_request(url)

    error = exc_info.value
    assert error.error_type == "http_status"
    assert error.status_code == 404
    assert error.url == url
    assert error.response_excerpt == "not found"


@pytest.mark.asyncio
async def test_make_api_request_wraps_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    url = f"{api.BASE_URL}/stat"

    monkeypatch.setattr(
        api.httpx,
        "AsyncClient",
        lambda **kwargs: FakeAsyncClient(error=httpx.TimeoutException("timed out"), **kwargs),
    )

    with pytest.raises(api.LymcpApiError) as exc_info:
        await api.make_api_request(url)

    error = exc_info.value
    assert error.error_type == "timeout"
    assert error.status_code is None
    assert error.url == url


@pytest.mark.asyncio
async def test_make_api_request_wraps_non_json_response(monkeypatch: pytest.MonkeyPatch) -> None:
    url = f"{api.BASE_URL}/stat"
    response = httpx.Response(
        200,
        request=httpx.Request("GET", url),
        text="<html>not json</html>",
    )

    monkeypatch.setattr(api.httpx, "AsyncClient", lambda **kwargs: FakeAsyncClient(response=response, **kwargs))

    with pytest.raises(api.LymcpApiError) as exc_info:
        await api.make_api_request(url)

    error = exc_info.value
    assert error.error_type == "invalid_json"
    assert error.status_code == 200
    assert error.url == url
    assert error.response_excerpt == "<html>not json</html>"
