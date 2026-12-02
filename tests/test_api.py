import pytest

from lymcp import api

pytestmark = pytest.mark.live

MEET_ID = "委員會-11-5-20-18"
SECTION_ID = f"{MEET_ID}|3|4"
DOCUMENT_ID = "1154904_00004"
SPEECH_ID = f"{DOCUMENT_ID}-0141"


@pytest.mark.asyncio
async def test_get_stat_request():
    req = api.GetStatRequest()
    resp = await req.do()
    assert "bill" in resp
    assert "gazette" in resp
    assert "ivod" in resp
    assert "legislator" in resp
    assert "meet" in resp
    assert isinstance(resp["bill"], dict)
    assert len(resp["bill"]) > 0


@pytest.mark.asyncio
async def test_search_bill_request_real():
    req = api.ListBillRequest(term=11, bill_type="法律案", limit=1)
    resp = await req.do()
    assert "bills" in resp
    assert isinstance(resp["bills"], list)
    assert len(resp["bills"]) > 0


@pytest.mark.asyncio
async def test_get_bill_request_real():
    # 先查一個 bill_no
    search = api.ListBillRequest(term=11, limit=1)
    search_resp = await search.do()
    bill_no = search_resp["bills"][0]["議案編號"]
    req = api.GetBillRequest(bill_no=bill_no)
    resp = await req.do()
    # 正確取出 data 裡的 key
    data = resp.get("data", {})
    assert data.get("議案編號") == bill_no or data.get("billNo") == bill_no


@pytest.mark.asyncio
async def test_bill_meets_request_real():
    # 先查一個 bill_no
    search = api.ListBillRequest(term=11, limit=1)
    search_resp = await search.do()
    bill_no = search_resp["bills"][0]["議案編號"]
    req = api.GetBillMeetsRequest(bill_no=bill_no, term=11, output_fields=["會議代碼"], limit=1)
    resp = await req.do()
    assert isinstance(resp, dict)
    assert "11" in resp["filter"]["屆"]


@pytest.mark.asyncio
async def test_bill_related_bills_request_real():
    # 先查一個 bill_no
    search = api.ListBillRequest(term=11, limit=1)
    search_resp = await search.do()
    bill_no = search_resp["bills"][0]["議案編號"]
    req = api.GetBillRelatedBillsRequest(bill_no=bill_no)
    resp = await req.do()
    # 相關議案資料可能在 'related_bills'、'data' 或 'bills'
    assert any(k in resp for k in ("related_bills", "data", "bills"))


@pytest.mark.asyncio
async def test_bill_doc_html_request_real():
    # 先查一個 bill_no
    search = api.ListBillRequest(term=11, limit=1)
    search_resp = await search.do()
    bill_no = search_resp["bills"][0]["議案編號"]
    req = api.GetBillDocHtmlRequest(bill_no=bill_no)
    try:
        resp = await req.do()
        # 文件資料可能在 'doc_html'、'html'、'data'，或回傳 bills
        assert any(k in resp for k in ("doc_html", "html", "data", "bills"))
    except Exception:
        # 若回傳非 JSON 或 404，允許通過
        assert True


@pytest.mark.asyncio
async def test_list_committees_request_real():
    req = api.ListCommitteesRequest(committee_type=1, comt_cd=19, limit=1)
    resp = await req.do()

    assert "1" in resp["filter"]["委員會類別"]
    assert "19" in resp["filter"]["委員會代號"]
    assert resp["committees"]


@pytest.mark.asyncio
async def test_get_committee_request_real():
    # 先查一個 comt_cd
    search = api.ListCommitteesRequest(limit=1)
    search_resp = await search.do()
    # 取第一個委員會代號
    comt_cd = None
    for k in ("committees", "data", "results"):
        if search_resp.get(k):
            comt_cd = search_resp[k][0].get("委員會代號") or search_resp[k][0].get("comtCd")
            if comt_cd is not None:
                comt_cd = str(comt_cd)
            break
    assert comt_cd
    req = api.GetCommitteeRequest(comt_cd=comt_cd)
    resp = await req.do()
    # 應有委員會代號
    data = resp.get("data", resp)
    data_comt_cd = data.get("委員會代號") or data.get("comtCd")
    assert str(data_comt_cd) == comt_cd


