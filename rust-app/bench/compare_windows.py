"""Measure and inspect the shipped GUIs, not an instrumented build."""
import argparse
from ctypes import WinDLL, Structure, WINFUNCTYPE, byref, create_string_buffer, create_unicode_buffer, sizeof
from ctypes import c_size_t, c_uint, c_void_p, wintypes as W
import json
import math
from pathlib import Path
import platform
import statistics
import struct
import subprocess
from time import perf_counter_ns, sleep
import zlib

u = WinDLL("user32", use_last_error=True)
g = WinDLL("gdi32", use_last_error=True)
k = WinDLL("kernel32", use_last_error=True)
ps = WinDLL("psapi", use_last_error=True)
CB = WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
PTR = c_void_p
SIZE = c_size_t

def use(dll, name, args, restype=W.BOOL):
    fn = getattr(dll, name)
    fn.argtypes = args
    fn.restype = restype
    return fn

use(u, "SetProcessDPIAware", [])
use(u, "EnumWindows", [CB,W.LPARAM])
use(u, "EnumChildWindows", [W.HWND, CB, W.LPARAM])
use(u, "IsWindowVisible", [W.HWND])
use(u, "GetWindowThreadProcessId", [W.HWND, PTR], W.DWORD)
use(u, "GetWindowTextW", [W.HWND, W.LPWSTR, W.INT], W.INT)
use(u, "GetClassNameW", [W.HWND, W.LPWSTR, W.INT], W.INT)
use(u, "GetClientRect", [W.HWND, PTR])
use(u, "GetWindowRect", [W.HWND, PTR])
use(u, "SetWindowPos", [W.HWND, W.HWND, W.INT, W.INT, W.INT, W.INT, W.UINT])
use(u, "SetForegroundWindow", [W.HWND])
use(u, "PostMessageW", [W.HWND, W.UINT, W.WPARAM, W.LPARAM])
use(u, "SendMessageTimeoutW", [W.HWND,W.UINT,W.WPARAM,W.LPARAM,W.UINT,W.UINT,PTR], W.LPARAM)
use(u, "PrintWindow", [W.HWND, W.HDC, W.UINT])
use(u, "ClientToScreen", [W.HWND, PTR])
use(u, "ScreenToClient", [W.HWND, PTR])
use(u, "GetDC", [W.HWND], W.HDC)
use(u, "ReleaseDC", [W.HWND, W.HDC], W.INT)
use(g, "CreateCompatibleDC", [W.HDC], W.HDC)
use(g, "CreateCompatibleBitmap", [W.HDC, W.INT,W.INT], W.HBITMAP)
use(g, "DeleteDC", [W.HDC])
use(g, "SelectObject", [W.HDC,W.HGDIOBJ], W.HGDIOBJ)
use(g, "DeleteObject", [W.HGDIOBJ])
use(g, "GetDIBits", [W.HDC,W.HBITMAP,W.UINT,W.UINT,PTR,PTR,W.UINT], W.INT)
use(g, "BitBlt", [W.HDC,W.INT,W.INT,W.INT,W.INT,W.HDC,W.INT,W.INT,W.DWORD])
use(k, "OpenProcess", [W.DWORD,W.BOOL,W.DWORD], W.HANDLE)
use(k, "CloseHandle", [W.HANDLE])
use(ps, "GetProcessMemoryInfo", [W.HANDLE,PTR,W.DWORD])

class Counters(Structure):
    _fields_ = [("cb", W.DWORD), ("faults", W.DWORD)] + [(n,SIZE) for n in (
        "peak_working", "working", "peak_paged", "paged", "peak_nonpaged", "nonpaged",
        "pagefile", "peak_pagefile", "private")]

def find_window(pid):
    matching = []
    errors = []
    @CB
    def callback(hwnd, unused):
        current = W.DWORD()
        u.GetWindowThreadProcessId(hwnd, byref(current))
        if current.value == pid and u.IsWindowVisible(hwnd):
            title = create_unicode_buffer(256)
            u.GetWindowTextW(hwnd,title,len(title))
            kind = create_unicode_buffer(256)
            u.GetClassNameW(hwnd,kind,len(kind))
            if title.value == "mp3-downloader" and kind.value == "TkTopLevel":
                matching.append(hwnd)
            if kind.value == "#32770":
                captions = []
                @CB
                def child_text(child, ignored):
                    child_title = create_unicode_buffer(4096)
                    u.GetWindowTextW(child,child_title,len(child_title))
                    if child_title.value:
                        captions.append(child_title.value)
                    return True
                u.EnumChildWindows(hwnd,child_text,0)
                errors.append(f"{title.value}: {' '.join(captions)}")
        return True
    u.EnumWindows(callback,0)
    if errors and not matching:
        raise RuntimeError(f"Startup dialog: {errors[0]}")
    return matching[0] if matching else None

