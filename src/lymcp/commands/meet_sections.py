from typing import Annotated

import typer

from lymcp import api
from lymcp.commands.speeches import SpeechIvodId
from lymcp.commands.speeches import SpeechOrderOption
from lymcp.commands.speeches import SpeechSpeaker
from lymcp.commands.speeches import _speech_order
from lymcp.commands.support import Agency
from lymcp.commands.support import DataSplitter
from lymcp.commands.support import Fields
from lymcp.commands.support import HasAiTranscript
from lymcp.commands.support import HasGazetteSpeeches
from lymcp.commands.support import MeetingAttribute
from lymcp.commands.support import _fields
from lymcp.commands.support import _run

app = typer.Typer(no_args_is_help=True, help="Query meeting sections in gazette documents.")

SectionId = Annotated[str, typer.Argument(help="Quote the section ID, for example '委員會-11-5-20-18|3|4'.")]
SectionSpeaker = Annotated[str | None, typer.Option(help="Speaker name as written in the gazette.")]


@app.command("list")
def list_meet_sections(
    term: int | None = None,
    meeting_code: str | None = None,
    meeting_type: str | None = None,
    splitter: api.MeetingSplitter | None = None,
    date: str | None = None,
    document_id: str | None = None,
    unit_order: int | None = None,
    unit_type: str | None = None,
    section_type: api.SectionType | None = None,
    label: str | None = None,
    speaker: SectionSpeaker = None,
    page: int = 1,
    limit: int = 20,
    fields: Fields = None,
) -> None:
    """List meeting sections."""
    _run(
        api.ListMeetSectionsRequest(
            term=term,
            meeting_code=meeting_code,
            meeting_type=meeting_type,
            splitter=splitter,
            date=date,
            document_id=document_id,
            unit_order=unit_order,
            unit_type=unit_type,
            section_type=section_type,
            label=label,
            speaker=speaker,
            page=page,
            limit=limit,
            output_fields=_fields(fields),
        ),
        "Failed to list meeting sections",
    )


@app.command("get")
def get_meet_section(section_id: SectionId) -> None:
    """Get meeting section details."""
    _run(api.GetMeetSectionRequest(section_id=section_id), "Failed to get meeting section")


@app.command("meets")
def get_meet_section_meets(
    section_id: SectionId,
    term: int | None = None,
    meeting_code: str | None = None,
    session: int | None = None,
    meeting_type: str | None = None,
    member: str | None = None,
    date: str | None = None,
    committee_code: int | None = None,
    meet_id: str | None = None,
    bill_no: str | None = None,
    law_number: str | None = None,
    page: int = 1,
    limit: int = 20,
    fields: Fields = None,
    meeting_attribute: MeetingAttribute = None,
    agency: Agency = None,
    data_splitter: DataSplitter = None,
    has_ai_transcript: HasAiTranscript = None,
    has_gazette_speeches: HasGazetteSpeeches = None,
) -> None:
    """Get meetings for a meeting section."""
    _run(
        api.GetMeetSectionMeetsRequest(
            section_id=section_id,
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
            page=page,
            limit=limit,
            output_fields=_fields(fields),
            meeting_attribute=meeting_attribute,
            agency=agency,
            data_splitter=data_splitter,
            has_ai_transcript=has_ai_transcript,
            has_gazette_speeches=has_gazette_speeches,
        ),
        "Failed to get section meetings",
    )


@app.command("speeches")
def get_meet_section_speeches(
    section_id: SectionId,
    term: int | None = None,
    session: int | None = None,
    meeting_code: str | None = None,
    meeting_type: str | None = None,
    committee_code: int | None = None,
    gazette_id: str | None = None,
    gazette_agenda_id: str | None = None,
    document_id: str | None = None,
    date: str | None = None,
    order: SpeechOrderOption = None,
    block_type: api.SpeechBlockType | None = None,
    speaker: SpeechSpeaker = None,
    speaker_role: api.SpeakerRole | None = None,
    speaker_original: str | None = None,
    questioning_member: str | None = None,
    time_source: api.SpeechTimeSource | None = None,
    ivod_id: SpeechIvodId = None,
    page: int = 1,
    limit: int = 20,
    fields: Fields = None,
) -> None:
    """Get speeches from the section's gazette document. Use --order with the section's speech bounds."""
    _run(
        api.GetMeetSectionSpeechesRequest(
            section_id=section_id,
            term=term,
            session=session,
            meeting_code=meeting_code,
            meeting_type=meeting_type,
            committee_code=committee_code,
            gazette_id=gazette_id,
            gazette_agenda_id=gazette_agenda_id,
            document_id=document_id,
            date=date,
            order=_speech_order(order),
            block_type=block_type,
            speaker=speaker,
            speaker_role=speaker_role,
            speaker_original=speaker_original,
            questioning_member=questioning_member,
            time_source=time_source,
            ivod_id=ivod_id,
            page=page,
            limit=limit,
            output_fields=_fields(fields),
        ),
        "Failed to get section document speeches",
    )
