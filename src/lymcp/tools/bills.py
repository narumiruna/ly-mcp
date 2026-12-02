import json
from typing import Annotated

from pydantic import Field

from lymcp.api import GetBillDocHtmlRequest
from lymcp.api import GetBillMeetsRequest
from lymcp.api import GetBillRelatedBillsRequest
from lymcp.api import GetBillRequest
from lymcp.api import ListBillRequest
from lymcp.api import MeetingSplitter
from lymcp.tools.support import serialize_tool_error as _serialize_tool_error


async def list_bills(
    term: Annotated[int | None, Field(description="屆，例：11")] = None,
    session: Annotated[int | None, Field(description="會期，例：2")] = None,
    bill_flow_status: Annotated[str | None, Field(description="議案流程狀態，如：交付審查、三讀")] = None,
    bill_type: Annotated[str | None, Field(description="議案類別，如：法律案、預算案")] = None,
    proposer: Annotated[str | None, Field(description="提案人姓名")] = None,
    cosigner: Annotated[str | None, Field(description="連署人姓名")] = None,
    law_number: Annotated[str | None, Field(description="法律編號")] = None,
    bill_status: Annotated[str | None, Field(description="議案狀態，如：交付審查、三讀、排入院會")] = None,
    meeting_code: Annotated[str | None, Field(description="會議代碼")] = None,
    proposal_source: Annotated[str | None, Field(description="提案來源，如：委員提案、政府提案")] = None,
    bill_number: Annotated[str | None, Field(description="議案編號")] = None,
    proposal_number: Annotated[str | None, Field(description="提案編號")] = None,
    reference_number: Annotated[str | None, Field(description="字號")] = None,
    article_number: Annotated[str | None, Field(description="法條編號")] = None,
    proposal_date: Annotated[str | None, Field(description="提案日期，格式：YYYY-MM-DD")] = None,
    proposal_unit_or_member: Annotated[str | None, Field(description="提案單位或提案委員")] = None,
    page: Annotated[int, Field(description="頁數，預設1")] = 1,
    limit: Annotated[int, Field(description="每頁筆數，預設20，建議不超過100")] = 20,
    output_fields: Annotated[
        list[str] | None, Field(description="自訂回傳欄位（如需指定欄位，請填寫欄位名稱列表）")
    ] = None,
) -> str:
    """
    列出立法院議案列表。

    Args:
        term: 屆，例：11
        session: 會期，例：2
        bill_flow_status: 議案流程狀態，如：交付審查、三讀
        bill_type: 議案類別，如：法律案、預算案
        proposer: 提案人姓名
        cosigner: 連署人姓名
        law_number: 法律編號
        bill_status: 議案狀態，如：交付審查、三讀、排入院會
        meeting_code: 會議代碼
        proposal_source: 提案來源，如：委員提案、政府提案
        bill_number: 議案編號
        proposal_number: 提案編號
        reference_number: 字號
        article_number: 法條編號
        proposal_date: 提案日期，格式：YYYY-MM-DD
        proposal_unit_or_member: 提案單位或提案委員
        page: 頁數，預設1
        limit: 每頁筆數，預設20，建議不超過100
        output_fields: 自訂回傳欄位（如需指定欄位，請填寫欄位名稱列表）

    Returns:
        str: JSON 格式的議案查詢結果。

    Raises:
        例外時回傳中文錯誤訊息字串。
    """
    try:
        req = ListBillRequest(
            session=session,
            term=term,
            bill_flow_status=bill_flow_status,
            bill_type=bill_type,
            proposer=proposer,
            co_proposer=cosigner,
            law_number=law_number,
            bill_status=bill_status,
            meeting_code=meeting_code,
            proposal_source=proposal_source,
            bill_number=bill_number,
            proposal_number=proposal_number,
            reference_number=reference_number,
            article_number=article_number,
            proposal_date=proposal_date,
            proposal_unit_or_member=proposal_unit_or_member,
            page=page,
            limit=limit,
            output_fields=output_fields or [],
        )

        resp = await req.do()
        return json.dumps(resp, ensure_ascii=False, indent=2)

    except Exception as e:
        return _serialize_tool_error("Failed to list bills", e)


async def get_bill(
    bill_no: Annotated[str, Field(description="議案編號，必填，例: 203110077970000")],
) -> str:
    """
    取得特定議案的詳細資訊。

    Args:
        bill_no: 議案編號，必填，例：203110077970000

    Returns:
        str: JSON 格式，包含議案基本資料、提案人資訊、議案流程、相關法條等詳細資訊。

    Raises:
        例外時回傳中文錯誤訊息字串。
    """
    try:
        req = GetBillRequest(bill_no=bill_no)
        resp = await req.do()
        return json.dumps(resp, ensure_ascii=False, indent=2)
    except Exception as e:
        return _serialize_tool_error("Failed to get bill detail", e)


async def get_bill_related_bills(
    bill_no: Annotated[str, Field(description="議案編號，必填，例: 203110077970000")],
) -> str:
    """
    取得特定議案的相關議案列表。

    Args:
        bill_no: 議案編號，必填，例：203110077970000

    Returns:
        str: JSON 格式，包含該議案的相關議案資訊（關聯類型、相關議案編號等）。

    Raises:
        例外時回傳中文錯誤訊息字串。
    """
    try:
        req = GetBillRelatedBillsRequest(bill_no=bill_no)
        resp = await req.do()
        return json.dumps(resp, ensure_ascii=False, indent=2)
    except Exception as e:
        return _serialize_tool_error("Failed to get bill related bills", e)


