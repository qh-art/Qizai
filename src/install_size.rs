//! 仅登记安装程序自身大小；不包含在线更新逻辑。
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
