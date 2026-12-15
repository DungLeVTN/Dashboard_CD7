#!/usr/bin/env python3
"""Gộp file xuất OneBSS (XLDV Fiber) vào du-lieu/tong-hop.json.gz.

Cách dùng:
    python3 cong-cu/gop_onebss.py --ngay-du-lieu 14/12/2026 --rieng <thu_muc_rieng> file1.xlsx [file2.xlsx ...]
    python3 cong-cu/gop_onebss.py --ngay-du-lieu 14/12/2026 --rieng <thu_muc_rieng> --onu <XXX_BaoCaoChiTietOnu_*.xlsx ...>

- Quy tắc cố định DATA_FROM: chỉ giữ phiếu có Ngày báo hỏng từ 01/01/2026; phiếu báo hỏng trước đó bị loại khỏi
  tệp dữ liệu (dashboard cũng loại khi nạp, xem DATA_FROM trong index.html).
- --onu: file BaoCaoChiTietOnu từng tỉnh (Tỉnh/TP, Tên thuê bao, Loại Onu). Cập nhật bảng tra
  thuê bao -> chủng loại thiết bị đầu cuối trong thư mục riêng (khóa là mã băm, không có mã thuê bao) và tệp tổng hợp
  công khai du-lieu/chung-loai-onu.json (chỉ số lượng ONU theo tỉnh, chủng loại). Mọi phiếu có mã thuê bao được
  ghi cột "Chủng loại thiết bị đầu cuối" theo bảng tra, kể cả phiếu mới ở các lần gộp sau.

- Ngày dữ liệu: ngày chốt số liệu (00:00). File có số liệu đến sáng 14/12 vẫn đặt 14/12 để tháng 12
  tính trọn ngày đến 13/12; phiếu báo hỏng sau mốc này vẫn được lưu (dùng cho cảnh báo sắp đến hạn).
- Thư mục riêng (--rieng): KHÔNG nằm trong repo công khai. Lưu khóa bí mật và mã băm thuê bao theo
  từng phiếu để tính báo hỏng lặp ở các lần gộp sau. Repo chỉ nhận ID phiếu trước, không nhận mã thuê bao.
- Nhận hai dạng file:
  A. Một sheet có cột BAOHONG_ID, Đơn vị, MA_TB, Ngày báo hỏng, NHOM_NN, NGUYENHAN_SUA… (bản tổng hợp tháng).
  B. "Báo cáo OneBSS" nhiều sheet: "Bc vùng" (phiếu hoàn thành), "18001166", "IPCC" (phiếu tiếp nhận).
  Các file/sheet được xử lý theo thứ tự đưa vào; bản sau thắng khi bằng nhau.

Quy tắc:
- Ẩn danh: bỏ mã/tên thuê bao, hợp đồng, địa chỉ, điện thoại, nội dung báo hỏng, tên/mã nhân viên, đơn vị
  xử lý, phần ghi chú tự do trong nguyên nhân (chỉ giữ tên nguyên nhân chuẩn).
- Mã tỉnh: 63 tỉnh cũ quy về 34 tỉnh/thành từ 01/7/2025.
- Lọc trùng: cùng ID báo hỏng và cùng Ngày báo hỏng là cùng phiếu, giữ bản đã hoàn thành có Ngày hoàn thành
  muộn nhất (bằng nhau thì bản sau). ID là số thứ tự riêng của từng tỉnh cũ nên có thể trùng: cùng ID khác
  Ngày báo hỏng là phiếu khác, ghi ID dạng "<ID>_<Mã tỉnh>" (thêm số nếu vẫn trùng).
- Nhóm nguyên nhân để trống được suy ra từ mã/tên nguyên nhân.
- Đối chiếu ghi chú: phần ghi chú sau tên nguyên nhân ("[mã] Tên - | ngày: ghi chú") được đối chiếu với nguyên nhân
  bằng cong-cu/doi_chieu_ghi_chu.py; chỉ ghi kết quả vào cột "Đối chiếu ghi chú", không ghi nội dung ghi chú.
- Báo hỏng lặp: phiếu báo hỏng trong vòng 7 ngày (168 giờ) sau khi một phiếu khác của cùng thuê bao (cùng tỉnh)
  hoàn thành.
  Cột "Báo hỏng lặp (ID phiếu trước)" ghi ID phiếu hoàn thành gần nhất đó.
"""
import argparse
import collections
import datetime as dt
import gzip
import hashlib
import hmac
import json
import os
import re
import secrets
import sys
import time

