"""Generated notes waiting to be saved, kept in memory and on disk.

Each draft is also written to ``<config dir>/drafts/<id>/``: ``draft.json``
plus one file per piece of media, named by its hash and shared by the
draft's undo history. A reload of the page, a restart or a new container
(``/config`` is the volume every install keeps) finds it there again.

``draft.json`` has a ``version``. A draft this release can't read (a damaged
file, a newer format) is left on disk and out of the list. Only the newest
``DRAFT_LIMIT`` drafts are kept; saved ones go first.
"""

import dataclasses
import functools
import hashlib
import json
import os
import shutil
import time
from collections import OrderedDict
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any, ClassVar, Literal, Protocol

from loguru import logger
from pydantic import BaseModel

from ankinote.collections.common import MediaGap
from ankinote.collections.phrase.collection import PhraseCardData
from ankinote.collections.phrase.generator import PhraseMediaFiles
from ankinote.collections.phrase.models import MonolingualPhraseModel, PhraseModel
from ankinote.collections.sentence.collection import SentenceCardData
from ankinote.collections.sentence.generator import SentenceMediaFiles
from ankinote.collections.sentence.models import SentenceModel
from ankinote.collections.stem.collection import StemCardData, StemMedia
from ankinote.collections.stem.models import MODEL_TYPES as STEM_MODELS
from ankinote.collections.word.collection import WordCardData
from ankinote.collections.word.generator import WordMediaFiles
from ankinote.collections.word.models import MonolingualWordModel, WordModel
from ankinote.consts import Language
from ankinote.services.ai import Thinking
from ankinote.settings import _get_config_dir

if TYPE_CHECKING:
    from _typeshed import DataclassInstance

DRAFT_LIMIT = 50
UNDO_LIMIT = 20
# Bump when draft.json changes in a way an older release would misread.
VERSION = 1
_FILE = "draft.json"

Kind = Literal["word", "phrase", "sentence", "stem"]


class _Fields(Protocol):
    """What a collection gives a draft for a card: its note fields and media."""

    def note_fields(self, card: Any, /) -> dict[str, str]: ...

    def media_files(self, card: Any, /) -> dict[str, bytes]: ...


@dataclasses.dataclass(frozen=True)
class Version:
    """A draft's card as it was before an edit or rewrite, to undo to."""

    card: Any
    fields: dict[str, str]
    files: dict[str, bytes]


@dataclasses.dataclass
class Draft:
    id: str
    kind: Kind
    native: Language
    target: Language
    card: Any
    fields: dict[str, str]
    files: dict[str, bytes]
    # What it was generated from, and whether it may have media it can make
    # (a STEM rewrite draws a new diagram only if pictures were on).
    source: str = ""
    image: bool = False
    note_id: int | None = None
    # The picture a STEM card was made from, read again by a rewrite.
    picture: bytes | None = None
    picture_mime: str = "image/png"
    # The thinking choice it was made with, which rewrites and fixes keep.
    thinking: Thinking | None = None
    # The rest of the request, for the page to make the row again after a
    # reload: the context sentence, as typed, the senses chosen, the STEM
    # type asked for.
    context: str | None = None
    as_typed: bool = False
    # The senses chosen for a word or phrase (``{"gloss", "part_of_speech"}``).
    senses: list[dict[str, Any]] = dataclasses.field(default_factory=list)
    card_type: str | None = None
    # The problems the model saw in the line (``InputIssue`` dumps).
    issues: list[dict[str, Any]] = dataclasses.field(default_factory=list)
    # The notes one request made share a group, in the order made.
    group: str = ""
    position: int = 0
    created: float = dataclasses.field(default_factory=time.time)
    # The card last written to Anki: saving again updates that note.
    saved: Any = None
    # ``revision`` when it was saved: a later change is unsaved again.
    saved_revision: int | None = None
    # Bumped by each edit: a re-made clip keeps its name, so its URL changes.
    revision: int = 0
    history: list[Version] = dataclasses.field(default_factory=list)

    @property
    def unsaved(self) -> bool:
        """Has changes Anki doesn't have: never saved, or changed since."""
        return self.saved_revision != self.revision

    def replace(self, collection: _Fields, card: Any) -> None:
        """Make ``card`` the draft's card, keeping the old one to undo to."""
        self.history.append(Version(self.card, self.fields, self.files))
        del self.history[:-UNDO_LIMIT]
        self.card = card
        self.fields = collection.note_fields(card)
        self.files = collection.media_files(card)
        self.revision += 1

    def undo(self) -> None:
        """Put back the card as it was before the last edit or rewrite."""
        version = self.history.pop()
        self.card, self.fields, self.files = version.card, version.fields, version.files
        self.revision += 1

    def mark_saved(self, note_id: int) -> None:
        self.note_id, self.saved, self.saved_revision = (
            note_id,
            self.card,
            self.revision,
        )


