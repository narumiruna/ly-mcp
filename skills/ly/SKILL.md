---
name: ly
description: Use the `ly` CLI and summarize its JSON when a user asks about Taiwan Legislative Yuan bills, laws, amendment history, proposals, legislators, committees, votes, interpellations, gazettes, meetings, meeting sections, gazette speeches, IVOD recordings, or speech timestamps in a full meeting video.
---

# ly

## Overview

Use `ly` to query Taiwan Legislative Yuan API v2 from the terminal and summarize the result for the user.

Prefer running the CLI over guessing from memory. The CLI returns JSON by default, so inspect the fields you need and synthesize a concise answer instead of dumping the full payload unless the user asks for raw output.

## Installation

If `ly` is not available, install it with:

```bash
uv tool install lymcp
```

## Command Selection

- Run `ly ...` directly when the command is installed.
- If `ly` is missing, install it with `uv tool install lymcp`, then retry the same `ly ...` command.
- If installation fails because `uv` is missing, network access is restricted, package resolution fails, or the published version does not include `ly`, report the prerequisite clearly.

## Command Map

- Use `stat` for API statistics.
- Use `bills list` to find bills by term, session, bill type, proposer, date, status, law number, or other bill filters.
- Use `bills get BILL_NO` after a bill number is known.
- Use `bills related BILL_NO`, `bills meets BILL_NO`, and `bills doc-html BILL_NO` for related bills, deliberation records, and bill document HTML; `bills meets` supports meeting, attendee, committee, related-bill, and law filters.
- Use `laws list` to resolve a law number or law ID from a law name, category, status, authority, or latest version date.
- Use `laws get LAW_ID`, `laws progress LAW_ID`, `laws bills LAW_ID`, and `laws versions LAW_ID` after a law ID is known.
- Use `law-versions list`, `law-versions get LAW_VERSION_ID`, and `law-versions contents LAW_VERSION_ID` for amendment/version workflows.
- Use `law-contents list` and `law-contents get LAW_CONTENT_ID` for article text and article-level lookups.
- Use `meets list` after the user gives a term, session, meeting type, date, committee code, attendee, or meeting ID.
- Use `--meeting-attribute`, `--agency`, and `--data-splitter` to filter meeting results by subject, agency, or how the meeting record was split.
- Use `--has-ai-transcript` or `--no-ai-transcript` and `--has-gazette-speeches` or `--no-gazette-speeches` to require or exclude these records.
- Use `meets get MEET_ID`, `meets bills MEET_ID`, `meets interpellations MEET_ID`, and `meets ivods MEET_ID` after a meeting ID is known.
- Use `meets speeches MEET_ID` for meeting speeches and `meets meet-sections MEET_ID` for its section list.
- Use `speeches list` to find gazette speeches by speaker, document, meeting, or IVOD ID.
- Use `speeches get SPEECH_ID` for a speech and `speeches meets SPEECH_ID` for its meeting.
- Use `meet-sections list` to find sections across meetings, `meet-sections get SECTION_ID` for section details, and `meet-sections meets SECTION_ID` for the associated meeting.
- Use `meet-sections speeches SECTION_ID` for speeches in the section's gazette document.
- Use `votes list` to find votes by term, meeting, vote type or time, member position, or gazette document ID; use `votes get VOTE_ID` and `votes meets VOTE_ID` after a vote ID is known.
- Use `legislators list` to resolve legislators by term, party, district, ID, or name.
- Use `legislators get TERM NAME`, `legislators propose-bills TERM NAME`, `legislators cosign-bills TERM NAME`, `legislators meets TERM NAME`, and `legislators interpellations TERM NAME` for legislator-scoped workflows.
- Use `committees list`, `committees get COMT_CD`, and `committees meets COMT_CD` for committee workflows.
- Use `gazettes list`, `gazettes get GAZETTE_ID`, `gazettes agendas GAZETTE_ID`, `gazette-agendas list`, and `gazette-agendas get GAZETTE_AGENDA_ID` for gazette workflows; `gazettes agendas` also accepts `--gazette-number` as the documented query-level filter.
- Use `interpellations list` and `interpellations get INTERPELLATION_ID` for interpellation workflows.
- Use `--meeting-number` for the earliest meeting that published an interpellation, or `--meeting-code` for any plenary meeting that published it.
- Use `ivods list` and `ivods get IVOD_ID` for Legislative Yuan video records.
- Use `ivods speeches IVOD_ID` with the ID of a Full IVOD recording to get gazette speeches and their video offsets in `影片.秒數` when available.

## Query Workflow

1. Choose the narrowest command group for the requested record.
2. If the user gives a name but the CLI command needs an ID, run the relevant `list` command first with narrow filters and a small `--limit`.
3. Use IDs returned by list commands in detail or nested-resource commands.
4. For date-sensitive meeting questions, compare Asia/Taipei dates:
   - `latest known`: use upstream ordering and do not remove scheduled future records.
   - `latest occurred`: only use records whose relevant date is on or before the reference date.
   - `next scheduled`: only use records whose relevant date is after the reference date.
5. Use `--fields` to request upstream output fields when you need a smaller payload.
6. Use `--compact` when piping JSON to another tool. Use `--output PATH` when saving a successful response to a file.
7. Summarize the result in the user's language. Include the exact command when reproducibility helps.

### Speeches in a meeting section

1. Run `meets meet-sections MEET_ID` to find a section, then read its `發言起` and `發言迄` values.
2. Run `meet-sections speeches 'SECTION_ID' --order START,END`, using those values as inclusive bounds.
   - Quote section IDs because they contain `|`.
   - Get subsequent pages when needed.
   - Without `--order`, the command lists speeches from the whole source document, not just the section.

## Output And Error Handling

- Successful CLI calls print JSON to stdout.
- HTTP errors print a JSON error envelope to stderr and exit non-zero.
- A JSON response with `"error": true` can also mean that the upstream API did not find a record.
- Do not invent unsupported flags or commands. Run `ly --help` or `ly <group> <command> --help` when unsure.
- If a command returns no useful records, report that result and show which filters were used. Do not broaden filters silently unless the user asked for exploration.

## Examples

- "列出第 11 屆法律案" -> `ly bills list --term 11 --bill-type 法律案 --limit 10`
- "查勞動基準法修法歷程" -> `ly laws list --fields 法律編號,名稱 --limit 10`, then `ly laws versions LAW_ID --limit 20`
- "最近已發生的院會討論哪些議案？" -> `ly meets list --meeting-type 院會 --term 11 --limit 20`, choose the latest occurred meeting by date, then `ly meets bills MEET_ID --limit 50`
- "查韓國瑜提案紀錄" -> `ly legislators propose-bills 11 韓國瑜 --limit 20`
- "查某委員會會議" -> `ly committees list --fields 委員會代號,委員會名稱`, then `ly committees meets COMT_CD --term 11 --limit 20`
- "查黃國昌在哪些表決投贊成票" -> `ly votes list --agreeing-member 黃國昌 --limit 20`
- "只看會議段落裡的發言" -> `ly meet-sections get '委員會-11-5-20-18|3|4'`, then `ly meet-sections speeches '委員會-11-5-20-18|3|4' --order 141,213 --limit 20`
- "查完整會議影片裡的公報發言和時間" -> `ly ivods speeches 17856 --time-source gazette-clock --fields 發言編號,影片 --limit 5`
