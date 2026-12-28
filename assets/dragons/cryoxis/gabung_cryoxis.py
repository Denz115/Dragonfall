#!/usr/bin/env python3
"""Gabung Cryoxis v3 jadi siap game: mesh skinned per material + podium
per material, rig 27 tulang + animasi idle dipertahankan, partikel/
kabut/aura dibuang (VFX terpisah), warna biru es dipasang."""
import json, struct, sys
import numpy as np

SRC = '/home/hatch/workspace/blender-assets/cryoxis/cryoxis_v3.glb'
DST = sys.argv[1] if len(sys.argv) > 1 else 'cryoxis_game.glb'
d = open(SRC, 'rb').read()
ln = struct.unpack('<I', d[12:16])[0]
g = json.loads(d[20:20+ln])
off = 20 + ln
bln = struct.unpack('<I', d[off:off+4])[0]
binbuf = d[off+8:off+8+bln]

DT = {5120:'i1',5121:'u1',5122:'i2',5123:'u2',5125:'u4',5126:'f4'}
NC = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def acc(i):
    a = g['accessors'][i]; bv = g['bufferViews'][a['bufferView']]
    dt = np.dtype(DT[a['componentType']]); n = NC[a['type']]
    start = bv.get('byteOffset',0) + a.get('byteOffset',0)
    stride = bv.get('byteStride')
    if stride and stride != dt.itemsize*n:
        raw = np.frombuffer(binbuf, dtype=np.uint8, count=stride*a['count'], offset=start)
        raw = raw.reshape(a['count'], stride)[:, :dt.itemsize*n].copy()
        return raw.view(dt).reshape(a['count'], n)
    return np.frombuffer(binbuf, dtype=dt, count=a['count']*n, offset=start).reshape(a['count'], n).copy()

