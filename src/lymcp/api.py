from enum import StrEnum
from typing import Annotated
from typing import Final
from urllib.parse import quote

import httpx
from loguru import logger
from pydantic import AfterValidator
from pydantic import BaseModel
from pydantic import Field

from .translate import translate

BASE_URL: Final[str] = "https://ly.govapi.tw/v2"
HTTPX_TIMEOUT: Final[float] = 30.0
ERROR_EXCERPT_LIMIT: Final[int] = 500


class LymcpApiError(Exception):
    def __init__(
        self,
        error_type: str,
        message: str,
        *,
        url: str,
        status_code: int | None = None,
        response_excerpt: str | None = None,
    ) -> None:
        super().__init__(message)
        self.error_type = error_type
        self.message = message
        self.url = url
        self.status_code = status_code
        self.response_excerpt = response_excerpt

    def to_dict(self) -> dict[str, object]:
        error: dict[str, object] = {
            "type": self.error_type,
            "message": self.message,
            "url": self.url,
        }
        if self.status_code is not None:
            error["status_code"] = self.status_code
        if self.response_excerpt:
            error["response_excerpt"] = self.response_excerpt
        return error


def _response_excerpt(response: httpx.Response) -> str:
    return response.text.strip()[:ERROR_EXCERPT_LIMIT]


async def make_api_request(url: str, method: str = "GET", params: dict | None = None) -> dict:
    """Shared function to make API requests with consistent error handling."""
    async with httpx.AsyncClient(timeout=HTTPX_TIMEOUT) as client:
        if method.upper() == "GET":
            try:
                resp = await client.get(url, params=params)
            except httpx.TimeoutException as e:
                raise LymcpApiError(
                    "timeout",
                    f"Timed out requesting {url}",
                    url=url,
                ) from e
            except httpx.RequestError as e:
                raise LymcpApiError(
                    "network_error",
                    f"Network error requesting {url}: {e}",
                    url=url,
                ) from e
        else:
            raise ValueError(f"Unsupported HTTP method: {method}")
        try:
            resp.raise_for_status()
        except httpx.HTTPStatusError as e:
            raise LymcpApiError(
                "http_status",
                f"Upstream API returned HTTP {resp.status_code} for {resp.url}",
                url=str(resp.url),
                status_code=resp.status_code,
                response_excerpt=_response_excerpt(resp),
            ) from e
        try:
            return resp.json()
        except ValueError as e:
            raise LymcpApiError(
                "invalid_json",
                f"Upstream API returned non-JSON response for {resp.url}",
                url=str(resp.url),
                status_code=resp.status_code,
                response_excerpt=_response_excerpt(resp),
            ) from e


class MeetingSplitter(StrEnum):
    PLENARY = "院會"
    COMMITTEE_BUDGET_REVIEW = "委員會預算審查"
    PUBLIC_HEARING = "公聽會"
    CAUCUS_NEGOTIATION = "黨團協商"


class SpeechBlockType(StrEnum):
    SPEECH = "發言"
    CHAIR_PROCEDURE = "主席程序"
    ATTACHMENT = "附件"
    MINUTES = "議事錄"
    VOTE_ANNOUNCEMENT = "宣讀表決"
    HEADER = "標題"


class SpeakerRole(StrEnum):
    LEGISLATOR = "委員"
    CHAIR = "主席"
    OFFICIAL = "官員"
    OTHER = "其他"


class SpeechTimeSource(StrEnum):
    GAZETTE_CLOCK = "gazette-clock"
    CLIP = "clip"
    INTERPOLATED = "interpolated"


class SectionType(StrEnum):
    PERSON = "person"
    CASE = "case"
    STAGE = "stage"
    GROUP = "group"
    PROCEDURE = "procedure"
    ATTACHMENT = "attachment"


def _validate_order_range(value: str) -> str:
    start, end = map(int, value.split(","))
    if start > end:
        raise ValueError("Speech order range start must not exceed its end")
    return value


SpeechOrder = (
    Annotated[int, Field(ge=0)]
    | Annotated[str, Field(pattern=r"^[0-9]+,[0-9]+$"), AfterValidator(_validate_order_range)]
)


class _MeetingSearchFilters(BaseModel):
    meeting_attribute: str | None = Field(default=None, serialization_alias=translate["meeting_attribute"])
    agency: str | None = Field(default=None, serialization_alias=translate["agency"])
    data_splitter: MeetingSplitter | None = Field(default=None, serialization_alias=translate["data_splitter"])
    has_ai_transcript: bool | None = Field(default=None, serialization_alias=translate["has_ai_transcript"])
    has_gazette_speeches: bool | None = Field(default=None, serialization_alias=translate["has_gazette_speeches"])


class _ListRequest(BaseModel):
    page: int = 1
    limit: int = 20
    output_fields: list[str] = Field(default_factory=list)

    async def _get_page(self, path: str, *, exclude: set[str] | None = None) -> dict:
        params = self.model_dump(mode="json", exclude_none=True, by_alias=True, exclude=exclude)
        return await make_api_request(url=f"{BASE_URL}{path}", params=params)


class GetStatRequest(BaseModel):
    async def do(self) -> dict:
        logger.info("Getting statistics")
        return await make_api_request(url=f"{BASE_URL}/stat")


