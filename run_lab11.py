"""
Lab 11 - Configuration and Deployment Tools  |  Rayna Mhanna (AUB ID 202404585)

Does every graded step of the lab from the VS Code terminal and screenshots each one:
  Part 2 (Windows): compile helloworld.cpp (MSVC) -> build helloworld_Rayna_Mhanna.msi with the
                    WiX Toolset -> show MSI metadata -> install it with msiexec -> verify
  Part 3 (Linux)  : in WSL Debian, compile helloworld.c (gcc) -> dpkg -b -> dpkg -i -> verify
Then makes source.zip and REPORT.md, opens Programs and Features for the last screenshot,
and commits/pushes everything to GitHub.

Usage (VS Code maximized, terminal panel maximized):
    python run_lab11.py              # optional: --lines 30, --no-git, --skip-windows, --skip-linux
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import zipfile

NAME = "Rayna Mhanna"
STUDENT_ID = "202404585"
REPO_URL = "https://github.com/rayna989/Lab11-RaynaMhanna.git"
MSI_NAME = "helloworld_Rayna_Mhanna.msi"
DEB_DIR = "helloworld_Rayna_Mhanna"
DEB_NAME = DEB_DIR + ".deb"
DEB_PKG = "helloworld-rayna-mhanna"
DISTRO = "Debian"
WIX_URL = "https://github.com/wixtoolset/wix3/releases/download/wix3141rtm/wix314-binaries.zip"
INSTALL_DIR = r"C:\Program Files\HelloWorld_Rayna_Mhanna"

ROOT = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.path.join(ROOT, "screenshots")
OUTS = os.path.join(ROOT, "outputs")
BUILD = os.path.join(ROOT, "build")
TOOLS = os.path.join(ROOT, "tools")

ap = argparse.ArgumentParser()
ap.add_argument("--lines", type=int, default=30)
ap.add_argument("--no-git", action="store_true")
ap.add_argument("--skip-windows", action="store_true")
ap.add_argument("--skip-linux", action="store_true")
ap.add_argument("--cp-only", action="store_true", help="only redo the Programs and Features screenshot")
ARGS = ap.parse_args()

try:
    import PIL.ImageGrab  # noqa: F401  (screenshots)
except ImportError:
    print("Installing Pillow (needed for screenshots) ...", flush=True)
    subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "pillow"], check=True)

os.chdir(ROOT)
for d in (SHOTS, OUTS, BUILD, TOOLS):
    os.makedirs(d, exist_ok=True)
ENV = dict(os.environ, WSL_UTF8="1")
ENV["PATH"] = ENV.get("PATH", "") + r";C:\Program Files (x86)\Microsoft Visual Studio\Installer"
STEPS = []          # (key, title, [shot paths])


# ---------------------------------------------------------------- screen helpers
def clear():
    os.system("cls")


# ---- window capture (Windows API): screenshot ONE window even if other windows cover it
import ctypes
from ctypes import wintypes

if os.name == "nt":
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass
    _u32, _gdi = ctypes.windll.user32, ctypes.windll.gdi32
    _u32.GetWindowDC.restype = wintypes.HDC
    _u32.GetWindowDC.argtypes = [wintypes.HWND]
    _u32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
    _u32.PrintWindow.argtypes = [wintypes.HWND, wintypes.HDC, wintypes.UINT]
    _u32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    _u32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    _u32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    _u32.IsWindowVisible.argtypes = [wintypes.HWND]
    _u32.IsIconic.argtypes = [wintypes.HWND]
    _u32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    _u32.SetForegroundWindow.argtypes = [wintypes.HWND]
    _gdi.CreateCompatibleDC.restype = wintypes.HDC
    _gdi.CreateCompatibleDC.argtypes = [wintypes.HDC]
    _gdi.CreateCompatibleBitmap.restype = wintypes.HBITMAP
    _gdi.CreateCompatibleBitmap.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int]
    _gdi.SelectObject.restype = wintypes.HGDIOBJ
    _gdi.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
    _gdi.DeleteObject.argtypes = [wintypes.HGDIOBJ]
    _gdi.DeleteDC.argtypes = [wintypes.HDC]

    class _BIH(ctypes.Structure):
        _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
                    ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                    ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
                    ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
                    ("biClrImportant", wintypes.DWORD)]
    _gdi.GetDIBits.argtypes = [wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT, ctypes.c_void_p,
                               ctypes.POINTER(_BIH), wintypes.UINT]


def find_window(*parts):
    if os.name != "nt":
        return None
    found = []
    PROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def cb(h, _):
        if _u32.IsWindowVisible(h):
            n = _u32.GetWindowTextLengthW(h)
            if n:
                buf = ctypes.create_unicode_buffer(n + 1)
                _u32.GetWindowTextW(h, buf, n + 1)
                if all(p.lower() in buf.value.lower() for p in parts):
                    found.append(h)
        return True
    _u32.EnumWindows(PROC(cb), 0)
    return found[0] if found else None


def capture_window(hwnd):
    """Return a PIL image of one window (PrintWindow), or None."""
    from PIL import Image
    if not hwnd or _u32.IsIconic(hwnd):
        return None
    r = wintypes.RECT()
    _u32.GetWindowRect(hwnd, ctypes.byref(r))
    w, h = r.right - r.left, r.bottom - r.top
    if w < 50 or h < 50:
        return None
    hdc = _u32.GetWindowDC(hwnd)
    mdc = _gdi.CreateCompatibleDC(hdc)
    bmp = _gdi.CreateCompatibleBitmap(hdc, w, h)
    old = _gdi.SelectObject(mdc, bmp)
    ok = _u32.PrintWindow(hwnd, mdc, 2)   # PW_RENDERFULLCONTENT
    bih = _BIH(ctypes.sizeof(_BIH), w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
    buf = ctypes.create_string_buffer(w * h * 4)
    _gdi.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bih), 0)
    _gdi.SelectObject(mdc, old)
    _gdi.DeleteObject(bmp)
    _gdi.DeleteDC(mdc)
    _u32.ReleaseDC(hwnd, hdc)
    if not ok:
        return None
    img = Image.frombuffer("RGB", (w, h), buf, "raw", "BGRX", 0, 1)
    # a maximized window's rect extends ~8px past the screen on each side: trim that border
    if r.left < 0 and r.top < 0:
        img = img.crop((-r.left, -r.top, w + r.left, h + r.top))
    lo, hi = img.convert("L").getextrema()
    return img if hi - lo > 30 else None


def bring_front(hwnd):
    if not hwnd or os.name != "nt":
        return
    try:
        _u32.keybd_event(0x87, 0, 0, 0)        # harmless F24 key press lets us take the foreground
        _u32.keybd_event(0x87, 0, 2, 0)
        _u32.ShowWindow(hwnd, 3)               # SW_MAXIMIZE
        _u32.SetForegroundWindow(hwnd)
        time.sleep(0.4)
    except Exception:
        pass


def vscode_window():
    return find_window(os.path.basename(ROOT), "Visual Studio Code")


def grab(path, dialog_title=None):
    """Screenshot the VS Code window only (falls back to the full screen).
    If dialog_title is given and that window exists, paste it centred on top (installer progress)."""
    hwnd = vscode_window()
    img = capture_window(hwnd)
    if img is None:
        from PIL import ImageGrab
        bring_front(hwnd)
        img = ImageGrab.grab()
    if dialog_title:
        d = capture_window(find_window(dialog_title))
        if d is not None and d.width < img.width and d.height < img.height:
            img.paste(d, ((img.width - d.width) // 2, (img.height - d.height) // 2))
    img.save(path)


def win_prompt():
    return f"PS {ROOT}>"


def show_and_shoot(key, title, blocks):
    """blocks = list of (prompt, command, output). Print page by page and screenshot each."""
    lines = []
    for prompt, cmd, out in blocks:
        lines.append(f"{prompt} {cmd}")
        lines.extend(out.rstrip("\n").splitlines() if out.strip() else [])
    with open(os.path.join(OUTS, f"{key}.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    n = ARGS.lines
    pages = [lines[i:i + n] for i in range(0, max(len(lines), 1), n)]
    shots = []
    for i, page in enumerate(pages, 1):
        clear()
        part = f"   [part {i}/{len(pages)}]" if len(pages) > 1 else ""
        print(f"# {title}  -  {NAME} ({STUDENT_ID}){part}")
        print("\n".join(page), flush=True)
        time.sleep(1.3)
        p = os.path.join(SHOTS, f"{key}_{i}.png")
        grab(p)
        shots.append(p)
    STEPS.append((key, title, shots))


def run(cmd, shell=False, cwd=ROOT, check=False):
    p = subprocess.run(cmd, shell=shell, cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=ENV)
    out = (p.stdout or "") + (("\n" + p.stderr) if (p.stderr or "").strip() else "")
    if check and p.returncode != 0:
        print(out)
        raise SystemExit(f"Command failed ({p.returncode}): {cmd}")
    return p.returncode, out.strip("\n")


def banner(msg):
    print("\n" + "=" * 78 + f"\n{msg}\n" + "=" * 78, flush=True)


# ---------------------------------------------------------------- git
def git_out(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def git(*a):
    print(win_prompt(), "git", " ".join(a))
    return subprocess.run(["git", *a], cwd=ROOT).returncode


def git_setup():
    if not os.path.isdir(os.path.join(ROOT, ".git")):
        subprocess.run(["git", "init", "-b", "main"], cwd=ROOT)
        subprocess.run(["git", "remote", "add", "origin", REPO_URL], cwd=ROOT)
        subprocess.run(["git", "fetch", "origin"], cwd=ROOT)
        if git_out("rev-parse", "--verify", "origin/main"):
            subprocess.run(["git", "reset", "-q", "origin/main"], cwd=ROOT)
            for f in git_out("ls-files", "--deleted").splitlines():
                if f != "README.md":
                    subprocess.run(["git", "checkout", "--", f], cwd=ROOT)
    else:
        subprocess.run(["git", "reset", "-q"], cwd=ROOT)
    if not git_out("config", "user.name"):
        subprocess.run(["git", "config", "user.name", NAME], cwd=ROOT)
    if not git_out("config", "user.email"):
        subprocess.run(["git", "config", "user.email", "rayna989@users.noreply.github.com"], cwd=ROOT)


def git_commit_push(msg, paths):
    paths = [p for p in paths if os.path.exists(os.path.join(ROOT, p))]
    git("add", "-f", *paths)
    git("commit", "-m", msg)
    if git("push", "-u", "origin", "HEAD") != 0:
        print("!! push failed - sign in to GitHub and run: git push -u origin HEAD")


# ---------------------------------------------------------------- Part 2: Windows / MSI
def find_vcvars():
    vswhere = r"C:\Program Files (x86)\Microsoft Visual Studio\Installer\vswhere.exe"
    cands = []
    if os.path.exists(vswhere):
        rc, out = run([vswhere, "-latest", "-products", "*", "-property", "installationPath"])
        cands += [l.strip() for l in out.splitlines() if l.strip()]
    for ed in ("Community", "Professional", "Enterprise", "BuildTools"):
        cands.append(rf"C:\Program Files\Microsoft Visual Studio\2022\{ed}")
    for c in cands:
        v = os.path.join(c, r"VC\Auxiliary\Build\vcvars64.bat")
        if os.path.exists(v):
            return v
    return None


def compile_windows():
    exe = os.path.join(BUILD, "helloworld.exe")
    vcvars = find_vcvars()
    if vcvars:
        disp = r"cl /EHsc /MT /O2 src\helloworld.cpp /Fe:build\helloworld.exe"
        rc, out = run(f'"{vcvars}" >nul 2>&1 && cl /nologo /EHsc /MT /O2 src\\helloworld.cpp '
                      f'/Fe:build\\helloworld.exe /Fo:build\\', shell=True)
        lang = "C++ (MSVC)"
    else:
        rc = 1
    if rc != 0 or not os.path.exists(exe):
        csc = r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
        disp = r"csc /nologo /out:build\helloworld.exe src\helloworld.cs"
        rc, out = run([csc, "/nologo", r"/out:build\helloworld.exe", r"src\helloworld.cs"], check=True)
        lang = "C# (.NET Framework csc)"
    with open(os.path.join(BUILD, "language.txt"), "w") as f:
        f.write(lang)
    rc2, out2 = run([exe], check=True)
    show_and_shoot("01_win_compile", f"Part 2.1 - Compile the Windows app [{lang}]",
                   [(win_prompt(), disp, out), (win_prompt(), r"build\helloworld.exe", out2)])
    return lang


def get_wix():
    wixdir = os.path.join(TOOLS, "wix314")
    if not os.path.exists(os.path.join(wixdir, "candle.exe")):
        print("Downloading WiX Toolset v3.14 ...", flush=True)
        z = os.path.join(TOOLS, "wix314-binaries.zip")
        urllib.request.urlretrieve(WIX_URL, z)
        with zipfile.ZipFile(z) as zf:
            zf.extractall(wixdir)
    return wixdir


def build_msi():
    wix = get_wix()
    candle, light = os.path.join(wix, "candle.exe"), os.path.join(wix, "light.exe")
    rc1, o1 = run([candle, "-nologo", "-arch", "x64", r"packaging\Product.wxs", "-out", r"build\Product.wixobj"],
                  check=True)
    rc2, o2 = run([light, "-nologo", r"build\Product.wixobj", "-out", MSI_NAME])
    light_disp = rf"light build\Product.wixobj -out {MSI_NAME}"
    if rc2 != 0 or not os.path.exists(MSI_NAME):   # ICE validation can need extra rights
        rc2, o2 = run([light, "-nologo", "-sval", r"build\Product.wixobj", "-out", MSI_NAME], check=True)
        light_disp = rf"light -sval build\Product.wixobj -out {MSI_NAME}"
    rc3, o3 = run(f"dir {MSI_NAME}", shell=True)
    o3 = "\n".join(l for l in o3.splitlines() if MSI_NAME in l or "Directory of" in l)
    show_and_shoot("02_wix_build", "Part 2.2 - Build the MSI with the WiX Toolset (candle + light)",
                   [(win_prompt(), r"candle -arch x64 packaging\Product.wxs -out build\Product.wixobj", o1),
                    (win_prompt(), light_disp, o2), (win_prompt(), f"dir {MSI_NAME}", o3)])
    wxs = open(os.path.join(ROOT, "packaging", "Product.wxs"), encoding="utf-8").read()
    show_and_shoot("03_wix_source", "Part 2.2 - WiX source: directories, features and components",
                   [(win_prompt(), r"type packaging\Product.wxs", wxs)])


MSI_INFO_PS = r"""
param([string]$msi)
$i = New-Object -ComObject WindowsInstaller.Installer
$db = $i.GetType().InvokeMember('OpenDatabase','InvokeMethod',$null,$i,@((Resolve-Path $msi).Path,0))
function Q($sql){ $v=$db.GetType().InvokeMember('OpenView','InvokeMethod',$null,$db,@($sql));
  $v.GetType().InvokeMember('Execute','InvokeMethod',$null,$v,$null); $rows=@()
  while(($r=$v.GetType().InvokeMember('Fetch','InvokeMethod',$null,$v,$null)) -ne $null){
    $n=$r.GetType().InvokeMember('FieldCount','GetProperty',$null,$r,$null); $vals=@()
    for($k=1;$k -le $n;$k++){ $vals+=$r.GetType().InvokeMember('StringData','GetProperty',$null,$r,@($k)) }
    $rows+=,($vals -join ' | ') }; $rows }