def size(hwnd):
    client = W.RECT()
    if not u.GetClientRect(hwnd,byref(client)):
        raise RuntimeError("GetClientRect failed")
    return client.right, client.bottom

def memory(pid):
    handle = k.OpenProcess(0x0400|0x0010,False,pid)
    if not handle:
        raise RuntimeError("OpenProcess failed")
    try:
        counters = Counters()
        counters.cb = sizeof(counters)
        if not ps.GetProcessMemoryInfo(handle,byref(counters),sizeof(counters)):
            raise RuntimeError("GetProcessMemoryInfo failed")
        return {"private_mib": counters.private / 1048576, "working_set_mib": counters.working / 1048576}
    finally:
        k.CloseHandle(handle)

def close(process, hwnd):
    if process.poll() is not None:
        return
    if hwnd:
        u.PostMessageW(hwnd,0x0010,0,0)
        try:
            process.wait(3)
            return
        except subprocess.TimeoutExpired:
            pass
    process.kill()
    process.wait(5)

def start(exe, cwd):
    before = perf_counter_ns()
    proc = subprocess.Popen([str(exe)],cwd=cwd,stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    hwnd = None
    try:
        while perf_counter_ns() - before < 20_000_000_000:
            if proc.poll() is not None:
                raise RuntimeError(f"{exe.name} exited before showing its GUI: {proc.returncode}")
            hwnd = find_window(proc.pid)
            if hwnd and min(size(hwnd)) > 1 and u.SendMessageTimeoutW(hwnd,0,0,0,2,100,byref(SIZE())):
                return proc, hwnd, (perf_counter_ns()-before)/1e6
            sleep(.002)
        raise RuntimeError(f"{exe.name}: responsive visible window not found")
    except BaseException:
        close(proc,hwnd)
        raise

def encode_png(width, height, rows):
    def chunk(name, data):
        return struct.pack(">I",len(data))+name+data+struct.pack(">I",zlib.crc32(name+data))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR",struct.pack(">IIBBBBB",width,height,8,2,0,0,0))
            + chunk(b"IDAT",zlib.compress(b"".join(b"\0"+row for row in rows))) + chunk(b"IEND",b""))

def capture(hwnd, dest):
    width, height = size(hwnd)
    if not (10 <= width <= 4096 and 10 <= height <= 4096):
        raise RuntimeError(f"Unusable screenshot dimensions: {width}x{height}")
    screen = u.GetDC(None)
    mem = g.CreateCompatibleDC(screen)
    bitmap = g.CreateCompatibleBitmap(screen,width,height)
    previous = g.SelectObject(mem,bitmap)
    source = None
    try:
        pixels = create_string_buffer(width*height*4)
        head = create_string_buffer(struct.pack("<IiiHHIIiiII",40,width,-height,1,32,0,len(pixels),0,0,0,0))
        for mode in ("PrintWindow/full-content", "PrintWindow/client", "screen BitBlt"):
            if mode.startswith("PrintWindow"):
                ok = u.PrintWindow(hwnd,mem,3 if mode.endswith("full-content") else 1)
            else:
                client = W.POINT(0,0)
                u.ClientToScreen(hwnd,byref(client))
                ok = g.BitBlt(mem,0,0,width,height,screen,client.x,client.y,0x00CC0020)
            if not ok:
                continue
            g.SelectObject(mem,previous)
            got = g.GetDIBits(mem,bitmap,0,height,pixels,head,0)
            g.SelectObject(mem,bitmap)
            if got != height:
                continue
            # A successful PrintWindow return can still be blank on CI.
            raw = pixels.raw
            colours = {raw[i:i+3] for i in range(0,len(raw),388)}
            if len(colours) > 8 and {b"\xfc\xfc\xfd",b"\x1d\x1d\x20"}.issubset(colours):
                source = mode
                break
        if not source:
            raise RuntimeError("Runner did not return a populated client image")
        rgb = bytearray(width*height*3)
        rgb[0::3] = raw[2::4]
        rgb[1::3] = raw[1::4]
        rgb[2::3] = raw[0::4]
        rows = [bytes(rgb[i:i+width*3]) for i in range(0,len(rgb),width*3)]
        dest.write_bytes(encode_png(width,height,rows))
        return width,height,rows,source
    finally:
        g.SelectObject(mem,previous)
        g.DeleteObject(bitmap)
        g.DeleteDC(mem)
        u.ReleaseDC(None,screen)