class ListBillRequest(BaseModel):
    term: int | None = Field(default=None, serialization_alias=translate["term"])
    session: int | None = Field(default=None, serialization_alias=translate["session"])
    bill_flow_status: str | None = Field(default=None, serialization_alias=translate["bill_flow_status"])
    bill_type: str | None = Field(default=None, serialization_alias=translate["bill_type"])
    proposer: str | None = Field(default=None, serialization_alias=translate["proposer"])
    co_proposer: str | None = Field(default=None, serialization_alias=translate["co_proposer"])
    law_number: str | None = Field(default=None, serialization_alias=translate["law_number"])
    bill_status: str | None = Field(default=None, serialization_alias=translate["bill_status"])
    meeting_code: str | None = Field(default=None, serialization_alias=translate["meeting_code"])
    proposal_source: str | None = Field(default=None, serialization_alias=translate["proposal_source"])
    bill_number: str | None = Field(default=None, serialization_alias=translate["bill_number"])
    proposal_number: str | None = Field(default=None, serialization_alias=translate["proposal_number"])
    reference_number: str | None = Field(default=None, serialization_alias=translate["reference_number"])
    article_number: str | None = Field(default=None, serialization_alias=translate["article_number"])
    proposal_date: str | None = Field(default=None, serialization_alias=translate["proposal_date"])
    proposal_unit_or_member: str | None = Field(default=None, serialization_alias=translate["proposal_unit_or_member"])
    page: int = 1
    limit: int = 20
    output_fields: list[str] = Field(default_factory=list)

    async def do(self) -> dict:
        params = self.model_dump(exclude_none=True, by_alias=True)
        logger.info("Listing bills with parameters: {}", params)
        return await make_api_request(
            url=f"{BASE_URL}/bills",
            params=params,
        )


class GetBillRequest(BaseModel):
    bill_no: str = Field(..., serialization_alias=translate["bill_no"])

    async def do(self) -> dict:
        logger.info("Getting bill detail for bill_no: {}", self.bill_no)
        return await make_api_request(
            url=f"{BASE_URL}/bills/{self.bill_no}",
        )


class GetBillMeetsRequest(_MeetingSearchFilters):
    bill_no: str = Field(..., serialization_alias=translate["bill_no"])
    term: int | None = Field(default=None, serialization_alias=translate["term"])
    meeting_code: str | None = Field(default=None, serialization_alias=translate["meeting_code"])
    session: int | None = Field(default=None, serialization_alias=translate["session"])
    meeting_type: str | None = Field(default=None, serialization_alias=translate["meeting_type"])
    member: str | None = Field(default=None, serialization_alias=translate["member"])
    date: str | None = Field(default=None, serialization_alias=translate["date"])
    committee_code: int | None = Field(default=None, serialization_alias=translate["committee_code"])
    meet_id: str | None = Field(default=None, serialization_alias=translate["meet_id"])
    related_bill_no: str | None = Field(default=None, serialization_alias=translate["bill_no_nested"])
    law_number: str | None = Field(default=None, serialization_alias=translate["law_number_nested"])
    page: int = 1
    limit: int = 20
    output_fields: list[str] = Field(default_factory=list)

    async def do(self) -> dict:
        params = self.model_dump(exclude_none=True, by_alias=True, exclude={"bill_no"})
        logger.info("Getting bill meets for bill_no: {}, params: {}", self.bill_no, params)
        return await make_api_request(
            url=f"{BASE_URL}/bills/{self.bill_no}/meets",
            params=params,
        )


class GetBillRelatedBillsRequest(BaseModel):
    bill_no: str = Field(..., serialization_alias=translate["bill_no"])

    async def do(self) -> dict:
        logger.info("Getting bill related bills for bill_no: {}", self.bill_no)
        return await make_api_request(
            url=f"{BASE_URL}/bills/{self.bill_no}/related_bills",
        )


class GetBillDocHtmlRequest(BaseModel):
    bill_no: str = Field(..., serialization_alias=translate["bill_no"])

    async def do(self) -> dict:
        logger.info("Getting bill doc html for bill_no: {}", self.bill_no)
        return await make_api_request(
            url=f"{BASE_URL}/bills/{self.bill_no}/doc_html",
        )


class ListCommitteesRequest(BaseModel):
    committee_type: int | None = Field(default=None, serialization_alias=translate["committee_type"])
    comt_cd: int | None = Field(default=None, serialization_alias=translate["comt_cd"])
    page: int = 1
    limit: int = 20
    output_fields: list[str] = Field(default_factory=list)

    async def do(self) -> dict:
        params = self.model_dump(exclude_none=True, by_alias=True)
        logger.info("Listing committees with parameters: {}", params)
        return await make_api_request(
            url=f"{BASE_URL}/committees",
            params=params,
        )


class GetCommitteeRequest(BaseModel):
    comt_cd: str = Field(..., serialization_alias=translate["comt_cd"])

    async def do(self) -> dict:
        logger.info("Getting committee detail for comt_cd: {}", self.comt_cd)
        return await make_api_request(
            url=f"{BASE_URL}/committees/{self.comt_cd}",
        )


class GetCommitteeMeetsRequest(_MeetingSearchFilters):
    comt_cd: str = Field(..., serialization_alias=translate["comt_cd"])
    term: int | None = Field(default=None, serialization_alias=translate["term"])
    meeting_code: str | None = Field(default=None, serialization_alias=translate["meeting_code"])
    session: int | None = Field(default=None, serialization_alias=translate["session"])
    meeting_type: str | None = Field(default=None, serialization_alias=translate["meeting_type"])
    member: str | None = Field(default=None, serialization_alias=translate["member"])
    date: str | None = Field(default=None, serialization_alias=translate["date"])
    committee_code: int | None = Field(default=None, serialization_alias=translate["committee_code"])
    meet_id: str | None = Field(default=None, serialization_alias=translate["meet_id"])
    bill_no: str | None = Field(default=None, serialization_alias=translate["bill_no_nested"])
    law_number: str | None = Field(default=None, serialization_alias=translate["law_number_nested"])
    page: int = 1
    limit: int = 20
    output_fields: list[str] = Field(default_factory=list)

    async def do(self) -> dict:
        params = self.model_dump(exclude_none=True, by_alias=True, exclude={"comt_cd"})
        logger.info("Getting committee meets for comt_cd: {}, params: {}", self.comt_cd, params)
        return await make_api_request(
            url=f"{BASE_URL}/committees/{self.comt_cd}/meets",
            params=params,
        )


class ListGazettesRequest(BaseModel):
    gazette_id: str | None = Field(default=None, serialization_alias=translate["gazette_id"])
    volume: int | None = Field(default=None, serialization_alias=translate["volume"])
    page: int = 1
    limit: int = 20
    output_fields: list[str] = Field(default_factory=list)

    async def do(self) -> dict:
        params = self.model_dump(exclude_none=True, by_alias=True)
        logger.info("Listing gazettes with parameters: {}", params)
        return await make_api_request(
            url=f"{BASE_URL}/gazettes",
            params=params,
        )