$si = $db.GetType().InvokeMember('SummaryInformation','GetProperty',$null,$db,@(0))
function S($id){ $si.GetType().InvokeMember('Property','GetProperty',$null,$si,@($id)) }
"--- Summary information ---"
"Title    : " + (S 2); "Subject  : " + (S 3); "Author   : " + (S 4); "Comments : " + (S 6)
"Platform : " + (S 7)
"--- Property table (Property | Value) ---"
Q "SELECT Property, Value FROM Property WHERE Property='ProductName' OR Property='ProductVersion' OR Property='Manufacturer' OR Property='ProductCode' OR Property='UpgradeCode' OR Property='ARPCONTACT' OR Property='ARPCOMMENTS' OR Property='ALLUSERS'"
"--- Feature table (Feature | Title) ---"
Q "SELECT Feature, Title FROM Feature"
"--- Component table (Component | Directory) ---"
Q "SELECT Component, Directory_ FROM Component"
"--- Directory table (Directory | Parent | DefaultDir) ---"
Q "SELECT Directory, Directory_Parent, DefaultDir FROM Directory"
"--- File table (File | FileName | Size) ---"
Q "SELECT File, FileName, FileSize FROM File"
"""


def msi_metadata():
    ps1 = os.path.join(TOOLS, "msi_info.ps1")
    with open(ps1, "w", encoding="utf-8") as f:
        f.write(MSI_INFO_PS)
    rc, out = run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps1, MSI_NAME])
    show_and_shoot("04_msi_metadata", "Part 2.3 - MSI package metadata (read from the .msi database)",
                   [(win_prompt(), rf"powershell -File tools\msi_info.ps1 {MSI_NAME}", out)])


def install_msi():
    clear()
    banner("INSTALLING THE MSI  ->  click  YES  on the Windows (UAC) prompt if it appears")
    frames, stop = [], threading.Event()

    def capture():
        k = 0
        while not stop.is_set() and k < 40:
            time.sleep(1.0)
            k += 1
            p = os.path.join(SHOTS, f"05_msi_install_frame_{k:02d}.png")
            try:
                grab(p, dialog_title="HelloWorld Rayna Mhanna")
                frames.append(p)
            except Exception:
                pass
    t = threading.Thread(target=capture, daemon=True)
    print(win_prompt(), f"msiexec /i {MSI_NAME} /qb", flush=True)
    t.start()
    p = subprocess.run(["msiexec", "/i", MSI_NAME, "/qb", "/l*v", r"build\install.log"], cwd=ROOT)
    stop.set()
    t.join()
    rc = p.returncode
    msg = {0: "Installation completed successfully (exit code 0).",
           3010: "Installed - restart required (exit code 3010).",
           1602: "Installation cancelled by the user (exit code 1602).",
           1603: "Fatal error during installation (exit code 1603) - see build\\install.log."}.get(
        rc, f"msiexec exit code {rc}")
    # keep a few evenly spaced frames, drop the rest
    keep = frames[::max(1, len(frames) // 4)][:4] if frames else []
    for f in frames:
        if f not in keep:
            os.remove(f)
    STEPS.append(("05_msi_install_frames", "Part 2.4 - msiexec /i ... /qb running", keep))
    show_and_shoot("06_msi_install", "Part 2.4 - Install the MSI with msiexec",
                   [(win_prompt(), f"msiexec /i {MSI_NAME} /qb", msg)])
    if rc not in (0, 3010):
        raise SystemExit("MSI install failed - fix and re-run.")


def verify_msi():
    exe = os.path.join(INSTALL_DIR, "helloworld.exe")
    rc1, o1 = run([exe])
    rc2, o2 = run(f'dir /s /b "{INSTALL_DIR}"', shell=True)
    reg = ("Get-ItemProperty HKLM:\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\* | "
           "Where-Object { $_.DisplayName -like 'HelloWorld*' } | "
           "Format-List DisplayName, DisplayVersion, Publisher, InstallLocation, Contact, Comments, InstallDate")
    rc3, o3 = run(["powershell", "-NoProfile", "-Command", reg])
    show_and_shoot("07_msi_verify", "Part 2.5 - Run the installed app + Add/Remove Programs entry",
                   [(win_prompt(), f'& "{exe}"', o1),
                    (win_prompt(), f'dir /s /b "{INSTALL_DIR}"', o2),
                    (win_prompt(), "Get-ItemProperty HKLM:\\...\\Uninstall\\* | Where DisplayName -like 'HelloWorld*'",
                     o3)])


def control_panel_shot():
    subprocess.Popen(["control", "appwiz.cpl"])
    time.sleep(6)
    # UI Automation: scroll "HelloWorld Rayna Mhanna" into view and select it (no keystrokes needed);
    # if the list is virtualized, sort by "Installed On" (newest first) so it is at the top.
    ps = r"""
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$AE = [System.Windows.Automation.AutomationElement]
$TS = [System.Windows.Automation.TreeScope]
function NameCond($n) { New-Object System.Windows.Automation.PropertyCondition($AE::NameProperty, $n) }
$win = $null
for ($i = 0; $i -lt 20 -and -not $win; $i++) {
  $win = $AE::RootElement.FindFirst($TS::Children, (NameCond 'Programs and Features')); Start-Sleep -Milliseconds 300 }