# -- draft.json --------------------------------------------------------------
#
# Cards are dataclasses of pydantic models and media bytes. Objects are
# tagged: {"model": name, "data": ...}, {"dataclass": name, "fields": ...},
# {"dict": [[key, value], ...]} (keys may be numbers), {"blob": sha256} for
# bytes kept in a file beside draft.json. Lists and scalars are as they are.


def _named[T: type](*classes: T) -> dict[str, T]:
    return {f"{c.__module__}.{c.__qualname__}": c for c in classes}


_MODELS: dict[str, type[BaseModel]] = _named(
    WordModel,
    MonolingualWordModel,
    PhraseModel,
    MonolingualPhraseModel,
    SentenceModel,
    *STEM_MODELS.values(),
)
_DATACLASSES: dict[str, type[DataclassInstance]] = _named(
    Version,
    MediaGap,
    WordCardData,
    WordMediaFiles,
    PhraseCardData,
    PhraseMediaFiles,
    SentenceCardData,
    SentenceMediaFiles,
    StemCardData,
    StemMedia,
)


def _name(value: object, known: dict[str, Any]) -> str:
    name = f"{type(value).__module__}.{type(value).__qualname__}"
    if name not in known:
        raise TypeError(f"a draft can't hold {name}")
    return name


class _Encoder:
    """Turns a draft's values into JSON, collecting the bytes in ``blobs``."""

    def __init__(self) -> None:
        self.blobs: dict[str, bytes] = {}

    def __call__(self, value: object) -> object:
        if value is None or isinstance(value, str | int | float):
            return value
        if isinstance(value, list | tuple):
            return [self(item) for item in value]
        if isinstance(value, dict):
            return {"dict": [[self(k), self(v)] for k, v in value.items()]}
        return self._object(value)

    def _object(self, value: object) -> object:
        if isinstance(value, bytes):
            digest = hashlib.sha256(value).hexdigest()
            self.blobs[digest] = value
            return {"blob": digest}
        if isinstance(value, BaseModel):
            data = value.model_dump(mode="json")
            return {"model": _name(value, _MODELS), "data": data}
        if dataclasses.is_dataclass(value) and not isinstance(value, type):
            fields = {
                f.name: self(getattr(value, f.name)) for f in dataclasses.fields(value)
            }
            return {"dataclass": _name(value, _DATACLASSES), "fields": fields}
        raise TypeError(f"a draft can't hold {type(value).__name__}")


class _Decoder:
    """Turns ``draft.json`` values back, reading bytes from ``folder``."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder

    def __call__(self, value: object) -> Any:
        if isinstance(value, list):
            return [self(item) for item in value]
        if not isinstance(value, dict):
            return value
        tag = next((tag for tag in self._TAGS if tag in value), None)
        if tag is None:
            raise ValueError(f"unknown value in a draft: {sorted(value)}")
        return self._TAGS[tag](self, value)

    def _blob(self, value: dict) -> bytes:
        return (self.folder / _digest(value["blob"])).read_bytes()

    def _dict(self, value: dict) -> dict:
        return {self(k): self(v) for k, v in value["dict"]}

    def _model(self, value: dict) -> BaseModel:
        return _MODELS[value["model"]].model_validate(value["data"])

    def _dataclass(self, value: dict) -> object:
        cls = _DATACLASSES[value["dataclass"]]
        # A field a newer release added is left out; a missing one fails.
        known = {f.name for f in dataclasses.fields(cls)}
        return cls(**{k: self(v) for k, v in value["fields"].items() if k in known})

    _TAGS: ClassVar[dict[str, Callable[[_Decoder, dict], object]]] = {
        "blob": _blob,
        "dict": _dict,
        "model": _model,
        "dataclass": _dataclass,
    }


def _digest(value: object) -> str:
    """A blob's name, which must be a hash: never a path elsewhere."""
    if not isinstance(value, str) or len(value) != 64 or not value.isalnum():
        raise ValueError(f"not a blob name: {value!r}")
    return value


