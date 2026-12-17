"""Repack Firefox's optimized omni.ja without changing its startup read order."""

from copy import copy
from io import BytesIO
from struct import pack, unpack_from
from zipfile import ZipFile


def open_omni(data):
    # Mozilla stores the ZIP directory at byte 4, with a second end record
    # at EOF. Give Python a conventional directory without moving file data.
    directory_size, offset = unpack_from("<II", data, -10)
    if offset != 4 or data[4:8] != b"PK\x01\x02" or data[-22:-18] != b"PK\x05\x06":
        raise ValueError("Unexpected omni.ja layout")
    stream = BytesIO(data)
    stream.seek(-22, 2)
    stream.write(data[4:4 + directory_size])
    stream.write(data[-22:-6] + pack("<IH", len(data) - 22, 0))
    return ZipFile(stream)


def repack(path, transform, extra=None):
    extra = extra or {}
    data = path.read_bytes()
    preload_end, = unpack_from("<I", data)
    output = BytesIO()
    with open_omni(data) as source:
        start = source.infolist()[0].header_offset
        # Reserve one central directory header per new resource. Their ASCII
        # filenames have no extra fields or comments.
        start += sum(46 + len(name.encode("ascii")) for name in extra)
        output.seek(start)
        new_preload_end = 0
        with ZipFile(output, "w") as archive:
            for entry in source.infolist():
                archive.writestr(copy(entry), transform(entry.filename, source.read(entry)))
                if entry.header_offset < preload_end:
                    new_preload_end = output.tell()
            for name, content in extra.items():
                archive.writestr(name, content)
            directory = output.tell()

    output.seek(directory)
    index = output.read()
    if len(index) + 4 != start:
        raise ValueError("Unexpected change in ZIP directory size")
    index = index[:-6] + pack("<IH", 4, 0)
    output.seek(0)
    output.write(pack("<I", new_preload_end) + index)
    output.seek(directory)
    output.write(index[-22:])
    output.truncate()
    result = output.getvalue()
    with open_omni(result) as check:
        bad = check.testzip()
        if bad:
            raise ValueError(f"Corrupt entry: {bad}")
    path.write_bytes(result)
