#!/usr/bin/env python3
from __future__ import annotations
import argparse, base64
from pathlib import Path
from PIL import Image, ImageDraw

def read(p): return p.read_text(encoding="utf-8-sig")
def write(p, s, bom=False):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding="utf-8-sig" if bom else "utf-8", newline="\n")
def once(p, old, new, label):
    s=read(p); n=s.count(old)
    if n != 1: raise RuntimeError(f"{label}: expected one match in {p}, got {n}")
    write(p,s.replace(old,new),p.suffix.lower() in {".ps1",".cmd"})

def assets(root):
    a=root/"assets"; support=a/"support"; support.mkdir(parents=True,exist_ok=True)
    for b64name,name in [("qizai-wechat-qr.png.b64","qizai-wechat-qr.png"),("qizai-alipay-qr.png.b64","qizai-alipay-qr.png")]:
        raw=base64.b64decode((support/b64name).read_text(encoding="ascii").strip(),validate=True)
        target=support/name; target.write_bytes(raw)
        with Image.open(target) as im:
            if im.format!="PNG" or im.size!=(320,320): raise RuntimeError(f"{name}: invalid PNG size/format")
            im.verify()
        with Image.open(target) as im: im.load()
    logo=Image.new("RGBA",(1024,1024),(0,0,0,0)); d=ImageDraw.Draw(logo)
    d.rounded_rectangle((0,0,1023,1023),radius=180,fill=(0,0,0,255))
    d.rounded_rectangle((303,388,407,632),radius=52,fill=(255,255,255,255))
    d.rounded_rectangle((611,388,715,632),radius=52,fill=(255,255,255,255))
    logo.save(a/"qizai-logo.png",format="PNG",optimize=True)
    logo.save(a/"qizai.ico",format="ICO",sizes=[(256,256),(128,128),(64,64),(48,48),(32,32),(16,16)])

