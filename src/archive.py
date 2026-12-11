"""Read and validate the user's local Dirt Town DIGP asset archive (format 1)."""
from __future__ import annotations

import json
import struct
import zlib
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Entry:
    name: str
    compression: int
    offset: int
    raw_size: int
    stored_size: int


def key_from_executable(path: Path) -> bytes:
    import hashlib
    data=path.read_bytes()
    if hashlib.sha256(data).hexdigest() not in {'7de2c8575898322ab337147cba25dfff372b83295862123b93fe945a0c8ca140', '669f09a3627b38e7ca06119b6f39a6220142ea0dd7d417cf2765d531291c73e1'}:
        raise ValueError('This reader supports the inspected Steam builds 27184849 and 27290801 only.')
    key=bytes.fromhex('df022f76cac10a0a53bec444b6d5165d27bff9685ee55d3fecd6f75a13d27a8a')
    if data.count(key)!=1: raise ValueError('Archive key layout mismatch')
    return key


def xor(data: bytes, offset: int, key: bytes) -> bytes:
    return bytes(c ^ key[(offset + i - 4) & 31] for i, c in enumerate(data))


class Archive:
    def __init__(self, path: Path, key: bytes):
        self.path = path
        self.key = key
        self.entries: dict[str, Entry] = {}
        with path.open('rb') as stream:
            header = stream.read(24)
            if header[:4] != b'DIGP':
                raise ValueError('Not a DIGP archive.')
            version, self.index_offset, self.index_size = struct.unpack('<IQQ', xor(header[4:], 4, key))
            if version != 1 or self.index_offset + self.index_size != path.stat().st_size:
                raise ValueError('Unsupported or truncated archive.')
            stream.seek(self.index_offset)
            index = xor(stream.read(self.index_size), self.index_offset, key)
        count = struct.unpack_from('<I', index)[0]
        pos = 4
        for _ in range(count):
            length = struct.unpack_from('<H', index, pos)[0]
            pos += 2
            name = index[pos:pos + length].decode('utf-8')
            pos += length
            compression, offset, raw_size, stored_size = struct.unpack_from('<BQQQ', index, pos)
            pos += 25
            if name in self.entries or '..' in Path(name).parts or Path(name).is_absolute():
                raise ValueError('Invalid or duplicate archive path.')
            if compression not in (0, 1) or offset < 24 or offset + stored_size > self.index_offset:
                raise ValueError('Invalid entry: ' + name)
            self.entries[name] = Entry(name, compression, offset, raw_size, stored_size)
        if pos != len(index):
            raise ValueError('Unexpected index data.')

    def read(self, name: str) -> bytes:
        entry = self.entries[name]
        with self.path.open('rb') as stream:
            stream.seek(entry.offset)
            data = xor(stream.read(entry.stored_size), entry.offset, self.key)
        if entry.compression == 1:
            data = zlib.decompress(data, -15)
        if len(data) != entry.raw_size:
            raise ValueError('Entry size mismatch: ' + name)
        return data


if __name__ == '__main__':
    game = Path(r'E:\SteamLibrary\steamapps\common\Dirt Town')
    archive = Archive(game / 'data.pack', key_from_executable(game / 'dirttown.exe'))
    output = Path(__file__).parent / 'inspection'
    output.mkdir(exist_ok=True)
    (output / 'index.json').write_text(json.dumps({n: vars(e) for n, e in archive.entries.items()}, indent=2), encoding='utf-8')
    for name in archive.entries:
        if name.endswith('.toml') and ('/' not in name or 'dozer' in name):
            print(name)
            dest = output / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(archive.read(name))
    for name in ('machines/dozer.mesh', 'machines/dozer.coarse'):
        data = archive.read(name)
        (output / name).write_bytes(data)
        print(name, len(data), repr(data[:80]))
