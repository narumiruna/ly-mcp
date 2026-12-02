from typing import Annotated

import typer
from pydantic import TypeAdapter
from pydantic import ValidationError

from lymcp import api
from lymcp.commands.support import Agency
from lymcp.commands.support import DataSplitter
from lymcp.commands.support import Fields
from lymcp.commands.support import HasAiTranscript
from lymcp.commands.support import HasGazetteSpeeches
from lymcp.commands.support import MeetingAttribute
from lymcp.commands.support import _fields
from lymcp.commands.support import _run

app = typer.Typer(no_args_is_help=True, help="Query gazette speeches.")

SpeechOrderOption = Annotated[
    str | None,
    typer.Option(help="Order in the gazette document, starting at 0. Use 141,143 for an inclusive range."),
]
SpeechSpeaker = Annotated[str | None, typer.Option(help="Normalized speaker name.")]
SpeechIvodId = Annotated[int | None, typer.Option(help="Filter by Full IVOD ID.")]
_order_adapter = TypeAdapter(api.SpeechOrder)


def _speech_order(value: str | None) -> api.SpeechOrder | None:
    if value is None:
        return None
    try:
        return _order_adapter.validate_python(value)
    except ValidationError as exc:
        raise typer.BadParameter(
            "Use a non-negative integer or an inclusive range in ascending order, such as 141,143.",
            param_hint="--order",
        ) from exc


@app.command("list")
def list_speeches(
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
    """List gazette speeches. Use --document-id with --order to select orders in one document."""
    _run(
        api.ListSpeechesRequest(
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
        "Failed to list speeches",
    )


@app.command("get")
def get_speech(speech_id: str) -> None:
    """Get gazette speech details."""
    _run(api.GetSpeechRequest(speech_id=speech_id), "Failed to get speech")


@app.command("meets")
def get_speech_meets(
    speech_id: str,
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
    """Get meetings for a gazette speech."""
    _run(
        api.GetSpeechMeetsRequest(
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
            page=page,
            limit=limit,
            output_fields=_fields(fields),
            meeting_attribute=meeting_attribute,
            agency=agency,
            data_splitter=data_splitter,
            has_ai_transcript=has_ai_transcript,
            has_gazette_speeches=has_gazette_speeches,
        ),
        "Failed to get speech meetings",
    )
