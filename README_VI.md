Meh t ko biết cách thêm claude contribute vào như nào
 # AOV Tool + nhập Mesh FBX cho UnityPy_AOV

## Cài đặt
Chép đè vào thư mục chứa `UnityPy_AOV/` của bạn:

```
AOV_Tool.py                          <- giao diện (đặt cạnh thư mục UnityPy_AOV)
UnityPy_AOV/export/FBXParser.py      <- đọc FBX binary + ASCII (không cần thư viện ngoài)
UnityPy_AOV/export/MeshImporter.py   <- nhập FBX/OBJ vào Mesh (skin, bone, submesh...)
UnityPy_AOV/export/__init__.py       <- thêm 2 module trên
```
Chạy: `python AOV_Tool.py` (cần Python 3.12 + numpy, Pillow; tkinter có sẵn trong Python cho Windows).
Tuỳ chọn: `pip install tkinterdnd2` để kéo-thả file vào cửa sổ.

## Cách dùng
1. Mở file/thư mục assetbundle → chọn Mesh trong danh sách (có xem trước khung dây).
2. **Nhập Mesh (FBX/OBJ)** → chọn file → bấm Nhập → xem báo cáo (số đỉnh, bone khớp / không khớp, cảnh báo).
3. **Lưu (nén)** → chọn kiểu nén (`aov-fingerprint-1/2/3`, `lz4`, `original`, `none`).
   Có nút **Hoàn tác mesh** nếu nhập sai.

## Vì sao FBX sửa được lỗi "thân hỏng"
OBJ chỉ có hình học, không có skin weight / bone. Bộ nhập FBX:
* đọc skin weight + cluster bone từ FBX, giữ tối đa 4 bone/đỉnh, chuẩn hoá tổng = 1;
* **giữ nguyên danh sách bone + bindpose + hash của mesh gốc** (không đổi bộ xương), chỉ ánh xạ bone của FBX
  sang index bone gốc: ưu tiên theo tên bone của SkinnedMeshRenderer, rồi theo hash CRC32, rồi theo thứ tự;
* giữ nguyên layout kênh đỉnh gốc (kiểu dữ liệu từng kênh), tính lại tangent, AABB, BonesAABB, submesh;
* tắt nén mesh / xoá blendshape cũ / chuyển dữ liệu từ .resS về trong mesh;
* tự dùng index 32-bit nếu > 65535 đỉnh.

## Chế độ Skin
* **Tự động**: FBX có skin → dùng skin FBX; không có → chuyển skin từ đỉnh gần nhất của mesh gốc.
* **Dùng skin FBX**: bắt buộc FBX phải có Armature + vertex groups.
* **Chuyển skin từ mesh gốc**: dùng khi chỉ có hình (không có weight) mà dáng gần giống bản gốc.
* **Rigid**: gắn cả mesh vào 1 bone (giống đầu nhân vật).

## Nếu mesh trong game bị lệch / lộn ngược
* Giữ ✔ "Đảo trục X + đảo mặt" nếu FBX đi qua Blender từ OBJ export của UnityPy (mặc định). Bỏ tick nếu FBX lấy thẳng từ tool khác theo toạ độ Unity.
* Mesh quá to/nhỏ (Blender hay xuất 100×) → chỉnh **Scale** hoặc bật **Tự scale theo chiều cao mesh gốc**.
  Báo cáo có "Bounds gốc / Bounds mới" để so sánh.
* Bone báo "không khớp" → đặt tên bone trong Blender giống tên gốc (hậu tố `.001` được bỏ tự động).

## Giới hạn
* Chỉ Mesh Unity ≥ 2018 (typetree có m_VertexData.m_Channels).
* Không đổi bộ xương (thêm/bớt bone cần sửa cả SkinnedMeshRenderer.m_Bones); blendshape bị xoá.
* Đã test bằng FBX giả (binary/ASCII/Z-up).

## Sửa lỗi nhập texture RGB/RGBA
Bản vá `UnityPy_AOV/export/Texture2DConverter.py` chuẩn hoá ảnh đầu vào về RGBA
trước khi đọc kênh raw, giúp PNG RGB, RGBA, grayscale và palette tránh lỗi thiếu kênh.
Với texture `Alpha8`: ảnh có alpha giữ kênh alpha; ảnh RGB không alpha dùng grayscale làm
alpha map (không còn mặc định thành opaque). Bản vá đã kiểm tra cú pháp Python; kiểm tra
runtime đầy đủ cần các phụ thuộc UnityPy như `sm4` và `Crypto`. 

 PSPS
còn vài tính năng như nhập và xuất animation thì t chưa thử