if (-not $win) { 'window not found'; exit }
$item = $win.FindFirst($TS::Descendants, (NameCond 'HelloWorld Rayna Mhanna'))
if (-not $item) {
  $list = $win.FindFirst($TS::Descendants, (New-Object System.Windows.Automation.PropertyCondition($AE::ControlTypeProperty, [System.Windows.Automation.ControlType]::List)))
  try { $ic = $list.GetCurrentPattern([System.Windows.Automation.ItemContainerPattern]::Pattern)
        $item = $ic.FindItemByProperty($null, $AE::NameProperty, 'HelloWorld Rayna Mhanna')
        if ($item) { $item.GetCurrentPattern([System.Windows.Automation.VirtualizedItemPattern]::Pattern).Realize() } } catch {}
}
if ($item) {
  try { $item.GetCurrentPattern([System.Windows.Automation.ScrollItemPattern]::Pattern).ScrollIntoView() } catch {}
  try { $item.GetCurrentPattern([System.Windows.Automation.SelectionItemPattern]::Pattern).Select() } catch {}
  'selected'
} else {
  $hdr = $win.FindFirst($TS::Descendants, (NameCond 'Installed On'))
  if ($hdr) { $hdr.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke(); 'sorted by date' }
}
"""
    ps1 = os.path.join(TOOLS, "select_entry.ps1")
    with open(ps1, "w", encoding="utf-8") as f:
        f.write(ps)
    rc, out = run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps1])
    print("Programs and Features:", out.strip())
    time.sleep(2)
    p = os.path.join(SHOTS, "08_programs_and_features.png")
    win = find_window("Programs and Features") or find_window("HelloWorld", "Control Panel") \
        or find_window("Search Results in Programs and Features")
    img = capture_window(win)
    if img is None:
        from PIL import ImageGrab
        bring_front(win)
        img = ImageGrab.grab()
    img.save(p)
    STEPS.append(("08_programs_and_features", "Part 2.5 - Programs and Features (Control Panel)", [p]))


# ---------------------------------------------------------------- Part 3: Linux / DEB (WSL Debian)
def wsl(cmd, cwd="~/lab11_Rayna_Mhanna"):
    full = f"mkdir -p ~/lab11_Rayna_Mhanna; cd {cwd} && {cmd}"
    return run(["wsl", "-d", DISTRO, "-u", "root", "--exec", "bash", "-lc", full])


def ensure_debian():
    def distros():
        _, out = run(["wsl", "-l", "-q"])
        return [n.strip().replace("\x00", "") for n in out.splitlines()]

    if DISTRO not in distros():
        banner(f"Installing {DISTRO} for WSL (one-time, a few minutes)")
        for extra in (["--web-download"], ["--web-download"], []):
            cmd = ["wsl", "--install", "-d", DISTRO, "--no-launch"] + extra
            print(win_prompt(), " ".join(cmd), flush=True)
            subprocess.run(cmd, env=ENV)
            if DISTRO in distros():
                break
            time.sleep(5)
    rc, _ = run(["wsl", "-d", DISTRO, "-u", "root", "--exec", "true"])
    if rc != 0 and shutil.which("debian.exe"):
        subprocess.run(["debian.exe", "install", "--root"], env=ENV)
        rc, _ = run(["wsl", "-d", DISTRO, "-u", "root", "--exec", "true"])
    if rc != 0:
        raise SystemExit(f"\nCould not install/start WSL {DISTRO} (network error from Microsoft's server).\n"
                         f"Try: wsl --install -d {DISTRO} --web-download   then re-run: python run_lab11.py")


def linux_part():
    ensure_debian()
    rc, host = run(["wsl", "-d", DISTRO, "-u", "root", "--exec", "hostname"])
    prompt = f"root@{host.strip()}:~/lab11_Rayna_Mhanna#"
    _, wroot = run(["wsl", "-d", DISTRO, "-u", "root", "--exec", "wslpath", "-a", ROOT])
    wroot = wroot.strip()

    def block(cmds):
        res = []
        for c in cmds:
            rc, out = wsl(c)
            res.append((prompt, c, out))
            if rc != 0 and not c.startswith(("dpkg -l", "apt list", "which")):
                print(out)
                raise SystemExit(f"Linux step failed: {c}")
        return res

    banner("Installing gcc and dpkg-dev in WSL Debian ...")
    show_and_shoot("10_deb_setup", "Part 3 - Set up Debian (WSL): install gcc and dpkg-dev",
                   block(["apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq "
                          "gcc libc6-dev dpkg-dev > /dev/null && echo 'gcc and dpkg-dev installed'",
                          "cat /etc/os-release | head -3", "gcc --version | head -1",
                          "dpkg-deb --version | head -1"]))
    run(["wsl", "-d", DISTRO, "-u", "root", "--exec", "bash", "-lc",
         f"mkdir -p ~/lab11_Rayna_Mhanna && cp '{wroot}/src/helloworld.c' '{wroot}/docs/README.md' "
         f"'{wroot}/docs/user_guide.txt' '{wroot}/packaging/control' ~/lab11_Rayna_Mhanna/ && "
         f"rm -rf ~/lab11_Rayna_Mhanna/{DEB_DIR} ~/lab11_Rayna_Mhanna/{DEB_NAME}"], check=True)
    show_and_shoot("11_deb_compile", "Part 3.1 - Compile the Linux app with gcc",
                   block(["ls", "gcc -o helloworld helloworld.c", "./helloworld"]))
    doc = f"{DEB_DIR}/usr/share/doc/{DEB_PKG}"
    show_and_shoot("12_deb_structure", "Part 3.2 - Package directory structure + control file",
                   block([f"mkdir -p {DEB_DIR}/DEBIAN", f"mkdir -p {DEB_DIR}/usr/local/bin", f"mkdir -p {doc}",
                          f"cp helloworld {DEB_DIR}/usr/local/bin/",
                          f"cp README.md user_guide.txt {doc}/",
                          f"cp control {DEB_DIR}/DEBIAN/control",
                          f"cat {DEB_DIR}/DEBIAN/control", f"find {DEB_DIR} | sort"]))
    show_and_shoot("13_deb_build", "Part 3.2 - Build the .deb with dpkg -b",
                   block([f"dpkg -b {DEB_DIR}", f"ls -l {DEB_NAME}"]))
    show_and_shoot("14_deb_info", "Part 3.2 - Package metadata and contents",
                   block([f"dpkg-deb -I {DEB_NAME}", f"dpkg-deb -c {DEB_NAME}"]))
    show_and_shoot("15_deb_install", "Part 3.3 - Install the .deb with dpkg -i",
                   block([f"dpkg -i {DEB_NAME}"]))
    show_and_shoot("16_deb_verify", "Part 3.3 - Verify the installed package and run it",
                   block(["dpkg -l | grep helloworld", "apt list --installed 2>/dev/null | grep helloworld",
                          "which helloworld", "helloworld", f"ls /usr/share/doc/{DEB_PKG}"]))
    run(["wsl", "-d", DISTRO, "-u", "root", "--exec", "bash", "-lc",
         f"cp ~/lab11_Rayna_Mhanna/{DEB_NAME} '{wroot}/'"], check=True)


# ---------------------------------------------------------------- source.zip + report
def make_source_zip():
    with zipfile.ZipFile(os.path.join(ROOT, "source.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        z.write(os.path.join(ROOT, "docs", "README.md"), "README.md")
        z.write(os.path.join(ROOT, "docs", "user_guide.txt"), "user_guide.txt")
        for f in ("helloworld.cpp", "helloworld.c", "helloworld.cs"):
            z.write(os.path.join(ROOT, "src", f), "src/" + f)
        for f in ("Product.wxs", "control"):
            z.write(os.path.join(ROOT, "packaging", f), "packaging/" + f)


DISCUSS_MSI = """**Discussion – components of an MSI package.** An MSI is a small relational database that Windows Installer reads to install, repair and remove software.
- **Product / Package** – identity of the software (ProductName *HelloWorld Rayna Mhanna*, Manufacturer, Version 1.0.0.0, ProductCode, and an UpgradeCode that stays the same across versions so `MajorUpgrade` can replace older ones). The Package element is the .msi file's summary information (64-bit, per-machine, compressed).
- **Directories** – the target folder tree. `ProgramFiles64Folder` → `HelloWorld_Rayna_Mhanna` → `docs`, i.e. `C:\\Program Files\\HelloWorld_Rayna_Mhanna\\`.
- **Components** – the smallest unit Windows Installer installs and tracks; each has a GUID and one key file: `HelloWorldExe` (helloworld.exe), `ReadmeDoc` (README.md), `UserGuideDoc` (user_guide.txt). Reference counting per component is what makes clean uninstall and repair possible.
- **Features** – what the user sees and chooses to install; they group components: *ApplicationFeature* (the exe) and *DocumentationFeature* (README + user guide).
- **Media / cabinet** – the files are compressed into a cabinet embedded in the .msi (`MediaTemplate EmbedCab="yes"`), so the package is a single file.
- **ARP properties** – ARPCONTACT, ARPCOMMENTS, ARPHELPLINK fill in the entry shown in Add/Remove Programs.
WiX turns the XML (`Product.wxs`) into this database: `candle` compiles it to a `.wixobj`, `light` links it, runs ICE validation and writes the `.msi`."""

DISCUSS_DEB = """**Discussion – structure of a DEB package and the control file.** A `.deb` is an `ar` archive containing three members: `debian-binary` (format version 2.0), `control.tar` (package metadata and maintainer scripts – everything from the `DEBIAN/` folder) and `data.tar` (the files to install, laid out exactly as they will appear under `/`).
- `helloworld_Rayna_Mhanna/usr/local/bin/helloworld` → installed as `/usr/local/bin/helloworld` (on the PATH, so `helloworld` runs from anywhere).
- `helloworld_Rayna_Mhanna/usr/share/doc/helloworld-rayna-mhanna/` → README.md and user_guide.txt (help files).
- `helloworld_Rayna_Mhanna/DEBIAN/control` → metadata, not installed as a file.