class GetGazetteRequest(BaseModel):
    gazette_id: str = Field(..., serialization_alias=translate["gazette_id"])

    async def do(self) -> dict:
        logger.info("Getting gazette detail for gazette_id: {}", self.gazette_id)
        return await make_api_request(
            url=f"{BASE_URL}/gazettes/{self.gazette_id}",
        )


class GetGazetteAgendasRequest(BaseModel):
    gazette_id: str = Field(..., serialization_alias=translate["gazette_id"])
    gazette_number: str | None = Field(default=None, serialization_alias=translate["gazette_id"])
    volume: int | None = Field(default=None, serialization_alias=translate["volume"])
    issue: int | None = Field(default=None, serialization_alias=translate["issue"])
    booklet: int | None = Field(default=None, serialization_alias=translate["booklet"])
    term: int | None = Field(default=None, serialization_alias=translate["term"])
    meeting_date: str | None = Field(default=None, serialization_alias=translate["meeting_date"])
    page: int = 1
    limit: int = 20
    output_fields: list[str] = Field(default_factory=list)

    async def do(self) -> dict:
        params = self.model_dump(exclude_none=True, by_alias=True, exclude={"gazette_id"})
        logger.info("Getting gazette agendas for gazette_id: {}, params: {}", self.gazette_id, params)
        return await make_api_request(
            url=f"{BASE_URL}/gazettes/{self.gazette_id}/agendas",
            params=params,
        )


class ListGazetteAgendasRequest(BaseModel):
    gazette_id: str | None = Field(default=None, serialization_alias=translate["gazette_id"])
    volume: int | None = Field(default=None, serialization_alias=translate["volume"])
    issue: int | None = Field(default=None, serialization_alias=translate["issue"])
    booklet: int | None = Field(default=None, serialization_alias=translate["booklet"])
    term: int | None = Field(default=None, serialization_alias=translate["term"])
    meeting_date: str | None = Field(default=None, serialization_alias=translate["meeting_date"])
    page: int = 1
    limit: int = 20
    output_fields: list[str] = Field(default_factory=list)

    async def do(self) -> dict:
        params = self.model_dump(exclude_none=True, by_alias=True)
        logger.info("Listing gazette agendas with parameters: {}", params)
        return await make_api_request(
            url=f"{BASE_URL}/gazette_agendas",
            params=params,
        )


class GetGazetteAgendaRequest(BaseModel):
    gazette_agenda_id: str = Field(..., serialization_alias=translate["gazette_agenda_id"])

    async def do(self) -> dict:
        logger.info("Getting gazette agenda detail for gazette_agenda_id: {}", self.gazette_agenda_id)
        return await make_api_request(
            url=f"{BASE_URL}/gazette_agendas/{self.gazette_agenda_id}",
        )


class ListInterpellationsRequest(BaseModel):
    interpellation_member: str | None = Field(default=None, serialization_alias=translate["interpellation_member"])
    term: int | None = Field(default=None, serialization_alias=translate["term"])
    session: int | None = Field(default=None, serialization_alias=translate["session"])
    meeting_code: str | None = Field(default=None, serialization_alias=translate["meeting_code"])
    meeting_number: int | None = Field(default=None, serialization_alias=translate["meeting_number"])
    page: int = 1
    limit: int = 20
    output_fields: list[str] = Field(default_factory=list)

    async def do(self) -> dict:
        params = self.model_dump(exclude_none=True, by_alias=True)
        logger.info("Listing interpellations with parameters: {}", params)
        return await make_api_request(
            url=f"{BASE_URL}/interpellations",
            params=params,
        )


class GetInterpellationRequest(BaseModel):
    interpellation_id: str = Field(..., serialization_alias=translate["interpellation_id"])

    async def do(self) -> dict:
        logger.info("Getting interpellation detail for interpellation_id: {}", self.interpellation_id)
        return await make_api_request(
            url=f"{BASE_URL}/interpellations/{self.interpellation_id}",
        )


class GetLegislatorInterpellationsRequest(BaseModel):
    term: int = Field(..., serialization_alias=translate["term"])
    name: str
    interpellation_member: str | None = Field(default=None, serialization_alias=translate["interpellation_member"])
    term_query: int | None = Field(default=None, serialization_alias=translate["term"])
    session: int | None = Field(default=None, serialization_alias=translate["session"])
    meeting_code: str | None = Field(default=None, serialization_alias=translate["meeting_code"])
    meeting_number: int | None = Field(default=None, serialization_alias=translate["meeting_number"])
    page: int = 1
    limit: int = 20
    output_fields: list[str] = Field(default_factory=list)

    async def do(self) -> dict:
        params = self.model_dump(exclude_none=True, by_alias=True, exclude={"term", "name"})
        logger.info(
            "Getting legislator interpellations for term: {}, name: {}, params: {}", self.term, self.name, params
        )
        return await make_api_request(
            url=f"{BASE_URL}/legislators/{self.term}/{self.name}/interpellations",
            params=params,
        )


class ListIvodsRequest(BaseModel):
    term: int | None = Field(default=None, serialization_alias=translate["term"])
    session: int | None = Field(default=None, serialization_alias=translate["session"])
    meeting_code: str | None = Field(default=None, serialization_alias=translate["meeting_code_detailed"])
    member_name: str | None = Field(default=None, serialization_alias=translate["member_name"])
    committee_code: int | None = Field(default=None, serialization_alias=translate["committee_code_detailed"])
    meeting_code_data: str | None = Field(default=None, serialization_alias=translate["meeting_code_data"])
    date: str | None = Field(default=None, serialization_alias=translate["date"])
    video_type: str | None = Field(default=None, serialization_alias=translate["video_type"])
    page: int = 1
    limit: int = 20
    output_fields: list[str] = Field(default_factory=list)

    async def do(self) -> dict:
        params = self.model_dump(exclude_none=True, by_alias=True)
        logger.info("Listing IVODs with parameters: {}", params)
        return await make_api_request(
            url=f"{BASE_URL}/ivods",
            params=params,
        )


