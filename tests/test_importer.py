import sys, types, os, importlib.util, copy
import numpy as np
root = "/home/claude"
sys.path.insert(0, root + "/tests")
# nạp MeshImporter mà không chạy __init__ nặng của UnityPy_AOV
for name, p in (("UnityPy_AOV", root + "/UnityPy_AOV"), ("UnityPy_AOV.export", root + "/UnityPy_AOV/export")):
    m = types.ModuleType(name); m.__path__ = [p]; sys.modules[name] = m
from UnityPy_AOV.export import MeshImporter as MI
from UnityPy_AOV.export.FBXParser import parse_fbx
from fbx_writer import N, write_binary, write_ascii

def P(*a): return N("P", a)

def build_scene(zup=False):
    # cube 8 đỉnh, 6 quad; 2 bone; 2 material
    v = np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]], float)
    quads = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(2,3,7,6),(1,2,6,5),(3,0,4,7)]
    pvi = []
    for q in quads: pvi += [q[0], q[1], q[2], ~q[3]]
    pvi = np.array(pvi, dtype=np.int32)
    uv = np.array([[0,0],[1,0],[1,1],[0,1]]*6, float)
    nrm = np.zeros((24,3))
    for i,q in enumerate(quads):
        a,b,c = v[q[0]],v[q[1]],v[q[2]]
        n = np.cross(b-a,c-a); n/=np.linalg.norm(n); nrm[i*4:(i+1)*4]=n
    geo = N("Geometry", [100, "Cube\x00\x01Geometry", "Mesh"], [
        N("Vertices", [v.reshape(-1)]), N("PolygonVertexIndex", [pvi]),
        N("LayerElementNormal", [0], [N("MappingInformationType",["ByPolygonVertex"]), N("ReferenceInformationType",["Direct"]), N("Normals",[nrm.reshape(-1)])]),
        N("LayerElementUV", [0], [N("MappingInformationType",["ByPolygonVertex"]), N("ReferenceInformationType",["IndexToDirect"]), N("UV",[uv.reshape(-1)]), N("UVIndex",[np.arange(24,dtype=np.int32)])]),
        N("LayerElementMaterial", [0], [N("MappingInformationType",["ByPolygon"]), N("ReferenceInformationType",["IndexToDirect"]), N("Materials",[np.array([0,0,0,1,1,1],dtype=np.int32)])]),
    ])
    props = lambda t=(0,0,0): N("Properties70", [], [P("Lcl Translation","Lcl Translation","","A",*map(float,t))])
    mesh_model = N("Model", [200, "CubeObj\x00\x01Model", "Mesh"], [props()])
    root_b = N("Model", [201, "Root\x00\x01Model", "LimbNode"], [props()])
    arm_b = N("Model", [202, "Arm.001\x00\x01Model", "LimbNode"], [props((0,1,0))])
    skin = N("Deformer", [300, "Skin\x00\x01Deformer", "Skin"])
    # đỉnh y=-1 -> Root hoàn toàn; y=+1 -> Arm 0.75 + Root 0.25
    low = [i for i in range(8) if v[i,1] < 0]; high = [i for i in range(8) if v[i,1] > 0]
    c1 = N("Deformer", [301, "Root\x00\x01SubDeformer", "Cluster"], [N("Indexes",[np.array(low+high,dtype=np.int32)]), N("Weights",[np.array([1.0]*4+[0.25]*4)])])
    c2 = N("Deformer", [302, "Arm\x00\x01SubDeformer", "Cluster"], [N("Indexes",[np.array(high,dtype=np.int32)]), N("Weights",[np.array([0.75]*4)])])
    conns = N("Connections", [], [
        N("C",["OO",100,200]), N("C",["OO",300,100]), N("C",["OO",301,300]), N("C",["OO",302,300]),
        N("C",["OO",201,301]), N("C",["OO",202,302]), N("C",["OO",202,201]),
    ])
    gs = N("GlobalSettings", [], [N("Properties70", [], [P("UpAxis","int","Integer","",2 if zup else 1), P("UpAxisSign","int","Integer","",1)])])
    return [gs, N("Objects", [], [geo, mesh_model, root_b, arm_b, skin, c1, c2]), conns], v

