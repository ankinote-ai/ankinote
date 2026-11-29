"""Shared ``add`` / ``batch`` behavior for the card commands.

Reads the items, generates them with a concurrency cap and a per-minute
limit, reports one result per item, and sets the exit code: 0 when every
item was saved, 1 when any failed or Anki couldn't be reached, 2 for usage
errors. stdout carries only the result (the summary, or with ``--json`` one
JSON document); progress and anything printed while generating go to stderr.

``word`` and ``phrase`` also take the sentence each item came from (its
context), and whether to keep its spelling uncorrected: ``add --context``,
``add --as-typed``, and both keys of ``batch --format jsonl``. Language cards
report the problems the model saw in an item's input (``issues``) next to
its saved notes; they don't change the exit code.
"""

import asyncio
import json
import sys
from collections.abc import Awaitable, Callable, Coroutine, Iterable, Sequence
from contextlib import AbstractAsyncContextManager, redirect_stdout
from dataclasses import dataclass
from typing import Any, Literal, Protocol, TextIO, cast

import click
from asynciolimiter import StrictLimiter

from ankinote.collections.common import InputIssue, SavedNotes

MAX_CONCURRENCY = 10


class NoteMaker(Protocol):
    """A card collection: generates one item's card(s) and saves them."""

    def generate_and_add_note(
        self, text: str, /
    ) -> Awaitable[int | list[int] | SavedNotes]: ...


class ContextNoteMaker(Protocol):
    """A collection that can also focus a card on the sentence it came from,
    and keep a spelling the model would otherwise correct."""

    def generate_and_add_note(
        self, text: str, /, *, context: str | None = None, as_typed: bool = False
    ) -> Awaitable[int | list[int] | SavedNotes]: ...


type InputFormat = Literal["lines", "jsonl"]

type CollectionScope = Callable[[], AbstractAsyncContextManager[NoteMaker]]
"""Opens Anki and the collection; called once per command run."""


@dataclass(frozen=True, slots=True)
class Item:
    """One input to make cards from, with the sentence it came from if given.

    ``as_typed``: the spelling is meant; the model doesn't correct it.
    """

    text: str
    context: str | None = None
    as_typed: bool = False


@dataclass(frozen=True, slots=True)
class ItemResult:
    """What happened to one item: the saved note ids, or why it failed.

    ``issues``: what the model saw wrong with the input (a likely typo,
    several sentences on one line); the notes were saved as asked anyway.
    """

    item: Item
    note_ids: tuple[int, ...] = ()
    error: str | None = None
    issues: tuple[InputIssue, ...] = ()

    @property
    def ok(self) -> bool:
        return self.error is None


def json_option(cmd):
    """Add ``--json`` to an ``add`` or ``batch`` command."""
    return click.option(
        "--json",
        "as_json",
        is_flag=True,
        help=(
            "Print one JSON document with each item's result (note ids or "
            "error) to stdout; progress and logs go to stderr."
        ),
    )(cmd)


def context_option(cmd):
    """Add ``--context`` to an ``add`` command."""
    return click.option(
        "--context",
        help=(
            "The sentence the item came from. The card then covers only the "
            "sense used there, with this sentence as its first example."
        ),
    )(cmd)


def as_typed_option(cmd):
    """Add ``--as-typed`` to a word or phrase ``add`` command."""
    return click.option(
        "--as-typed",
        is_flag=True,
        help=(
            "Make the card for the spelling given, even if the model takes it "
            'for a misspelling (reported as a "corrected" issue).'
        ),
    )(cmd)


def batch_options(*, rpm_default: int, rpm_note: str = "", context: bool = False):
    """Add ``--file``, ``--rpm`` and ``--json`` to a ``batch`` command.

    :param rpm_default: the kind's default items per minute.
    :param rpm_note: appended to ``--rpm``'s help, e.g. why the default is low.
    :param context: also add ``--format``, whose ``jsonl`` reads each item's
        context from the file.
    """
    rpm_help = (
        "Max items started per minute; 0 for no limit. Each card makes "
        "several AI requests, so stay below your provider's limit."
    )

    file_help = "Read more items from a file, one per line; - reads stdin."

    def decorate(cmd):
        cmd = json_option(cmd)
        if context:
            cmd = click.option(
                "--format",
                "input_format",
                type=click.Choice(["lines", "jsonl"]),
                default="lines",
                show_default=True,
                help=(
                    "How --file is read. jsonl: one JSON object per line, "
                    '{"text": "...", "context": "...", "as_typed": true}; '
                    "context and as_typed optional."
                ),
            )(cmd)
        cmd = click.option(
            "--rpm",
            default=rpm_default,
            show_default=True,
            type=click.IntRange(min=0),
            help=f"{rpm_help} {rpm_note}".strip(),
        )(cmd)
        return click.option(
            "--file",
            "-f",
            type=click.File("r", encoding="utf-8"),
            help=file_help,
        )(cmd)

    return decorate


