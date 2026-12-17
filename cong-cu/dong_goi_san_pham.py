#!/usr/bin/env python3
"""Đóng gói Dashboard XLDV-Fiber thành sản phẩm chạy trên máy cá nhân, không cần internet, không cần cài đặt.

Cách dùng:
    python3 cong-cu/dong_goi_san_pham.py --phien-ban 1.1.0 --ra <thu_muc_ra>

Kết quả: <thu_muc_ra>/TrungTamDieuHanh-<phiên bản>.zip gồm
    TrungTamDieuHanh-<phiên bản>/
        Dashboard_XLDV_Fiber_<phiên bản>.html   một tệp duy nhất: trang + thư viện + dữ liệu (nhúng sẵn)
        Mo_Dashboard.bat                         mở trang bằng Edge hoặc Chrome
        HUONG_DAN_SU_DUNG.html                   hướng dẫn một trang
        Form_nhap_XLDV_Fiber.xlsx                form mẫu nhập liệu
        PHIEN_BAN.txt                            số phiên bản, ngày dữ liệu, mã kiểm tra SHA-256

Tệp HTML chạy được khi mở trực tiếp (file:///), không gọi ra ngoài:
- dữ liệu du-lieu/tong-hop.json.gz và du-lieu/chung-loai-onu.json được nhúng vào trang;
- may-chu-config.js, quan-tri-web.js (Vercel) bị bỏ; AI tắt hẳn, trợ lý và báo cáo dùng chế độ offline.
"""
import argparse
import base64
import datetime as dt
import hashlib
import html
import json
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def must_replace(text, old, new, what):
    if text.count(old) != 1:
        sys.exit('Không tìm thấy đúng một chỗ để thay: ' + what)
    return text.replace(old, new)


def ngay(ms):
    if not ms:
        return ''
    d = dt.datetime.fromtimestamp(ms / 1000, dt.timezone(dt.timedelta(hours=7)))
    return d.strftime('%d/%m/%Y')


def build_html(ver):
    src = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    gz = open(os.path.join(ROOT, 'du-lieu', 'tong-hop.json.gz'), 'rb').read()
    pb = json.load(open(os.path.join(ROOT, 'du-lieu', 'phien-ban.json'), encoding='utf-8'))
    onu = json.load(open(os.path.join(ROOT, 'du-lieu', 'chung-loai-onu.json'), encoding='utf-8'))
    data_day = ngay(pb.get('dataDate'))
    built = dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).strftime('%d/%m/%Y %H:%M')

    def js(obj):
        return json.dumps(obj, ensure_ascii=False).replace('<', '\\u003c').replace('\u2028', '\\u2028').replace('\u2029', '\\u2029')

    info = {'version': ver, 'dataDate': pb.get('dataDate'), 'soPhieu': pb.get('so_phieu'), 'built': built}
    cfg = ('<script>/* Bản đóng gói ' + ver + ': chạy trên máy cá nhân, không gọi internet */\n'
           'window.APP_VERSION = ' + js(info) + ';\n'
           'window.SERVER_CONFIG = { base: "" };\n'
           'window.__ONU_EMBED = ' + js(onu) + ';\n</script>')
    out = must_replace(src, '<script src="may-chu-config.js"></script>', cfg, 'may-chu-config.js')
    out = must_replace(out, '<script src="quan-tri-web.js"></script>', '', 'quan-tri-web.js')
    out = must_replace(out, '<script src="ai-config.js"></script>',
                       '<script>window.AI_CONFIG = { enabled: false, provider: "none", endpoint: "" }; /* bản không dùng internet: AI tắt */</script>',
                       'ai-config.js')
    emb = {'meta': {'updatedAt': pb.get('updatedAt') or 0}, 'gz': 'GZ1:' + base64.b64encode(gz).decode('ascii')}
    out = must_replace(out, '<script id="xldvEmbed" type="application/json">null</script>',
                       '<script id="xldvEmbed" type="application/json">' + js(emb) + '</script>', 'xldvEmbed')
    out = must_replace(out, "fetch('du-lieu/chung-loai-onu.json', { cache: 'no-cache' })",
                       "(window.__ONU_EMBED ? Promise.resolve({ ok: true, json: function(){ return window.__ONU_EMBED; } }) : fetch('du-lieu/chung-loai-onu.json', { cache: 'no-cache' }))",
                       'chung-loai-onu.json')
    out = must_replace(out, '<title>Trung tâm Điều hành Dịch vụ - Ban KTM</title>',
                       '<title>Trung tâm Điều hành Dịch vụ - Ban KTM · v' + ver + '</title>', 'title')
    badge = ('<h1>Trung tâm Điều hành Dịch vụ - Ban KTM <small style="font-size:12px;font-weight:600;'
             'background:rgba(255,255,255,.18);border-radius:10px;padding:2px 8px;vertical-align:middle" '
             'title="Đóng gói ' + html.escape(built) + '">Phiên bản ' + ver
             + (' · dữ liệu đến ' + data_day if data_day else '') + '</small></h1>')
    out = must_replace(out, '<h1>Trung tâm Điều hành Dịch vụ - Ban KTM</h1>', badge, 'h1')
    out = must_replace(out, 'Người quản trị nhập tệp mới thì mọi người xem đều thấy bản mới.</footer>',
                       'Phiên bản ' + ver + ' (đóng gói ' + built + '), chạy hoàn toàn trên máy này, không kết nối internet.</footer>',
                       'footer')
    out = must_replace(out, "'Bản quản trị: mỗi lần Nhập Excel, số liệu được cộng dồn vào file tổng và lưu trong trình duyệt này. Muốn mọi người cùng thấy số liệu mới: bấm Xuất dữ liệu web rồi tải tong-hop.json.gz lên thư mục du-lieu của repo (xem mục Hướng dẫn sử dụng).'",
                       js('Phiên bản ' + ver + ' (đóng gói ' + built + '), chạy hoàn toàn trên máy này, không kết nối internet. Nhập Excel để cộng dồn số liệu mới; số liệu lưu trong trình duyệt của máy này.'),
                       'chân trang')
    # Chốt chặn: trang đóng gói không được còn địa chỉ máy chủ ngoài
    for bad in ('vercel.app', 'api.openai.com', 'github.io'):
        if bad in out:
            sys.exit('Trang đóng gói vẫn còn địa chỉ ' + bad)
    return out, pb, data_day, built