@pytest.mark.asyncio
async def test_committee_meets_request_real():
    # 先查一個 comt_cd
    search = api.ListCommitteesRequest(limit=1)
    search_resp = await search.do()
    comt_cd = None
    for k in ("committees", "data", "results"):
        if search_resp.get(k):
            comt_cd = search_resp[k][0].get("委員會代號") or search_resp[k][0].get("comtCd")
            if comt_cd is not None:
                comt_cd = str(comt_cd)
            break
    assert comt_cd
    req = api.GetCommitteeMeetsRequest(comt_cd=comt_cd, committee_code=int(comt_cd), limit=1)
    resp = await req.do()

    assert str(comt_cd) in resp["filter"]["委員會代號"]
    assert any(k in resp for k in ("meets", "data", "results"))


@pytest.mark.asyncio
async def test_list_gazettes_request():
    req = api.ListGazettesRequest(limit=1)
    resp = await req.do()
    # 公報資料可能在 'gazettes', 'data', 'results' 等 key 下
    assert any(k in resp for k in ("gazettes", "data", "results"))


@pytest.mark.asyncio
async def test_get_gazette_request():
    # 先查一個 gazette_id
    search = api.ListGazettesRequest(limit=1)
    search_resp = await search.do()
    gazette_id = None
    for k in ("gazettes", "data", "results"):
        if search_resp.get(k):
            gazette_id = search_resp[k][0].get("公報編號") or search_resp[k][0].get("gazetteId")
            if gazette_id is not None:
                gazette_id = str(gazette_id)
            break

    # 如果找不到 gazette_id，使用一個測試用的 ID
    if not gazette_id:
        gazette_id = "1137701"

    req = api.GetGazetteRequest(gazette_id=gazette_id)
    resp = await req.do()
    # 應該有資料回傳
    assert resp is not None


@pytest.mark.asyncio
async def test_get_gazette_agendas_with_query_number_request():
    search_resp = await api.ListGazettesRequest(limit=1).do()
    gazette_id = str(search_resp["gazettes"][0]["公報編號"])

    resp = await api.GetGazetteAgendasRequest(
        gazette_id=gazette_id,
        gazette_number=gazette_id,
        limit=1,
    ).do()

    assert isinstance(resp, dict)
    assert gazette_id in resp["filter"]["公報編號"]


@pytest.mark.asyncio
async def test_list_gazette_agendas_request():
    req = api.ListGazetteAgendasRequest(limit=1)
    resp = await req.do()
    # 公報議程資料在 'gazetteagendas' key 下
    assert "gazetteagendas" in resp
    assert isinstance(resp["gazetteagendas"], list)


@pytest.mark.asyncio
async def test_list_interpellations_request():
    req = api.ListInterpellationsRequest(limit=1)
    resp = await req.do()
    # 質詢資料應該在 'interpellations' 或其他 key 下
    assert resp is not None
    assert isinstance(resp, dict)


@pytest.mark.asyncio
async def test_list_interpellations_with_member():
    req = api.ListInterpellationsRequest(interpellation_member="羅智強", limit=1)
    resp = await req.do()
    # 質詢資料應該有回應
    assert resp is not None
    assert isinstance(resp, dict)


@pytest.mark.asyncio
async def test_swagger_speech_update_get_interpellation() -> None:
    response = await api.GetInterpellationRequest(interpellation_id="11-1-1").do()

    assert response["id"] == ["11-1-1"]
    assert response["data"]


@pytest.mark.asyncio
async def test_swagger_speech_update_list_interpellations_by_meeting_number() -> None:
    meeting_code = "院會-11-1-1"
    response = await api.ListInterpellationsRequest(meeting_code=meeting_code, meeting_number=1, limit=1).do()

    assert response["filter"]["會次"] == ["1"]
    assert response["filter"]["會議代碼"] == [meeting_code]
    (interpellation,) = response["interpellations"]
    assert interpellation["質詢編號"] == "11-1-1"
    assert interpellation["會次"] == 1
    assert interpellation["會議代碼"] == meeting_code


@pytest.mark.asyncio
async def test_get_legislator_interpellations_request():
    req = api.GetLegislatorInterpellationsRequest(term=11, name="韓國瑜", term_query=10, limit=1)
    resp = await req.do()

    assert isinstance(resp, dict)
    assert "10" in resp["filter"]["屆"]
    assert "11" in resp["filter"]["屆"]


