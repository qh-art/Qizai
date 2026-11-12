#!/usr/bin/env python3
# Rebuild the user-customized Qizai 13.14 from the pinned upstream v0.6.63 tag.
# This builder regenerates clean, machine-readable QR images from the original
# payment payloads. It does NOT reproduce the avatars around the uploaded QR codes.
from pathlib import Path
import sys, re, io, shutil
from PIL import Image, ImageDraw
import qrcode

SRC=Path(sys.argv[1]).resolve()
if 'version = "0.6.63"' not in (SRC/'Cargo.toml').read_text(encoding='utf-8-sig'):
    raise SystemExit('Expected upstream Daozai source v0.6.63')

def edit(rel, fn):
    p=SRC/rel
    old=p.read_text(encoding='utf-8-sig')
    new=fn(old)
    if old==new: print('UNCHANGED',rel)
    else:
        # NSIS source literals must be UTF-8 with BOM; otherwise the Windows runner's ACP can mojibake Chinese text.
        output_encoding = 'utf-8-sig' if Path(rel).as_posix() == 'installer/setup.nsi' else 'utf-8'
        p.write_text(new,encoding=output_encoding)
        print('PATCHED',rel)

def replace_once(s, before, after):
    if before not in s: raise RuntimeError('Expected source text missing: '+before[:100])
    return s.replace(before,after)

# Preserve Rust library/crate identifiers: they are imported throughout the project.
def branding(s):
    return s.replace('岛仔','七仔').replace('Daozai','Qizai')

def extras(s):
    for before in [
       '        self.updates.poll(ctx);\n',
       '        self.updates.dialog_ui(ctx);\n',
       '                                ui.vertical(|ui|self.updates.ui(ui));\n',
       '                                ui.label(egui::RichText::new("设备图标：Solar Icons · 480 Design").size(11.0).color(settings_color(ctx,Color32::from_gray(150),Color32::from_gray(105))));\n',
       '                                ui.hyperlink_to("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/");\n'
    ]: s=replace_once(s,before,'')
    s=replace_once(s,'format!("版本 {}",env!("CARGO_PKG_VERSION"))','"版本 13.14"')
    s=replace_once(s,'小唐维护 · 岛仔陪伴','契仔维护 · 七仔陪伴')
    s=replace_once(s,'请小唐喝杯咖啡','请契仔喝杯咖啡')
    s=replace_once(s,'你的支持，陪小唐把它慢慢做好。','你的支持，陪契仔把它慢慢做好。')
    s=replace_once(s,'support-wechat-original.jpg','support-wechat-original.png')
    s=replace_once(s,'[330.0,370.0,600.0]','[0.0,0.0,600.0]')
    s=replace_once(s,'[200.0,660.0,860.0]','[0.0,0.0,600.0]')
    s=replace_once(s,'let pixels=((180.0*ctx.pixels_per_point()).ceil() as u32).clamp(180,600);','let pixels=((220.0*ctx.pixels_per_point()).ceil() as u32).clamp(220,600);')
    s=s.replace('support-wechat-original.png','qizai-wechat-qr.png').replace('support-alipay-original.jpg','qizai-alipay-qr.png')
    s=s.replace('let side=ui.available_width().min(180.0);','let side=ui.available_width().min(220.0);')
    s=s.replace('include_bytes!("../assets/support/support-wechat-original.jpg").as_slice(),[330.0,370.0,600.0]','include_bytes!("../assets/support/qizai-wechat-qr.png").as_slice(),[0.0,0.0,600.0]')
    s=s.replace('include_bytes!("../assets/support/support-alipay-original.jpg").as_slice(),[200.0,660.0,860.0]','include_bytes!("../assets/support/qizai-alipay-qr.png").as_slice(),[0.0,0.0,600.0]')
    s=replace_once(s,'''fn support_code_image(bytes:&[u8],crop:[f32;3],pixels:u32)->egui::ColorImage {
    let image=image::load_from_memory(bytes).expect("内置收款码图片有效");
    let side=(crop[2] as u32).min(image.width().saturating_sub(crop[0] as u32)).min(image.height().saturating_sub(crop[1] as u32));
    let code=image.crop_imm(crop[0] as u32,crop[1] as u32,side,side).resize_exact(pixels,pixels,image::imageops::FilterType::Lanczos3).to_rgba8();
    egui::ColorImage::from_rgba_unmultiplied([pixels as usize,pixels as usize],code.as_raw())
}''','''fn support_code_image(bytes:&[u8],crop:[f32;3],pixels:u32)->egui::ColorImage {
    let side_px=pixels.max(1) as usize;
    let fallback=||{
        let mut image=egui::ColorImage::new([side_px,side_px],vec![Color32::from_gray(245);side_px*side_px]);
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
}''')
    s=replace_once(s,'''    }
    let ctx=egui::Context::default();''','''    }
    let fallback=support_code_image(b"not a valid PNG",[0.0,0.0,600.0],64);
    assert_eq!(fallback.size,[64,64],"无效图片应回退而不是导致程序崩溃");
    let ctx=egui::Context::default();''')
    return branding(s)