def read_items(
    args: Sequence[str],
    file: TextIO | None,
    *,
    noun: str,
    input_format: InputFormat = "lines",
) -> list[Item]:
    """Items from the arguments, then the file's non-blank lines.

    :param noun: the kind's plural, for the error message ("words").
    :param input_format: ``lines``, one item per line, or ``jsonl``, one
        ``{"text", "context", "as_typed"}`` object per line. Arguments are
        always items.
    :raises click.UsageError: there are no items, or a jsonl line is invalid.
    """
    items = [Item(arg.strip()) for arg in args if arg.strip()]
    if file is not None:
        lines = file.read().splitlines()
        if input_format == "jsonl":
            items += [
                _parse_jsonl(number, line)
                for number, line in enumerate(lines, start=1)
                if line.strip()
            ]
        else:
            items += [Item(line.strip()) for line in lines if line.strip()]
    if not items:
        raise click.UsageError(
            f"No {noun} given: pass them as arguments or with --file."
        )
    return items


def add_one(
    scope: CollectionScope,
    text: str,
    *,
    kind: str,
    as_json: bool,
    context: str | None = None,
    as_typed: bool = False,
) -> None:
    """Make one item's card(s) and print the saved note ids.

    :param kind: the command group ("word"), named in the JSON document.
    :param context: the sentence the item came from, if given.
    :param as_typed: make the card for the spelling given, uncorrected.
    :raises click.ClickException: Anki is unreachable, or (without
        ``as_json``) the item failed.
    """
    [result] = _make_all_quietly(
        scope, [Item(text, (context or "").strip() or None, as_typed)], rpm=0
    )
    if as_json:
        _print_json(kind, [result])
    elif result.ok:
        click.echo(f"✓ Added: {text} ({_notes(result.note_ids)})")
        _print_issues(result, indent="  ")
    else:
        raise click.ClickException(f"{text}: {result.error}")
    if not result.ok:
        click.get_current_context().exit(1)


def add_many(
    scope: CollectionScope,
    items: list[Item],
    *,
    kind: str,
    noun: str,
    rpm: int,
    as_json: bool,
) -> None:
    """Make every item's cards and report each result; exit 1 if any failed."""
    click.echo(
        f"Processing {len(items)} {noun} "
        f"(concurrency={MAX_CONCURRENCY}, rpm={rpm or 'no limit'}) ...",
        err=True,
    )
    results = _make_all_quietly(scope, items, rpm=rpm)
    if as_json:
        _print_json(kind, results)
    else:
        _print_summary(results)
    if not all(result.ok for result in results):
        click.get_current_context().exit(1)


def run[T](coro: Coroutine[object, object, T]) -> T:
    """Run a command's coroutine; turn unexpected errors into a one-line error.

    :raises click.ClickException: the coroutine raised anything but a click
        error (Anki unreachable, a bad setting).
    """
    try:
        return asyncio.run(coro)
    except click.ClickException:
        raise
    except Exception as e:
        raise click.ClickException(_describe(e)) from e


def _make_all_quietly(
    scope: CollectionScope, items: Iterable[Item], *, rpm: int
) -> list[ItemResult]:
    """Generate the items with stdout sent to stderr.

    Providers' libraries print to stdout (litellm does on some errors), which
    would corrupt the result an agent parses.
    """
    try:
        with redirect_stdout(sys.stderr):
            return run(_make_all(scope, items, rpm=rpm))
    finally:
        sys.stderr.flush()


async def _make_all(
    scope: CollectionScope, items: Iterable[Item], *, rpm: int
) -> list[ItemResult]:
    semaphore = asyncio.Semaphore(MAX_CONCURRENCY)
    limiter = StrictLimiter(rpm / 60) if rpm > 0 else None

    async with scope() as collection:

        async def make(item: Item) -> ItemResult:
            async with semaphore:
                if limiter is not None:
                    await limiter.wait()
                try:
                    saved = await _make(collection, item)
                except Exception as e:  # one item's failure is reported, not fatal
                    return ItemResult(item, error=_describe(e))
                return _saved(item, saved)

        async with asyncio.TaskGroup() as group:
            tasks = [group.create_task(make(item)) for item in items]
    return [task.result() for task in tasks]