import openpyxl

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from doi_chieu_ghi_chu import DC_COL, classify, note_of_cause  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'du-lieu', 'tong-hop.json.gz')
TZ = dt.timezone(dt.timedelta(hours=7))
REPEAT_HOURS = 7 * 24
DATA_FROM = dt.datetime(2026, 1, 1)   # quy tắc cố định: chỉ tính phiếu báo hỏng từ 01/01/2026
ONU_PUBLIC = os.path.join(ROOT, 'du-lieu', 'chung-loai-onu.json')

OLD_TO_NEW = {
    'Hà Nội': 'HNI', 'TP Hồ Chí Minh': 'HCM', 'TP.HCM': 'HCM', 'TP. Hồ Chí Minh': 'HCM', 'Bình Dương': 'HCM', 'Bà Rịa - Vũng Tàu': 'HCM',
    'Hải Phòng': 'HPG', 'Hải Dương': 'HPG', 'Đà Nẵng': 'DNG', 'Quảng Nam': 'DNG',
    'Cần Thơ': 'CTO', 'Sóc Trăng': 'CTO', 'Hậu Giang': 'CTO', 'Thừa Thiên Huế': 'HUE', 'Huế': 'HUE',
    'Lai Châu': 'LCU', 'Điện Biên': 'DBN', 'Sơn La': 'SLA', 'Lạng Sơn': 'LSN', 'Quảng Ninh': 'QNH',
    'Thanh Hoá': 'THA', 'Thanh Hóa': 'THA', 'Nghệ An': 'NAN', 'Hà Tĩnh': 'HTH', 'Cao Bằng': 'CBG',
    'Tuyên Quang': 'TQG', 'Hà Giang': 'TQG', 'Lào Cai': 'LCI', 'Yên Bái': 'LCI',
    'Thái Nguyên': 'TNN', 'Bắc Kạn': 'TNN', 'Phú Thọ': 'PTO', 'Vĩnh Phúc': 'PTO', 'Hòa Bình': 'PTO', 'Hoà Bình': 'PTO',
    'Bắc Ninh': 'BNH', 'Bắc Giang': 'BNH', 'Hưng Yên': 'HYN', 'Thái Bình': 'HYN',
    'Ninh Bình': 'NBH', 'Hà Nam': 'NBH', 'Nam Định': 'NBH', 'Quảng Trị': 'QTI', 'Quảng Bình': 'QTI',
    'Quảng Ngãi': 'QNI', 'Kon Tum': 'QNI', 'Gia Lai': 'GLI', 'Bình Định': 'GLI',
    'Khánh Hoà': 'KHA', 'Khánh Hòa': 'KHA', 'Ninh Thuận': 'KHA',
    'Lâm Đồng': 'LDG', 'Đắk Nông': 'LDG', 'Bình Thuận': 'LDG', 'Đắk Lắk': 'DLK', 'Phú Yên': 'DLK',
    'Đồng Nai': 'DNI', 'Bình Phước': 'DNI', 'Tây Ninh': 'TNH', 'Long An': 'TNH',
    'Vĩnh Long': 'VLG', 'Bến Tre': 'VLG', 'Trà Vinh': 'VLG', 'Đồng Tháp': 'DTP', 'Tiền Giang': 'DTP',
    'Cà Mau': 'CMU', 'Bạc Liêu': 'CMU', 'An Giang': 'AGG', 'Kiên Giang': 'AGG',
}
CODES34 = set(OLD_TO_NEW.values())
assert len(CODES34) == 34

# Nhóm KH -> ID phân loại đại diện; mã con (CB3...) -> ID theo bảng PMAP của dashboard
HANG_TO_PID = {'CA': '9', 'CB': '15', 'DA': '1', 'DB': '4', 'DC': '8'}
SUB_TO_PID = {'DA1': '1', 'DA2': '2', 'DA3': '3', 'DB1': '4', 'DB2': '6', 'DB3': '7', 'DC2': '8', 'CA1': '9', 'CA2': '10',
              'CA3': '11', 'CA4': '12', 'CB1': '13', 'CB2': '14', 'CB3': '15', 'CB4': '16', 'DC1': '17'}