DISABLED_UPDATES = r'''//! Qizai 13.14: update polling, notifications, downloads and installation removed.
#[derive(Default)]
pub(crate) struct State;

#[cfg(windows)]
pub fn record_install_size() {
    use std::path::PathBuf;
    use windows::{core::w, Win32::System::Registry::{RegGetValueW, RegSetKeyValueW, HKEY_CURRENT_USER, REG_DWORD, RRF_RT_REG_SZ}};
    let key = w!("Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\Qizai");
    let Some(dir) = std::env::current_exe().ok().and_then(|exe| exe.parent().map(PathBuf::from)) else { return };
    let mut buffer = [0u16; 1024];
    let mut size = (buffer.len() * 2) as u32;
    if unsafe { RegGetValueW(HKEY_CURRENT_USER, key, w!("InstallLocation"), RRF_RT_REG_SZ, None, Some(buffer.as_mut_ptr().cast()), Some(&mut size)) }.is_err() { return; }
    let location = String::from_utf16_lossy(&buffer[..buffer.iter().position(|c| *c == 0).unwrap_or(0)]);
    let same = |a: &std::path::Path, b: &std::path::Path| a.canonicalize().ok().zip(b.canonicalize().ok()).is_some_and(|(a, b)| a == b);
    if location.trim().is_empty() || !same(std::path::Path::new(location.trim()), &dir) { return; }
    let bytes: u64 = ["Qizai.exe", "Uninstall.exe", "LICENSE", "THIRD_PARTY_NOTICES.txt"].iter()
        .filter_map(|name| std::fs::metadata(dir.join(name)).ok()).filter(|meta| meta.is_file()).map(|meta| meta.len()).sum();
    let kb = bytes.div_ceil(1024).min(u64::from(u32::MAX)) as u32;
    if kb == 0 { return; }
    let _ = unsafe { RegSetKeyValueW(HKEY_CURRENT_USER, key, w!("EstimatedSize"), REG_DWORD.0, Some((&kb as *const u32).cast()), 4) };
}
'''

for p in sorted((SRC/'src').rglob('*.rs')):
    rel=p.relative_to(SRC)
    if p.name=='updates.rs': edit(rel,lambda s:DISABLED_UPDATES)
    elif p.name=='extras.rs': edit(rel,extras)
    elif p.name=='tray.rs': edit(rel,lambda s:branding(s).replace('env!("CARGO_PKG_VERSION")','"13.14"'))
    elif p.name=='model.rs': edit(rel,lambda s:branding(s).replace('DAOZAI_DATA_DIR','QIZAI_DATA_DIR'))
    else: edit(rel,branding)

edit('Cargo.toml',lambda s:replace_once(s,'version = "0.6.63"','version = "13.14.0"').replace('岛仔：','七仔：'))
def app_rc(s):
    s=branding(s).replace('daozai.exe','Qizai.exe')
    s=replace_once(replace_once(s,'FILEVERSION 0,6,63,0','FILEVERSION 13,14,0,0'),'PRODUCTVERSION 0,6,63,0','PRODUCTVERSION 13,14,0,0').replace('"0.6.63"','"13.14"')
    s=replace_once(s,'            VALUE "FileDescription", "七仔"','            VALUE "CompanyName", "qh"\n            VALUE "FileDescription", "七仔"')
    return s
edit('app.rc',app_rc)

def installer(s):
    s=branding(s)
    s=s.replace('daozai.exe','Qizai.exe').replace('daozai-previous.exe','Qizai-previous.exe')
    s=replace_once(s,'VIProductVersion "${APP_VERSION}.0"','VIProductVersion "13.14.0.0"')
    s=s.replace('"${APP_VERSION}"','"13.14"').replace('v${APP_VERSION}','v13.14')
    s=replace_once(s,'VIAddVersionKey /LANG=2052 "FileVersion" "13.14"','VIAddVersionKey /LANG=2052 "FileVersion" "13.14"\nVIAddVersionKey /LANG=2052 "CompanyName" "qh"')
    s=replace_once(s,'WriteRegStr HKCU "${UNINSTALL_KEY}" "Publisher" "七仔"','WriteRegStr HKCU "${UNINSTALL_KEY}" "Publisher" "qh"')
    return s
edit('installer/setup.nsi',installer)

# Enforce NSIS Unicode source encoding and publisher metadata after all text replacements.
nsis_path=SRC/'installer/setup.nsi'
nsis_text=nsis_path.read_text(encoding='utf-8-sig')
if 'VIAddVersionKey /LANG=2052 "CompanyName"' not in nsis_text:
    marker='VIAddVersionKey /LANG=2052 "FileVersion" "13.14"'
    if marker not in nsis_text:
        raise RuntimeError('Cannot locate NSIS FileVersion metadata line')
    nsis_text=nsis_text.replace(marker, marker+'\\nVIAddVersionKey /LANG=2052 "CompanyName" "qh"', 1)
