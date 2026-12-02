import json
from typing import Annotated

from pydantic import Field

from lymcp.api import GetSpeechMeetsRequest
from lymcp.api import GetSpeechRequest
from lymcp.api import ListSpeechesRequest
from lymcp.api import MeetingSplitter
from lymcp.api import SpeakerRole
from lymcp.api import SpeechBlockType
from lymcp.api import SpeechOrder
from lymcp.api import SpeechTimeSource
from lymcp.tools.support import serialize_tool_error as _serialize_tool_error


async def list_speeches(
    term: Annotated[int | None, Field(description="屆，例：11")] = None,
    session: Annotated[int | None, Field(description="會期，例：5")] = None,
    meeting_code: Annotated[str | None, Field(description="會議代碼，例：委員會-11-5-20-18")] = None,
    meeting_type: Annotated[str | None, Field(description="會議種類，例：委員會")] = None,
    committee_code: Annotated[int | None, Field(description="委員會代號，例：20")] = None,
    gazette_id: Annotated[str | None, Field(description="公報編號，例：1154904")] = None,
    gazette_agenda_id: Annotated[str | None, Field(description="公報議程編號，例：1154904_00003")] = None,
    document_id: Annotated[str | None, Field(description="公報子文件編號，例：1154904_00004")] = None,
    date: Annotated[str | None, Field(description="會議日期，格式：YYYY-MM-DD")] = None,
    order: Annotated[SpeechOrder | None, Field(description="文件內順序，從 0 起；閉區間例：141,143")] = None,
    block_type: Annotated[SpeechBlockType | None, Field(description="區塊種類，例：發言")] = None,
    speaker: Annotated[str | None, Field(description="正規化後的發言者姓名，例：林德福")] = None,
    speaker_role: Annotated[SpeakerRole | None, Field(description="發言者身分，例：委員")] = None,
    speaker_original: Annotated[str | None, Field(description="發言者的公報原文，例：林委員德福")] = None,
    questioning_member: Annotated[str | None, Field(description="質詢輪次委員，包含同一輪的官員答詢")] = None,
    time_source: Annotated[SpeechTimeSource | None, Field(description="發言時間來源，例：gazette-clock")] = None,
    ivod_id: Annotated[int | None, Field(description="對應的 Full 影片 IVOD_ID，例：17856")] = None,
    page: Annotated[int, Field(description="頁數，預設1")] = 1,
    limit: Annotated[int, Field(description="每頁筆數，預設20，建議不超過100")] = 20,
    output_fields: Annotated[list[str] | None, Field(description="自訂上游回傳欄位列表")] = None,
) -> str:
    """列出公報發言。"""
    try:
        req = ListSpeechesRequest(
            term=term,
            session=session,
            meeting_code=meeting_code,
            meeting_type=meeting_type,
            committee_code=committee_code,
            gazette_id=gazette_id,
            gazette_agenda_id=gazette_agenda_id,
            document_id=document_id,
            date=date,
            order=order,
            block_type=block_type,
            speaker=speaker,
            speaker_role=speaker_role,
            speaker_original=speaker_original,
            questioning_member=questioning_member,
            time_source=time_source,
            ivod_id=ivod_id,
            page=page,
            limit=limit,
            output_fields=output_fields or [],
        )
        return json.dumps(await req.do(), ensure_ascii=False, indent=2)
    except Exception as e:
        return _serialize_tool_error("Failed to list speeches", e)


async def get_speech(speech_id: Annotated[str, Field(description="發言編號，例：1154904_00004-0141")]) -> str:
    """取得特定公報發言的詳細資訊。"""
    try:
        return json.dumps(await GetSpeechRequest(speech_id=speech_id).do(), ensure_ascii=False, indent=2)
    except Exception as e:
        return _serialize_tool_error("Failed to get speech", e)


async def get_speech_meets(
    speech_id: Annotated[str, Field(description="發言編號，例：1154904_00004-0141")],
    term: Annotated[int | None, Field(description="屆，例：11")] = None,
    meeting_code: Annotated[str | None, Field(description="會議代碼，例：委員會-11-5-20-18")] = None,
    session: Annotated[int | None, Field(description="會期，例：5")] = None,
    meeting_type: Annotated[str | None, Field(description="會議種類，例：委員會")] = None,
    member: Annotated[str | None, Field(description="出席委員姓名")] = None,
    date: Annotated[str | None, Field(description="日期，格式：YYYY-MM-DD")] = None,
    committee_code: Annotated[int | None, Field(description="委員會代號，例：20")] = None,
    meet_id: Annotated[str | None, Field(description="會議資料中的會議編號")] = None,
    bill_no: Annotated[str | None, Field(description="關係文書中的議案編號")] = None,
    law_number: Annotated[str | None, Field(description="關係文書中的法律編號")] = None,
    meeting_attribute: Annotated[str | None, Field(description="會議屬性，例：預算審查")] = None,
    agency: Annotated[str | None, Field(description="會議事由提到的中央機關，例：內政部")] = None,
    data_splitter: Annotated[MeetingSplitter | None, Field(description="會議紀錄切分器，有段落目錄時適用")] = None,
    has_ai_transcript: Annotated[bool | None, Field(description="是否有 Full 影片的 AI 逐字稿")] = None,
    has_gazette_speeches: Annotated[bool | None, Field(description="是否有公報發言索引")] = None,
    page: Annotated[int, Field(description="頁數，預設1")] = 1,
    limit: Annotated[int, Field(description="每頁筆數，預設20，建議不超過100")] = 20,
    output_fields: Annotated[list[str] | None, Field(description="自訂上游回傳欄位列表")] = None,
) -> str:
    """取得特定公報發言所屬的會議列表。"""
    try:
        req = GetSpeechMeetsRequest(
            speech_id=speech_id,
            term=term,
            meeting_code=meeting_code,
            session=session,
            meeting_type=meeting_type,
            member=member,
            date=date,
            committee_code=committee_code,
            meet_id=meet_id,
            bill_no=bill_no,
            law_number=law_number,
            meeting_attribute=meeting_attribute,
            agency=agency,
            data_splitter=data_splitter,
            has_ai_transcript=has_ai_transcript,
            has_gazette_speeches=has_gazette_speeches,
            page=page,
            limit=limit,
            output_fields=output_fields or [],
        )
        return json.dumps(await req.do(), ensure_ascii=False, indent=2)
    except Exception as e:
        return _serialize_tool_error("Failed to get speech meets", e)
