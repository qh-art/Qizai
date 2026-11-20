# Qizai 13.14 — qh maintained

Private bootstrap repository for rebuilding the latest pinned upstream project as 七仔 Qizai 13.14.

- Maintainer / installer publisher: qh
- Upstream repository: https://github.com/Renly1994/xiaotang-daozai
- Pinned upstream commit: 657c8276804a697f3dd89d428f0f98ba78e55785
- Custom patch: scripts/patch_qizai.py
- Windows CI: .github/workflows/qizai-sync-build.yml

The workflow checks out the pinned upstream source, applies Qizai branding and compatibility changes, replaces this private repository's main branch with the patched complete source tree, then builds and uploads the Windows x64 installer.

The legacy user data directory and installer registration identifiers are intentionally retained for compatibility. The MIT LICENSE and THIRD_PARTY_NOTICES from upstream are preserved; only old in-app promotional branding is removed.

The workflow regenerates the QR PNGs from the exact WeChat and Alipay payment payloads and verifies their PNG integrity before building. Scan both after installation before distributing the package.
