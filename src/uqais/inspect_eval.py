"""Read an Inspect ``.eval`` log as plain records, for the event-graph verifier (``uqais.dag``).

This is a source format, like JSON Lines. It knows Inspect's file layout and nothing about any workflow.
Each tool call a model event proposed becomes one ``tool_call`` record; each tool event becomes one
``tool_event`` record. A mapping file then names the events these records supply. The score is never read.
"""
import io
import re
import struct
import zipfile
import zlib

from . import actions
from . import cleanup as c

MAX_BYTES = 64 * 1024 * 1024
MEMBERS = re.compile(r"header\.json|summaries\.json|reductions\.json|_journal/start\.json|"
                     r"_journal/summaries/\d+\.json|samples/[A-Za-z0-9_.-]+_epoch_\d+\.json")


def _zstd(raw, size):
    try:
        from compression import zstd  # Python 3.14 and later
        return zstd.decompress(raw)
    except ImportError:
        import zstandard
        reader = zstandard.ZstdDecompressor().stream_reader(io.BytesIO(raw), read_across_frames=True)
        out = bytearray()
        while len(out) <= size:
            chunk = reader.read(1 << 20)
            if not chunk:
                break
            out += chunk
        return bytes(out)


def members(data):
    """Every member of the archive, read without trusting it: unique names, sizes and CRCs checked."""
    archive = zipfile.ZipFile(io.BytesIO(data))
    infos = archive.infolist()
    names = [i.filename for i in infos]
    if len(names) != len(set(names)):
        raise ValueError("a member name appears twice in the archive")
    if sum(i.file_size for i in infos) > MAX_BYTES:
        raise ValueError("the archive is larger than this reader accepts")
    out = {}
    for info in infos:
        if info.flag_bits & 0x1:
            raise ValueError("an encrypted member")
        at = info.header_offset
        if data[at:at + 4] != b"PK\x03\x04":
            raise ValueError(f"{info.filename} has no local header")
        name_len, extra_len = struct.unpack("<HH", data[at + 26:at + 30])
        raw = data[at + 30 + name_len + extra_len:at + 30 + name_len + extra_len + info.compress_size]
        if info.compress_type == zipfile.ZIP_STORED:
            content = raw
        elif info.compress_type == zipfile.ZIP_DEFLATED:
            content = zlib.decompress(raw, -15)
        elif info.compress_type == 93:
            content = _zstd(raw, info.file_size)
        else:
            raise ValueError(f"{info.filename} uses compression method {info.compress_type}")
        if len(content) != info.file_size or zlib.crc32(content) != info.CRC:
            raise ValueError(f"{info.filename} does not match its recorded size and CRC")
        out[info.filename] = content
    stray = [n for n in out if not MEMBERS.fullmatch(n)]
    if stray:
        raise ValueError(f"the .eval holds members Inspect does not write: {stray[:5]}")
    return out


def _resolve(sample, value):
    if isinstance(value, str) and value.startswith("attachment://"):
        return sample["attachments"][value[len("attachment://"):]]
    return value


def _model_input(sample, event):
    """The messages one model event read, from its input or its input_refs (half-open ranges)."""
    if event.get("input"):
        return event["input"]
    data = sample.get("events_data")
    pool = data.get("messages", []) if isinstance(data, dict) else []
    out = []
    for start, end in event.get("input_refs") or []:
        if not (isinstance(start, int) and isinstance(end, int) and 0 <= start <= end <= len(pool)):
            raise ValueError("a model event's input_refs is out of range")
        out += pool[start:end]
    return out


def records(data):
    """(member reference, canonical native text, record) for every tool call and tool event, in log order."""
    files = members(data)
    out, uuids = [], set()
    for member in sorted(n for n in files if n.startswith("samples/")):
        sample = actions.strict_json(files[member].decode("utf-8"))
        uuid = sample["uuid"]
        if uuid in uuids:
            raise ValueError("two samples share a UUID")
        uuids.add(uuid)
        base = {"sample_uuid": uuid, "sample_id": str(sample["id"]), "epoch": sample.get("epoch")}
        for ev in sample["events"]:
            raw = c.dump(ev)
            if ev.get("event") == "model":
                inputs = [m["tool_call_id"] for m in _model_input(sample, ev) if m.get("role") == "tool"]
                for call in ev["output"]["choices"][0]["message"].get("tool_calls") or []:
                    out.append((f"{member}#event={ev.get('uuid')}#call={call['id']}", raw,
                                {"record": "tool_call", "id": call["id"], "function": call["function"],
                                 "arguments": call["arguments"], "model_event": ev.get("uuid"),
                                 "read_results": inputs, **base}))
            elif ev.get("event") == "tool":
                out.append((f"{member}#event={ev.get('uuid')}", raw,
                            {"record": "tool_event", "id": ev["id"], "function": ev["function"],
                             "arguments": _resolve(sample, ev.get("arguments")),
                             "result": _resolve(sample, ev.get("result")), "error": ev.get("error"),
                             "tool_event": ev.get("uuid"), **base}))
    return out