GUIDE = """<!DOCTYPE html>
<html lang="vi"><head><meta charset="utf-8"><title>Hướng dẫn sử dụng · Dashboard XLDV-Fiber v{ver}</title>
<style>body{{font-family:"Segoe UI",Arial,sans-serif;max-width:820px;margin:24px auto;padding:0 20px;color:#172430;line-height:1.55}}
h1{{font-size:22px;color:#004A84;margin-bottom:4px}}h2{{font-size:16px;color:#004A84;margin:18px 0 6px}}
.v{{color:#5A6B7C;font-size:14px}}code,kbd{{background:#EEF3F8;border-radius:4px;padding:1px 5px}}li{{margin:3px 0}}
.box{{border:1px solid #D6DFE8;border-radius:8px;padding:10px 14px;background:#F7FAFC}}</style></head><body>
<h1>Dashboard XLDV-Fiber · Phiên bản {ver}</h1>
<div class="v">Dữ liệu đến {day} · {so_phieu} phiếu (T9–T12/2026, đã lọc trùng, ẩn danh) · Đóng gói {built}</div>

<h2>1. Mở dashboard (không cần internet, không cần cài đặt)</h2>
<ol>
<li>Giải nén tệp <b>TrungTamDieuHanh-{ver}.zip</b> ra một thư mục bất kỳ (nhấp chuột phải → <i>Extract All…</i>). Không mở trực tiếp bên trong tệp zip.</li>
<li>Nhấp đúp <b>Mo_Dashboard.bat</b> (mở bằng Edge hoặc Chrome), hoặc nhấp đúp <b>Dashboard_XLDV_Fiber_{ver}.html</b>.</li>
<li>Chờ khoảng 10–20 giây để trang giải nén và tính số liệu. Dòng dưới tiêu đề ghi <i>“dữ liệu nhúng trong tệp”</i> là đã nạp xong.</li>
</ol>
<div class="box">Mọi thư viện và dữ liệu nằm sẵn trong tệp HTML. Trang không kết nối internet, không dùng máy chủ (kể cả máy chủ CĐS), không gửi dữ liệu đi đâu. Dùng <b>Microsoft Edge</b> hoặc <b>Google Chrome</b> bản mới.</div>

<h2>2. Các chức năng</h2>
<ul>
<li>Menu bên trái: Tổng quan, Cảnh báo, Tỷ lệ &amp; xếp hạng 34 tỉnh, Tiếp nhận &amp; nguyên nhân, Thiết bị đầu cuối, Chi tiết phiếu, Báo cáo, Dữ liệu &amp; hướng dẫn.</li>
<li>Nút <b>Xuất file</b> ở mỗi mục: Excel tổng hợp, Excel chi tiết phiếu, Word.</li>
<li><b>Trợ lý tra cứu</b> và <b>Báo cáo</b> chạy ở chế độ offline: trả lời và lập bản nháp từ số liệu trên trang, không dùng AI trên mạng.</li>
<li>Hướng dẫn chi tiết từng mục: menu <b>Dữ liệu &amp; hướng dẫn → Hướng dẫn sử dụng</b>.</li>
</ul>

<h2>3. Cập nhật số liệu mới trên máy này</h2>
<ol>
<li>Bấm <b>Nhập Excel</b>, chọn báo cáo XLDV chi tiết (đúng cột như <b>Form_nhap_XLDV_Fiber.xlsx</b>, hoặc bản xuất OneBSS / bản lọc trùng). Số liệu được cộng dồn, trùng ID báo hỏng thì bản mới thay bản cũ.</li>
<li>Số liệu đã nhập được lưu trong trình duyệt của máy này; lần sau mở lại vẫn còn. Máy khác không thấy.</li>
<li>Muốn sao lưu: <b>Xuất Excel tổng</b> (mục Dữ liệu &amp; hướng dẫn → Công cụ dữ liệu).</li>
</ol>

<h2>4. Nhận bản mới</h2>
<ul>
<li>Mỗi bản phát hành là <b>một tệp zip có số phiên bản trong tên</b>, ví dụ <code>TrungTamDieuHanh-{ver}.zip</code>. Số lớn hơn là bản mới hơn; chỉ cần giữ bản mới nhất, xóa thư mục bản cũ.</li>
<li>Số phiên bản và ngày dữ liệu hiện ở đầu trang, trên tab trình duyệt và trong tệp <code>PHIEN_BAN.txt</code>.</li>
<li>Khi mở bản mới có dữ liệu mới hơn, trang tự dùng dữ liệu của bản mới thay cho số liệu đã nhập trên máy.</li>
</ul>

<h2>5. Nếu có trục trặc</h2>
<ul>
<li>Trang trắng hoặc báo lỗi giải nén: mở bằng Edge/Chrome bản mới (không dùng Internet Explorer), kiểm tra đã giải nén zip.</li>
<li>Muốn về đúng dữ liệu gốc của bản: mở trang trong cửa sổ InPrivate/Ẩn danh, hoặc xóa dữ liệu trang web của trình duyệt.</li>
<li>Kiểm tra tệp nguyên vẹn: so mã SHA-256 trong <code>PHIEN_BAN.txt</code> (lệnh <code>certutil -hashfile Dashboard_XLDV_Fiber_{ver}.html SHA256</code>).</li>
</ul>
</body></html>
"""

