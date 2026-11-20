# 七仔 Qizai 13.14

维护者：qh

本项目基于上游 Renly1994/xiaotang-daozai 的最新公开源码定制，准确上游提交见 UPSTREAM_COMMIT.txt。

## 定制内容
- 用户可见品牌统一为七仔 Qizai，安装包发行商为 qh。
- 黑底双白胶囊眼睛圆角 Logo。
- 关于页版本固定显示 13.14。
- 删除自动/手动更新模块及检查更新 UI，程序不再请求上游 GitHub Releases。
- 删除关于页收集诊断按钮及图标许可说明 UI；原始 LICENSE 和 THIRD_PARTY_NOTICES.txt 保留。
- 支持作者文案更新为契仔/七仔。
- 微信使用绿色标识二维码，支付宝使用卡通头像二维码；两张图片均为 320 × 320，界面同尺寸显示。

## 兼容性
旧数据目录 %APPDATA%\Daozai、卸载注册表键、开机启动值和单实例互斥体继续保留，确保原有设置和原地升级不受影响。这些是内部兼容标识，不是用户界面品牌。

## 构建
Windows 10/11 x64，安装 Rust stable、Python 3、Pillow 和 NSIS：
    python -m pip install pillow
    cargo +stable-x86_64-pc-windows-msvc build --locked --release --bin qizai --target x86_64-pc-windows-msvc
    .\scripts\package.ps1 -SkipBuild -Executable .\target\x86_64-pc-windows-msvc\release\qizai.exe

## 许可
保留上游 MIT LICENSE 与 THIRD_PARTY_NOTICES.txt。移除的是旧作者宣传文案，不删除法律要求保留的版权及第三方许可声明。