BASE_HEADERS = ['Trạng Thái', 'Dịch vụ', 'Mã tỉnh', 'ID báo hỏng', 'Mã báo hỏng', 'Trạng thái báo hỏng',
                'Ngày báo hỏng', 'Ngày hoàn thành', 'Hẹn sửa từ', 'Hẹn sửa đến', 'Tổng thời gian',
                'Nhóm nguyên nhân', 'Nguyên nhân', 'ID phân loại khách hàng']
LAP_COL = 'Báo hỏng lặp (ID phiếu trước)'
LOAI_COL = 'Chủng loại thiết bị đầu cuối'
HEADERS = BASE_HEADERS + [LAP_COL, LOAI_COL, DC_COL]
CAUSE_RE = re.compile(r'^\s*\[(\d+)\]\s*(.*)$', re.S)
FMT = '%d/%m/%Y %H:%M:%S'


def fmt(d):
    return d.strftime(FMT) if d else ''


def pdate(v):
    """datetime hoặc chuỗi 'dd/mm/yyyy HH:MM:SS' / 'yyyy-mm-dd HH:MM:SS'; 'None' và rỗng -> None."""
    if v is None:
        return None
    if isinstance(v, dt.datetime):
        return v
    if isinstance(v, dt.date):
        return dt.datetime(v.year, v.month, v.day)
    s = str(v).strip()
    if not s or s == 'None':
        return None
    for f in (FMT, '%Y-%m-%d %H:%M:%S', '%d/%m/%Y %H:%M', '%d/%m/%Y', '%Y-%m-%d'):
        try:
            return dt.datetime.strptime(s, f)
        except ValueError:
            pass
    raise ValueError('Ngày sai định dạng: %r' % s)


def clean(v):
    s = '' if v is None else str(v).strip()
    return '' if s == 'None' else s


class Causes:
    """Chuẩn hóa nguyên nhân và suy ra nhóm nguyên nhân."""

    def __init__(self, old_rows):
        self.groups = {r[11] for r in old_rows if r[11]}
        self.names = {r[12] for r in old_rows if r[12]}
        self.name_group = collections.defaultdict(collections.Counter)
        for r in old_rows:
            if r[12] and r[11]:
                self.name_group[r[12]][r[11]] += 1
        self.code_group = collections.defaultdict(collections.Counter)

    def parse(self, text):
        """'[595] Tên - ghi chú' -> (mã, tên chuẩn)."""
        m = CAUSE_RE.match(clean(text))
        if not m:
            # Bản lọc trùng lấy dòng "Bc vùng" ghi tên nguyên nhân không kèm [mã]: vẫn giữ tên nguyên nhân
            t = clean(text)
            return '', ('' if t.startswith('-') else t.split(' - ')[0].strip())   # "- ghi chú": không có nguyên nhân
        code, rest = m.group(1), m.group(2)
        cands = [k for k in self.names if rest.startswith(k)]
        return code, (max(cands, key=len) if cands else rest.split(' - ')[0].strip())

    def learn(self, code, name, nhom):
        if nhom in self.groups:
            if code:
                self.code_group[code][nhom] += 1
            if name:
                self.name_group[name][nhom] += 1

    def group(self, code, name, nhom):
        if nhom in self.groups:
            return nhom, False
        if code and self.code_group.get(code):
            return self.code_group[code].most_common(1)[0][0], True
        if name in self.name_group:
            return self.name_group[name].most_common(1)[0][0], True
        if nhom:
            g = next((k for k in sorted(self.groups, key=len, reverse=True) if nhom.startswith(k)), '')
            return g, bool(g)
        return '', False


def prov_of(name):
    p = OLD_TO_NEW.get(clean(name))
    if not p:
        sys.exit('Không ánh xạ được tỉnh: %r' % name)
    return p


# Tên cột khác nhau giữa các bản xuất: đưa về tên chuẩn
HDR_ALIAS = {'ID báo hỏng (BAOHONG_ID)': 'BAOHONG_ID', 'ID báo hỏng': 'BAOHONG_ID', 'BAOHONG ID': 'BAOHONG_ID',
              'Mã thuê bao (MA_TB)': 'MA_TB', 'Trạng thái báo hỏng': 'TRANGTHAI_BH'}
# Dịch vụ không thuộc XLDV Fiber (bản lọc trùng có cột Dịch vụ): loại
NON_FIBER = {'DTCD', 'MYTV', 'IMS'}


