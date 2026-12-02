from __future__ import annotations

from collections.abc import Callable
from logging import getLogger
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

from zx.core import Is, Who, required, to_ascii
from zx.lib.serial.errors import RegistryError

if TYPE_CHECKING:
    from zx.lib.serial.json import JSONType

SerializerFunction = Callable[[Any], "JSONType"]
SerializerDecorator = Callable[[SerializerFunction], SerializerFunction]

SERIALIZER_REGISTRY: dict[type, SerializerFunction] = {}

_DIRECT_CALL_ARGUMENTS = 2

logger = getLogger(__name__)


def serializer(
    *classes: type | str | bytes | SerializerFunction,
) -> SerializerFunction | SerializerDecorator:

    direct_call = len(classes) == _DIRECT_CALL_ARGUMENTS and Is.function(
        classes[1],
    )

    def name(obj: Any) -> str:
        return f"{Who.Addr(obj)}({Who.File(obj)})"

    def serialize(func: SerializerFunction) -> SerializerFunction:

        order = [classes[0]] if direct_call else classes
        for cls in order:
            if isinstance(cls, bytes | str):
                cls = required(to_ascii(cls))  # noqa: PLW2901

            if not isinstance(cls, type):
                msg = f"serializer target is not a class: {Who.Cast(cls)}"
                raise RegistryError(msg)

            if cls in SERIALIZER_REGISTRY:
                registered = SERIALIZER_REGISTRY[cls]
                if Who.Name(registered) == Who.Name(func) and Who.File(
                    registered,
                ) == Who.File(func):
                    continue

                msg = (
                    f"serializer already registered for {Who.Cast(cls)}: "
                    f"{name(registered)}; refusing {name(func)}"
                )
                raise RegistryError(msg)
            SERIALIZER_REGISTRY[cls] = func

        title = Who.Is(func)
        msg = ", ".join(map(Who.Is, order))
        if not (direct_call or title.endswith(".<lambda>")):
            msg = f"{msg} -> {title}"

        logger.info(
            "registered serializer",
            extra={
                "serializer": title,
                "class": Who.Cast(order[0]),
                "mapping": msg,
            },
        )
        return func

    if direct_call:
        return serialize(cast("SerializerFunction", classes[1]))
    return serialize



@serializer(Path)
def from_pathlib(obj: Path) -> JSONType:
    return str(obj)