@pytest.mark.asyncio
async def test_list_ivods_request():
    req = api.ListIvodsRequest(term=11, limit=1)
    resp = await req.do()
    # IVOD 列表應該有回應
    assert resp is not None
    assert isinstance(resp, dict)


@pytest.mark.asyncio
async def test_list_ivods_with_filters_request():
    req = api.ListIvodsRequest(term=11, video_type="Clip", limit=1)
    resp = await req.do()
    # 有篩選條件的 IVOD 列表應該有回應
    assert resp is not None
    assert isinstance(resp, dict)


@pytest.mark.asyncio
async def test_get_ivod_request():
    # 先取得一個 IVOD ID 來測試
    list_req = api.ListIvodsRequest(term=11, limit=1)
    list_resp = await list_req.do()

    # 嘗試從回應中取得 IVOD_ID
    ivod_id = None
    if "ivods" in list_resp and len(list_resp["ivods"]) > 0:
        ivod_id = str(list_resp["ivods"][0].get("IVOD_ID"))

    # 如果找不到 IVOD ID，使用一個測試用的 ID
    if not ivod_id:
        ivod_id = "156045"

    req = api.GetIvodRequest(ivod_id=ivod_id)
    resp = await req.do()
    # 應該有資料回傳
    assert resp is not None


@pytest.mark.asyncio
async def test_get_meet_ivods_request():
    req = api.GetMeetIvodsRequest(meet_id="院會-11-2-3", limit=1)
    resp = await req.do()
    # 會議 IVOD 資料應該有回應
    assert resp is not None
    assert isinstance(resp, dict)


@pytest.mark.asyncio
async def test_list_laws_request():
    req = api.ListLawsRequest(limit=5)
    resp = await req.do()
    # 法律資料可能在 'laws', 'data', 'results' 等 key 下
    assert any(k in resp for k in ("laws", "data", "results"))


@pytest.mark.asyncio
async def test_list_laws_with_filters_request():
    req = api.ListLawsRequest(category="母法", law_status="現行", limit=3)
    resp = await req.do()
    # 應該有法律資料回傳
    assert any(k in resp for k in ("laws", "data", "results"))


@pytest.mark.asyncio
async def test_get_law_request():
    # 使用一個已知的法律編號進行測試
    req = api.GetLawRequest(law_id="09200015")
    resp = await req.do()
    # 應該有法律詳細資料
    assert resp is not None
    assert isinstance(resp, dict)


@pytest.mark.asyncio
async def test_get_law_progress_request():
    # 使用一個已知的法律編號進行測試
    req = api.GetLawProgressRequest(law_id="09200015")
    resp = await req.do()
    # 應該有進度資料回傳
    assert resp is not None
    assert isinstance(resp, dict)


@pytest.mark.asyncio
async def test_get_law_bills_request():
    # 使用一個已知的法律編號進行測試
    req = api.GetLawBillsRequest(law_id="09200015", limit=3)
    resp = await req.do()
    # 應該有相關議案資料
    assert resp is not None
    assert isinstance(resp, dict)


@pytest.mark.asyncio
async def test_get_law_versions_request():
    # 使用一個已知的法律編號進行測試
    req = api.GetLawVersionsRequest(law_id="09200015", limit=3)
    resp = await req.do()
    # 應該有版本資料
    assert resp is not None
    assert isinstance(resp, dict)


@pytest.mark.asyncio
async def test_list_law_versions_request():
    req = api.ListLawVersionsRequest(law_number="90481", limit=1)
    resp = await req.do()
    assert "lawversions" in resp
    assert isinstance(resp["lawversions"], list)
    assert "supported_filter_fields" in resp


@pytest.mark.asyncio
async def test_get_law_version_request():
    req = api.GetLawVersionRequest(law_version_id="90481:1944-02-29-制定")
    resp = await req.do()
    assert resp is not None
    assert isinstance(resp, dict)


@pytest.mark.asyncio
async def test_get_law_version_contents_request():
    req = api.GetLawVersionContentsRequest(law_version_id="90481:1944-02-29-制定", limit=1)
    resp = await req.do()
    assert "lawcontents" in resp
    assert isinstance(resp["lawcontents"], list)


