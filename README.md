# 七仔 Qizai 13.14 - Windows 私有构建项目

本私有仓库用于根据上游 `Renly1994/xiaotang-daozai` 的 `v0.6.63` 源码重新编译七仔 Qizai 13.14。支持替换软件图标、名称、版本、作者支持文案、收款二维码，以及在源码层禁用检查更新、下载和安装更新。

项目包含私人收款二维码，请保持 Private。构建产物仅在 GitHub Actions Artifacts 保存，不对外发布。

最终目标：`Qizai-Setup-v13.14-x64.exe`。

构建流程请查看 `.github/workflows/build-qizai.yml`。上传工作流和素材后自动触发第一次构建；Windows EXE 仍需安装与扫码实测。

沿用上游项目 MIT 授权及第三方通知；修改 UI 的声明不影响保留必要许可文件。
