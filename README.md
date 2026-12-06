# LG G7 ThinQ (`judyln`) — KernelSU-Next Builder (GitHub Actions)

Dự án này chứa workflow GitHub Actions để tự động build **N0kernel (Linux 4.9.235)** tích hợp **KernelSU-Next (`legacy` / Manual Hook)** cho **LG G7 ThinQ (`judyln`)**, đóng gói sẵn thành file **AnyKernel3 `.zip`** flash qua OrangeFox.

## Thành phần
- `.github/workflows/build-kernel.yml`: Workflow build kernel trên `ubuntu-22.04` bằng Proton Clang 13.
- `scripts/apply_ksunext_patches.py`: Script tự động thêm các điểm hook còn thiếu cho KernelSU-Next `legacy` (`kernel/reboot.c`, `fs/stat.c`, `SECURITY_WRITABLE_HOOKS`, và defconfig `lineageos_judyln_defconfig`).

## Cách chạy build trên GitHub
1. Tạo một repository mới trên GitHub (ví dụ `judyln-ksunext-builder`).
2. Push toàn bộ thư mục này lên nhánh `main` của repository đó.
3. Mở tab **Actions** trên GitHub > chọn **Build LG G7 (judyln) KernelSU-Next Kernel** > bấm **Run workflow**.
   - `kernel_branch`: giữ mặc định **`T`** (cho ROM Android 13 như DerpFest 13).
   - `ksunext_ref`: giữ mặc định **`legacy`**.
4. Chờ build xong (khoảng 5–10 phút), vào mục **Artifacts** ở cuối trang run để tải file `N0kernel-KSUNext-judyln.zip` (giải nén 1 lần sẽ thấy file `.zip` AnyKernel3 bên trong).

## Lưu ý trước khi flash
- **Bắt buộc:** Vào **OrangeFox Recovery**, backup phân vùng **Boot** (`boot_a`, hiện máy đang chạy ở slot A) trước khi flash.
- Flash file `N0kernel-KSUNext-judyln-*.zip` qua OrangeFox, rồi reboot vào hệ thống.
- Cài app **KernelSU Next** từ trang Releases chính thức của `KernelSU-Next/KernelSU-Next` để kiểm tra trạng thái.
- Nếu gặp bootloop, vào lại OrangeFox và restore `boot_a` vừa backup.