def node_matrix(n):
    m = np.eye(4)
    if 'matrix' in n:
        return np.array(n['matrix'], dtype=np.float64).reshape(4,4).T
    t = n.get('translation',[0,0,0]); r = n.get('rotation',[0,0,0,1]); s = n.get('scale',[1,1,1])
    x,y,z,w = r
    R = np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
                  [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
                  [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
    m[:3,:3] = R @ np.diag(s); m[:3,3] = t
    return m

# kumpulkan primitif: (grup, material) -> daftar (pos,nor,uv,joints,weights,idx)
groups = {}
stats = {'sebelum_mesh': len(g['meshes']),
         'sebelum_tri': sum(g['accessors'][p['indices']]['count']//3
                            for m in g['meshes'] for p in m['primitives'])}
dibuang = []
for n in g['nodes']:
    if 'mesh' not in n: continue
    name = n.get('name','')
    if 'skin' in n:
        if name.startswith('Aura'):
            dibuang.append(name); continue
        grup = 'naga'
    elif name.startswith(('Podium','RunePodium','KristalPodium')):
        grup = 'podium'
    else:
        dibuang.append(name); continue
    M = node_matrix(n); R = M[:3,:3]
    for pr in g['meshes'][n['mesh']]['primitives']:
        at = pr['attributes']
        pos = acc(at['POSITION']).astype(np.float64)
        pos = (M[:3,:3] @ pos.T).T + M[:3,3]
        nor = acc(at['NORMAL']).astype(np.float64)
        nor = (R @ nor.T).T
        ln_ = np.linalg.norm(nor, axis=1, keepdims=True); ln_[ln_==0]=1
        nor = nor/ln_
        uv = acc(at['TEXCOORD_0']).astype(np.float32)
        if 'JOINTS_0' in at:
            j = acc(at['JOINTS_0']).astype(np.uint16)
            w = acc(at['WEIGHTS_0']).astype(np.float32)
        else:
            j = w = None
        idx = acc(pr['indices']).reshape(-1).astype(np.uint32)
        groups.setdefault((grup, pr.get('material')), []).append(
            (pos.astype(np.float32), nor.astype(np.float32), uv, j, w, idx))

# warna biru es (baseColorFactor), membran tetap transparan
WARNA = {'BatuPodium':[0.32,0.40,0.52,1],'RuneEs':[0.25,0.75,0.95,1],
 'TanahEs':[0.75,0.88,0.97,1],'KristalEs':[0.35,0.80,1.0,1],
 'SisikEs':[0.10,0.35,0.75,1],'KukuEs':[0.85,0.95,1.0,1],
 'TulangSayap':[0.55,0.80,0.95,1],'MataCyan':[0.2,0.95,1.0,1],
 'PelatPerutEs':[0.88,0.95,1.0,1],'MembranSayapEs':[0.55,0.85,1.0,0.42]}
mats = []
for m in g['materials']:
    m = json.loads(json.dumps(m))
    if m['name'] in WARNA:
        m.setdefault('pbrMetallicRoughness',{})['baseColorFactor'] = WARNA[m['name']]
    mats.append(m)

out_bin = bytearray(); views=[]; accessors=[]
def add(arr, typ, comp, minmax=False):
    raw = arr.tobytes()
    while len(out_bin) % 4: out_bin.append(0)
    views.append({'buffer':0,'byteOffset':len(out_bin),'byteLength':len(raw)})
    out_bin.extend(raw)
    a = {'bufferView':len(views)-1,'componentType':comp,'count':len(arr),'type':typ}
    if minmax:
        a['min'] = arr.min(axis=0).tolist(); a['max'] = arr.max(axis=0).tolist()
    accessors.append(a); return len(accessors)-1

meshes = []; mesh_of = {}
for grup in ('naga','podium'):
    prims = []
    for (gr, mat), parts in sorted(groups.items(), key=lambda kv:(kv[0][0], kv[0][1] or -1)):
        if gr != grup: continue
        pos=[];nor=[];uv=[];j=[];w=[];idx=[];base=0
        for p_,n_,u_,j_,w_,i_ in parts:
            pos.append(p_);nor.append(n_);uv.append(u_)
            if j_ is not None: j.append(j_);w.append(w_)
            idx.append(i_+base); base += len(p_)
        attrs = {'POSITION':add(np.vstack(pos),'VEC3',5126,True),
                 'NORMAL':add(np.vstack(nor),'VEC3',5126),
                 'TEXCOORD_0':add(np.vstack(uv),'VEC2',5126)}
        if j:
            attrs['JOINTS_0'] = add(np.vstack(j),'VEC4',5123)
            attrs['WEIGHTS_0'] = add(np.vstack(w),'VEC4',5126)
        prims.append({'attributes':attrs,
                      'indices':add(np.concatenate(idx).reshape(-1,1),'SCALAR',5125),
                      'material':mat})
    mesh_of[grup] = len(meshes)
    meshes.append({'name':'Cryoxis' if grup=='naga' else 'PodiumCryoxis','primitives':prims})

# node: pertahankan hierarki rig (node tanpa mesh), buang node mesh lama
keep = [i for i,n in enumerate(g['nodes']) if 'mesh' not in n]
remap = {old:new for new,old in enumerate(keep)}
nodes = []
for i in keep:
    n = json.loads(json.dumps(g['nodes'][i]))
    if 'children' in n:
        n['children'] = [remap[c] for c in n['children'] if c in remap]
        if not n['children']: del n['children']
    nodes.append(n)
skin = json.loads(json.dumps(g['skins'][0]))
skin['joints'] = [remap[j] for j in skin['joints']]
if 'skeleton' in skin: skin['skeleton'] = remap[skin['skeleton']]
# inverseBindMatrices: salin accessor apa adanya
ibm = acc(g['skins'][0]['inverseBindMatrices']).astype(np.float32)
# acc() meratakan MAT4 jadi 16 kolom; tulis ulang
raw = ibm.tobytes()
while len(out_bin) % 4: out_bin.append(0)
views.append({'buffer':0,'byteOffset':len(out_bin),'byteLength':len(raw)})
out_bin.extend(raw)
accessors.append({'bufferView':len(views)-1,'componentType':5126,
                  'count':len(ibm),'type':'MAT4'})
skin['inverseBindMatrices'] = len(accessors)-1

naga_node = len(nodes); nodes.append({'name':'Cryoxis','mesh':mesh_of['naga'],'skin':0})
podium_node = len(nodes); nodes.append({'name':'PodiumCryoxis','mesh':mesh_of['podium']})
roots = [remap[i] for i in g['scenes'][0]['nodes'] if i in remap]
# buang OrbitRig dari root (kamera pratinjau)
roots = [r for r in roots if nodes[r].get('name') != 'OrbitRig']
scene_nodes = roots + [naga_node, podium_node]

# animasi idle saja (terakhir, 81 channel ke tulang), remap target + salin sampler
src_anim = g['animations'][-1]
anims = []
samplers=[];channels=[]
for ch in src_anim['channels']:
    if ch['target']['node'] not in remap: continue
    s = src_anim['samplers'][ch['sampler']]
    def copy_acc(ai):
        a = g['accessors'][ai]; arr = acc(ai)
        comp = a['componentType']
        return add(arr.astype(np.dtype(DT[comp])), a['type'], comp,
                   minmax=(a['type']=='SCALAR'))
    samplers.append({'input':copy_acc(s['input']),'output':copy_acc(s['output']),
                     'interpolation':s.get('interpolation','LINEAR')})
    channels.append({'sampler':len(samplers)-1,
                     'target':{'node':remap[ch['target']['node']],'path':ch['target']['path']}})
anims.append({'name':'idle','samplers':samplers,'channels':channels})

out = {'asset':{'version':'2.0','generator':'ReSuRrecTion gabung Cryoxis siap game'},
 'scene':0,'scenes':[{'name':'Cryoxis','nodes':scene_nodes}],
 'nodes':nodes,'meshes':meshes,'materials':mats,'skins':[skin],
 'animations':anims,'accessors':accessors,'bufferViews':views,
 'buffers':[{'byteLength':len(out_bin)}]}
js = json.dumps(out).encode()
js += b' ' * ((4 - len(js)%4) % 4)
bb = bytes(out_bin); bb += b'\0' * ((4 - len(bb)%4) % 4)
total = 12 + 8 + len(js) + 8 + len(bb)
with open(DST,'wb') as f:
    f.write(struct.pack('<III',0x46546C67,2,total))
    f.write(struct.pack('<II',len(js),0x4E4F534A)); f.write(js)
    f.write(struct.pack('<II',len(bb),0x004E4942)); f.write(bb)

tri = sum(accessors[p['indices']]['count']//3 for m in meshes for p in m['primitives'])
print(json.dumps({'sebelum_mesh':stats['sebelum_mesh'],'sebelum_tri':stats['sebelum_tri'],
 'sesudah_mesh':len(meshes),'sesudah_primitif':sum(len(m['primitives']) for m in meshes),
 'sesudah_tri':tri,'node':len(nodes),'tulang':len(skin['joints']),
 'animasi':[a['name'] for a in anims],'channel_idle':len(channels),
 'dibuang_objek':len(dibuang),'byte':total}, indent=1))