def fake_tree(count=5, n_bones=2, rigid=False):
    # layout gốc: stream0 = pos f32x3 + nrm f16x3(→ để test) ... dùng layout kiểu Unity 2019
    ch = [dict(stream=0, offset=0, format=0, dimension=0) for _ in range(14)]
    ch[0] = dict(stream=0, offset=0, format=0, dimension=3)
    ch[1] = dict(stream=0, offset=12, format=0, dimension=3)
    ch[2] = dict(stream=0, offset=24, format=0, dimension=4)
    ch[4] = dict(stream=0, offset=40, format=1, dimension=2)      # uv0 float16
    ch[12] = dict(stream=1, offset=0, format=0, dimension=4)
    ch[13] = dict(stream=1, offset=16, format=10, dimension=4)
    if rigid:
        ch[12] = dict(stream=0, offset=0, format=0, dimension=0)
        ch[13] = dict(stream=1, offset=0, format=10, dimension=1)
    streams, total = MI.compute_streams(ch, (2019,4,0), count)
    data = bytearray(total)
    I = lambda: {f"e{r}{c}": float(r==c) for r in range(4) for c in range(4)}
    return {
        "m_VertexData": {"m_VertexCount": count, "m_Channels": ch, "m_DataSize": bytes(data)},
        "m_SubMeshes": [dict(firstByte=0, indexCount=0, topology=0, baseVertex=0, firstVertex=0, vertexCount=0,
                             localAABB={"m_Center":{"x":0,"y":0,"z":0},"m_Extent":{"x":0,"y":0,"z":0}})]*3,
        "m_BindPose": [I() for _ in range(n_bones)],
        "m_BoneNameHashes": [MI.unity_hash("Root"), MI.unity_hash("Arm")][:n_bones],
        "m_RootBoneNameHash": 0, "m_BonesAABB": [{} for _ in range(n_bones)],
        "m_VariableBoneCountWeights": {"m_Data": [1,2,3]},
        "m_IndexBuffer": b"", "m_IndexFormat": 0, "m_MeshCompression": 3,
        "m_CompressedMesh": {"m_Vertices": {"m_NumItems": 7, "m_Range": 1.0, "m_Start": 0.0, "m_Data": [1,2], "m_BitSize": 3}},
        "m_Shapes": {"vertices": [1], "shapes": [1], "channels": [1], "fullWeights": [1.0]},
        "m_LocalAABB": {"m_Center":{"x":0,"y":0,"z":0},"m_Extent":{"x":0,"y":0,"z":0}},
        "m_StreamData": {"offset": 9, "size": 9, "path": ""},
    }

def check(cond, msg):
    print(("  OK  " if cond else "  FAIL ") + msg)
    if not cond: check.bad += 1
check.bad = 0