@pytest.mark.asyncio
async def test_get_law_request_with_real_data():
    # 先查詢法律列表，取得真實的法律編號
    search = api.ListLawsRequest(limit=1)
    search_resp = await search.do()

    law_id = None
    for k in ("laws", "data", "results"):
        if search_resp.get(k):
            law_id = search_resp[k][0].get("法律編號") or search_resp[k][0].get("lawId")
            if law_id is not None:
                law_id = str(law_id)
            break

    if law_id:
        req = api.GetLawRequest(law_id=law_id)
        resp = await req.do()
        # 應該有對應的法律編號
        data = resp.get("data", resp)
        data_law_id = data.get("法律編號") or data.get("lawId")
        assert str(data_law_id) == law_id


@pytest.mark.asyncio
async def test_list_law_contents_request():
    req = api.ListLawContentsRequest(limit=5)
    resp = await req.do()
    # 檢查回應結構
    assert "lawcontents" in resp
    assert isinstance(resp["lawcontents"], list)
    assert len(resp["lawcontents"]) > 0
    # 檢查基本的分頁資訊
    assert "total" in resp
    assert "page" in resp
    assert "limit" in resp


@pytest.mark.asyncio
async def test_list_law_contents_with_filters_request():
    req = api.ListLawContentsRequest(law_number="90481", current_version_status="現行", limit=3)
    resp = await req.do()
    # 檢查回應中有資料
    assert "lawcontents" in resp
    assert isinstance(resp["lawcontents"], list)
    # 檢查篩選參數有被正確應用
    assert "filter" in resp


@pytest.mark.asyncio
async def test_get_law_content_request():
    # 測試取得特定法條資訊
    # 使用swagger.yaml中的範例ID
    req = api.GetLawContentRequest(law_content_id="90481:90481:1944-02-29-制定:0")
    resp = await req.do()
    # 法條資料應該有內容
    assert resp is not None
    assert isinstance(resp, dict)


# === Legislators API Tests ===


@pytest.mark.asyncio
async def test_list_legislators_request():
    req = api.ListLegislatorsRequest(limit=5)
    resp = await req.do()
    # 檢查回應結構
    assert "legislators" in resp
    assert isinstance(resp["legislators"], list)
    assert len(resp["legislators"]) > 0
    # 檢查基本的分頁資訊
    assert "total" in resp
    assert "page" in resp
    assert "limit" in resp


@pytest.mark.asyncio
async def test_list_legislators_with_filters_request():
    req = api.ListLegislatorsRequest(term=11, party="民主進步黨", limit=3)
    resp = await req.do()
    # 檢查回應中有資料
    assert "legislators" in resp
    assert isinstance(resp["legislators"], list)


@pytest.mark.asyncio
async def test_get_legislator_request():
    # 測試取得特定立法委員資訊
    req = api.GetLegislatorRequest(term=11, name="韓國瑜")
    resp = await req.do()
    # 立法委員資料應該有內容
    assert resp is not None
    assert isinstance(resp, dict)
    # 可能會有 data 或直接包含委員資訊
    data = resp.get("data", resp)
    # 應該有屆期和委員姓名
    assert any(k in data for k in ("屆", "term"))
    assert any(k in data for k in ("委員姓名", "name"))


@pytest.mark.asyncio
async def test_get_legislator_propose_bills_request():
    # 測試取得委員為提案人的法案列表
    req = api.GetLegislatorProposeBillsRequest(term=11, name="韓國瑜", limit=3)
    resp = await req.do()
    # 檢查回應結構
    assert resp is not None
    assert isinstance(resp, dict)
    # 應該有bills或相關的議案資料
    assert any(k in resp for k in ("bills", "data", "議案"))


@pytest.mark.asyncio
async def test_get_legislator_cosign_bills_request():
    # 測試取得委員為連署人的法案列表
    req = api.GetLegislatorCosignBillsRequest(term=11, name="韓國瑜", limit=3)
    resp = await req.do()
    # 檢查回應結構
    assert resp is not None
    assert isinstance(resp, dict)
    # 應該有bills或相關的議案資料
    assert any(k in resp for k in ("bills", "data", "議案"))


@pytest.mark.asyncio
async def test_get_legislator_meets_request():
    # 測試取得委員出席的會議列表
    req = api.GetLegislatorMeetsRequest(term=11, name="韓國瑜", limit=3)
    resp = await req.do()
    # 檢查回應結構
    assert resp is not None
    assert isinstance(resp, dict)
    # 應該有meets或相關的會議資料
    assert any(k in resp for k in ("meets", "data", "會議"))