async def get_bill_meets(
    bill_no: Annotated[str, Field(description="議案編號，必填，例: 203110077970000")],
    term: Annotated[int | None, Field(description="屆，例: 11")] = None,
    meeting_code: Annotated[str | None, Field(description="會議代碼，例: 院會-11-2-6")] = None,
    session: Annotated[int | None, Field(description="會期，例: 2")] = None,
    meeting_type: Annotated[str | None, Field(description="會議種類，例: 院會、委員會")] = None,
    member: Annotated[str | None, Field(description="出席委員姓名")] = None,
    date: Annotated[str | None, Field(description="會議日期，格式：YYYY-MM-DD，例: 2024-10-25")] = None,
    committee_code: Annotated[int | None, Field(description="委員會代號，例: 23")] = None,
    meet_id: Annotated[str | None, Field(description="會議資料中的會議編號")] = None,
    related_bill_no: Annotated[str | None, Field(description="關係文書中的議案編號")] = None,
    law_number: Annotated[str | None, Field(description="關係文書中的法律編號")] = None,
    page: Annotated[int, Field(description="頁數，預設1")] = 1,
    limit: Annotated[int, Field(description="每頁筆數，預設20")] = 20,
    output_fields: Annotated[
        list[str] | None, Field(description="自訂回傳欄位（如需指定欄位，請填寫欄位名稱列表）")
    ] = None,
    meeting_attribute: Annotated[str | None, Field(description="會議屬性，例：預算審查")] = None,
    agency: Annotated[str | None, Field(description="會議事由提到的中央機關，例：內政部")] = None,
    data_splitter: Annotated[MeetingSplitter | None, Field(description="會議紀錄切分器，有段落目錄時適用")] = None,
    has_ai_transcript: Annotated[bool | None, Field(description="是否有 Full 影片的 AI 逐字稿")] = None,
    has_gazette_speeches: Annotated[bool | None, Field(description="是否有公報發言索引")] = None,
) -> str:
    """
    取得特定議案的相關會議列表。

    Args:
        bill_no: 議案編號，必填，例：203110077970000
        term: 屆期篩選，例：11
        meeting_code: 會議代碼篩選
        session: 會期篩選，例：2
        meeting_type: 會議種類篩選，例：院會、委員會
        member: 出席委員篩選
        date: 會議日期篩選，格式：YYYY-MM-DD
        committee_code: 委員會代號篩選
        meet_id: 會議資料中的會議編號
        related_bill_no: 關係文書中的議案編號
        law_number: 關係文書中的法律編號
        page: 頁數，預設1
        limit: 每頁筆數，預設20
        output_fields: 自訂回傳欄位
        meeting_attribute: 會議屬性
        agency: 會議事由提到的中央機關
        data_splitter: 會議紀錄切分器
        has_ai_transcript: 是否有 Full 影片的 AI 逐字稿
        has_gazette_speeches: 是否有公報發言索引

    Returns:
        str: JSON 格式，包含該議案在各會議中的審議紀錄（會議資訊、審議結果、發言紀錄等）。

    Raises:
        例外時回傳中文錯誤訊息字串。
    """
    try:
        req = GetBillMeetsRequest(
            bill_no=bill_no,
            term=term,
            meeting_code=meeting_code,
            session=session,
            meeting_type=meeting_type,
            member=member,
            date=date,
            committee_code=committee_code,
            meet_id=meet_id,
            related_bill_no=related_bill_no,
            law_number=law_number,
            page=page,
            limit=limit,
            output_fields=output_fields or [],
            meeting_attribute=meeting_attribute,
            agency=agency,
            data_splitter=data_splitter,
            has_ai_transcript=has_ai_transcript,
            has_gazette_speeches=has_gazette_speeches,
        )
        resp = await req.do()
        return json.dumps(resp, ensure_ascii=False, indent=2)
    except Exception as e:
        return _serialize_tool_error("Failed to get bill meets", e)


async def get_bill_doc_html(
    bill_no: Annotated[str, Field(description="議案編號，必填，例: 203110077970000")],
) -> str:
    """
    取得特定議案的文件 HTML 內容列表。

    Args:
        bill_no: 議案編號，必填，例：203110077970000

    Returns:
        str: JSON 格式，包含該議案的所有相關文件 HTML 內容（議案本文、附件、修正對照表等）。

    Notes:
        若回傳空白內容，可能原因包含：該議案尚無正式文件、文件尚未數位化、或 API 資料延遲更新。
        建議先使用 get_bill_detail 確認議案存在後再查詢文件內容。

    Raises:
        例外時回傳中文錯誤訊息字串。
    """
    try:
        req = GetBillDocHtmlRequest(bill_no=bill_no)
        resp = await req.do()
        return json.dumps(resp, ensure_ascii=False, indent=2)
    except Exception as e:
        return _serialize_tool_error("Failed to get bill doc html", e)
