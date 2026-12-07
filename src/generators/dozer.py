"""Build the stock-dozer upgrade and a verified DIGP archive in the workspace."""
from __future__ import annotations

import copy
import hashlib
import json
import math
import re
import shutil
import struct
import tomllib
import zipfile
from pathlib import Path

from archive import Archive, Entry, key_from_executable, xor

ROOT = Path(__file__).resolve().parent
GAME = Path(r'E:\SteamLibrary\steamapps\common\Dirt Town')
WORKSPACE = ROOT.parents[1]
OUTPUT = WORKSPACE / 'outputs' / 'DirtTown-Bulldozer-Schubkraft'
ASSETS = ROOT / 'replacement-assets'
STAGING = ROOT / 'replacement-staging'
BODY_SCALE = 1.08
BLADE_WIDTH_SCALE = 1.25
BLADE_HEIGHT_SCALE = 2.0 / 1.263
ORIGINAL_PACK_SHA256 = '50aa0cd265220977800b8cd3fd660cb6b15089bda5784a34d8408dbcf21456c7'
SUPPORTED_EXE_SHA256 = '2c00bcf74f0c00ba3afa26fb5290cf8ffe9e77e64d12885ad0e3b2d5cff731ee'
PREVIOUS_PACK_SHA256 = '50b5b7b3dbd0ae57df6f7b6f80607ffbfa182e7569d6b4999ecc077a4f604e32'
LEGACY_PACK_SHA256 = '6e384752e5e8a969089b34a2c511231ebd4b9f0ccc6b6490ac3dffa063a3a30c'
PREVIOUS_TUNING = {'power':225000,'rimpull':500000,'longitudinal_friction':2.25,
                   'mass':22000,'lift_force':270000,'pitch_force':210000,'tilt_force':180000}
TUNING = {'power':450000,'rimpull':900000,'longitudinal_friction':3.6,
          'mass':27500,'lift_force':405000,'pitch_force':315000,'tilt_force':270000}
ALLOWED = ['machines/dozer.coarse', 'machines/dozer.mesh', 'machines/dozer.toml',
           'machines/dozer.walk.toml', 'machines/dozer_rig.toml']