publisher_line='WriteRegStr HKCU "${UNINSTALL_KEY}" "Publisher" "qh"'
if publisher_line not in nsis_text:
    import re
    nsis_text,n=re.subn(r'WriteRegStr HKCU "${UNINSTALL_KEY}" "Publisher" "[^"]*"', publisher_line, nsis_text, count=1)
    if n != 1:
        raise RuntimeError('Cannot locate NSIS uninstall Publisher registry value')
nsis_path.write_bytes(bytes([239,187,191])+nsis_text.encode('utf-8'))
print('NSIS encoding: UTF-8 BOM; Publisher: qh; CompanyName: qh')


for name in ['install.ps1','uninstall.ps1']:
    p=SRC/'installer'/name
    if p.exists(): edit('installer/'+name,lambda s:branding(s).replace('daozai.exe','Qizai.exe').replace('daozai-previous.exe','Qizai-previous.exe'))
(SRC/'installer/update.ps1').write_text('throw "Qizai 13.14 does not support online updates."\n',encoding='utf-8')

# Generate the requested minimal black-square logo and Windows icon.
logo=Image.new('RGB',(512,512),'#000000')
d=ImageDraw.Draw(logo)
for x in [152,306]:
    d.rounded_rectangle((x,194,x+54,318),radius=27,fill='white')
# Transparent canvas with a rounded black tile; preserve the two white capsule eyes.
rounded=Image.new('RGBA',(512,512),(0,0,0,0))
rd=ImageDraw.Draw(rounded)
rd.rounded_rectangle((8,8,504,504),radius=112,fill=(0,0,0,255))
for x in [152,306]:
    rd.rounded_rectangle((x,194,x+54,318),radius=27,fill=(255,255,255,255))
rounded.save(SRC/'assets/daozai-logo.png')
rounded.save(SRC/'assets/daozai.ico',format='ICO',sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])

# Rebuild scan-safe QR PNGs from the exact payloads decoded from the user's original QR images.
# The previous base64 PNG assets were truncated; generate complete images instead of trusting
# a valid PNG header and dimensions alone. High error correction keeps scans reliable at UI size.
support=SRC/'assets/support'
QR_PAYLOADS={
    'qizai-wechat-qr.png': 'wxp://f2f0cqRfGkfnrndk8NvfCO0nPk4ULRCq4QBbp--fEH_cR6qJ9WSHMAp_6CkWGEIVn3bb',
    'qizai-alipay-qr.png': 'https://qr.alipay.com/fkx10029r55z6xgo1stg5a2',
}
for target_name,payload in QR_PAYLOADS.items():
    qr=qrcode.QRCode(version=None,error_correction=qrcode.constants.ERROR_CORRECT_H,box_size=10,border=4)
    qr.add_data(payload)
    qr.make(fit=True)
    generated=qr.make_image(fill_color='#000000',back_color='#FFFFFF').convert('RGB')
    if generated.width > 600 or generated.height > 600:
        raise RuntimeError(f'{target_name} exceeds the 600x600 canvas')
    canvas=Image.new('RGB',(600,600),'white')
    canvas.paste(generated,((600-generated.width)//2,(600-generated.height)//2))
    target=support/target_name
    canvas.save(target,format='PNG',optimize=True,compress_level=9)
    # verify() checks the PNG structure; load() forces full pixel decompression and catches truncation.
    with Image.open(target) as check:
        if check.format != 'PNG' or check.size != (600,600):
            raise RuntimeError(f'{target_name} has an unexpected image format or size')
        check.verify()
    with Image.open(target) as check:
        check.load()
        if check.size != (600,600):
            raise RuntimeError(f'{target_name} failed full image decoding')
print('Generated and fully decoded 600x600 WeChat and Alipay QR assets.')

assert 'ureq' not in (SRC/'src/updates.rs').read_text()
assert '检查更新' not in (SRC/'src/extras.rs').read_text()
assert (SRC/'THIRD_PARTY_NOTICES.txt').is_file()
nsis_bytes=(SRC/'installer/setup.nsi').read_bytes()
if not nsis_bytes.startswith(bytes([239,187,191])):
    raise RuntimeError('NSIS installer script is missing UTF-8 BOM')
nsis_text=nsis_bytes.decode('utf-8-sig')
if 'WriteRegStr HKCU "${UNINSTALL_KEY}" "Publisher" "qh"' not in nsis_text:
    raise RuntimeError('NSIS Publisher registry value is not Personal')
if 'VIAddVersionKey /LANG=2052 "CompanyName" "qh"' not in nsis_text:
    raise RuntimeError('NSIS CompanyName version resource is not Personal')
print('Qizai 13.14 patch complete; UTF-8 NSIS and Personal publisher verified.')