def read_sheets(path):
    try:
        from python_calamine import CalamineWorkbook
        wb = CalamineWorkbook.from_path(path)
        for name in wb.sheet_names:
            data = wb.get_sheet_by_name(name).to_python()
            if not data:
                continue
            h = [HDR_ALIAS.get(clean(x), clean(x)) for x in data[0]]
            yield name, h, [r for r in data[1:] if any(v not in (None, '') for v in r)]
        return
    except ImportError:
        pass
    wb = openpyxl.load_workbook(path, read_only=True)
    for ws in wb.worksheets:
        it = ws.iter_rows(values_only=True)
        try:
            h = [HDR_ALIAS.get(clean(x), clean(x)) for x in next(it)]
        except StopIteration:
            continue
        rows = [r for r in it if any(v is not None for v in r)]
        yield ws.title, h, rows


def records(path, causes):
    """Đọc một file, trả về danh sách bản ghi trung gian (dict)."""
    out = []
    for title, h, rows in read_sheets(path):
        ix = {c: i for i, c in enumerate(h)}

        def g(r, c):
            return r[ix[c]] if c in ix and ix[c] < len(r) else None
        if 'BAOHONG_ID' not in ix:
            continue
        if 'Đơn vị' in ix:
            kind = 'A'
        elif 'GIO_BH' in ix:
            kind = 'VUNG'
        elif 'TEN_PHANVUNG' in ix and 'NGAY_BH' in ix:
            kind = 'KENH'
        else:
            continue
        n0 = len(out)
        for r in rows:
            rid = clean(g(r, 'BAOHONG_ID'))
            if not rid:
                continue
            if kind == 'A':
                if clean(g(r, 'Dịch vụ')).upper() in NON_FIBER:
                    continue
                prov = prov_of(g(r, 'Đơn vị'))
                bh, ht, hden = pdate(g(r, 'Ngày báo hỏng')), pdate(g(r, 'Ngày hoàn thành')), pdate(g(r, 'Hẹn sửa đến'))
                code, name = causes.parse(g(r, 'NGUYENHAN_SUA'))
                note = note_of_cause(g(r, 'NGUYENHAN_SUA')) if 'NGUYENHAN_SUA' in ix else None
                nhom = clean(g(r, 'NHOM_NN'))
                hk = clean(g(r, 'Hạng KH'))
                pid = HANG_TO_PID.get(hk) or SUB_TO_PID.get(hk) or HANG_TO_PID.get(hk[:2], '')
                tt = clean(g(r, 'TRANGTHAI_BH'))
                sub = clean(g(r, 'MA_TB'))
            elif kind == 'VUNG':
                prov = prov_of(g(r, 'TEN_PHANVUNG'))
                bh = pdate(clean(g(r, 'NGAY_BH')) + ' ' + clean(g(r, 'GIO_BH')))
                ht = pdate(clean(g(r, 'NGAY_HT')) + ' ' + clean(g(r, 'GIO_HT'))) if clean(g(r, 'NGAY_HT')) else None
                hden = pdate(g(r, 'THOIGIAN_KH_HEN'))
                code, name = '', clean(g(r, 'NGUYENNHAN'))
                note = None      # sheet Bc vùng không có ghi chú
                nhom = ''
                pl = clean(g(r, 'PLKH'))
                pid = SUB_TO_PID.get(pl) or HANG_TO_PID.get(pl[:2], '')
                tt = ''
                sub = clean(g(r, 'USER_NAME'))
            else:
                prov = prov_of(g(r, 'TEN_PHANVUNG'))
                bh, ht, hden = pdate(g(r, 'NGAY_BH')), pdate(g(r, 'NGAY_HT')), pdate(g(r, 'HENSUADEN'))
                code, name = causes.parse(g(r, 'NGUYENHAN_SUA'))
                note = note_of_cause(g(r, 'NGUYENHAN_SUA')) if 'NGUYENHAN_SUA' in ix else None
                nhom = clean(g(r, 'NHOM_NN'))
                pid = HANG_TO_PID.get(clean(g(r, 'PHANLOAI_KH')), '')
                tt = clean(g(r, 'TRANGTHAI_BH'))
                sub = clean(g(r, 'MA_TB'))
            if bh is None:
                continue
            causes.learn(code, name, nhom)
            out.append({'id': rid, 'prov': prov, 'bh': bh, 'ht': ht, 'hden': hden, 'code': code, 'name': name,
                        'nhom': nhom, 'pid': pid, 'tt': tt, 'sub': sub.lower(), 'note': note})
        print('  %s / %s (%s): %d dòng' % (os.path.basename(path), title, kind, len(out) - n0))
    return out


