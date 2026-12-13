#!/usr/bin/env python3
"""Gộp file xuất OneBSS (XLDV Fiber) vào du-lieu/tong-hop.json.gz.

Cách dùng:
    python3 cong-cu/gop_onebss.py <file_OneBSS.xlsx> <ngay_du_lieu dd/mm/yyyy> [--nhan "T12 01-13/12"]

Ngày dữ liệu là ngày sau ngày cuối có số liệu (file 01-13/12 thì ngày dữ liệu 14/12/2026).

Quy tắc:
- Ánh xạ cột OneBSS sang 14 cột của bộ dữ liệu chung (xem COLS bên dưới).
- Ẩn danh: bỏ MA_TB, NOIDUNG_BH, DONVI_XL_CUOI, phần ghi chú tự do trong NGUYENHAN_SUA
  (chỉ giữ tên nguyên nhân chuẩn), các cột lọc nội bộ của OneBSS.
- Mã tỉnh: cột "Đơn vị" theo 63 tỉnh cũ, quy về 34 tỉnh/thành từ 01/7/2025.
- Lọc trùng theo ID báo hỏng: cùng ID và cùng Ngày báo hỏng là cùng phiếu, giữ bản đã hoàn thành
  có Ngày hoàn thành muộn nhất (bằng nhau thì bản từ file mới hơn).
  ID báo hỏng là số thứ tự riêng của từng tỉnh nên hai tỉnh có thể trùng số: cùng ID nhưng khác
  Ngày báo hỏng là hai phiếu khác nhau, phiếu mới được ghi ID dạng "<ID>_<Mã tỉnh>".
- Nhóm nguyên nhân để trống trong OneBSS (nguồn IPCC) được suy ra từ mã nguyên nhân.
"""
import argparse
import collections
import datetime as dt
import gzip
import json
import os
import re
import sys
import time

import openpyxl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'du-lieu', 'tong-hop.json.gz')
TZ = dt.timezone(dt.timedelta(hours=7))