def _dump(draft: Draft) -> tuple[dict[str, object], dict[str, bytes]]:
    encode = _Encoder()
    data = {f.name: encode(getattr(draft, f.name)) for f in dataclasses.fields(Draft)}
    return {"version": VERSION, **data}, encode.blobs


def _load(folder: Path) -> Draft:
    data = json.loads((folder / _FILE).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("version") != VERSION:
        raise ValueError(f"draft version {data.get('version')!r} is not {VERSION}")
    decode = _Decoder(folder)
    known = {f.name for f in dataclasses.fields(Draft)}
    draft = Draft(**{k: decode(v) for k, v in data.items() if k in known})
    draft.native, draft.target = Language(draft.native), Language(draft.target)
    if draft.id != folder.name:
        raise ValueError(f"draft {draft.id!r} is in the folder {folder.name!r}")
    return draft


def _write(folder: Path, name: str, data: bytes) -> None:
    """Write a whole file or none of it."""
    temp = folder / f".{name}.tmp"
    temp.write_bytes(data)
    os.replace(temp, folder / name)


class DraftStore:
    """The drafts in one folder, newest last; read from disk on first use."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._drafts: OrderedDict[str, Draft] | None = None

    @property
    def _loaded(self) -> OrderedDict[str, Draft]:
        if self._drafts is None:
            self._drafts = OrderedDict((d.id, d) for d in self._read_all())
        return self._drafts

    def _read_all(self) -> list[Draft]:
        found = []
        folders = sorted(self.path.iterdir()) if self.path.is_dir() else []
        for folder in folders:
            if not (folder / _FILE).is_file():
                continue
            try:
                found.append(_load(folder))
            except Exception as exc:
                logger.warning("Draft {} left out: {}", folder.name, exc)
        return sorted(found, key=lambda d: (d.created, d.group, d.position))

    def get(self, draft_id: str) -> Draft | None:
        return self._loaded.get(draft_id)

    def all(self) -> list[Draft]:
        return list(self._loaded.values())

    def put(self, draft: Draft) -> None:
        """Keep ``draft`` (new or changed) in memory and on disk.

        A draft that can't be written stays in memory: it's only lost on a
        restart, as before drafts were kept on disk.
        """
        self._loaded[draft.id] = draft
        try:
            self._save(draft)
        except Exception as exc:
            logger.warning("Draft {} not written to disk: {}", draft.id, exc)
        while len(self._loaded) > DRAFT_LIMIT:
            self.delete(self._oldest())

    def _oldest(self) -> str:
        """The draft to drop first: the oldest saved one, else the oldest."""
        drafts = self._loaded.values()
        return next((d.id for d in drafts if not d.unsaved), next(iter(self._loaded)))

    def _save(self, draft: Draft) -> None:
        data, blobs = _dump(draft)
        folder = self.path / draft.id
        folder.mkdir(parents=True, exist_ok=True)
        for digest, content in blobs.items():
            if not (folder / digest).exists():
                _write(folder, digest, content)
        _write(folder, _FILE, json.dumps(data, ensure_ascii=False).encode())
        # Media no version of the card uses any more.
        for file in folder.iterdir():
            if file.name != _FILE and file.name not in blobs:
                file.unlink()

    def delete(self, draft_id: str) -> bool:
        """Forget a draft, in memory and on disk; False if there was none."""
        if self._loaded.pop(draft_id, None) is None:
            return False
        shutil.rmtree(self.path / draft_id, ignore_errors=True)
        return True


@functools.cache
def store_at(path: Path) -> DraftStore:
    return DraftStore(path)


def store() -> DraftStore:
    """The drafts of the config directory in use (``XDG_CONFIG_HOME``)."""
    return store_at(_get_config_dir() / "drafts")