class GetIvodRequest(BaseModel):
    ivod_id: str = Field(..., serialization_alias=translate["ivod_id"])

    async def do(self) -> dict:
        logger.info("Getting IVOD detail for ivod_id: {}", self.ivod_id)
        return await make_api_request(
            url=f"{BASE_URL}/ivods/{self.ivod_id}",
        )


class GetMeetIvodsRequest(BaseModel):
    meet_id: str = Field(..., serialization_alias=translate["meet_id"])
    term: int | None = Field(default=None, serialization_alias=translate["term"])
    session: int | None = Field(default=None, serialization_alias=translate["session"])
    meeting_code: str | None = Field(default=None, serialization_alias=translate["meeting_code_detailed"])
    member_name: str | None = Field(default=None, serialization_alias=translate["member_name"])
    committee_code: int | None = Field(default=None, serialization_alias=translate["committee_code_detailed"])
    meeting_code_data: str | None = Field(default=None, serialization_alias=translate["meeting_code_data"])
    date: str | None = Field(default=None, serialization_alias=translate["date"])
    video_type: str | None = Field(default=None, serialization_alias=translate["video_type"])
    page: int = 1
    limit: int = 20
    output_fields: list[str] = Field(default_factory=list)

    async def do(self) -> dict:
        params = self.model_dump(exclude_none=True, by_alias=True, exclude={"meet_id"})
        logger.info("Getting meet IVODs for meet_id: {}, params: {}", self.meet_id, params)
        return await make_api_request(
            url=f"{BASE_URL}/meets/{self.meet_id}/ivods",
            params=params,
        )


class ListLawsRequest(BaseModel):
    law_number: str | None = Field(default=None, serialization_alias=translate["law_number"])
    category: str | None = Field(default=None, serialization_alias=translate["law_category"])
    parent_law_number: str | None = Field(default=None, serialization_alias=translate["parent_law_number"])
    law_status: str | None = Field(default=None, serialization_alias=translate["law_status"])
    authority: str | None = Field(default=None, serialization_alias=translate["authority"])
    latest_version_date: str | None = Field(default=None, serialization_alias=translate["latest_version_date"])
    page: int = 1
    limit: int = 20
    output_fields: list[str] = Field(default_factory=list)

    async def do(self) -> dict:
        params = self.model_dump(exclude_none=True, by_alias=True)
        logger.info("Listing laws with parameters: {}", params)
        return await make_api_request(
            url=f"{BASE_URL}/laws",
            params=params,
        )


class GetLawRequest(BaseModel):
    law_id: str = Field(..., serialization_alias=translate["law_id"])

    async def do(self) -> dict:
        logger.info("Getting law detail for law_id: {}", self.law_id)
        return await make_api_request(
            url=f"{BASE_URL}/laws/{self.law_id}",
        )


class GetLawProgressRequest(BaseModel):
    law_id: str = Field(..., serialization_alias=translate["law_id"])

    async def do(self) -> dict:
        logger.info("Getting law progress for law_id: {}", self.law_id)
        return await make_api_request(
            url=f"{BASE_URL}/laws/{self.law_id}/progress",
        )


class GetLawBillsRequest(BaseModel):
    law_id: str = Field(..., serialization_alias=translate["law_id"])
    term: int | None = Field(default=None, serialization_alias=translate["term"])
    session: int | None = Field(default=None, serialization_alias=translate["session"])
    bill_flow_status: str | None = Field(default=None, serialization_alias=translate["bill_flow_status"])
    bill_type: str | None = Field(default=None, serialization_alias=translate["bill_type"])
    proposer: str | None = Field(default=None, serialization_alias=translate["proposer"])
    co_proposer: str | None = Field(default=None, serialization_alias=translate["co_proposer"])
    law_number: str | None = Field(default=None, serialization_alias=translate["law_number"])
    bill_status: str | None = Field(default=None, serialization_alias=translate["bill_status"])
    meeting_code: str | None = Field(default=None, serialization_alias=translate["meeting_code"])
    proposal_source: str | None = Field(default=None, serialization_alias=translate["proposal_source"])
    bill_number: str | None = Field(default=None, serialization_alias=translate["bill_number"])
    proposal_number: str | None = Field(default=None, serialization_alias=translate["proposal_number"])
    reference_number: str | None = Field(default=None, serialization_alias=translate["reference_number"])
    article_number: str | None = Field(default=None, serialization_alias=translate["article_number"])
    proposal_date: str | None = Field(default=None, serialization_alias=translate["proposal_date"])
    proposal_unit_or_member: str | None = Field(default=None, serialization_alias=translate["proposal_unit_or_member"])
    page: int = 1
    limit: int = 20
    output_fields: list[str] = Field(default_factory=list)

    async def do(self) -> dict:
        params = self.model_dump(exclude_none=True, by_alias=True, exclude={"law_id"})
        logger.info("Getting law bills for law_id: {}, params: {}", self.law_id, params)
        return await make_api_request(
            url=f"{BASE_URL}/laws/{self.law_id}/bills",
            params=params,
        )


class GetLawVersionsRequest(BaseModel):
    law_id: str = Field(..., serialization_alias=translate["law_id"])
    law_number: str | None = Field(default=None, serialization_alias=translate["law_number"])
    version_number: str | None = Field(default=None, serialization_alias=translate["version_number"])
    date: str | None = Field(default=None, serialization_alias=translate["date"])
    action: str | None = Field(default=None, serialization_alias=translate["action"])
    main_proposer: str | None = Field(default=None, serialization_alias=translate["main_proposer"])
    progress: str | None = Field(default=None, serialization_alias=translate["progress"])
    current_version: str | None = Field(default=None, serialization_alias=translate["current_version"])
    page: int = 1
    limit: int = 20
    output_fields: list[str] = Field(default_factory=list)

    async def do(self) -> dict:
        params = self.model_dump(exclude_none=True, by_alias=True, exclude={"law_id"})
        logger.info("Getting law versions for law_id: {}, params: {}", self.law_id, params)
        return await make_api_request(
            url=f"{BASE_URL}/laws/{self.law_id}/versions",
            params=params,
        )