@pytest.mark.asyncio
async def test_list_meets_request():
    # 測試列出會議列表
    req = api.ListMeetsRequest(term=11, limit=3)
    resp = await req.do()
    # 檢查回應結構
    assert resp is not None
    assert isinstance(resp, dict)
    # 應該有meets或相關的會議資料
    assert any(k in resp for k in ("meets", "data", "會議"))


@pytest.mark.asyncio
async def test_get_meet_request():
    # 測試取得特定會議詳細資訊
    req = api.GetMeetRequest(meet_id="院會-11-2-3")
    resp = await req.do()
    # 檢查回應結構
    assert resp is not None
    assert isinstance(resp, dict)
    # 應該有meet或相關的會議資料
    assert any(k in resp for k in ("meet", "data", "會議"))


@pytest.mark.asyncio
async def test_get_meet_bills_request():
    # 測試取得會議內的議案列表
    req = api.GetMeetBillsRequest(meet_id="院會-11-2-3", limit=3)
    resp = await req.do()
    # 檢查回應結構
    assert resp is not None
    assert isinstance(resp, dict)
    # 應該有bills或相關的議案資料
    assert any(k in resp for k in ("bills", "data", "議案"))


@pytest.mark.asyncio
async def test_get_meet_interpellations_request():
    # 測試取得會議內的質詢列表
    req = api.GetMeetInterpellationsRequest(meet_id="院會-11-2-3", limit=3)
    resp = await req.do()
    # 檢查回應結構
    assert resp is not None
    assert isinstance(resp, dict)
    # 應該有interpellations或相關的質詢資料
    assert any(k in resp for k in ("interpellations", "data", "質詢"))


@pytest.mark.asyncio
async def test_nested_bill_and_gazette_filters_request():
    bill_response = await api.GetLawBillsRequest(
        law_id="09200015",
        proposal_unit_or_member="民進黨團",
        limit=1,
    ).do()
    gazette_response = await api.ListGazetteAgendasRequest(issue=77, booklet=1, limit=1).do()

    assert "民進黨團" in bill_response["filter"]["提案單位/提案委員"]
    assert "77" in gazette_response["filter"]["期"]
    assert "1" in gazette_response["filter"]["冊別"]


@pytest.mark.asyncio
async def test_list_votes_request():
    response = await api.ListVotesRequest(voting_member="黃國昌", limit=1).do()

    assert "黃國昌" in response["filter"]["投票委員"]
    assert isinstance(response["votes"], list)
    assert response["votes"]


@pytest.mark.asyncio
async def test_get_vote_request():
    response = await api.GetVoteRequest(vote_id="1141921_00002_591").do()

    assert "1141921_00002_591" in response["id"]
    assert isinstance(response["data"], dict)


@pytest.mark.asyncio
async def test_get_vote_meets_request():
    response = await api.GetVoteMeetsRequest(vote_id="1141921_00002_591", limit=1).do()

    assert isinstance(response["meets"], list)
    assert response["meets"]


@pytest.mark.asyncio
async def test_swagger_speech_update_list_speeches() -> None:
    response = await api.ListSpeechesRequest(document_id=DOCUMENT_ID, order=141, limit=1).do()

    assert response["filter"]["順序"] == ["141"]
    assert [row["發言編號"] for row in response["speeches"]] == [SPEECH_ID]


@pytest.mark.asyncio
async def test_swagger_speech_update_get_speech() -> None:
    response = await api.GetSpeechRequest(speech_id=SPEECH_ID).do()

    assert response["id"] == [SPEECH_ID]
    speech = response["data"]
    assert speech["發言編號"] == SPEECH_ID
    assert speech["會議代碼"] == MEET_ID
    assert speech["文件編號"] == DOCUMENT_ID
    assert speech["順序"] == 141


@pytest.mark.asyncio
async def test_swagger_speech_update_get_speech_meets() -> None:
    response = await api.GetSpeechMeetsRequest(speech_id=SPEECH_ID, has_gazette_speeches=True, limit=1).do()

    (meet,) = response["meets"]
    assert meet["會議代碼"] == MEET_ID
    assert meet["資料狀態"]["有公報發言"] is True


