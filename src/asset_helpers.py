import json, math, struct, shutil, tomllib
from archive import Archive, Entry, xor

def fnv(data: bytes) -> int:
    value = 14695981039346656037
    for byte in data:
        value = (value ^ byte) * 1099511628211 & 18446744073709551615
    return value

def toml_value(value):
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, bool):
        return 'true' if value else 'false'
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError('Non-finite TOML value')
        return repr(value)
    if isinstance(value, list):
        return '[' + ', '.join((toml_value(v) for v in value)) + ']'
    if isinstance(value, dict):
        return '{ ' + ', '.join((k + ' = ' + toml_value(v) for k, v in value.items())) + ' }'
    raise TypeError(type(value))

def dump_toml(document):
    lines = ['# Bagger und Anbaugeraete: mehr Ladevolumen, Leistung und Standfestigkeit.']
    for key, value in document.items():
        if not isinstance(value, dict) and (not (isinstance(value, list) and value and isinstance(value[0], dict))):
            lines.append(key + ' = ' + toml_value(value))
    for key, value in document.items():
        if isinstance(value, dict):
            lines.extend(['', '[' + key + ']'])
            lines.extend((k + ' = ' + toml_value(v) for k, v in value.items()))
        elif isinstance(value, list) and value and isinstance(value[0], dict):
            for item in value:
                lines.extend(['', '[[' + key + ']]'])
                lines.extend((k + ' = ' + toml_value(v) for k, v in item.items()))
    result = '\n'.join(lines) + '\n'
    if tomllib.loads(result) != document:
        raise AssertionError('TOML serialization changed a value')
    return result.encode('utf-8')

def build_coarse(original, old_hash, new_hash, np, nv):
    if original[:4] != b'DIGC':
        raise ValueError('Invalid coarse mesh')
    version, hash_value, levels, parts, index_count, a, b = struct.unpack_from('<IQIIIff', original, 4)
    if version != 1 or hash_value != old_hash or parts != np or (len(original) != 36 + levels * parts * 8 + index_count * 4):
        raise ValueError('Unsupported coarse sidecar')
    for i in range(levels * parts):
        start, count = struct.unpack_from('<II', original, 36 + i * 8)
        if start + count > index_count or count % 3:
            raise ValueError('Invalid coarse range')
    result = bytearray(original)
    struct.pack_into('<Q', result, 8, new_hash)
    if result[:8] != original[:8] or result[16:] != original[16:]:
        raise AssertionError('Coarse topology changed')
    return bytes(result)

def build_pack(archive, replacements, destination):
    if destination.exists():
        destination.unlink()
    shutil.copyfile(archive.path, destination)
    entries = dict(archive.entries)
    with destination.open('r+b') as stream:
        stream.seek(0, 2)
        for name in sorted(replacements):
            stream.write(b'\x00' * (-stream.tell() % 32))
            offset = stream.tell()
            content = replacements[name]
            stream.write(xor(content, offset, archive.key))
            entries[name] = Entry(name, 0, offset, len(content), len(content))
        stream.write(b'\x00' * (-stream.tell() % 32))
        index_offset = stream.tell()
        index = bytearray(struct.pack('<I', len(entries)))
        for name, e in entries.items():
            encoded = name.encode('utf-8')
            index.extend(struct.pack('<H', len(encoded)) + encoded + struct.pack('<BQQQ', e.compression, e.offset, e.raw_size, e.stored_size))
        stream.write(xor(index, index_offset, archive.key))
        stream.seek(4)
        stream.write(xor(struct.pack('<IQQ', 1, index_offset, len(index)), 4, archive.key))
        stream.flush()
    check = Archive(destination, archive.key)
    if list(check.entries) != list(archive.entries):
        raise AssertionError('Archive membership changed')
    for name in archive.entries:
        if name in replacements:
            if check.read(name) != replacements[name]:
                raise AssertionError('Payload readback failed: ' + name)
        elif check.entries[name] != archive.entries[name]:
            raise AssertionError('An unrelated archive entry changed: ' + name)