# 63 tỉnh cũ -> mã 34 tỉnh/thành (Nghị quyết 202/2025/QH15, hiệu lực 01/7/2025)
OLD_TO_NEW = {
    'Hà Nội': 'HNI', 'TP Hồ Chí Minh': 'HCM', 'TP.HCM': 'HCM', 'TP. Hồ Chí Minh': 'HCM', 'Bình Dương': 'HCM', 'Bà Rịa - Vũng Tàu': 'HCM',
    'Hải Phòng': 'HPG', 'Hải Dương': 'HPG', 'Đà Nẵng': 'DNG', 'Quảng Nam': 'DNG',
    'Cần Thơ': 'CTO', 'Sóc Trăng': 'CTO', 'Hậu Giang': 'CTO', 'Thừa Thiên Huế': 'HUE',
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

# Hạng KH -> ID phân loại khách hàng đại diện (mã phổ biến nhất của nhóm trong dữ liệu cũ).
# Dashboard chỉ dùng nhóm (CA/CB/DA/DB/DC) để tính ngưỡng SLA.
HANG_TO_PID = {'CA': '9', 'CB': '15', 'DA': '1', 'DB': '4', 'DC': '8'}

HEADERS = ['Trạng Thái', 'Dịch vụ', 'Mã tỉnh', 'ID báo hỏng', 'Mã báo hỏng', 'Trạng thái báo hỏng',
           'Ngày báo hỏng', 'Ngày hoàn thành', 'Hẹn sửa từ', 'Hẹn sửa đến', 'Tổng thời gian',
           'Nhóm nguyên nhân', 'Nguyên nhân', 'ID phân loại khách hàng']
CAUSE_RE = re.compile(r'^\s*\[(\d+)\]\s*(.*)$', re.S)


def fmt(d):
    return d.strftime('%d/%m/%Y %H:%M:%S') if d else ''


def parse_vn(s):
    return dt.datetime.strptime(s, '%d/%m/%Y %H:%M:%S') if s else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('xlsx')
    ap.add_argument('ngay_du_lieu')
    ap.add_argument('--nhan', default='OneBSS')
    ap.add_argument('--ra', default=DATA)
    a = ap.parse_args()
    data_date = dt.datetime.strptime(a.ngay_du_lieu, '%d/%m/%Y').replace(tzinfo=TZ)
    data_ms = int(data_date.timestamp() * 1000)

    base = json.load(gzip.open(DATA, 'rt', encoding='utf-8'))
    assert base['aoa'][0] == HEADERS, 'Cột của bộ dữ liệu chung đã đổi'
    old = base['aoa'][1:]
    src = base['src']
    known_groups = {r[11] for r in old if r[11]}
    known_causes = {r[12] for r in old if r[12]}
    name_group = collections.defaultdict(collections.Counter)
    for r in old:
        if r[12] and r[11]:
            name_group[r[12]][r[11]] += 1

    ws = openpyxl.load_workbook(a.xlsx, read_only=True).worksheets[0]
    it = ws.iter_rows(values_only=True)
    h = list(next(it))
    ix = {c: i for i, c in enumerate(h)}
    need = ['BAOHONG_ID', 'Đơn vị', 'Dịch vụ', 'TRANGTHAI_BH', 'Ngày báo hỏng', 'Ngày hoàn thành',
            'Hẹn sửa đến', 'Hạng KH', 'NHOM_NN', 'NGUYENHAN_SUA']
    miss = [c for c in need if c not in ix]
    if miss:
        sys.exit('Thiếu cột: ' + ', '.join(miss))
    raw = [r for r in it if r[ix['BAOHONG_ID']] not in (None, '')]

    # Mã nguyên nhân -> tên chuẩn, nhóm (từ các dòng có NHOM_NN đơn)
    code_group = collections.defaultdict(collections.Counter)
    parsed = []
    for r in raw:
        m = CAUSE_RE.match(str(r[ix['NGUYENHAN_SUA']] or ''))
        code = name = ''
        if m:
            code, rest = m.group(1), m.group(2)
            cands = [k for k in known_causes if rest.startswith(k)]
            name = max(cands, key=len) if cands else rest.split(' - ')[0].strip()
        nhom = str(r[ix['NHOM_NN']] or '').strip()
        if code and nhom in known_groups:
            code_group[code][nhom] += 1
        parsed.append((code, name, nhom))

    stat = collections.Counter()
    new_rows = []
    for r, (code, name, nhom) in zip(raw, parsed):
        dv = r[ix['Đơn vị']]
        prov = OLD_TO_NEW.get(dv)
        if not prov:
            sys.exit('Không ánh xạ được Đơn vị: %r' % dv)
        if nhom not in known_groups:
            g = ''
            if code and code_group.get(code):
                g = code_group[code].most_common(1)[0][0]
            elif name in name_group:
                g = name_group[name].most_common(1)[0][0]
            elif nhom:
                g = next((k for k in sorted(known_groups, key=len, reverse=True) if nhom.startswith(k)), '')
            stat['nhom_suy_ra' if g else 'nhom_trong'] += 1
            nhom = g
        bh, ht, hden = r[ix['Ngày báo hỏng']], r[ix['Ngày hoàn thành']], r[ix['Hẹn sửa đến']]
        tong = '%.2f' % ((ht - bh).total_seconds() / 3600) if ht else ''
        new_rows.append([
            'Hoàn thành' if ht else 'Tồn', 'FIBER', prov, str(r[ix['BAOHONG_ID']]).strip(), '',
            str(r[ix['TRANGTHAI_BH']] or ''), fmt(bh), fmt(ht), '', fmt(hden), tong,
            nhom, name, HANG_TO_PID.get(str(r[ix['Hạng KH']] or '').strip(), ''),
        ])

    # Lọc trùng
    rows = [list(x) for x in old]
    srcs = list(src)
    by_id = {}
    for i, x in enumerate(rows):
        by_id.setdefault(x[3], []).append(i)

    def better(n, o):
        nh, oh = parse_vn(n[7]), parse_vn(o[7])
        if nh and not oh:
            return True
        if oh and not nh:
            return False
        if nh and oh:
            return nh >= oh   # bằng nhau: file mới hơn thắng
        return True

    for x in new_rows:
        rid = x[3]
        same = [i for i in by_id.get(rid, []) + by_id.get(rid + '_' + x[2], []) if rows[i][6] == x[6]]
        if same:
            i = same[0]
            x[3] = rows[i][3]
            if better(x, rows[i]):
                rows[i], srcs[i] = x, data_ms
                stat['thay_ban_cu'] += 1
            else:
                stat['giu_ban_cu'] += 1
            continue
        if rid in by_id:
            x[3] = rid + '_' + x[2]
            stat['doi_id_trung_tinh_khac'] += 1
            if x[3] in by_id:
                sys.exit('ID trùng sau khi thêm mã tỉnh: ' + x[3])
        by_id.setdefault(x[3], []).append(len(rows))
        rows.append(x)
        srcs.append(data_ms)
        stat['them_moi'] += 1

    ids = [x[3] for x in rows]
    assert len(ids) == len(set(ids)), 'Còn ID trùng'
    assert all(x[2] in CODES34 for x in rows)

    files = base['files'] + [{'id': 'onebss-' + data_date.strftime('%Y%m%d'), 'name': 'OneBSS %s (lọc trùng, ẩn danh)' % a.nhan,
                              'dataDate': data_ms, 'uploadedAt': int(time.time() * 1000)}]
    out = dict(base)
    out.update({
        'fileName': 'Dữ liệu XLDV Fiber T9–T%d/2026 (đã lọc trùng)' % (data_date - dt.timedelta(days=1)).month,
        'aoa': [HEADERS] + rows, 'dd': [], 'src': srcs, 'files': files, 'dataDate': max(base['dataDate'], data_ms),
    })
    with gzip.open(a.ra, 'wt', encoding='utf-8', compresslevel=9) as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
    print('Dòng OneBSS:', len(raw))
    print('Kết quả:', dict(stat))
    print('Tổng phiếu:', len(rows))


if __name__ == '__main__':
    main()