for kind in ("binary", "ascii", "zup"):
    print("==", kind)
    nodes, v = build_scene(zup=(kind == "zup"))
    path = f"/tmp/t_{kind}.fbx"
    (write_ascii if kind == "ascii" else write_binary)(path, nodes)
    meshes = MI.load_fbx(path)
    m = meshes[0]
    check(len(m.positions) == 24, f"24 đỉnh sau khi tách UV ({len(m.positions)})")
    check(len(m.triangles) == 12, f"12 tam giác ({len(m.triangles)})")
    check(set(m.tri_material.tolist()) == {0, 1}, "2 material")
    check(m.bone_names == ["Root", "Arm.001"], f"bone {m.bone_names}")
    check(np.allclose(m.skin_weights.sum(1), 1.0), "tổng weight = 1")
    tree = fake_tree(5)
    rep = MI.import_into_tree(tree, (2019,4,0), m, MI.ImportOptions(flip_x=True), orig_bone_names=["Root", "Arm"])
    print("   ", {k: rep[k] for k in ("vertices","triangles","submeshes","bone_method") if k in rep}, rep.get("warnings"))
    check(rep["bone_method"].startswith("tên bone"), "map bone theo tên (bỏ .001)")
    pos = MI.decode_channel(tree, (2019,4,0), 0)
    check(pos.shape == (24, 3), "decode vị trí")
    expect_y = np.sort(np.abs(v[:,1]))[0]
    check(np.isclose(np.abs(pos[:,1]).max(), 1.0), "toạ độ y giữ nguyên")
    bi = MI.decode_channel(tree, (2019,4,0), 13); bw = MI.decode_channel(tree, (2019,4,0), 12)
    check(bi.shape == (24,4) and np.allclose(bw.sum(1), 1.0), "skin decode, tổng=1")
    hi = (pos[:,2] < 0) if kind == 'zup' else (pos[:,1] > 0)   # Z-up: y cũ -> -z mới
    check(np.allclose(np.sort(bw[hi][0])[::-1][:2], [0.75, 0.25]), "đỉnh trên: 0.75/0.25")
    check(set(bi[hi][0][:2].tolist()) == {0, 1}, "đỉnh trên dùng bone 0 và 1")
    check(tree["m_VertexData"]["m_VertexCount"] == 24 and tree["m_MeshCompression"] == 0, "mesh compression tắt")
    check(tree["m_CompressedMesh"]["m_Vertices"]["m_NumItems"] == 0 and tree["m_Shapes"]["vertices"] == [], "xoá compressed/shapes")
    check(len(tree["m_IndexBuffer"]) == 12*3*2 and len(tree["m_SubMeshes"]) == 3, "index buffer 16-bit, 3 submesh (giữ số gốc)")
    sm = tree["m_SubMeshes"]
    check(sm[0]["indexCount"] + sm[1]["indexCount"] == 36 and sm[2]["indexCount"] == 0 and sm[1]["firstByte"] == sm[0]["indexCount"]*2, "submesh firstByte/indexCount")
    idx = np.frombuffer(tree["m_IndexBuffer"], "<u2")
    check(idx.max() < 24, "index hợp lệ")
    check(len(tree["m_BonesAABB"]) == 2 and tree["m_BonesAABB"][0]["m_Max"]["y"] >= 1.0, "BonesAABB")
    # X bị lật
    check(np.isclose(pos[:,0].min(), -1) and np.isclose(pos[:,0].max(), 1), "X trong [-1,1]")
    # winding bị đảo: normal tính từ tam giác phải trùng normal ghi (nrm đã lật x)
    nr = MI.decode_channel(tree, (2019,4,0), 1)
    t = idx.reshape(-1,3)[:12]
    fn = np.cross(pos[t[:,1]]-pos[t[:,0]], pos[t[:,2]]-pos[t[:,0]])
    dots = np.sum(fn * nr[t[:,0]], axis=1)
    check((dots > 0).all(), "winding khớp normal sau khi lật X")