def _saved(item: Item, saved: int | list[int] | SavedNotes) -> ItemResult:
    if isinstance(saved, SavedNotes):
        return ItemResult(
            item, note_ids=tuple(saved.note_ids), issues=tuple(saved.issues)
        )
    ids = saved if isinstance(saved, list) else [saved]
    return ItemResult(item, note_ids=tuple(ids))


async def _make(collection: NoteMaker, item: Item) -> int | list[int] | SavedNotes:
    # Only what was given, so a collection that takes neither is called as is.
    options: dict[str, Any] = {}
    if item.context is not None:
        options["context"] = item.context
    if item.as_typed:
        options["as_typed"] = True
    if not options:
        return await collection.generate_and_add_note(item.text)
    # Only the commands whose collections take these offer a way to give them.
    maker = cast(ContextNoteMaker, collection)
    return await maker.generate_and_add_note(item.text, **options)


def _parse_jsonl(number: int, line: str) -> Item:
    """One ``--format jsonl`` line as an item.

    :raises click.UsageError: the line isn't an object with a non-empty
        string ``text``, an optional string ``context`` and an optional
        boolean ``as_typed``.
    """

    def bad(problem: str) -> click.UsageError:
        return click.UsageError(f"--file line {number}: {problem}")

    try:
        record = json.loads(line)
    except json.JSONDecodeError as e:
        raise bad(f"not JSON ({e.msg})") from e
    if not isinstance(record, dict):
        raise bad('expected an object like {"text": "...", "context": "..."}')
    for key in record:
        if key not in ("text", "context", "as_typed"):
            raise bad(f'unknown key "{key}" (use "text", "context" and "as_typed")')
    text = record.get("text")
    if not isinstance(text, str) or not text.strip():
        raise bad('"text" must be a non-empty string')
    context = record.get("context")
    if context is not None and not isinstance(context, str):
        raise bad('"context" must be a string')
    as_typed = record.get("as_typed", False)
    if not isinstance(as_typed, bool):
        raise bad('"as_typed" must be true or false')
    return Item(text.strip(), (context or "").strip() or None, as_typed)


def _print_json(kind: str, results: Sequence[ItemResult]) -> None:
    succeeded = sum(result.ok for result in results)
    document = {
        "kind": kind,
        "total": len(results),
        "succeeded": succeeded,
        "failed": len(results) - succeeded,
        "results": [_result_json(result) for result in results],
    }
    click.echo(json.dumps(document, ensure_ascii=False))


def _result_json(result: ItemResult) -> dict[str, object]:
    echo: dict[str, object] = {"input": result.item.text}
    if result.item.context is not None:
        echo["context"] = result.item.context
    if result.ok:
        return {
            **echo,
            "ok": True,
            "note_ids": [*result.note_ids],
            "issues": [issue.model_dump() for issue in result.issues],
        }
    return {**echo, "ok": False, "error": result.error}


def _print_summary(results: list[ItemResult]) -> None:
    saved = [result for result in results if result.ok]
    failed = [result for result in results if not result.ok]
    click.echo(f"\n✅ {len(saved)}/{len(results)} saved")
    for result in saved:
        click.echo(f"   • {result.item.text} ({_notes(result.note_ids)})")
        _print_issues(result, indent="       ")
    if failed:
        click.echo(f"\n❌ {len(failed)} failed")
        for result in failed:
            click.echo(f"   • {result.item.text}: {result.error}")


def _print_issues(result: ItemResult, *, indent: str) -> None:
    """One line per problem with the input: kind, note, and the suggestion."""
    for issue in result.issues:
        line = f"{indent}⚠ {issue.kind}: {issue.note}".rstrip()
        if issue.correction:
            line += f" → {issue.correction}"
        if issue.parts:
            line += " → " + " | ".join(issue.parts)
        click.echo(line)


def _notes(note_ids: Sequence[int]) -> str:
    label = "note" if len(note_ids) == 1 else "notes"
    return f"{label} {', '.join(map(str, note_ids))}"


def _describe(error: Exception) -> str:
    return str(error) or type(error).__name__