def to_row(x, causes, stat):
    nhom, inferred = causes.group(x['code'], x['name'], x['nhom'])
    if x['nhom'] not in causes.groups:
        stat['nhom_suy_ra' if inferred else 'nhom_trong'] += 1
    ht, bh = x['ht'], x['bh']
    return ['Hoàn thành' if ht else 'Tồn', 'FIBER', x['prov'], x['id'], '', x['tt'], fmt(bh), fmt(ht), '', fmt(x['hden']),
            '%.2f' % ((ht - bh).total_seconds() / 3600) if ht else '', nhom, x['name'], x['pid'], '', '',
            classify(nhom, x['name'], x['note'], bool(ht)) if x.get('note') is not None else '']


def prov_of_onu(name):
    s = re.sub(r'^(tỉnh|thành phố|tp\.?)\s+', '', clean(name), flags=re.I).strip().lower()
    for k, v in OLD_TO_NEW.items():
        k = k.lower()
        if k == s or k == 'tp ' + s:
            return v
    return None


def onu_rows(path):
    """(Tỉnh/TP, tên thuê bao, loại ONU) từ một file BaoCaoChiTietOnu."""
    try:
        import python_calamine as pc
        wb = pc.CalamineWorkbook.from_path(path)
        sheets = [wb.get_sheet_by_name(n).to_python(skip_empty_area=True) for n in wb.sheet_names]
    except ImportError:
        wb = openpyxl.load_workbook(path, read_only=True)
        sheets = []
        for ws in wb.worksheets:
            ws.reset_dimensions()
            sheets.append(list(ws.iter_rows(values_only=True)))
    for rows in sheets:
        if not rows:
            continue
        h = [clean(x) for x in rows[0]]
        if 'Loại Onu' not in h:
            continue
        ix = {c: i for i, c in enumerate(h)}
        for r in rows[1:]:
            def g(c):
                return clean(r[ix[c]]) if c in ix and ix[c] < len(r) else ''
            sub = g('Tên thuê bao')     # dòng không có tên thuê bao (chỉ có Slid) thì bỏ qua
            if sub and g('Loại Onu'):
                yield g('Tỉnh/TP'), sub.lower(), g('Loại Onu')


def load_private(folder):
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, 'thue-bao-theo-phieu.json.gz')
    if os.path.exists(path):
        d = json.load(gzip.open(path, 'rt', encoding='utf-8'))
    else:
        d = {'secret': secrets.token_hex(32), 'sub': {}}
    return path, d