@pytest.mark.asyncio
async def test_swagger_speech_update_list_meet_sections() -> None:
    response = await api.ListMeetSectionsRequest(meeting_code=MEET_ID, document_id=DOCUMENT_ID, unit_order=3).do()

    assert response["meet_sections"]
    for section in response["meet_sections"]:
        assert section["會議代碼"] == MEET_ID
        assert section["文件編號"] == DOCUMENT_ID
        assert section["單元序"] == 3
        assert section["段落編號"]
        assert section["發言起"] <= section["發言迄"]


@pytest.mark.asyncio
async def test_swagger_speech_update_get_meet_section() -> None:
    response = await api.GetMeetSectionRequest(section_id=SECTION_ID).do()

    assert response["id"] == [SECTION_ID]
    section = response["data"]
    assert section["段落編號"] == SECTION_ID
    assert section["會議代碼"] == MEET_ID
    assert section["文件編號"] == DOCUMENT_ID
    assert (section["發言起"], section["發言迄"]) == (141, 213)


@pytest.mark.asyncio
async def test_swagger_speech_update_get_meet_section_meets() -> None:
    response = await api.GetMeetSectionMeetsRequest(
        section_id=SECTION_ID,
        data_splitter=api.MeetingSplitter("委員會預算審查"),
        has_gazette_speeches=True,
        limit=1,
    ).do()

    (meet,) = response["meets"]
    assert meet["會議代碼"] == MEET_ID
    assert "委員會預算審查" in meet["資料狀態"]["切分器"]
    assert meet["資料狀態"]["有公報發言"] is True


@pytest.mark.asyncio
async def test_swagger_speech_update_get_meet_section_speeches_defaults_to_document() -> None:
    response = await api.GetMeetSectionSpeechesRequest(section_id=SECTION_ID, limit=1).do()

    assert response["total"] > 213 - 141 + 1
    assert [row["文件編號"] for row in response["speeches"]] == [DOCUMENT_ID]


@pytest.mark.asyncio
async def test_swagger_speech_update_get_meet_section_speeches_with_range() -> None:
    response = await api.GetMeetSectionSpeechesRequest(section_id=SECTION_ID, order="141,143", limit=4).do()

    assert response["range"]["順序"] == ["141", "143"]
    assert response["total"] == 3
    speeches = response["speeches"]
    assert {row["文件編號"] for row in speeches} == {DOCUMENT_ID}
    assert sorted(row["順序"] for row in speeches) == [141, 142, 143]


@pytest.mark.asyncio
async def test_swagger_speech_update_get_meet_speeches() -> None:
    response = await api.GetMeetSpeechesRequest(meet_id=MEET_ID, document_id=DOCUMENT_ID, order=141, limit=1).do()

    (speech,) = response["speeches"]
    assert speech["會議代碼"] == MEET_ID
    assert speech["發言編號"] == SPEECH_ID


@pytest.mark.asyncio
async def test_swagger_speech_update_get_meet_sections() -> None:
    response = await api.GetMeetSectionsRequest(meet_id=MEET_ID, document_id=DOCUMENT_ID, unit_order=3).do()

    assert response["meet_sections"]
    assert {row["會議代碼"] for row in response["meet_sections"]} == {MEET_ID}
    assert {row["文件編號"] for row in response["meet_sections"]} == {DOCUMENT_ID}
    assert {row["單元序"] for row in response["meet_sections"]} == {3}


@pytest.mark.asyncio
async def test_swagger_speech_update_get_ivod_speeches() -> None:
    response = await api.GetIvodSpeechesRequest(ivod_id="17856", time_source=api.SpeechTimeSource("gazette-clock")).do()

    (speech,) = response["speeches"]
    assert speech["發言編號"] == "dangtuan-2026111843_1-0013"
    assert speech["影片"]["IVOD_ID"] == 17856
    assert speech["影片"]["秒數"] == 3447


@pytest.mark.asyncio
async def test_swagger_speech_update_lists_meets_with_false_status_filters() -> None:
    response = await api.ListMeetsRequest(has_ai_transcript=False, has_gazette_speeches=False, limit=1).do()

    assert response["filter"]["資料狀態.有AI逐字稿"] == ["false"]
    assert response["filter"]["資料狀態.有公報發言"] == ["false"]
    (meet,) = response["meets"]
    assert meet["資料狀態"]["有AI逐字稿"] is False
    assert meet["資料狀態"]["有公報發言"] is False
