# Đóng gói Cây Thông Ước Nguyện

Workflow **Build installable apps** tạo ba nhóm artifact:

- Android: APK debug để cài thử trên thiết bị Android.
- Windows: bộ cài NSIS và bản portable EXE.
- iOS: bản App cho iOS Simulator, chưa ký số và không cài trực tiếp lên iPhone/iPad thật.

## Chạy build

Vào GitHub → Actions → Build installable apps → Run workflow. Khi hoàn tất, tải các artifact ở cuối trang run.

## Phát hành iOS lên iPhone/iPad thật

Cần macOS/Xcode, Apple Developer Team hoặc cấu hình ký số hợp lệ, Bundle ID và provisioning profile. Không đưa certificate, private key hay provisioning profile vào repository công khai. Bản simulator artifact chỉ dùng trong Simulator.

## Lưu ý

Ứng dụng đóng gói dùng chung mã website và vẫn cần Internet cho Google Fonts, Supabase và các dịch vụ trực tuyến. APK hiện là bản debug để thử nghiệm, chưa phải bản Play Store đã ký phát hành.