def ink_button(image, min_x=12, max_x=65):
    width,height,rows,_ = image
    colour = bytes((32,29,29))
    for y in range(65,min(height-5,245)):
        for x in range(min_x,min(max_x,width-35)):
            end = x
            row = rows[y]
            while end < min(175,width) and row[end*3:end*3+3] == colour:
                end += 1
            if end-x >= 42 and all(rows[y+i][(x+10)*3:(x+11)*3]==colour for i in range(4)):
                return x,end,y+6
    raise RuntimeError("Could not locate the active source button")

def click(hwnd, x,y):
    p = W.POINT(x,y)
    u.ClientToScreen(hwnd,byref(p))
    # Native Tk buttons check the real cursor location for enter/release.
    # A pure PostMessage click is only a fallback on noninteractive desktops.
    set_cursor = use(u, "SetCursorPos", [W.INT, W.INT])
    mouse_event = use(u, "mouse_event", [W.DWORD, W.DWORD, W.DWORD, W.DWORD, c_size_t], None)
    if set_cursor(p.x,p.y):
        sleep(.05)
        mouse_event(0x0002,0,0,0,0)
        sleep(.03)
        mouse_event(0x0004,0,0,0,0)
        sleep(.15)
        set_cursor(0,0)
        sleep(.10)
        return
    candidates = []
    @CB
    def callback(child, unused):
        r=W.RECT()
        if u.IsWindowVisible(child) and u.GetWindowRect(child,byref(r)):
            if r.left <= p.x < r.right and r.top <= p.y < r.bottom:
                candidates.append(((r.right-r.left)*(r.bottom-r.top),child))
        return True
    u.EnumChildWindows(hwnd,callback,0)
    if not candidates:
        raise RuntimeError("No visible Tk child under the source button")
    child = min(candidates)[1]
    u.ScreenToClient(child,byref(p))
    message_pos = (p.y << 16) | p.x
    u.PostMessageW(child,0x0200,0,message_pos)
    u.PostMessageW(child,0x0201,1,message_pos)
    sleep(.03)
    u.PostMessageW(child,0x0202,0,message_pos)
    sleep(.25)

def resize(hwnd,width,height):
    w,h = size(hwnd)
    rect = W.RECT()
    if not u.GetWindowRect(hwnd,byref(rect)):
        raise RuntimeError("GetWindowRect failed")
    if not u.SetWindowPos(hwnd,None,0,0,width+rect.right-rect.left-w,
                          height+rect.bottom-rect.top-h,0x0016):
        raise RuntimeError("SetWindowPos failed")
    sleep(.35)
    if size(hwnd) != (width,height):
        raise RuntimeError(f"Requested {(width,height)}, received {size(hwnd)}")

def inspect(exe, cwd, out, label):
    p, hw, _ = start(exe,cwd)
    images, info = {}, {}
    try:
        u.SetWindowPos(hw,None,10,10,0,0,0x0041)
        u.SetForegroundWindow(hw)
        sleep(.45)
        for scenario in ("default_songs","default_links","narrow_links","narrow_songs"):
            try:
                if scenario == "default_links":
                    x,right,y=ink_button(images["default_songs"])
                    click(hw,right+15,y)
                if scenario == "narrow_links":
                    resize(hw,420,430)
                if scenario == "narrow_songs":
                    # Text wrapping at the smaller width can move the whole row.
                    _, _, y_narrow = ink_button(images["narrow_links"], right+4, right+25)
                    click(hw,x+10,y_narrow)
                image = capture(hw,out/f"{label}-{scenario}.png")
                if scenario == "default_links" and image[:3]==images["default_songs"][:3]:
                    raise RuntimeError("Source button click did not change client pixels")
                if scenario == "narrow_songs" and image[:3]==images["narrow_links"][:3]:
                    raise RuntimeError("Return to songs did not change client pixels")
                images[scenario]=image
                info[scenario]={"width":image[0],"height":image[1],"capture":image[3]}
            except (RuntimeError,KeyError,UnboundLocalError) as e:
                info[scenario]={"unverified":str(e)}
                if scenario == "default_links":
                    # Preserve a valid narrow view even on a runner that cannot input.
                    resize(hw,420,430)
                    try:
                        image=capture(hw,out/f"{label}-narrow_songs.png")
                        images["narrow_songs"]=image
                        info["narrow_songs"]={"width":image[0],"height":image[1],"capture":image[3]}
                    except RuntimeError as err:
                        info["narrow_songs"]={"unverified":str(err)}
                    break
        info["resized_client_size"]=list(size(hw))
    finally:
        close(p,hw)
    return images,info

