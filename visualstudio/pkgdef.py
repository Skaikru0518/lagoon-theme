"""Read/write the binary "Data" blobs of Visual Studio theme .pkgdef files.

Blob layout (little-endian), mirroring microsoft/theme-converter's ColorCompiler:
  int32 byteLength, int32 version, int32 categoryCount,
  per category: GUID(16), int32 colorCount,
  per color: int32 nameLen, name(utf-8), byte bgType, [uint32 bg], byte fgType, [uint32 fg]
Colors with type RAW/COLORINDEX/SYSCOLOR/AUTOMATIC carry 4 bytes; RAW bytes are R,G,B,A.
"""
import re
import struct
import uuid

CT_RAW = 1
_HAS_DATA = {1, 2, 3, 5}  # CT_RAW, CT_COLORINDEX, CT_SYSCOLOR, CT_AUTOMATIC

SECTION = re.compile(r'^\[(?P<key>[^\]]+)\]\s*$', re.M)


def decode(blob):
    length, version, ncat = struct.unpack_from('<iii', blob, 0)
    pos, cats = 12, []
    for _ in range(ncat):
        guid = uuid.UUID(bytes_le=bytes(blob[pos:pos + 16]))
        (n,) = struct.unpack_from('<i', blob, pos + 16)
        pos += 20
        colors = {}
        for _ in range(n):
            (ln,) = struct.unpack_from('<i', blob, pos)
            name = blob[pos + 4:pos + 4 + ln].decode('utf-8')
            pos += 4 + ln
            entry = []
            for _side in (0, 1):
                t = blob[pos]
                pos += 1
                val = bytes(blob[pos:pos + 4]) if t in _HAS_DATA else None
                pos += 4 if t in _HAS_DATA else 0
                entry += [t, val]
            colors[name] = entry
        cats.append((guid, colors))
    assert pos == length, (pos, length)
    return version, cats


def encode(version, cats):
    body = struct.pack('<i', len(cats))
    for guid, colors in cats:
        body += guid.bytes_le + struct.pack('<i', len(colors))
        for name, (bt, bv, ft, fv) in colors.items():
            nb = name.encode('utf-8')
            body += struct.pack('<i', len(nb)) + nb
            body += bytes([bt]) + (bv if bt in _HAS_DATA else b'')
            body += bytes([ft]) + (fv if ft in _HAS_DATA else b'')
    return struct.pack('<ii', 8 + len(body), version) + body


def read_pkgdef(path):
    """Return [(section_key, {value_name: raw_text_or_bytes})] keeping file order."""
    text = open(path, encoding='utf-8-sig').read()
    sections = []
    for m in SECTION.finditer(text):
        end = text.find('\n[', m.end())
        chunk = text[m.end():] if end < 0 else text[m.end():end]
        values = {}
        for line in re.findall(r'^(".*?"|@)=(.*?)(?=^\S|\Z)', chunk, re.M | re.S):
            name, val = line[0], line[1].strip()
            if val.startswith('hex:'):
                val = bytes.fromhex(re.sub(r'[\\\s,]', '', val[4:]))
            values[name] = val
        sections.append((m.group('key'), values))
    return sections


def write_pkgdef(path, sections):
    out = []
    for key, values in sections:
        out.append(f'[{key}]')
        for name, val in values.items():
            if isinstance(val, bytes):
                val = 'hex:' + ','.join(f'{b:02x}' for b in val)
            out.append(f'{name}={val}')
        out.append('')
    with open(path, 'w', encoding='utf-8-sig', newline='\r\n') as f:
        f.write('\n'.join(out))


def rgba(hex_color):
    h = hex_color.lstrip('#')
    return bytes.fromhex(h + ('ff' if len(h) == 6 else ''))