def patch_ui(root):
    p=root/"src/extras.rs"
    once(p,"        self.updates.poll(ctx);\n        self.updates.dialog_ui(ctx);\n","", "disable all updater polling")
    once(p,
'''                            ui.horizontal(|ui|{
                                ui.label(egui::RichText::new(format!("版本 {}",env!("CARGO_PKG_VERSION"))).size(13.0));
                                ui.add_space(8.0);
                                ui.vertical(|ui|self.updates.ui(ui));
                            });''',
'''                            ui.label(egui::RichText::new("版本 13.14").size(13.0));''',"remove check-update UI and set version")
    once(p,
'''                                if ui.button("收集诊断").clicked(){
                                    // 另起 `daozai.exe --collect-diagnostics`：在新窗口里收集，诊断包保存到桌面并自动选中。
                                    if crate::diagnostics_tool::launch().is_err(){self.say("无法启动诊断收集，请从开始菜单打开「收集岛仔诊断」");}
                                }
''',"","remove collect diagnostics button")
    once(p,
'''                                ui.label(egui::RichText::new("设备图标：Solar Icons · 480 Design").size(11.0).color(settings_color(ctx,Color32::from_gray(150),Color32::from_gray(105))));
                                ui.hyperlink_to("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/");
''',"","remove icon credit UI only")
    once(p,'    ui.label(egui::RichText::new("小唐维护 · 岛仔陪伴").size(10.5).color(accent));','    ui.label(egui::RichText::new("契仔维护 · 七仔陪伴").size(10.5).color(accent));',"support maintainer")
    once(p,'    ui.label(egui::RichText::new("请小唐喝杯咖啡").size(19.0).strong());','    ui.label(egui::RichText::new("请契仔喝杯咖啡").size(19.0).strong());',"support coffee title")
    once(p,'    ui.label("岛仔陪你认真生活，\\n你的支持，陪小唐把它慢慢做好。");','    ui.label("七仔陪你认真生活，\\n你的支持，陪契仔把它慢慢做好。");',"support author copy")
    once(p,
'                ("微信支付",include_bytes!("../assets/support/support-wechat-original.jpg").as_slice(),[330.0,370.0,600.0],Color32::from_rgb(5,160,80)),\n                ("支付宝",include_bytes!("../assets/support/support-alipay-original.jpg").as_slice(),[200.0,660.0,860.0],Color32::from_rgb(22,120,255)),',
'                ("微信支付",include_bytes!("../assets/support/qizai-wechat-qr.png").as_slice(),[0.0,0.0,320.0],Color32::from_rgb(5,160,80)),\n                ("支付宝",include_bytes!("../assets/support/qizai-alipay-qr.png").as_slice(),[0.0,0.0,320.0],Color32::from_rgb(22,120,255)),',
"map correct QR images")
    once(p,'        let pixels=((180.0*ctx.pixels_per_point()).ceil() as u32).clamp(180,600);','        let pixels=((180.0*ctx.pixels_per_point()).ceil() as u32).clamp(180,320);',"same size QR textures")
    once(p,
'''fn support_code_image(bytes:&[u8],crop:[f32;3],pixels:u32)->egui::ColorImage {
    let image=image::load_from_memory(bytes).expect("内置收款码图片有效");
    let side=(crop[2] as u32).min(image.width().saturating_sub(crop[0] as u32)).min(image.height().saturating_sub(crop[1] as u32));
    let code=image.crop_imm(crop[0] as u32,crop[1] as u32,side,side).resize_exact(pixels,pixels,image::imageops::FilterType::Lanczos3).to_rgba8();
    egui::ColorImage::from_rgba_unmultiplied([pixels as usize,pixels as usize],code.as_raw())
}''',
'''fn support_code_image(bytes:&[u8],crop:[f32;3],pixels:u32)->egui::ColorImage {
    let side_px=pixels.max(1) as usize;
    let fallback=||{
        let mut image=egui::ColorImage::new([side_px,side_px],Color32::from_gray(245));
        for i in 0..side_px {
            image.pixels[i*side_px+i]=Color32::from_rgb(210,65,65);
            image.pixels[i*side_px+(side_px-1-i)]=Color32::from_rgb(210,65,65);
        }
        image
    };
    let Ok(image)=image::load_from_memory(bytes) else {
        eprintln!("Qizai: failed to decode embedded support QR image");
        return fallback();
    };
    let x=crop[0].max(0.0) as u32;
    let y=crop[1].max(0.0) as u32;
    if x>=image.width() || y>=image.height() { return fallback(); }
    let side=(crop[2].max(0.0) as u32).min(image.width()-x).min(image.height()-y);
    if side==0 { return fallback(); }
    let code=image.crop_imm(x,y,side,side).resize_exact(side_px as u32,side_px as u32,image::imageops::FilterType::Lanczos3).to_rgba8();
    egui::ColorImage::from_rgba_unmultiplied([side_px,side_px],code.as_raw())
}''',"non-panicking QR decoder")
    once(p,
'    for (bytes,crop) in [(include_bytes!("../assets/support/support-wechat-original.jpg").as_slice(),[330.0,370.0,600.0]),(include_bytes!("../assets/support/support-alipay-original.jpg").as_slice(),[200.0,660.0,860.0])] {',
'    for (bytes,crop) in [(include_bytes!("../assets/support/qizai-wechat-qr.png").as_slice(),[0.0,0.0,320.0]),(include_bytes!("../assets/support/qizai-alipay-qr.png").as_slice(),[0.0,0.0,320.0])] {',"QR tests")
    once(root/"src/app.rs","    pub(crate) updates: crate::updates::State,\n","", "remove updater state")
    once(root/"src/app.rs",'            updates: crate::updates::State::load(model::config_dir().join("update-check.json")),\n',"","remove updater startup")
    once(root/"src/lib.rs","mod updates;\n#[cfg(windows)]\npub use updates::record_install_size;","mod install_size;\n#[cfg(windows)]\npub use install_size::record_install_size;","remove updater module")
    up=root/"src/updates.rs"
    if up.exists(): up.unlink()
    install_size=r'''//! 仅登记安装程序自身大小；不包含在线更新逻辑。
use std::path::PathBuf;
fn own_files_kb(dir:&std::path::Path)->u32 {
    let bytes:u64=["qizai.exe","Uninstall.exe","LICENSE","THIRD_PARTY_NOTICES.txt"].iter()
        .filter_map(|name|std::fs::metadata(dir.join(name)).ok()).filter(|m|m.is_file()).map(|m|m.len()).sum();
    bytes.div_ceil(1024).min(u64::from(u32::MAX)) as u32
}
#[cfg(windows)]
pub fn record_install_size() {
    use windows::{core::w,Win32::System::Registry::{RegGetValueW,RegSetKeyValueW,HKEY_CURRENT_USER,REG_DWORD,RRF_RT_REG_SZ}};
    let key=w!("Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\Daozai");
    let Some(dir)=std::env::current_exe().ok().and_then(|exe|exe.parent().map(PathBuf::from)) else{return};
    let mut buffer=[0u16;1024];let mut size=(buffer.len()*2) as u32;
    if unsafe{RegGetValueW(HKEY_CURRENT_USER,key,w!("InstallLocation"),RRF_RT_REG_SZ,None,Some(buffer.as_mut_ptr().cast()),Some(&mut size))}.is_err(){return;}
    let location=String::from_utf16_lossy(&buffer[..buffer.iter().position(|c|*c==0).unwrap_or(0)]);
    let same=|a:&std::path::Path,b:&std::path::Path|a.canonicalize().ok().zip(b.canonicalize().ok()).is_some_and(|(a,b)|a==b);
    if location.trim().is_empty() || !same(std::path::Path::new(location.trim()),&dir){return;}
    let kb=own_files_kb(&dir);if kb==0{return;}
    let _=unsafe{RegSetKeyValueW(HKEY_CURRENT_USER,key,w!("EstimatedSize"),REG_DWORD.0,Some((&kb as *const u32).cast()),4)};
}
'''
    write(root/"src/install_size.rs",install_size)