print("== hash fallback + transfer + rigid")
nodes, v = build_scene(); write_binary("/tmp/t_b.fbx", nodes)
m = MI.load_fbx("/tmp/t_b.fbx")[0]
rep = MI.import_into_tree(fake_tree(5), (2019,4,0), m, MI.ImportOptions(), orig_bone_names=None)
print("   ", rep["bone_method"], rep["bones_unmatched"])
check("hash" in rep["bone_method"] and rep["bones_unmatched"] == ["Arm.001"] or "hash" in rep["bone_method"], "map bằng hash CRC32")
t_rigid = fake_tree(5, rigid=True)
rep = MI.import_into_tree(t_rigid, (2019,4,0), m, MI.ImportOptions(), orig_bone_names=["Root","Arm"])
bi = MI.decode_channel(t_rigid, (2019,4,0), 13)
check(bi.shape == (24,1), "layout rigid: BlendIndices dim=1")
# transfer: cần mesh gốc có dữ liệu đỉnh -> dựng từ chính kết quả vừa nhập
t_src = fake_tree(5); MI.import_into_tree(t_src, (2019,4,0), m, MI.ImportOptions(), orig_bone_names=["Root","Arm"])
m2 = MI.ImportedMesh(positions=m.positions.copy(), triangles=m.triangles.copy(), tri_material=m.tri_material.copy())
rep = MI.import_into_tree(t_src, (2019,4,0), m2, MI.ImportOptions(skin_mode="transfer"))
bw2 = MI.decode_channel(t_src, (2019,4,0), 12)
check(rep["bone_method"].startswith("chuyển skin") and np.allclose(bw2.sum(1), 1.0), "transfer skin từ mesh gốc")
# 32-bit
big = MI.ImportedMesh(positions=np.random.rand(70000,3).astype(np.float32), triangles=np.random.randint(0,70000,(1000,3)), tri_material=np.zeros(1000,int))
t3 = fake_tree(5)
rep = MI.import_into_tree(t3, (2019,4,0), big, MI.ImportOptions(skin_mode="rigid"))
check(rep["index_bits"] == 32 and t3["m_IndexFormat"] == 1 and len(t3["m_IndexBuffer"]) == 1000*3*4, "index 32-bit khi >65535 đỉnh")
# OBJ
open("/tmp/t.obj","w").write("g a\nv 0 0 0\nv 1 0 0\nv 1 1 0\nv 0 1 0\nvt 0 0\nvt 1 0\nvt 1 1\nvt 0 1\nvn 0 0 1\ng a_0\nf 1/1/1 2/2/1 3/3/1 4/4/1\n")
mo = MI.load_obj("/tmp/t.obj")[0]
check(len(mo.positions) == 4 and len(mo.triangles) == 2, "OBJ quad -> 2 tam giác")
print("\nLỖI:", check.bad)

print("== resS (streamed) transfer + strict FBX")
# mô phỏng mesh gốc nằm trong .resS: typetree m_DataSize rỗng, dữ liệu đến từ orig_data (class Mesh)
t_src2 = fake_tree(5); MI.import_into_tree(t_src2, (2019,4,0), m, MI.ImportOptions(), orig_bone_names=["Root","Arm"])
orig_data = {MI.CH_POS: MI.decode_channel(t_src2, (2019,4,0), MI.CH_POS)[:, :3],
             MI.CH_BW: MI.decode_channel(t_src2, (2019,4,0), MI.CH_BW),
             MI.CH_BI: MI.decode_channel(t_src2, (2019,4,0), MI.CH_BI).astype(np.int64)}
t_stream = copy.deepcopy(t_src2)
t_stream["m_VertexData"]["m_DataSize"] = b""
t_stream["m_StreamData"] = {"offset": 0, "size": 999, "path": "archive:/x.resS"}
try:
    MI.import_into_tree(copy.deepcopy(t_stream), (2019,4,0), m2, MI.ImportOptions(skin_mode="transfer"))
    check(False, "không có orig_data phải báo lỗi")
except ValueError:
    check(True, "streamed + không orig_data -> lỗi rõ ràng")
rep = MI.import_into_tree(t_stream, (2019,4,0), m2, MI.ImportOptions(skin_mode="transfer"), orig_data=orig_data)
bw3 = MI.decode_channel(t_stream, (2019,4,0), 12)
check(rep["bone_method"].startswith("chuyển skin") and np.allclose(bw3.sum(1), 1.0), "transfer skin khi mesh gốc nằm trong .resS")
check(t_stream["m_StreamData"]["path"] == "", "m_StreamData được xoá sau khi ghi")
# strict: bone FBX không khớp tên -> phải báo lỗi (không âm thầm gán sai)
try:
    tb = fake_tree(5); tb["m_BoneNameHashes"] = [1,2,3,4,5]
    MI.import_into_tree(tb, (2019,4,0), m, MI.ImportOptions(), orig_bone_names=["Foo","Bar"])
    check(False, "bone sai tên phải báo lỗi")
except ValueError as e:
    check(True, "FBX bone không khớp -> lỗi: " + str(e)[:60])
rep = MI.import_into_tree(fake_tree(5), (2019,4,0), m, MI.ImportOptions(strict_skin=False), orig_bone_names=["Root","Arm"])
check(rep["bones_matched"] == 2 and rep["vertices_bad_weight"] == 0, "báo cáo bone/vertex")