class ListLawVersionsRequest(BaseModel):
    law_number: str | None = Field(default=None, serialization_alias=translate["law_number"])
    version_number: str | None = Field(default=None, serialization_alias=translate["version_number"])
    date: str | None = Field(default=None, serialization_alias=translate["date"])
    action: str | None = Field(default=None, serialization_alias=translate["action"])
    main_proposer: str | None = Field(default=None, serialization_alias=translate["main_proposer"])
    progress: str | None = Field(default=None, serialization_alias=translate["progress"])
    current_version: str | None = Field(default=None, serialization_alias=translate["current_version"])
    page: int = 1
    limit: int = 20
    output_fields: list[str] = Field(default_factory=list)

    async def do(self) -> dict:
        params = self.model_dump(exclude_none=True, by_alias=True)
        logger.info("Listing law versions with parameters: {}", params)
        return await make_api_request(
            url=f"{BASE_URL}/law_versions",
            params=params,
        )


class GetLawVersionRequest(BaseModel):
    law_version_id: str = Field(..., serialization_alias=translate["law_version_id"])

    async def do(self) -> dict:
        logger.info("Getting law version detail for law_version_id: {}", self.law_version_id)
        return await make_api_request(
            url=f"{BASE_URL}/law_versions/{self.law_version_id}",
        )


class GetLawVersionContentsRequest(BaseModel):
    law_version_id: str = Field(..., serialization_alias=translate["law_version_id"])
    law_number: str | None = Field(default=None, serialization_alias=translate["law_number"])
    version_id: str | None = Field(default=None, serialization_alias=translate["version_id"])
    order: int | None = Field(default=None, serialization_alias=translate["order"])
    article_number: str | None = Field(default=None, serialization_alias=translate["law_article_number"])
    current_version_status: str | None = Field(default=None, serialization_alias=translate["current_version_status"])
    version_tracking: str | None = Field(default=None, serialization_alias=translate["version_tracking"])
    page: int = 1
    limit: int = 20
    output_fields: list[str] = Field(default_factory=list)

    async def do(self) -> dict:
        params = self.model_dump(exclude_none=True, by_alias=True, exclude={"law_version_id"})
        logger.info("Getting law version contents for law_version_id: {}, params: {}", self.law_version_id, params)
        return await make_api_request(
            url=f"{BASE_URL}/law_versions/{self.law_version_id}/contents",
            params=params,
        )


class ListLawContentsRequest(BaseModel):
    law_number: str | None = Field(default=None, serialization_alias=translate["law_number"])
    version_id: str | None = Field(default=None, serialization_alias=translate["version_id"])
    order: int | None = Field(default=None, serialization_alias=translate["order"])
    article_number: str | None = Field(default=None, serialization_alias=translate["law_article_number"])
    current_version_status: str | None = Field(default=None, serialization_alias=translate["current_version_status"])
    version_tracking: str | None = Field(default=None, serialization_alias=translate["version_tracking"])
    page: int = 1
    limit: int = 20
    output_fields: list[str] = Field(default_factory=list)

    async def do(self) -> dict:
        params = self.model_dump(exclude_none=True, by_alias=True)
        logger.info("Listing law contents with parameters: {}", params)
        return await make_api_request(
            url=f"{BASE_URL}/law_contents",
            params=params,
        )


class GetLawContentRequest(BaseModel):
    law_content_id: str = Field(..., serialization_alias=translate["law_content_id"])

    async def do(self) -> dict:
        logger.info("Getting law content detail for law_content_id: {}", self.law_content_id)
        return await make_api_request(
            url=f"{BASE_URL}/law_contents/{self.law_content_id}",
        )


# Legislators API models


class ListLegislatorsRequest(BaseModel):
    term: int | None = Field(default=None, serialization_alias=translate["term"])
    party: str | None = Field(default=None, serialization_alias=translate["party"])
    district_name: str | None = Field(default=None, serialization_alias=translate["district_name"])
    legislator_id: int | None = Field(default=None, serialization_alias=translate["legislator_id"])
    legislator_name: str | None = Field(default=None, serialization_alias=translate["legislator_name"])
    page: int = 1
    limit: int = 20
    output_fields: list[str] = Field(default_factory=list)

    async def do(self) -> dict:
        params = self.model_dump(exclude_none=True, by_alias=True)
        logger.info("Listing legislators with parameters: {}", params)
        return await make_api_request(
            url=f"{BASE_URL}/legislators",
            params=params,
        )


class GetLegislatorRequest(BaseModel):
    term: int = Field(...)
    name: str = Field(...)

    async def do(self) -> dict:
        logger.info("Getting legislator detail for term: {}, name: {}", self.term, self.name)
        return await make_api_request(
            url=f"{BASE_URL}/legislators/{self.term}/{self.name}",
        )