def image_diff(left,right,path):
    width,height,a,_ = left
    if (width,height) != right[:2]:
        return {"dimensions_match":False,"python":[width,height],"rust":list(right[:2])}
    exact = large = total = 0
    montage = []
    for row_a,row_b in zip(a,right[2]):
        overlay = bytearray()
        for i in range(0,width*3,3):
            delta = [abs(row_a[i+c]-row_b[i+c]) for c in range(3)]
            total += sum(delta)
            exact += any(delta)
            severe = max(delta)>20
            large += severe
            overlay.extend((255,60,55) if severe else (242,242,242))
        montage.append(row_a+b"\xe3\xde\xde"*8+row_b+b"\xe3\xde\xde"*8+overlay)
    path.write_bytes(encode_png(width*3+16,height,montage))
    return {"dimensions_match":True,"nonidentical_pixel_pct":round(100*exact/(width*height),3),
            "delta_over_20_pixel_pct":round(100*large/(width*height),3),
            "mean_channel_delta_0_to_255":round(total/(width*height*3),3)}

def summarize(rows):
    result={}
    for key in ("launch_ms","private_mib","working_set_mib"):
        values=sorted(item[key] for item in rows)
        result[key]={"median":round(statistics.median(values),3),
                     "p95_nearest_rank":round(values[math.ceil(.95*len(values))-1],3),
                     "min":round(values[0],3),"max":round(values[-1],3)}
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--python", type=Path, required=True, help="Shipped Python portable EXE")
    parser.add_argument("--rust", type=Path, required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--rounds",type=int,default=16)
    args=parser.parse_args()
    if args.rounds<1:
        parser.error("--rounds must be positive")
    u.SetProcessDPIAware()
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    # Both processes have identical default output and songs.txt paths.
    cwd=out/"same-working-directory"
    cwd.mkdir(exist_ok=True)
    exe={"python":args.python.resolve(),"rust":args.rust.resolve()}
    result={
      "environment":{"windows":platform.platform(),"machine":platform.machine(),
                     "cpu":platform.processor(),"logical_processors":__import__("os").cpu_count()},
      "method":{"baseline":"public v1.1.6 extracted Windows portable",
                "startup":"CreateProcess through responsive visible Tk HWND; warmed filesystem cache",
                "idle_sample":"750 ms after responsive visible window",
                "order":"AB/BA alternating by round, one discarded warmup per implementation",
                "cold_start_measured":False,"live_network_measured":False,
                "p95":"nearest rank"},
      "samples":{"python":[],"rust":[]},"gui":{},"pkg_bytes":{}}
    def measure(label):
        process,hwnd,ms=start(exe[label],cwd)
        try:
            sleep(.75)
            return {"launch_ms":ms,**memory(process.pid)}
        finally: close(process,hwnd)
    for label in exe:
        measure(label)
        result["pkg_bytes"][label]=sum(p.stat().st_size for p in exe[label].parent.rglob("*") if p.is_file())
    for i in range(args.rounds):
        for label in (("python","rust") if i%2==0 else ("rust","python")):
            result["samples"][label].append({"round":i+1,**measure(label)})
    result["summary"]={x:summarize(result["samples"][x]) for x in exe}
    for key in ("launch_ms","private_mib","working_set_mib"):
        before=result["summary"]["python"][key]["median"]
        after=result["summary"]["rust"][key]["median"]
        result["summary"].setdefault("rust_reduction_pct",{})[key]=round((1-after/before)*100,2)
    report=out/"benchmark.json"
    report.write_text(json.dumps(result,indent=2),encoding="utf-8")
    actual={}
    for label in exe:
        actual[label],result["gui"][label]=inspect(exe[label],cwd,out,label)
    result["gui"]["comparison"]={
        scenario:image_diff(actual["python"][scenario],actual["rust"][scenario],out/f"compare-{scenario}.png")
        for scenario in sorted(actual["python"].keys() & actual["rust"].keys())}
    report.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps({k:result[k] for k in ("summary","gui","pkg_bytes")},indent=2))

if __name__=="__main__":
    main()