The **control file** tells dpkg/apt what the package is: `Package` (unique lowercase name used by `dpkg -l`, `dpkg -r`), `Version` (used to decide upgrades), `Section` and `Priority` (classification), `Architecture` (amd64 – the binary is x86-64 machine code), `Maintainer` (who is responsible) and `Description` (short summary + indented long description). It could also list `Depends:` so apt installs required libraries first. `dpkg -b` builds the archive from the folder, `dpkg-deb -I` prints this metadata, `dpkg -i` installs it and registers it in the dpkg database, which is why it then shows up in `dpkg -l` and `apt list --installed`."""


def write_report(lang):
    def imgs(key):
        for k, title, shots in STEPS:
            if k == key:
                return f"**{title}**\n\n" + "\n\n".join(
                    f"![{os.path.basename(s)}](screenshots/{os.path.basename(s)})" for s in shots) + "\n"
        return ""
    md = f"""# Lab 11 – Configuration and Deployment Tools

**{NAME} · AUB ID {STUDENT_ID} · EECE 435L Software Tools Lab, Fall 2026-2027**

## Deliverables in this repository
| Required | File |
|---|---|
| MSI file | [`{MSI_NAME}`]({MSI_NAME}) |
| Debian file | [`{DEB_NAME}`]({DEB_NAME}) |
| Source code | [`source.zip`](source.zip) (also unzipped in `src/`, `docs/`, `packaging/`) |
| README (compile + run) | [`docs/README.md`](docs/README.md) |
| Debian control file | [`packaging/control`](packaging/control) |
| WiX source of the MSI | [`packaging/Product.wxs`](packaging/Product.wxs) |
| Screenshots | [`screenshots/`](screenshots) – all shown below |