class GetLegislatorProposeBillsRequest(BaseModel):
    term: int = Field(...)
    name: str = Field(...)
    # Bill search parameters
    bill_term: int | None = Field(default=None, serialization_alias=translate["term"])
    session: int | None = Field(default=None, serialization_alias=translate["session"])
    bill_flow_status: str | None = Field(default=None, serialization_alias=translate["bill_flow_status"])
    bill_type: str | None = Field(default=None, serialization_alias=translate["bill_type"])
    proposer: str | None = Field(default=None, serialization_alias=translate["proposer"])
    co_proposer: str | None = Field(default=None, serialization_alias=translate["co_proposer"])
    law_number: str | None = Field(default=None, serialization_alias=translate["law_number"])
    bill_status: str | None = Field(default=None, serialization_alias=translate["bill_status"])
    meeting_code: str | None = Field(default=None, serialization_alias=translate["meeting_code"])
    proposal_source: str | None = Field(default=None, serialization_alias=translate["proposal_source"])
    bill_number: str | None = Field(default=None, serialization_alias=translate["bill_number"])
    proposal_number: str | None = Field(default=None, serialization_alias=translate["proposal_number"])
    reference_number: str | None = Field(default=None, serialization_alias=translate["reference_number"])
    article_number: str | None = Field(default=None, serialization_alias=translate["article_number"])
    proposal_date: str | None = Field(default=None, serialization_alias=translate["proposal_date"])
    proposal_unit_or_member: str | None = Field(default=None, serialization_alias=translate["proposal_unit_or_member"])
    page: int = 1
    limit: int = 20
    output_fields: list[str] = Field(default_factory=list)

    async def do(self) -> dict:
        params = self.model_dump(exclude_none=True, by_alias=True, exclude={"term", "name"})
        logger.info("Getting legislator propose bills for term: {}, name: {}, params: {}", self.term, self.name, params)
        return await make_api_request(
            url=f"{BASE_URL}/legislators/{self.term}/{self.name}/propose_bills",
            params=params,
        )


class GetLegislatorCosignBillsRequest(BaseModel):
    term: int = Field(...)
    name: str = Field(...)
    # Bill search parameters
    bill_term: int | None = Field(default=None, serialization_alias=translate["term"])
    session: int | None = Field(default=None, serialization_alias=translate["session"])
    bill_flow_status: str | None = Field(default=None, serialization_alias=translate["bill_flow_status"])
    bill_type: str | None = Field(default=None, serialization_alias=translate["bill_type"])
    proposer: str | None = Field(default=None, serialization_alias=translate["proposer"])
    co_proposer: str | None = Field(default=None, serialization_alias=translate["co_proposer"])
    law_number: str | None = Field(default=None, serialization_alias=translate["law_number"])
    bill_status: str | None = Field(default=None, serialization_alias=translate["bill_status"])
    meeting_code: str | None = Field(default=None, serialization_alias=translate["meeting_code"])
    proposal_source: str | None = Field(default=None, serialization_alias=translate["proposal_source"])
    bill_number: str | None = Field(default=None, serialization_alias=translate["bill_number"])
    proposal_number: str | None = Field(default=None, serialization_alias=translate["proposal_number"])
    reference_number: str | None = Field(default=None, serialization_alias=translate["reference_number"])
    article_number: str | None = Field(default=None, serialization_alias=translate["article_number"])
    proposal_date: str | None = Field(default=None, serialization_alias=translate["proposal_date"])
    proposal_unit_or_member: str | None = Field(default=None, serialization_alias=translate["proposal_unit_or_member"])
    page: int = 1
    limit: int = 20
    output_fields: list[str] = Field(default_factory=list)

    async def do(self) -> dict:
        params = self.model_dump(exclude_none=True, by_alias=True, exclude={"term", "name"})
        logger.info("Getting legislator cosign bills for term: {}, name: {}, params: {}", self.term, self.name, params)
        return await make_api_request(
            url=f"{BASE_URL}/legislators/{self.term}/{self.name}/cosign_bills",
            params=params,
        )


class GetLegislatorMeetsRequest(_MeetingSearchFilters):
    term: int = Field(...)
    name: str = Field(...)
    # Meet search parameters
    meet_term: int | None = Field(default=None, serialization_alias=translate["term"])
    meeting_code: str | None = Field(default=None, serialization_alias=translate["meeting_code"])
    session: int | None = Field(default=None, serialization_alias=translate["session"])
    meeting_type: str | None = Field(default=None, serialization_alias=translate["meeting_type"])
    member: str | None = Field(default=None, serialization_alias=translate["member"])
    date: str | None = Field(default=None, serialization_alias=translate["date"])
    committee_code: int | None = Field(default=None, serialization_alias=translate["committee_code"])
    meet_id: str | None = Field(default=None, serialization_alias=translate["meet_id"])
    bill_no_nested: str | None = Field(default=None, serialization_alias=translate["bill_no_nested"])
    law_number_nested: str | None = Field(default=None, serialization_alias=translate["law_number_nested"])
    page: int = 1
    limit: int = 20
    output_fields: list[str] = Field(default_factory=list)

    async def do(self) -> dict:
        params = self.model_dump(exclude_none=True, by_alias=True, exclude={"term", "name"})
        logger.info("Getting legislator meets for term: {}, name: {}, params: {}", self.term, self.name, params)
        return await make_api_request(
            url=f"{BASE_URL}/legislators/{self.term}/{self.name}/meets",
            params=params,
        )


class ListMeetsRequest(_MeetingSearchFilters):
    term: int | None = Field(default=None, serialization_alias=translate["term"])
    meeting_code: str | None = Field(default=None, serialization_alias=translate["meeting_code"])
    session: int | None = Field(default=None, serialization_alias=translate["session"])
    meeting_type: str | None = Field(default=None, serialization_alias=translate["meeting_type"])
    meeting_attendee: str | None = Field(default=None, serialization_alias=translate["meeting_attendee"])
    date: str | None = Field(default=None, serialization_alias=translate["date"])
    committee_code: int | None = Field(default=None, serialization_alias=translate["committee_code"])
    meeting_id: str | None = Field(default=None, serialization_alias=translate["meeting_id"])
    meeting_bills_bill_no: str | None = Field(default=None, serialization_alias=translate["meeting_bills_bill_no"])
    meeting_bills_law_no: str | None = Field(default=None, serialization_alias=translate["meeting_bills_law_no"])
    page: int = 1
    limit: int = 20
    output_fields: list[str] = Field(default_factory=list)

    async def do(self) -> dict:
        params = self.model_dump(exclude_none=True, by_alias=True)
        logger.info("Listing meets with parameters: {}", params)
        return await make_api_request(
            url=f"{BASE_URL}/meets",
            params=params,
        )


class GetMeetRequest(BaseModel):
    meet_id: str = Field(...)

    async def do(self) -> dict:
        logger.info("Getting meet detail for meet_id: {}", self.meet_id)
        return await make_api_request(
            url=f"{BASE_URL}/meets/{self.meet_id}",
        )