def patch_build_metadata(root):
    p=root/"src/theme.rs"; s=read(p); s=s.replace('include_bytes!("../assets/daozai-logo.png")','include_bytes!("../assets/qizai-logo.png")'); write(p,s)
    p=root/"src/tray.rs"; s=read(p); s=s.replace('include_bytes!("../assets/daozai.ico")','include_bytes!("../assets/qizai.ico")'); write(p,s)
    p=root/"build.rs"; s=read(p).replace("assets/daozai.ico","assets/qizai.ico").replace("daozai.res","qizai.res"); write(p,s)
    p=root/"src/main.rs"; s=read(p).replace("daozai::","qizai::").replace("daozai.exe","qizai.exe"); write(p,s)
    p=root/"Cargo.toml"; s=read(p)
    s=s.replace('name = "daozai-record"','name = "qizai-record"').replace('name = "daozai"','name = "qizai"').replace('default-run = "daozai"','default-run = "qizai"')
    s=s.replace('version = "0.6.66"','version = "13.14.0"',1)
    s=s.replace('description = "岛仔：Windows 顶部的桌面伙伴与信息岛"','description = "七仔 Qizai：Windows 桌面伙伴与信息岛"')
    s=s.replace('repository = "https://github.com/Renly1994/xiaotang-daozai"','repository = "https://github.com/qh-art/qh-private"')
    s=s.replace('license = "MIT"\n','license = "MIT"\nauthors = ["qh"]\n',1); write(p,s)
    p=root/"Cargo.lock"; s=read(p); old='name = "daozai"\nversion = "0.6.66"'
    if s.count(old)!=1: raise RuntimeError("Cargo.lock root package marker not found exactly once")
    write(p,s.replace(old,'name = "qizai"\nversion = "13.14.0"',1))
    p=root/"app.rc"; s=read(p)
    for a,b in [('assets/daozai.ico','assets/qizai.ico'),('FILEVERSION 0,6,66,0','FILEVERSION 13,14,0,0'),('PRODUCTVERSION 0,6,66,0','PRODUCTVERSION 13,14,0,0'),('"岛仔"','"七仔 Qizai"'),('"Daozai"','"Qizai"'),('"daozai.exe"','"qizai.exe"'),('"岛仔 Daozai"','"七仔 Qizai"'),('"0.6.66"','"13.14.0"')]: s=s.replace(a,b)
    write(p,s)