BAT = r"""@echo off
rem Mo Dashboard XLDV-Fiber v{ver} bang Edge hoac Chrome (khong can internet)
cd /d "%~dp0"
set "F=%~dp0Dashboard_XLDV_Fiber_{ver}.html"
set "EDGE=%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"
if not exist "%EDGE%" set "EDGE=%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"
set "CHROME=%ProgramFiles%\Google\Chrome\Application\chrome.exe"
if not exist "%CHROME%" set "CHROME=%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"
if not exist "%CHROME%" set "CHROME=%LocalAppData%\Google\Chrome\Application\chrome.exe"
if exist "%EDGE%" ( start "" "%EDGE%" "%F%" & goto :eof )
if exist "%CHROME%" ( start "" "%CHROME%" "%F%" & goto :eof )
start "" "%F%"
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--phien-ban', required=True, help='ví dụ 1.1.0')
    ap.add_argument('--ra', required=True, help='thư mục ghi tệp zip')
    a = ap.parse_args()
    ver = a.phien_ban.strip().lstrip('vV')
    page, pb, day, built = build_html(ver)
    page_b = page.encode('utf-8')
    sha = hashlib.sha256(page_b).hexdigest()
    top = 'TrungTamDieuHanh-' + ver + '/'
    html_name = 'Dashboard_XLDV_Fiber_' + ver + '.html'
    so_phieu = '{:,}'.format(pb.get('so_phieu') or 0).replace(',', '.')
    info = ('Dashboard XLDV-Fiber - Trung tam Dieu hanh Dich vu, Ban KTM\r\n'
            'Phien ban     : ' + ver + '\r\n'
            'Dong goi luc  : ' + built + ' (gio Viet Nam)\r\n'
            'Du lieu den   : ' + day + ' (' + so_phieu + ' phieu T9-T12/2026, da loc trung, an danh)\r\n'
            'Tep chinh     : ' + html_name + '\r\n'
            'SHA-256       : ' + sha + '\r\n'
            'Chay tren may ca nhan, khong can internet, khong can cai dat, khong dung may chu.\r\n')
    os.makedirs(a.ra, exist_ok=True)
    zpath = os.path.join(a.ra, 'TrungTamDieuHanh-' + ver + '.zip')
    with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr(top + html_name, page_b)
        z.writestr(top + 'Mo_Dashboard.bat', BAT.format(ver=ver).replace('\n', '\r\n'))
        z.writestr(top + 'HUONG_DAN_SU_DUNG.html', GUIDE.format(ver=ver, day=day, so_phieu=so_phieu, built=built))
        z.write(os.path.join(ROOT, 'Form_nhap_XLDV_Fiber.xlsx'), top + 'Form_nhap_XLDV_Fiber.xlsx')
        z.writestr(top + 'PHIEN_BAN.txt', info)
    print('Đã tạo', zpath, '(%.1f MB)' % (os.path.getsize(zpath) / 1048576))
    print('Trang', html_name, '%.1f MB' % (len(page_b) / 1048576), 'SHA-256', sha)


if __name__ == '__main__':
    main()