class GetMeetBillsRequest(BaseModel):
    meet_id: str = Field(...)
    term: int | None = Field(default=None, serialization_alias=translate["term"])
    session: int | None = Field(default=None, serialization_alias=translate["session"])
    bill_flow_status: str | None = Field(default=None, serialization_alias=translate["bill_flow_status"])
    bill_type: str | None = Field(default=None, serialization_alias=translate["bill_type"])
    proposer: str | None = Field(default=None, serialization_alias=translate["proposer"])
    co_proposer: str | None = Field(default=None, serialization_alias=translate["co_proposer"])
    law_number: str | None = Field(default=None, serialization_alias=translate["law_number"])
    bill_status: str | None = Field(default=None, serialization_alias=translate["bill_status"])
    meeting_code: str | None = Field(default=None, serialization_alias=translate["meeting_code"])
    proposal_source: str | None = Field(default=None, serialization_alias=translate["proposal_source"])
    bill_number: str | None = Field(default=None, serialization_alias=translate["bill_number"])
    proposal_number: str | None = Field(default=None, serialization_alias=translate["proposal_number"])
    reference_number: str | None = Field(default=None, serialization_alias=translate["reference_number"])
    article_number: str | None = Field(default=None, serialization_alias=translate["article_number"])
    proposal_date: str | None = Field(default=None, serialization_alias=translate["proposal_date"])
    proposal_unit_or_member: str | None = Field(default=None, serialization_alias=translate["proposal_unit_or_member"])
    page: int = 1
    limit: int = 20
    output_fields: list[str] = Field(default_factory=list)

    async def do(self) -> dict:
        params = self.model_dump(exclude_none=True, by_alias=True, exclude={"meet_id"})
        logger.info("Getting meet bills for meet_id: {}, params: {}", self.meet_id, params)
        return await make_api_request(
            url=f"{BASE_URL}/meets/{self.meet_id}/bills",
            params=params,
        )


class GetMeetInterpellationsRequest(BaseModel):
    meet_id: str = Field(...)
    interpellation_member: str | None = Field(default=None, serialization_alias=translate["interpellation_member"])
    term: int | None = Field(default=None, serialization_alias=translate["term"])
    session: int | None = Field(default=None, serialization_alias=translate["session"])
    meeting_code: str | None = Field(default=None, serialization_alias=translate["meeting_code"])
    meeting_number: int | None = Field(default=None, serialization_alias=translate["meeting_number"])
    page: int = 1
    limit: int = 20
    output_fields: list[str] = Field(default_factory=list)

    async def do(self) -> dict:
        params = self.model_dump(exclude_none=True, by_alias=True, exclude={"meet_id"})
        logger.info("Getting meet interpellations for meet_id: {}, params: {}", self.meet_id, params)
        return await make_api_request(
            url=f"{BASE_URL}/meets/{self.meet_id}/interpellations",
            params=params,
        )


class _SpeechFilters(_ListRequest):
    term: int | None = Field(default=None, serialization_alias=translate["term"])
    session: int | None = Field(default=None, serialization_alias=translate["session"])
    meeting_code: str | None = Field(default=None, serialization_alias=translate["meeting_code"])
    meeting_type: str | None = Field(default=None, serialization_alias=translate["meeting_type"])
    committee_code: int | None = Field(default=None, serialization_alias=translate["committee_code"])
    gazette_id: str | None = Field(default=None, serialization_alias=translate["gazette_id"])
    gazette_agenda_id: str | None = Field(default=None, serialization_alias=translate["gazette_agenda_id"])
    document_id: str | None = Field(default=None, serialization_alias=translate["document_id"])
    date: str | None = Field(default=None, serialization_alias=translate["date"])
    order: SpeechOrder | None = Field(default=None, serialization_alias=translate["order"])
    block_type: SpeechBlockType | None = Field(default=None, serialization_alias=translate["block_type"])
    speaker: str | None = Field(default=None, serialization_alias=translate["speaker"])
    speaker_role: SpeakerRole | None = Field(default=None, serialization_alias=translate["speaker_role"])
    speaker_original: str | None = Field(default=None, serialization_alias=translate["speaker_original"])
    questioning_member: str | None = Field(default=None, serialization_alias=translate["questioning_member"])
    time_source: SpeechTimeSource | None = Field(default=None, serialization_alias=translate["time_source"])

    async def _get_speeches(self, path: str, *, exclude: set[str] | None = None) -> dict:
        if not isinstance(self.order, str):
            return await self._get_page(path, exclude=exclude)

        params = self.model_dump(mode="json", exclude_none=True, by_alias=True, exclude=(exclude or set()) | {"order"})
        query = httpx.QueryParams(params)
        # Upstream parses ranges only as bare field:start,end tokens, without "=".
        return await make_api_request(url=f"{BASE_URL}{path}?{query}&{quote(translate['order'])}:{self.order}")


class _SpeechListRequest(_SpeechFilters):
    ivod_id: int | None = Field(default=None, serialization_alias=translate["ivod_id"])


class ListSpeechesRequest(_SpeechListRequest):
    async def do(self) -> dict:
        return await self._get_speeches("/speeches")


class GetSpeechRequest(BaseModel):
    speech_id: str

    async def do(self) -> dict:
        return await make_api_request(url=f"{BASE_URL}/speeches/{quote(self.speech_id, safe='')}")


class GetMeetSpeechesRequest(_SpeechListRequest):
    meet_id: str

    async def do(self) -> dict:
        return await self._get_speeches(f"/meets/{quote(self.meet_id, safe='')}/speeches", exclude={"meet_id"})


class GetMeetSectionSpeechesRequest(_SpeechListRequest):
    section_id: str

    async def do(self) -> dict:
        return await self._get_speeches(
            f"/meet_sections/{quote(self.section_id, safe='')}/speeches",
            exclude={"section_id"},
        )


