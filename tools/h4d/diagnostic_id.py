"""Look up a grip display message in Hasselblad H4D body firmware CB141208."""

import argparse
from hashlib import sha256
from pathlib import Path
from struct import unpack_from


COMPONENT_SHA256 = "c312d6aa54c7a89fe405b62816c2276fd64a6d37e32ab834cfe2550e34103bfc"
COMPONENT_BYTES = 160352
IMAGE_BASE = 0x08000800
DISPLAY_LITERALS = 0x0801A1C8
EVENT_COUNT = 136


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("component", type=Path, help="raw component 8 extracted from CB141208.hbf")
    parser.add_argument("event", type=int, help="decimal event number (0 to 135)")
    parser.add_argument(
        "detail", type=int, nargs="?",
        help="decimal detail number (0 to 255), shown as {detail} when omitted and used",
    )
    args = parser.parse_args()
    if not 0 <= args.event < EVENT_COUNT:
        parser.error("event must be in the range 0 to 135")
    if args.detail is not None and not 0 <= args.detail <= 255:
        parser.error("detail must be in the range 0 to 255")
    try:
        with args.component.open("rb") as stream:
            data = stream.read(COMPONENT_BYTES + 1)
    except OSError as exc:
        parser.error(str(exc))
    if len(data) != COMPONENT_BYTES or sha256(data).hexdigest() != COMPONENT_SHA256:
        parser.error("input does not match the stock CB141208 component 8 SHA-256")
    table, pool = unpack_from("<II", data, DISPLAY_LITERALS - IMAGE_BASE)
    offset = unpack_from("<H", data, table - IMAGE_BASE + 2 * args.event)[0]
    record = pool - IMAGE_BASE + offset
    length = data[record + 1]
    template = data[record + 2 : record + 2 + length].decode("ascii")
    detail = "{detail}" if args.detail is None else str(args.detail)
    print(template.replace("\x02", str(args.event)).replace("\x01", detail))


if __name__ == "__main__":
    main()