def ghi_phien_ban(ra, data_ms, n):
    """du-lieu/phien-ban.json cạnh tệp tổng: trang so với bản quản trị viên đăng trên web và dùng bản mới hơn."""
    path = os.path.join(os.path.dirname(os.path.abspath(ra)), 'phien-ban.json')
    with open(path, 'w', encoding='utf-8') as f:
        json.dump({'dataDate': data_ms, 'updatedAt': int(time.time() * 1000), 'so_phieu': n,
                   'ghi_chu': 'Tạo bởi cong-cu/gop_onebss.py cùng lúc với tong-hop.json.gz'}, f, ensure_ascii=False, indent=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('files', nargs='*')
    ap.add_argument('--onu', nargs='*', default=[], help='File BaoCaoChiTietOnu từng tỉnh')
    ap.add_argument('--ngay-du-lieu', required=True, help='dd/mm/yyyy')
    ap.add_argument('--rieng', required=True, help='Thư mục riêng (ngoài repo) giữ mã băm thuê bao')
    ap.add_argument('--nhan', default='')
    ap.add_argument('--vao', default=DATA)
    ap.add_argument('--ra', default=DATA)
    ap.add_argument('--kpsc', nargs='*', default=[], help='File KPSC (cột thuebao_id) để bổ sung khóa thuê bao cho phiếu cũ')
    a = ap.parse_args()
    data_ms = int(dt.datetime.strptime(a.ngay_du_lieu, '%d/%m/%Y').replace(tzinfo=TZ).timestamp() * 1000)

    base = json.load(gzip.open(a.vao, 'rt', encoding='utf-8'))
    assert base['aoa'][0][:len(BASE_HEADERS)] == BASE_HEADERS, 'Cột của bộ dữ liệu chung đã đổi'
    old_n = len(base['aoa']) - 1
    keep = [i for i, r in enumerate(base['aoa'][1:]) if r[6] and pdate(r[6]) >= DATA_FROM]
    old_h = base['aoa'][0]
    dci = old_h.index(DC_COL) if DC_COL in old_h else None

    def old_dc(r):
        return r[dci] if dci is not None and dci < len(r) else ''
    rows = [list(base['aoa'][1 + i][:len(BASE_HEADERS)]) + ['', '', old_dc(base['aoa'][1 + i])] for i in keep]
    srcs = [base['src'][i] for i in keep]
    if old_n - len(rows):
        print('Loại phiếu báo hỏng trước 01/01/2026 (hoặc thiếu ngày báo hỏng):', old_n - len(rows))
    causes = Causes(rows)
    priv_path, priv = load_private(a.rieng)
    key = priv['secret'].encode()

    def hsub(s):
        return hmac.new(key, s.encode(), hashlib.sha256).hexdigest()[:20]
    subs = priv['sub']

    if a.kpsc:
        by = {(r[3].split('_')[0], r[6]): r[3] for r in rows}
        n = 0
        for f in a.kpsc:
            ws = openpyxl.load_workbook(f, read_only=True).worksheets[0]
            it = ws.iter_rows(values_only=True)
            ix = {c: i for i, c in enumerate(next(it))}
            for r in it:
                rid = by.get((clean(r[ix['baohong_id']]), clean(r[ix['ngay_bh']])))
                tb = clean(r[ix['thuebao_id']])
                if rid and tb and rid not in subs:
                    # thuebao_id là số riêng của từng tỉnh: gắn mã tỉnh để không nhầm thuê bao khác tỉnh
                    subs[rid] = hsub('kpsc:' + clean(r[ix['matinh']]) + ':' + tb)
                    n += 1
        print('Khóa thuê bao từ KPSC:', n)

    recs = []
    for f in a.files:
        recs += records(f, causes)

    stat = collections.Counter()
    index, used = {}, set()
    for i, r in enumerate(rows):
        index[(r[3].split('_')[0], r[6])] = i
        used.add(r[3])

    def better(n, o):
        nh, oh = pdate(n[7]), pdate(o[7])
        if nh and oh:
            return nh >= oh
        return bool(nh) or not oh

    for x in recs:
        if x['bh'] < DATA_FROM:
            stat['loai_bao_hong_truoc_2026'] += 1
            continue
        row = to_row(x, causes, stat)
        k = (x['id'], row[6])
        if k in index:
            i = index[k]
            row[3] = rows[i][3]
            if x.get('note') is None and not row[-1]:
                row[-1] = rows[i][-1]   # nguồn không có ghi chú (Bc vùng): giữ kết quả đối chiếu cũ
            if better(row, rows[i]):
                rows[i], srcs[i] = row, data_ms
                stat['cap_nhat'] += 1
            else:
                stat['giu_ban_cu'] += 1
        else:
            if x['id'] in used:
                cand, n = x['id'] + '_' + x['prov'], 2
                while cand in used:
                    cand, n = '%s_%s%d' % (x['id'], x['prov'], n), n + 1
                row[3] = cand
                stat['doi_id_trung_so'] += 1
            used.add(row[3])
            index[k] = len(rows)
            rows.append(row)
            srcs.append(data_ms)
            stat['them_moi'] += 1
        if x['sub']:
            subs[row[3]] = hsub(x['prov'] + ':' + x['sub'])

    ids = [r[3] for r in rows]
    assert len(ids) == len(set(ids)), 'Còn ID trùng'
    assert all(r[2] in CODES34 for r in rows)

    # Báo hỏng lặp: trong 7 ngày sau khi phiếu khác của cùng thuê bao hoàn thành
    pos = {r[3]: i for i, r in enumerate(rows)}
    by_sub = collections.defaultdict(list)
    for rid, h in subs.items():
        if rid in pos:
            by_sub[h].append(pos[rid])
    nlap = 0
    for lst in by_sub.values():
        if len(lst) < 2:
            continue
        t = [(pdate(rows[i][6]), pdate(rows[i][7]), i) for i in lst]
        for bh, _, i in t:
            best = None
            for _, ht2, j in t:
                if j == i or ht2 is None or ht2 > bh:
                    continue
                if (bh - ht2).total_seconds() <= REPEAT_HOURS * 3600 and (best is None or ht2 > best[0]):
                    best = (ht2, j)
            if best:
                rows[i][HEADERS.index(LAP_COL)] = rows[best[1]][3]
                nlap += 1
    stat['bao_hong_lap_7_ngay'] = nlap

    # Chủng loại thiết bị đầu cuối theo thuê bao
    onu_path = os.path.join(a.rieng, 'chung-loai-theo-thue-bao.json.gz')
    onu = json.load(gzip.open(onu_path, 'rt', encoding='utf-8')) if os.path.exists(onu_path) else {'map': {}, 'nguon': {}}
    if a.onu:
        pub = json.load(open(ONU_PUBLIC, encoding='utf-8')) if os.path.exists(ONU_PUBLIC) else {'tinh': {}, 'nguon': {}}
        for f in a.onu:
            cnt, provs, m = collections.Counter(), collections.Counter(), {}
            for tinh, sub, loai in onu_rows(f):
                pv = prov_of_onu(tinh)
                if not pv:
                    continue
                provs[pv] += 1
                m[hsub(pv + ':' + sub)] = loai
                cnt[(pv, loai)] += 1
            if not provs:
                print('  Bỏ qua (không đọc được):', os.path.basename(f))
                continue
            pv = provs.most_common(1)[0][0]
            ngay = re.search(r'(20\d{6})', os.path.basename(f))
            ngay = dt.datetime.strptime(ngay.group(1), '%Y%m%d').strftime('%d/%m/%Y') if ngay else ''
            # một tỉnh = một file mới nhất: thay toàn bộ số liệu cũ của tỉnh đó
            pub['tinh'][pv] = {l: n for (p2, l), n in cnt.most_common() if p2 == pv}
            pub['nguon'][pv] = {'ngay': ngay, 'so_onu': provs[pv]}
            onu['map'].update(m)
            onu['nguon'][pv] = ngay
            print('  ONU %s: %d thuê bao (%s)' % (pv, provs[pv], ngay))
        pub['ghi_chu'] = 'Số ONU theo tỉnh và chủng loại từ BaoCaoChiTietOnu; chỉ số lượng, không có mã thuê bao.'
        with open(ONU_PUBLIC, 'w', encoding='utf-8') as f:
            json.dump(pub, f, ensure_ascii=False, indent=0, sort_keys=True)
        with gzip.open(onu_path, 'wt', encoding='utf-8') as f:
            json.dump(onu, f, separators=(',', ':'))
    li = HEADERS.index(LOAI_COL)
    nl = 0
    for rid, h in subs.items():
        i = pos.get(rid)
        if i is not None and onu['map'].get(h):
            rows[i][li] = onu['map'][h]
            nl += 1
    stat['co_chung_loai'] = nl

    files = base['files'] + ([] if not a.files else [{'id': 'onebss-%d' % int(time.time()),
                              'name': 'OneBSS %s (lọc trùng, ẩn danh)' % (a.nhan or ', '.join(os.path.basename(f) for f in a.files)),
                              'dataDate': data_ms, 'uploadedAt': int(time.time() * 1000)}])
    out = dict(base)
    last_month = (dt.datetime.fromtimestamp(data_ms / 1000, TZ) - dt.timedelta(days=1)).month
    out.update({'fileName': 'Dữ liệu XLDV Fiber T9–T%d/2026 (đã lọc trùng)' % last_month,
                'aoa': [HEADERS] + rows, 'dd': [], 'src': srcs, 'files': files, 'dataDate': max(base['dataDate'], data_ms)})
    with gzip.open(a.ra, 'wt', encoding='utf-8', compresslevel=9) as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
    ghi_phien_ban(a.ra, out['dataDate'], len(rows))
    priv['sub'] = {k: v for k, v in subs.items() if k in pos}
    with gzip.open(priv_path, 'wt', encoding='utf-8') as f:
        json.dump(priv, f, separators=(',', ':'))
    print('Kết quả:', dict(stat))
    print('Tổng phiếu:', len(rows), '· có khóa thuê bao:', len(priv['sub']))


if __name__ == '__main__':
    main()