class GetIvodSpeechesRequest(_SpeechFilters):
    ivod_id: str
    ivod_id_query: int | None = Field(default=None, serialization_alias=translate["ivod_id"])

    async def do(self) -> dict:
        return await self._get_speeches(f"/ivods/{quote(self.ivod_id, safe='')}/speeches", exclude={"ivod_id"})


class _MeetSectionFilters(_ListRequest):
    term: int | None = Field(default=None, serialization_alias=translate["term"])
    meeting_code: str | None = Field(default=None, serialization_alias=translate["meeting_code"])
    meeting_type: str | None = Field(default=None, serialization_alias=translate["meeting_type"])
    splitter: MeetingSplitter | None = Field(default=None, serialization_alias=translate["splitter"])
    date: str | None = Field(default=None, serialization_alias=translate["date"])
    document_id: str | None = Field(default=None, serialization_alias=translate["document_id"])
    unit_order: int | None = Field(default=None, serialization_alias=translate["unit_order"])
    unit_type: str | None = Field(default=None, serialization_alias=translate["unit_type"])
    section_type: SectionType | None = Field(default=None, serialization_alias=translate["section_type"])
    label: str | None = Field(default=None, serialization_alias=translate["label"])
    speaker: str | None = Field(default=None, serialization_alias=translate["speaker"])


class ListMeetSectionsRequest(_MeetSectionFilters):
    async def do(self) -> dict:
        return await self._get_page("/meet_sections")


class GetMeetSectionRequest(BaseModel):
    section_id: str

    async def do(self) -> dict:
        return await make_api_request(url=f"{BASE_URL}/meet_sections/{quote(self.section_id, safe='')}")


class GetMeetSectionsRequest(_MeetSectionFilters):
    meet_id: str

    async def do(self) -> dict:
        return await self._get_page(f"/meets/{quote(self.meet_id, safe='')}/meet_sections", exclude={"meet_id"})


class _RelatedMeetingFilters(_MeetingSearchFilters, _ListRequest):
    term: int | None = Field(default=None, serialization_alias=translate["term"])
    meeting_code: str | None = Field(default=None, serialization_alias=translate["meeting_code"])
    session: int | None = Field(default=None, serialization_alias=translate["session"])
    meeting_type: str | None = Field(default=None, serialization_alias=translate["meeting_type"])
    member: str | None = Field(default=None, serialization_alias=translate["member"])
    date: str | None = Field(default=None, serialization_alias=translate["date"])
    committee_code: int | None = Field(default=None, serialization_alias=translate["committee_code"])
    meet_id: str | None = Field(default=None, serialization_alias=translate["meet_id"])
    bill_no: str | None = Field(default=None, serialization_alias=translate["bill_no_nested"])
    law_number: str | None = Field(default=None, serialization_alias=translate["law_number_nested"])


class GetSpeechMeetsRequest(_RelatedMeetingFilters):
    speech_id: str

    async def do(self) -> dict:
        return await self._get_page(f"/speeches/{quote(self.speech_id, safe='')}/meets", exclude={"speech_id"})


class GetMeetSectionMeetsRequest(_RelatedMeetingFilters):
    section_id: str

    async def do(self) -> dict:
        return await self._get_page(f"/meet_sections/{quote(self.section_id, safe='')}/meets", exclude={"section_id"})


class ListVotesRequest(BaseModel):
    term: int | None = Field(default=None, serialization_alias=translate["term"])
    meeting_code: str | None = Field(default=None, serialization_alias=translate["meeting_code"])
    vote_type: str | None = Field(default=None, serialization_alias=translate["vote_type"])
    vote_time: str | None = Field(default=None, serialization_alias=translate["vote_time"])
    voting_member: str | None = Field(default=None, serialization_alias=translate["voting_member"])
    agreeing_member: str | None = Field(default=None, serialization_alias=translate["agreeing_member"])
    opposing_member: str | None = Field(default=None, serialization_alias=translate["opposing_member"])
    abstaining_member: str | None = Field(default=None, serialization_alias=translate["abstaining_member"])
    gazette_document_id: str | None = Field(default=None, serialization_alias=translate["gazette_document_id"])
    page: int = 1
    limit: int = 20
    output_fields: list[str] = Field(default_factory=list)

    async def do(self) -> dict:
        params = self.model_dump(exclude_none=True, by_alias=True)
        logger.info("Listing votes with parameters: {}", params)
        return await make_api_request(
            url=f"{BASE_URL}/votes",
            params=params,
        )


class GetVoteRequest(BaseModel):
    vote_id: str

    async def do(self) -> dict:
        logger.info("Getting vote detail for vote_id: {}", self.vote_id)
        return await make_api_request(
            url=f"{BASE_URL}/votes/{self.vote_id}",
        )


class GetVoteMeetsRequest(_MeetingSearchFilters):
    vote_id: str
    term: int | None = Field(default=None, serialization_alias=translate["term"])
    meeting_code: str | None = Field(default=None, serialization_alias=translate["meeting_code"])
    session: int | None = Field(default=None, serialization_alias=translate["session"])
    meeting_type: str | None = Field(default=None, serialization_alias=translate["meeting_type"])
    member: str | None = Field(default=None, serialization_alias=translate["member"])
    date: str | None = Field(default=None, serialization_alias=translate["date"])
    committee_code: int | None = Field(default=None, serialization_alias=translate["committee_code"])
    meet_id: str | None = Field(default=None, serialization_alias=translate["meet_id"])
    bill_no: str | None = Field(default=None, serialization_alias=translate["bill_no_nested"])
    law_number: str | None = Field(default=None, serialization_alias=translate["law_number_nested"])
    page: int = 1
    limit: int = 20
    output_fields: list[str] = Field(default_factory=list)

    async def do(self) -> dict:
        params = self.model_dump(exclude_none=True, by_alias=True, exclude={"vote_id"})
        logger.info("Getting vote meets for vote_id: {}, params: {}", self.vote_id, params)
        return await make_api_request(
            url=f"{BASE_URL}/votes/{self.vote_id}/meets",
            params=params,
        )