def sha(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def fnv(data: bytes) -> int:
    value = 0xcbf29ce484222325
    for byte in data:
        value = ((value ^ byte) * 0x100000001b3) & 0xffffffffffffffff
    return value


def scaled(value, factor=BODY_SCALE):
    if isinstance(value, list):
        return [scaled(item, factor) for item in value]
    return float(value) * factor


def scale_keys(table, keys):
    for key in keys:
        if key not in table:
            raise ValueError('Missing expected key: ' + key)
        table[key] = scaled(table[key])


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
        return '[' + ', '.join(toml_value(v) for v in value) + ']'
    if isinstance(value, dict):
        return '{ ' + ', '.join(k + ' = ' + toml_value(v) for k, v in value.items()) + ' }'
    raise TypeError(type(value))


def dump_toml(document):
    lines = ['# Bulldozer-Umbau: groesseres Fahrzeug, groesseres Schild, mehr Leistung.']
    for key, value in document.items():
        if not isinstance(value, dict) and not (isinstance(value, list) and value and isinstance(value[0], dict)):
            lines.append(key + ' = ' + toml_value(value))
    for key, value in document.items():
        if isinstance(value, dict):
            lines.extend(['', '[' + key + ']'])
            lines.extend(k + ' = ' + toml_value(v) for k, v in value.items())
        elif isinstance(value, list) and value and isinstance(value[0], dict):
            for item in value:
                lines.extend(['', '[[' + key + ']]'])
                lines.extend(k + ' = ' + toml_value(v) for k, v in item.items())
    result = '\n'.join(lines) + '\n'
    if tomllib.loads(result) != document:
        raise AssertionError('TOML serialization changed a value')
    return result.encode('utf-8')


def build_config(native):
    data = copy.deepcopy(native)
    scale_keys(data['body'], ['com_y', 'base_half', 'cab_seat'])
    for box in data['body']['hull_boxes']:
        scale_keys(box, ['center', 'half'])
    data['body']['mass'] = TUNING['mass']
    scale_keys(data['wheels'], ['axle_y', 'radius', 'width', 'seat', 'flat_length'])
    scale_keys(data['tracks'], ['x', 'wheel_spacing'])
    data['tracks']['longitudinal_friction'] = TUNING['longitudinal_friction']
    scale_keys(data['drive'], ['flood_center', 'flood_half'])
    data['drive']['power'] = TUNING['power']
    data['drive']['rimpull'] = TUNING['rimpull']
    scale_keys(data['arm'], ['pivot', 'length', 'end_offset'])
    for box in data['arm']['frame_boxes']:
        scale_keys(box, ['center', 'half'])
    data['arm']['mass'] = round(native['arm']['mass'] * BODY_SCALE**3)
    data['arm']['lift_force'] = TUNING['lift_force']
    blade = data['blade']
    blade['profile'] = [[point[0] * BLADE_HEIGHT_SCALE, point[1] * BODY_SCALE] for point in native['blade']['profile']]
    blade['width'] = native['blade']['width'] * BLADE_WIDTH_SCALE
    blade['height'] = native['blade']['height'] * BLADE_HEIGHT_SCALE
    blade['thickness'] *= BODY_SCALE
    blade['mass'] = round(native['blade']['mass'] * BODY_SCALE * BLADE_WIDTH_SCALE * BLADE_HEIGHT_SCALE)
    scale_keys(blade, ['pitch_lever', 'tilt_lever'])
    blade['pitch_force'] = TUNING['pitch_force']
    blade['tilt_force'] = TUNING['tilt_force']
    for point in data['recovery']:
        factors = [BLADE_WIDTH_SCALE, BLADE_HEIGHT_SCALE, BODY_SCALE] if point.get('unit') == 2 else [BODY_SCALE]*3
        point['at'] = [v * f for v, f in zip(point['at'], factors)]
    scale_keys(data['tow'], ['hitch', 'ask_reach', 'keep_reach'])
    scale_keys(data['soil'], ['compact_depth'])
    scale_keys(data['mesh'], ['offset'])
    scale_keys(data['cab'], ['seat_travel', 'key_length'])
    scale_keys(data['indicators'], ['screen_from_needle', 'screen_half', 'bar_at', 'bar_height', 'bar_width'])
    return data


def build_rig(native):
    data = copy.deepcopy(native)
    scale_keys(data['path'], ['points', 'length'])
    for item in data['track']:
        scale_keys(item, ['phase_m'])
    for item in data['wheel']:
        scale_keys(item, ['radius_m'])
    for item in data['cylinder']:
        scale_keys(item, ['barrel_length_m'])
    for item in data['hose']:
        scale_keys(item, ['points', 'weight_min', 'weight_max', 'radius'])
        for key in ('inverse0', 'inverse1'):
            matrix = item[key]
            if len(matrix) != 16:
                raise ValueError('Unexpected hose transform')
            matrix[12:15] = scaled(matrix[12:15])
    return data


def build_mesh(original):
    if original[:4] != b'DIGM':
        raise ValueError('Invalid mesh')
    version, nn, np, nv, ni = struct.unpack_from('<5I', original, 4)
    if version != 4:
        raise ValueError('Unsupported mesh version')
    parts_offset = 24 + nn*64
    vertices_offset = parts_offset + np*20
    indices_offset = vertices_offset + nv*28
    tail = indices_offset + ni*4
    npaint = struct.unpack_from('<I', original, tail)[0]
    if tail + 4 + npaint*32 + np*4 != len(original):
        raise ValueError('Unexpected mesh layout')
    result = bytearray(original)
    names = [original[24+i*64:56+i*64].split(b'\0')[0].decode() for i in range(nn)]
    blade_names = {'d5_blade_geo', 'ext_blade_end_left', 'ext_blade_end_right'}
    if not blade_names.issubset(names):
        raise ValueError('Missing blade nodes')
    target_vertices = set()
    vertex_nodes = {}
    for i in range(np):
        node, material, first, count, base = struct.unpack_from('<5I', original, parts_offset+i*20)
        if node >= nn or first+count > ni or count % 3:
            raise ValueError('Invalid mesh part')
        for index in struct.unpack_from('<' + str(count) + 'I', original, indices_offset+first*4):
            vertex = base + index
            if vertex >= nv:
                raise ValueError('Invalid vertex index')
            vertex_nodes.setdefault(vertex, set()).add(node)
            if names[node] in blade_names:
                target_vertices.add(vertex)
    if any(any(names[node] not in blade_names for node in vertex_nodes[v]) for v in target_vertices):
        raise ValueError('Blade geometry shares vertices with another part')
    for i in range(nn):
        offset = 24+i*64+36
        point = struct.unpack_from('<3f', original, offset)
        factors = (BODY_SCALE, BLADE_WIDTH_SCALE, BLADE_HEIGHT_SCALE) if names[i] in blade_names else (BODY_SCALE,)*3
        struct.pack_into('<3f', result, offset, *(v*f for v, f in zip(point, factors)))
    original_blade_y, new_blade_y = [], []
    original_blade_z, new_blade_z = [], []
    for i in range(nv):
        offset = vertices_offset+i*28
        x,y,z,nx,ny,nz,color = struct.unpack_from('<6fI', original, offset)
        factors = (BODY_SCALE, BLADE_WIDTH_SCALE, BLADE_HEIGHT_SCALE) if i in target_vertices else (BODY_SCALE,)*3
        px,py,pz = (v*f for v,f in zip((x,y,z),factors))
        if i in target_vertices:
            nx,ny,nz = nx/factors[0],ny/factors[1],nz/factors[2]
            length = math.sqrt(nx*nx+ny*ny+nz*nz)
            if length < 1e-8:
                raise ValueError('Invalid normal')
            nx,ny,nz = nx/length,ny/length,nz/length
            original_blade_y.append(y);new_blade_y.append(py)
            original_blade_z.append(z);new_blade_z.append(pz)
        struct.pack_into('<6fI', result, offset, px,py,pz,nx,ny,nz,color)
    if original[parts_offset:vertices_offset] != result[parts_offset:vertices_offset] or original[indices_offset:] != result[indices_offset:]:
        raise AssertionError('Topology or paint mappings changed')
    if not math.isclose((max(new_blade_y)-min(new_blade_y))/(max(original_blade_y)-min(original_blade_y)), BLADE_WIDTH_SCALE, rel_tol=1e-6):
        raise AssertionError('Incorrect blade width')
    return bytes(result), {'nodes':nn,'parts':np,'vertices':nv,'triangles':ni//3,'blade_vertices':len(target_vertices),
        'mesh_blade_width_m':max(new_blade_y)-min(new_blade_y),'blade_width_scale':BLADE_WIDTH_SCALE,'blade_height_scale':BLADE_HEIGHT_SCALE}


def build_walk(native, mesh_hash):
    data = copy.deepcopy(native)
    data['mesh_hash'] = f'{mesh_hash:016x}'
    for hull in data['hull']:
        is_blade = hull['body'] == 2 and (hull['part'] == 'd#_blade_geo' or hull['part'].startswith('ext_blade_end_'))
        factors = [BLADE_WIDTH_SCALE, BLADE_HEIGHT_SCALE, BODY_SCALE] if is_blade else [BODY_SCALE]*3
        hull['points'] = [value * factors[i%3] for i,value in enumerate(hull['points'])]
    return data


def build_coarse(original, old_hash, new_hash, np, nv):
    if original[:4] != b'DIGC':
        raise ValueError('Invalid coarse mesh')
    version, hash_value, levels, parts, index_count, a, b = struct.unpack_from('<IQIIIff', original, 4)
    if version != 1 or hash_value != old_hash or parts != np or len(original) != 36+levels*parts*8+index_count*4:
        raise ValueError('Unsupported coarse sidecar')
    # Coarse LODs reference the same vertex buffer. Topology and base-vertex ranges are retained.
    for i in range(levels*parts):
        start,count = struct.unpack_from('<II', original, 36+i*8)
        if start+count > index_count or count % 3:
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
        stream.seek(0,2)
        for name in sorted(replacements):
            stream.write(b'\0' * (-stream.tell() % 32))
            offset = stream.tell()
            content = replacements[name]
            # Flag 0 deliberately uses the native uncompressed payload path for predictable installation.
            stream.write(xor(content,offset,archive.key))
            entries[name] = Entry(name,0,offset,len(content),len(content))
        stream.write(b'\0' * (-stream.tell() % 32))
        index_offset = stream.tell()
        index = bytearray(struct.pack('<I',len(entries)))
        for name,e in entries.items():
            encoded = name.encode('utf-8')
            index.extend(struct.pack('<H',len(encoded))+encoded+struct.pack('<BQQQ',e.compression,e.offset,e.raw_size,e.stored_size))
        stream.write(xor(index,index_offset,archive.key))
        stream.seek(4)
        stream.write(xor(struct.pack('<IQQ',1,index_offset,len(index)),4,archive.key))
        stream.flush()
    check = Archive(destination,archive.key)
    if list(check.entries) != list(archive.entries):
        raise AssertionError('Archive membership changed')
    for name in archive.entries:
        if name in replacements:
            if check.read(name) != replacements[name]:
                raise AssertionError('Payload readback failed: '+name)
        elif check.entries[name] != archive.entries[name]:
            raise AssertionError('An unrelated archive entry changed: '+name)


def main():
    OUTPUT.mkdir(parents=True,exist_ok=True)
    STAGING.mkdir(exist_ok=True)
    if sha(GAME/'dirttown.exe') != SUPPORTED_EXE_SHA256:
        raise ValueError('This generator only supports the inspected game executable.')
    original_pack = GAME/'data.pack'
    if sha(original_pack) != ORIGINAL_PACK_SHA256:
        original_pack = GAME/'TK-Bulldozer-XL-Backup/data.original.pack'
    if not original_pack.is_file() or sha(original_pack) != ORIGINAL_PACK_SHA256:
        raise ValueError('A verified original game archive is required; do not scale a modified model again.')
    key = key_from_executable(GAME/'dirttown.exe')
    source = Archive(original_pack,key)
    original_mesh = source.read('machines/dozer.mesh')
    original_hash = fnv(original_mesh)
    native_walk = tomllib.loads(source.read('machines/dozer.walk.toml').decode())
    if native_walk['mesh_hash'] != f'{original_hash:016x}':
        raise ValueError('Original mesh and walking collision sidecar disagree')
    mesh,report = build_mesh(original_mesh)
    mesh_hash = fnv(mesh)
    config = build_config(tomllib.loads(source.read('machines/dozer.toml').decode()))
    replacements = {
        'machines/dozer.mesh':mesh,
        'machines/dozer.toml':dump_toml(config),
        'machines/dozer.walk.toml':dump_toml(build_walk(native_walk,mesh_hash)),
        'machines/dozer_rig.toml':dump_toml(build_rig(tomllib.loads(source.read('machines/dozer_rig.toml').decode()))),
        'machines/dozer.coarse':build_coarse(source.read('machines/dozer.coarse'),original_hash,mesh_hash,report['parts'],report['vertices']),
    }
    for name,content in replacements.items():
        target=ASSETS/name
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(content)
    staged=STAGING/'data.pack'
    build_pack(source,replacements,staged)
    payload=OUTPUT/'Payload.zip'
    with zipfile.ZipFile(payload,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as bundle:
        for name in ALLOWED:
            bundle.writestr(name,replacements[name])
    if not math.isclose(config['blade']['height'], 2.0, abs_tol=1e-9):
        raise AssertionError('The blade is not two metres high.')
    # This update only changes tuning. Retain the proven version 1.1 geometry.
    previous_assets = ROOT.parent/'DirtTownBigBlade2m/replacement-assets'
    for name in ALLOWED:
        if name != 'machines/dozer.toml' and (previous_assets/name).exists():
            if replacements[name] != (previous_assets/name).read_bytes():
                raise AssertionError('The power update changed existing geometry: '+name)
    manifest={'Id':'tk-stock-dozer-upgrade','Version':'1.2.0','GameBuild':'27140130',
        'SuggestedGameDirectory':str(GAME),'ExeSha256':sha(GAME/'dirttown.exe'),
        'OriginalPackSha256':sha(original_pack),'ModdedPackSha256':sha(staged),
        'PreviousPackSha256':PREVIOUS_PACK_SHA256,'LegacyPackSha256':LEGACY_PACK_SHA256,
        'BodyScale':BODY_SCALE,'PowerKw':TUNING['power']/1000,'BladeWidthM':config['blade']['width'],'BladeHeightM':config['blade']['height'],
        'Files':[{'Name':name,'Sha256':hashlib.sha256(replacements[name]).hexdigest(),'Size':len(replacements[name])} for name in ALLOWED]}
    (OUTPUT/'ModManifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    report.update({'body_scale':BODY_SCALE,'drive_power_kw':TUNING['power']/1000,
        'drive_power_increase_percent_vs_v1_1':100*(TUNING['power']/PREVIOUS_TUNING['power']-1),
        'previous_tuning_v1_1':PREVIOUS_TUNING,'new_tuning_v1_2':TUNING,
        'tuning_change_percent_vs_v1_1':{key:round(100*(value/PREVIOUS_TUNING[key]-1),6) for key,value in TUNING.items()},
        'soil_mass_capacity_target_percent':50,'soil_mass_capacity_measured_percent':None,
        'soil_mass_capacity_status':'Not measured. Tuning increases do not prove an equal increase in moved soil mass.',
        'physics_blade_width_m':config['blade']['width'],'physics_blade_height_m':config['blade']['height'],
        'mesh_hash':f'{mesh_hash:016x}','archive_entries':len(source.entries),
        'modified_resources':ALLOWED,'original_pack_sha256':manifest['OriginalPackSha256'],
        'staged_pack_sha256':manifest['ModdedPackSha256'],'native_game_test':'pending','installed':False})
    (OUTPUT/'Pruefbericht.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))


if __name__ == '__main__':
    main()