def patch_installer(root):
    p=root/"installer/setup.nsi"; s=read(p)
    s=s.replace('!define APP_NAME "岛仔"','!define APP_NAME "七仔 Qizai"').replace('assets\\daozai.ico','assets\\qizai.ico')
    s=s.replace('daozai.exe','qizai.exe').replace('岛仔','七仔').replace('小唐','契仔')
    s=s.replace('BrandingText "七仔 · Daozai"','BrandingText "七仔 · Qizai"')
    s=s.replace('$'+'{APP_NAME} Daozai','$'+'{APP_NAME} Qizai')
    s=s.replace('"Publisher" "七仔"','"Publisher" "qh"').replace('"LegalCopyright" "七仔贡献者"','"LegalCopyright" "qh"')
    source_line='  File /oname=qizai.exe "'+chr(36)+'{SOURCE_EXE}"\n'
    if s.count(source_line)!=1: raise RuntimeError("NSIS executable copy line not found")
    s=s.replace(source_line,source_line+'  Delete "$INSTDIR\\daozai.exe"\n',1)
    dollar=chr(36)
    marker='  '+dollar+'{If} '+dollar+'{FileExists} "$INSTDIR\\qizai.exe"\n    Return\n  '+dollar+'{EndIf}\n'
    if s.count(marker)!=1: raise RuntimeError("NSIS install-folder marker not found")
    s=s.replace(marker,marker+'  '+dollar+'{If} '+dollar+'{FileExists} "$INSTDIR\\daozai.exe"\n    Return\n  '+dollar+'{EndIf}\n',1)
    s=s.replace('  Delete "$INSTDIR\\qizai.exe"\n','  Delete "$INSTDIR\\qizai.exe"\n  Delete "$INSTDIR\\daozai.exe"\n',1)
    write(p,s)
    p=root/"installer/install.ps1"; s=read(p)
    s=s.replace('..\\daozai.exe','..\\qizai.exe').replace('release\\daozai.exe','release\\qizai.exe')
    s=s.replace("$exePath=Join-Path $installDir 'daozai.exe'","$exePath=Join-Path $installDir 'qizai.exe'")
    s=s.replace('Get-Process daozai -ErrorAction','Get-Process qizai,daozai -ErrorAction')
    s=s.replace('岛仔','七仔').replace('小唐','契仔').replace("'岛仔.lnk'","'七仔.lnk'").replace("'岛仔设置.lnk'","'七仔设置.lnk'")
    s=s.replace("$_.Path -eq $exePath","$_.Path -eq $exePath -or $_.Path -eq (Join-Path $installDir 'daozai.exe')")
    s=s.replace("DisplayName='七仔 Daozai';DisplayVersion=$version;Publisher='七仔'","DisplayName='七仔 Qizai';DisplayVersion=$version;Publisher='qh'")
    s=s.replace("Write-Output ('七仔 '+$version", "Write-Output ('七仔 '+$version")
    s=s.replace("if(Test-Path -LiteralPath $exePath){Copy-Item -LiteralPath $exePath -Destination (Join-Path $installDir 'daozai-previous.exe') -Force}","if(Test-Path -LiteralPath $exePath){Copy-Item -LiteralPath $exePath -Destination (Join-Path $installDir 'qizai-previous.exe') -Force}")
    s=s.replace("Copy-Item -LiteralPath $sourcePath -Destination $exePath -Force","Copy-Item -LiteralPath $sourcePath -Destination $exePath -Force\n$oldExe=Join-Path $installDir 'daozai.exe';if(Test-Path -LiteralPath $oldExe){Remove-Item -LiteralPath $oldExe -Force}")
    write(p,s,bom=True)
    p=root/"installer/uninstall.ps1"; s=read(p)
    s=s.replace("$exePath=Join-Path $installDir 'daozai.exe'","$exePath=Join-Path $installDir 'qizai.exe'")
    s=s.replace('Get-Process daozai -ErrorAction','Get-Process qizai,daozai -ErrorAction')
    s=s.replace('岛仔','七仔').replace('小唐','契仔')
    s=s.replace("'daozai.exe'","'qizai.exe'")
    s=s.replace("'daozai-previous.exe'","'qizai-previous.exe'")
    s=s.replace("'收集七仔诊断.cmd'","'收集七仔诊断.cmd'")
    s=s.replace("$exePath -eq $exePath","$exePath -eq $exePath")
    # Remove both new and legacy binary names.
    s=s.replace("'qizai.exe','qizai-previous.exe'","'qizai.exe','daozai.exe','qizai-previous.exe','daozai-previous.exe'")
    write(p,s,bom=True)
    p=root/"scripts/package.ps1"; s=read(p)
    for a,b in [('daozai.exe','qizai.exe'),('--bin daozai','--bin qizai'),('Daozai-v','Qizai-v'),('Daozai-Setup-v','Qizai-Setup-v'),('收集岛仔诊断.cmd','收集七仔诊断.cmd'),('=daozai','=qizai'),('岛仔','七仔'),('小唐','契仔')]: s=s.replace(a,b)
    write(p,s,bom=True)

