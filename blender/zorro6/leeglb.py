"""Lee un GLB sin compresión: mallas con pesos en numpy."""
import json, struct, numpy as np
def lee(f):
    b = open(f, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + n]); B = b[28 + n:]
    def acc(i):
        a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; t = np.dtype({5126: '<f4', 5121: 'u1', 5123: '<u2', 5125: '<u4', 5122: '<i2', 5120: 'i1'}[a['componentType']]); k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]
        o = v.get('byteOffset', 0) + a.get('byteOffset', 0); s = v.get('byteStride') or t.itemsize * k; r = np.ndarray((a['count'], k), t, B, o, (s, t.itemsize)).copy()
        if a.get('normalized'): r = r.astype('f4') / {'u1': 255, 'i1': 127, '<u2': 65535, '<i2': 32767, 'uint8': 255, 'int8': 127, 'uint16': 65535, 'int16': 32767}[t.name]
        return r
    return J, acc