Windows app language: **{lang}**. Linux app: **C (gcc)**. Both print `Hello, World from Rayna_Mhanna!`.

---
## Part 2 – MSI package on Windows (WiX Toolset)
### Preparing the software
{imgs("01_win_compile")}
### Creating the MSI package (MSI creation tool: WiX Toolset v3.14)
{imgs("02_wix_build")}
{imgs("03_wix_source")}
### MSI metadata
{imgs("04_msi_metadata")}
### Installing the MSI (`msiexec /i {MSI_NAME} /qb`)
{imgs("05_msi_install_frames")}
{imgs("06_msi_install")}
### Installed application: running it + Add/Remove Programs
{imgs("07_msi_verify")}
{imgs("08_programs_and_features")}

{DISCUSS_MSI}

---
## Part 3 – DEB package on Debian-based Linux (Debian in WSL)
{imgs("10_deb_setup")}
### Preparing the software
{imgs("11_deb_compile")}
### Creating the DEB package
{imgs("12_deb_structure")}
{imgs("13_deb_build")}
### Package metadata verification
{imgs("14_deb_info")}
### Installing and running
{imgs("15_deb_install")}
{imgs("16_deb_verify")}

{DISCUSS_DEB}

---
## Conclusion
An installation package bundles the binary, its help files and metadata so the software can be installed, found, upgraded and removed cleanly. On Windows, the WiX Toolset describes the install as XML (directories → components → features) and produces an MSI database that Windows Installer executes and registers in Add/Remove Programs. On Debian-based Linux, `dpkg -b` packs a folder that mirrors the target file system plus a `DEBIAN/control` metadata file into a `.deb`, which `dpkg -i` installs and records in the package database. (Part 4, RPM, is optional and was not done; it would use the same binary with a SPEC file and `rpmbuild`.)
"""
    with open(os.path.join(ROOT, "REPORT.md"), "w", encoding="utf-8") as f:
        f.write(md)
    readme = open(os.path.join(ROOT, "docs", "README.md"), encoding="utf-8").read()
    readme += ("\n## Lab 11 submission\nAll deliverables (MSI, DEB, source.zip, control file) and the screenshots "
               "with the discussion are in **[REPORT.md](REPORT.md)**.\n")
    with open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8") as f:
        f.write(readme)


# ---------------------------------------------------------------- main
def main():
    if not ARGS.no_git:
        git_setup()
    lang = "C++ (MSVC)"
    if ARGS.cp_only:
        ARGS.skip_windows = ARGS.skip_linux = True
        if os.path.exists(os.path.join(BUILD, "language.txt")):
            lang = open(os.path.join(BUILD, "language.txt")).read()
        control_panel_shot()
    if not ARGS.skip_windows:
        for f in os.listdir(SHOTS):
            if ARGS.skip_linux and f[:2] not in ("01", "02", "03", "04", "05", "06", "07", "08"):
                continue
            os.remove(os.path.join(SHOTS, f))
        lang = compile_windows()
        build_msi()
        msi_metadata()
        install_msi()
        verify_msi()
    elif os.path.exists(os.path.join(BUILD, "language.txt")):
        lang = open(os.path.join(BUILD, "language.txt")).read()
    if not ARGS.skip_linux:
        linux_part()
    make_source_zip()
    if not ARGS.skip_windows:
        control_panel_shot()
    # rebuild STEPS from files on disk so a partial re-run still gets every screenshot in the report
    import json
    tfile = os.path.join(OUTS, "titles.json")
    titles = json.load(open(tfile)) if os.path.exists(tfile) else {}
    titles.update({k: t for k, t, _ in STEPS})
    json.dump(titles, open(tfile, "w"), indent=1)
    found = {}
    for f in sorted(os.listdir(SHOTS)):
        m = re.match(r"(\d\d_[a-z_]+?)(?:_\d+|_frame_\d+)?\.png$", f)
        if m:
            key = m.group(1) if not f.startswith("05_") else "05_msi_install_frames"
            found.setdefault(key, []).append(os.path.join(SHOTS, f))
    STEPS[:] = [(k, titles.get(k, k), v) for k, v in sorted(found.items())]
    write_report(lang)
    if not ARGS.no_git:
        git_commit_push("Lab 11: MSI + DEB packages, source, screenshots and report",
                        [".gitignore", "README.md", "REPORT.md", "run_lab11.py", "src", "docs", "packaging",
                         "screenshots", "outputs", "source.zip", MSI_NAME, DEB_NAME])
        git("log", "--oneline", "-3")
    print(f"\nDone. Deliverables: {MSI_NAME}, {DEB_NAME}, source.zip, packaging/control, REPORT.md")


if __name__ == "__main__":
    main()