def finish(root,sha):
    for suffix in (".rs",".ps1",".cmd",".nsi"):
        for p in root.rglob("*"+suffix):
            s=read(p)
            t=s.replace("岛仔","七仔").replace("小唐","契仔").replace("daozai::","qizai::").replace("daozai.exe","qizai.exe")
            t=t.replace("daozai-logo.png","qizai-logo.png").replace("daozai.ico","qizai.ico").replace("daozai-coffee.svg","qizai-coffee.svg").replace("qweather-03-daozai.png","qweather-03-qizai.png")
            t=t.replace("收集岛仔诊断","收集七仔诊断").replace("daozai-diagnostics-tool","qizai-diagnostics-tool")
            if t!=s: write(p,t,p.suffix.lower() in {".ps1",".cmd"})
    moves=[(root/"assets/support/daozai-coffee.svg",root/"assets/support/qizai-coffee.svg"),(root/"assets/weather/qweather-03-daozai.png",root/"assets/weather/qweather-03-qizai.png")]
    for a,b in moves:
        if a.exists() and not b.exists(): a.rename(b)
    for p in [root/"assets/support/support-wechat-original.jpg",root/"assets/support/support-alipay-original.jpg",root/"assets/daozai-logo.png",root/"assets/daozai.ico"]:
        if p.exists(): p.unlink()
    old=root/"installer/收集岛仔诊断.cmd"; new=root/"installer/收集七仔诊断.cmd"
    if old.exists() and not new.exists(): old.rename(new)
    readme="""# 七仔 Qizai 13.14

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
旧数据目录 %APPDATA%\\Daozai、卸载注册表键、开机启动值和单实例互斥体继续保留，确保原有设置和原地升级不受影响。这些是内部兼容标识，不是用户界面品牌。

## 构建
Windows 10/11 x64，安装 Rust stable、Python 3、Pillow 和 NSIS：
    python -m pip install pillow
    cargo +stable-x86_64-pc-windows-msvc build --locked --release --bin qizai --target x86_64-pc-windows-msvc
    .\\scripts\\package.ps1 -SkipBuild -Executable .\\target\\x86_64-pc-windows-msvc\\release\\qizai.exe

## 许可
保留上游 MIT LICENSE 与 THIRD_PARTY_NOTICES.txt。移除的是旧作者宣传文案，不删除法律要求保留的版权及第三方许可声明。
"""
    write(root/"README.md",readme)
    write(root/"UPSTREAM_ATTRIBUTION.md","""# 上游来源与许可

基于 https://github.com/Renly1994/xiaotang-daozai 的公开源码定制。

- 同步提交：见 UPSTREAM_COMMIT.txt。
- 上游 MIT 许可证：原始 LICENSE 文件保持不变。
- 第三方依赖和素材许可：THIRD_PARTY_NOTICES.txt 保持不变。
- 用户界面、安装包发行商和维护者品牌由 qh 定制为七仔 Qizai。

删除的仅是应用 UI 中的旧作者宣传文案/品牌展示，不删除法律要求保留的版权、许可证或第三方署名。
""")
    write(root/"UPSTREAM_COMMIT.txt",sha+"\n")
    checks={
        "crate qizai/version 13.14.0":'name = "qizai"' in read(root/"Cargo.toml") and 'version = "13.14.0"' in read(root/"Cargo.toml"),
        "updater module removed":not (root/"src/updates.rs").exists(),
        "updater state removed":"crate::updates::State" not in read(root/"src/app.rs"),
        "update polling removed":"self.updates" not in read(root/"src/extras.rs"),
        "logo files":(root/"assets/qizai-logo.png").exists() and (root/"assets/qizai.ico").exists(),
        "wechat QR":Image.open(root/"assets/support/qizai-wechat-qr.png").size==(320,320),
        "alipay QR":Image.open(root/"assets/support/qizai-alipay-qr.png").size==(320,320),
    }
    bad=[k for k,v in checks.items() if not v]
    if bad: raise RuntimeError("Qizai patch validation failed: "+", ".join(bad))
    print("Qizai patch passed: "+", ".join(checks))

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--root",default="."); ap.add_argument("--upstream-sha",required=True); a=ap.parse_args()
    root=Path(a.root).resolve()
    assets(root); patch_ui(root); patch_build_metadata(root); patch_installer(root); finish(root,a.upstream_sha)
if __name__=="__main__": main()
