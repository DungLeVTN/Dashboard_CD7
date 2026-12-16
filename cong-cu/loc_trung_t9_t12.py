#!/usr/bin/env python3
"""Lọc trùng lại toàn bộ dữ liệu XLDV Fiber T9–T12/2026 theo "Prompt lọc trùng XLDV Fiber T9–T12" (quản lý tồn cuốn chiếu).

Cách dùng:
    python3 cong-cu/loc_trung_t9_t12.py --rieng <thu_muc_rieng> --excel <thu_muc_xuat> \
        --moc-t12 "16/12/2026 01:26:00" --ngay-du-lieu 16/12/2026 nguon1.xlsx nguon2.xlsx ...

Các nguồn đưa vào theo thứ tự thời gian (file sau mới hơn). Mỗi sheet tự nhận dạng theo tên cột:
  - FIBER : sheet "Chi tiết XLDV Tx" (Mã tỉnh, ID báo hỏng, ID thuê bao, Mã thuê bao…)
  - KPSC  : MATINH/matinh, BAOHONG_ID, MA_BH, THUEBAO_ID, NGAY_BH, NGAY_HT… (mã tỉnh cũ 63 tỉnh)
  - TONG  : bản OneBSS/lọc trùng một sheet (BAOHONG_ID, Đơn vị, MA_TB, Ngày báo hỏng…); dòng có "Nguồn giữ"
            là báo cáo vùng được coi là dòng báo cáo vùng
  - KENH  : sheet IPCC hoặc 18001166 (TEN_PHANVUNG, BAOHONG_ID, NGAY_BH, NGAY_HT…)
  - VUNG  : sheet báo cáo vùng (NGAY_BH + GIO_BH, NGAY_HT + GIO_HT, PLKH, NGUYENNHAN…)
  Sheet Tổng hợp, Nhật ký, Quy tắc bị bỏ qua (chỉ là bản sao đã xử lý).

Quy tắc chính (xem file Word):
  - Chỉ dịch vụ Fiber (băng rộng cố định); chỉ phiếu báo hỏng từ 01/01/2026.
  - Khóa: BAOHONG_ID. ID là số thứ tự riêng của từng tỉnh cũ nên có thể trùng giữa các tỉnh: cùng ID khác tỉnh mới,
    hoặc cùng tỉnh mới nhưng ngày báo hỏng cách nhau quá 3 ngày, là phiếu khác (ghi sheet Kiểm tra ID và mã).
  - Báo cáo vùng chỉ dùng bổ sung, đối soát (đặc biệt ngày hoàn thành). ID chỉ có ở báo cáo vùng không thêm vào tập chính.
  - Ngày HT: ưu tiên ngày HT của dòng đại diện (nguồn chính mới nhất có ngày HT hợp lệ); thiếu thì lấy báo cáo vùng,
    rồi KPSC, rồi các file XLDV lọc trùng. Ngày HT trước ngày báo hỏng bị loại. Lưu các giá trị mâu thuẫn.
  - Hạng KH theo QĐ 1263; chỉ tiêu CA 6h, CB 12h, DA 4h, DB 5h, DC 6h; có hẹn: hạn = hẹn + 2 giờ.
  - Cuốn chiếu T9 → T10 → T11 → T12, mốc chốt cuối tháng, T12 chốt theo --moc-t12.
Kết quả:
  - <excel>/XLDV_FIBER_T09_2026.xlsx … XLDV_FIBER_T12_2026_DEN_dd.mm.xlsx, TONG_HOP_XLDV_FIBER_T9_T12_2026.xlsx
    (có mã thuê bao: chỉ để trong thư mục riêng của dự án, KHÔNG đưa lên repo)
  - du-lieu/tong-hop.json.gz cho dashboard (đã ẩn danh) và cập nhật khóa thuê bao trong thư mục riêng.
"""
import argparse
import collections
import datetime as dt
import gzip
import hashlib
import hmac
import json
import os
import pickle
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gop_onebss as G  # noqa: E402

from python_calamine import CalamineWorkbook  # noqa: E402

DATA_FROM = G.DATA_FROM
NON_FIBER = {'DTCD', 'MYTV', 'IMS', 'MESH', 'TSL', 'CAM'}
SAME_TICKET_DAYS = 3
T12_START = dt.datetime(2026, 12, 1)
LIMIT_H = {'CA': 6, 'CB': 12, 'DA': 4, 'DB': 5, 'DC': 6}
HEN_H = 2
PID_TO_HANG = {k: v[:2] for k, v in {'1': 'DA1', '2': 'DA2', '3': 'DA3', '4': 'DB1', '6': 'DB2', '7': 'DB3', '8': 'DC2',
                                      '9': 'CA1', '10': 'CA2', '11': 'CA3', '12': 'CA4', '13': 'CB1', '14': 'CB2',
                                      '15': 'CB3', '16': 'CB4', '17': 'DC1'}.items()}
# Mã tỉnh cũ (63) -> mới (34), theo cột ma_tinh_moi của KPSC T10/T11; DLC (Đắk Lắk) -> DLK
OLD_CODE = {'AGG': 'AGG', 'VTU': 'HCM', 'BGG': 'BNH', 'BKN': 'TNN', 'BNH': 'BNH', 'BDH': 'GLI', 'BTE': 'VLG', 'BDG': 'HCM',
            'BPC': 'DNI', 'BTN': 'LDG', 'BLU': 'CMU', 'CBG': 'CBG', 'CTO': 'CTO', 'CMU': 'CMU', 'DNG': 'DNG', 'DLC': 'DLK',
            'DLK': 'DLK', 'DNI': 'DNI', 'DTP': 'DTP', 'GLI': 'GLI', 'HGG': 'TQG', 'HNI': 'HNI', 'DBN': 'DBN', 'HTH': 'HTH',
            'HYN': 'HYN', 'HNM': 'NBH', 'HPG': 'HPG', 'HDG': 'HPG', 'HCM': 'HCM', 'KHA': 'KHA', 'KGG': 'AGG', 'KTM': 'QNI',
            'LCU': 'LCU', 'LSN': 'LSN', 'LCI': 'LCI', 'LDG': 'LDG', 'LAN': 'TNH', 'NDH': 'NBH', 'NAN': 'NAN', 'NBH': 'NBH',
            'NTN': 'KHA', 'PYN': 'DLK', 'QBH': 'QTI', 'QNM': 'DNG', 'QNI': 'QNI', 'QNH': 'QNH', 'QTI': 'QTI', 'STG': 'CTO',
            'SLA': 'SLA', 'TNH': 'TNH', 'TBH': 'HYN', 'THA': 'THA', 'HUE': 'HUE', 'TGG': 'DTP', 'TVH': 'VLG', 'TQG': 'TQG',
            'VLG': 'VLG', 'VPC': 'PTO', 'PTO': 'PTO', 'YBI': 'LCI', 'TNN': 'TNN', 'DNO': 'LDG', 'HBH': 'PTO', 'HGI': 'CTO'}
assert set(OLD_CODE.values()) == G.CODES34
PROV_NAME = {}

SRC_LABEL = {'FIBER': 'Fiber T9.10.11', 'KPSC': 'KPSC', 'TONG': 'XLDV lọc trùng', 'IPCC': 'IPCC', '1166': '18001166',
             'VUNG': 'Báo cáo vùng'}


def clean(v):
    if v is None:
        return ''
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    s = str(v).strip()
    return '' if s in ('None', 'nan') else s


def pdate(v):
    if v is None or v == '':
        return None
    if isinstance(v, dt.datetime):
        return v.replace(microsecond=0)
    if isinstance(v, dt.date):
        return dt.datetime(v.year, v.month, v.day)
    if isinstance(v, float):
        return dt.datetime(1899, 12, 30) + dt.timedelta(days=v)
    s = str(v).strip()
    if not s or s == 'None':
        return None
    for f in ('%d/%m/%Y %H:%M:%S', '%Y-%m-%d %H:%M:%S', '%d/%m/%Y %H:%M', '%d/%m/%Y', '%Y-%m-%d'):
        try:
            return dt.datetime.strptime(s, f)
        except ValueError:
            pass
    return None


CAUSE_RE = re.compile(r'^\s*\[(\d+)\]\s*(.*)$', re.S)


def cause_name(text):
    """'[595] Tên - | ghi chú' -> tên nguyên nhân (bỏ phần ghi chú tự do)."""
    s = clean(text)
    m = CAUSE_RE.match(s)
    if m:
        s = m.group(2)
    s = s.split(' - ')[0].strip(' -|')
    return s


def hang_from(pid='', sub='', loai='', cn=''):
    pid, sub, loai, cn = clean(pid), clean(sub).upper(), clean(loai).upper(), clean(cn).upper()
    if pid in PID_TO_HANG:
        return PID_TO_HANG[pid], pid, 'ID phân loại'
    if sub[:2] in LIMIT_H:
        p = G.SUB_TO_PID.get(sub) or G.HANG_TO_PID[sub[:2]]
        return sub[:2], p, 'Hạng OneBSS'
    if loai in ('L01', 'L11', 'L21'):
        return 'CA', G.HANG_TO_PID['CA'], 'Loại KH ' + loai
    if cn in ('CN', 'CÁ NHÂN', 'VIP') or cn.startswith('C') and 'NH' in cn:
        return 'CB', G.HANG_TO_PID['CB'], 'Cá nhân khác'
    if cn in ('DN', 'DOANH NGHIỆP') or cn.startswith('DOANH'):
        return 'DC', G.HANG_TO_PID['DC'], 'Doanh nghiệp'
    return '', '', ''


# ---------------------------------------------------------------- đọc nguồn
def read_book(path):
    wb = CalamineWorkbook.from_path(path)
    for name in wb.sheet_names:
        if re.search(r'tổng hợp|nhật ký|quy tắc|sheet2|sheet3', name, re.I):
            continue
        data = wb.get_sheet_by_name(name).to_python()
        if len(data) < 2:
            continue
        yield name, [clean(x) for x in data[0]], data[1:]


def load_sources(files):
    """Trả về danh sách bản ghi (dict). order = thứ tự file; role = main/vung."""
    recs, log = [], []
    for order, path in enumerate(files):
        base = os.path.basename(path)
        for sheet, h, rows in read_book(path):
            H = h if ('Mã tỉnh' in h and 'ID báo hỏng' in h) else [G.HDR_ALIAS.get(c, c) for c in h]
            up = [c.upper() for c in H]
            ix = {c: i for i, c in enumerate(H)}
            ixu = {c: i for i, c in enumerate(up)}
            if 'Mã tỉnh' in ix and 'ID báo hỏng' in ix:
                kind = 'FIBER'
            elif 'MATINH' in ixu and 'BAOHONG_ID' in ixu:
                kind = 'KPSC'
            elif 'BAOHONG_ID' in ix and 'Đơn vị' in ix:
                kind = 'TONG'
            elif 'GIO_BH' in ix:
                kind = 'VUNG'
            elif 'TEN_PHANVUNG' in ix and 'NGAY_BH' in ix:
                kind = 'IPCC' if 'ipcc' in sheet.lower() else '1166'
            else:
                log.append((base, sheet, len(rows), 'bỏ qua (không nhận dạng được cột)'))
                continue

            def g(r, c, _ix=ix):
                i = _ix.get(c)
                return r[i] if i is not None and i < len(r) else None

            def gu(r, c):
                i = ixu.get(c)
                return r[i] if i is not None and i < len(r) else None
            n0, skip = len(recs), collections.Counter()
            for rn, r in enumerate(rows, start=2):
                x = {'file': base, 'sheet': sheet, 'row': rn, 'order': order, 'kind': kind, 'role': 'main'}
                if kind == 'FIBER':
                    x.update(id=clean(g(r, 'ID báo hỏng')), pgoc=clean(g(r, 'Mã tỉnh')), ma_bh=clean(g(r, 'Mã báo hỏng')),
                             tb=clean(g(r, 'ID thuê bao')), ma_tb=clean(g(r, 'Mã thuê bao')), dv=clean(g(r, 'Dịch vụ')),
                             tt=clean(g(r, 'Trạng thái báo hỏng')), bh=pdate(g(r, 'Ngày báo hỏng')), ht=pdate(g(r, 'Ngày hoàn thành')),
                             htu=pdate(g(r, 'Hẹn sửa từ')), hden=pdate(g(r, 'Hẹn sửa đến')), yc=pdate(g(r, 'Ngày yêu cầu')),
                             nhom=clean(g(r, 'Nhóm nguyên nhân')), nn=clean(g(r, 'Nguyên nhân')), lydo=clean(g(r, 'Lý do tồn')),
                             giao=clean(g(r, 'Đơn vị giao phiếu')), nhan=clean(g(r, 'Đơn vị nhận phiếu')),
                             hang=hang_from(g(r, 'ID phân loại khách hàng'), '', g(r, 'Loại khách hàng'), g(r, 'Nhóm loại khách hàng')))
                    x['prov'] = OLD_CODE.get(x['pgoc'])
                    x['loai'] = clean(g(r, 'Loại khách hàng')).upper()
                elif kind == 'KPSC':
                    x.update(id=clean(gu(r, 'BAOHONG_ID')), pgoc=clean(gu(r, 'MATINH')), ma_bh=clean(gu(r, 'MA_BH')),
                             tb=clean(gu(r, 'THUEBAO_ID')), ma_tb='', dv='FIBER',
                             tt='Mã trạng thái ' + clean(gu(r, 'TRANGTHAI_BH')) if clean(gu(r, 'TRANGTHAI_BH')) else '',
                             bh=pdate(gu(r, 'NGAY_BH')), ht=pdate(gu(r, 'NGAY_HT')), htu=pdate(gu(r, 'HENSUATU')),
                             hden=pdate(gu(r, 'HENSUADEN')), yc=None, nhom=clean(gu(r, 'NHOM_NGUYENNHAN')),
                             nn=clean(gu(r, 'NGUYENNHAN')), lydo='', giao=clean(gu(r, 'DV_GIAO_PHIEU')), nhan=clean(gu(r, 'DV_NHAN_PHIEU')),
                             hang=hang_from(gu(r, 'PHANLOAIKH_ID'), '', gu(r, 'LOAI_KH'), gu(r, 'CN-DN')))
                    x['loai'] = clean(gu(r, 'LOAI_KH')).upper()
                    moi = clean(gu(r, 'MA_TINH_MOI'))
                    x['prov'] = OLD_CODE.get(moi) or OLD_CODE.get(x['pgoc'])
                elif kind == 'TONG':
                    ng = clean(g(r, 'Nguồn giữ')).lower()
                    if 'vùng' in ng:
                        x['role'] = 'vung'
                    x.update(id=clean(g(r, 'BAOHONG_ID')), pgoc=clean(g(r, 'Đơn vị')), ma_bh=clean(g(r, 'Mã báo hỏng')),
                             tb=clean(g(r, 'ID thuê bao')), ma_tb=clean(g(r, 'MA_TB')), dv=clean(g(r, 'Dịch vụ')),
                             tt=clean(g(r, 'TRANGTHAI_BH')), bh=pdate(g(r, 'Ngày báo hỏng')), ht=pdate(g(r, 'Ngày hoàn thành')),
                             htu=None, hden=pdate(g(r, 'Hẹn sửa đến')), yc=None,
                             nhom=clean(g(r, 'NHOM_NN')), nn=cause_name(g(r, 'NGUYENHAN_SUA')), lydo='', giao='',
                             nhan='', hang=hang_from('', g(r, 'Hạng KH')))
                    x['prov'] = G.OLD_TO_NEW.get(x['pgoc'])
                elif kind == 'VUNG':
                    x['role'] = 'vung'
                    ht = (clean(g(r, 'NGAY_HT')) + ' ' + clean(g(r, 'GIO_HT'))).strip()
                    x.update(id=clean(g(r, 'BAOHONG_ID')), pgoc=clean(g(r, 'TEN_PHANVUNG')), ma_bh='', tb='',
                             ma_tb=clean(g(r, 'USER_NAME')), dv=clean(g(r, 'DICHVU')), tt='',
                             bh=pdate(clean(g(r, 'NGAY_BH')) + ' ' + clean(g(r, 'GIO_BH'))), ht=pdate(ht),
                             htu=None, hden=pdate(g(r, 'THOIGIAN_KH_HEN')), yc=None, nhom='', nn=clean(g(r, 'NGUYENNHAN')),
                             lydo='', giao=clean(g(r, 'TEN_DV')), nhan='', hang=hang_from('', g(r, 'PLKH')))
                    x['prov'] = G.OLD_TO_NEW.get(x['pgoc'])
                else:
                    x.update(id=clean(g(r, 'BAOHONG_ID')), pgoc=clean(g(r, 'TEN_PHANVUNG')), ma_bh='', tb='',
                             ma_tb=clean(g(r, 'MA_TB')), dv=clean(g(r, 'LOAIHINH_TB')) or clean(g(r, 'TEN_DVVT')),
                             tt=clean(g(r, 'TRANGTHAI_BH')), bh=pdate(g(r, 'NGAY_BH')), ht=pdate(g(r, 'NGAY_HT')),
                             htu=None, hden=pdate(g(r, 'HENSUADEN')), yc=pdate(g(r, 'NGAYGIAO')),
                             nhom=clean(g(r, 'NHOM_NN')), nn=cause_name(g(r, 'NGUYENHAN_SUA')), lydo='',
                             giao=clean(g(r, 'DONVI_XL_CUOI')), nhan=clean(g(r, 'TEN_DV')),
                             hang=hang_from('', g(r, 'PHANLOAI_KH'), '', g(r, 'LOAI_KH')))
                    x['prov'] = G.OLD_TO_NEW.get(x['pgoc'])
                x.setdefault('loai', '')
                if not x['id']:
                    skip['thiếu ID báo hỏng'] += 1
                    continue
                if x['dv'].upper() in NON_FIBER:
                    skip['dịch vụ ' + x['dv'].upper()] += 1
                    continue
                if not x['prov']:
                    skip['không ánh xạ được tỉnh %s' % x['pgoc']] += 1
                    continue
                if x['bh'] is None:
                    skip['thiếu ngày báo hỏng'] += 1
                    continue
                recs.append(x)
            if kind == 'KPSC' and len(recs) > n0 and max(x['bh'] for x in recs[n0:]) >= T12_START:
                # Tập phiếu T12 hình thành từ IPCC và 18001166: KPSC T12 chỉ dùng đối soát, bổ sung
                for x in recs[n0:]:
                    x['role'] = 'phu'
                kind = 'KPSC (nguồn bổ sung T12)'
            log.append((base, sheet, len(rows), '%s: nhận %d dòng; %s' % (kind, len(recs) - n0, dict(skip) or '')))
            print('  %s / %s (%s): %d dòng, nhận %d %s' % (base, sheet, kind, len(rows), len(recs) - n0, dict(skip) or ''),
                  flush=True)
    return recs, log


# ---------------------------------------------------------------- gộp theo ID
KENH_RANK = {'IPCC': 6, '1166': 6, 'FIBER': 5, 'KPSC': 4, 'TONG': 3, 'VUNG': 1}


def src_name(x):
    return '%s (%s%s)' % (SRC_LABEL[x['kind'].split(' ')[0]], x['file'], '' if x['sheet'].lower().startswith('sheet') else ' / ' + x['sheet'])


def group_tickets(recs):
    """Nhóm bản ghi thành phiếu: cùng ID báo hỏng + cùng tỉnh mới + ngày báo hỏng cách nhau không quá 3 ngày."""
    by = collections.defaultdict(list)
    for x in recs:
        by[(x['id'], x['prov'])].append(x)
    groups, conflicts = [], []
    for (rid, prov), lst in by.items():
        lst.sort(key=lambda x: x['bh'])
        cur = [lst[0]]
        parts = [cur]
        for x in lst[1:]:
            if (x['bh'] - cur[0]['bh']).total_seconds() > SAME_TICKET_DAYS * 86400:
                cur = [x]
                parts.append(cur)
            else:
                cur.append(x)
        if len(parts) > 1:
            conflicts.append((rid, prov, 'Cùng ID, cùng tỉnh mới nhưng ngày báo hỏng cách nhau > %d ngày: tách %d phiếu (%s)'
                              % (SAME_TICKET_DAYS, len(parts), ', '.join(G.fmt(p[0]['bh']) + ' – ' + p[0]['pgoc'] for p in parts))))
        groups += parts
    return groups, conflicts


def valid_ht(x):
    return x['ht'] is not None and x['ht'] >= x['bh']


def build_ticket(rows, causes):
    main = [x for x in rows if x['role'] == 'main']
    vung = [x for x in rows if x['role'] == 'vung']
    phu = [x for x in rows if x['role'] == 'phu']
    t = {'rows': len(rows), 'notes': []}
    pool = main or vung or phu
    bh = min(x['bh'] for x in pool)
    t['bh'] = bh
    t['id'], t['prov'] = pool[0]['id'], pool[0]['prov']
    t['vung_only'] = not main
    # dòng đại diện: nguồn chính mới nhất có ngày HT hợp lệ; nếu không có thì nguồn chính mới nhất
    done = [x for x in main if valid_ht(x)]
    if done:
        rep = max(done, key=lambda x: (x['order'], x['ht'], x['yc'] or dt.datetime.min))
    elif main:
        rep = max(main, key=lambda x: (x['order'], x['yc'] or dt.datetime.min))
    else:
        rep = max(vung or phu, key=lambda x: (x['order'], x['ht'] or dt.datetime.min))
    t['rep'] = rep
    # ---- ngày hoàn thành
    cand = collections.OrderedDict()
    for x in sorted(rows, key=lambda x: -x['order']):
        if x['ht'] is None:
            continue
        lab = SRC_LABEL[x['kind'].split(' ')[0]]
        if x['ht'] < x['bh']:
            t['notes'].append('Ngày HT %s (%s) trước ngày báo hỏng: loại' % (G.fmt(x['ht']), lab))
            continue
        cand.setdefault(lab, x['ht'])
    t['ht_src'] = {k: v for k, v in cand.items()}
    if done:
        t['ht'], t['ht_from'] = rep['ht'], src_name(rep)
    else:
        vv = [x for x in vung if valid_ht(x)] or [x for x in phu if valid_ht(x)]
        if vv:
            b = max(vv, key=lambda x: (x['order'], x['ht']))
            t['ht'], t['ht_from'] = b['ht'], src_name(b)
            if main:
                t['notes'].append('Ngày HT bổ sung từ ' + ('báo cáo vùng' if b['role'] == 'vung' else 'KPSC'))
        else:
            t['ht'], t['ht_from'] = None, ''
    vals = sorted({v for v in cand.values()})
    if len(vals) > 1 and (vals[-1] - vals[0]).total_seconds() > 60:
        t['notes'].append('Ngày HT khác nhau giữa các nguồn: ' + '; '.join('%s %s' % (k, G.fmt(v)) for k, v in cand.items()))
        t['ht_conflict'] = True
    # ---- các trường khác: dòng đại diện trước, rồi nguồn chính mới -> cũ, rồi báo cáo vùng
    # Báo cáo vùng chỉ cho ngày hoàn thành: không lấy các trường khác từ báo cáo vùng
    order = [rep] + sorted([x for x in main if x is not rep], key=lambda x: -x['order']) + \
        sorted([x for x in phu if x is not rep], key=lambda x: -x['order'])
    nonv = [x for x in rows if x['role'] != 'vung' or x is rep]

    def first(f):
        for x in order:
            if x[f]:
                return x[f], x
        return '', None
    for f in ('ma_bh', 'ma_tb', 'tb', 'tt', 'lydo', 'giao', 'nhan', 'pgoc'):
        t[f], src = first(f)
        if f == 'tb':
            t['tb_from'] = src_name(src) if src else ''
    t['ma_tb'] = t['ma_tb'].lower()
    # mâu thuẫn định danh
    for f, lab in (('tb', 'ID thuê bao'), ('ma_bh', 'Mã báo hỏng')):
        s = {x[f] for x in nonv if x[f]}
        if len(s) > 1:
            t['notes'].append('Xung đột %s: %s' % (lab, ', '.join(sorted(s))))
            t.setdefault('id_conflict', []).append(lab)
    # hẹn: ưu tiên dòng hoàn công (đại diện), nếu thiếu lấy hẹn muộn nhất hợp lệ.
    # Hẹn hợp lệ: không trước ngày báo hỏng quá 1 ngày và không sau ngày báo hỏng quá 90 ngày (loại hẹn sai năm, ví dụ 2016).
    def ok(v):
        return v is not None and bh - dt.timedelta(days=1) <= v <= bh + dt.timedelta(days=90)
    bad = sorted({v for x in nonv for v in (x['hden'], x['htu']) if v is not None and not ok(v)})
    if bad:
        t['notes'].append('Hẹn không hợp lệ, không dùng: ' + ', '.join(G.fmt(v) for v in bad))
        t['hen_bad'] = True

    def hen(x):
        return (x['hden'] if ok(x['hden']) else None) or (x['htu'] if ok(x['htu']) else None)
    b = rep if hen(rep) else max((x for x in nonv if hen(x)), key=hen, default=None)
    if b is not None:
        t['hden'] = b['hden'] if ok(b['hden']) else None
        t['htu'] = b['htu'] if ok(b['htu']) else None
    else:
        t['hden'] = t['htu'] = None
    t['hen'] = t['hden'] or t['htu']
    # hạng KH
    rank = {'ID phân loại': 0, 'Hạng OneBSS': 1}
    hs = [(rank.get(x['hang'][2], 2), i, x) for i, x in enumerate(order) if x['hang'][0]]
    if hs:
        _, _, b = min(hs, key=lambda z: (z[0], z[1]))
        t['hang'], t['pid'], t['hang_from'] = b['hang'][0], b['hang'][1], b['hang'][2]
    else:
        t['hang'] = t['pid'] = t['hang_from'] = ''
    # nguyên nhân
    nns = []
    for x in order:
        if x['nn'] and x['nn'] not in nns:
            nns.append(x['nn'])
    t['nn_all'] = ' | '.join(nns)
    t['nn'] = rep['nn'] or (nns[0] if nns else '')
    nh = rep['nhom'] or next((x['nhom'] for x in order if x['nhom']), '')
    t['nhom'], _ = causes.group('', t['nn'], nh)
    t['sources'] = sorted({src_name(x) for x in rows})
    return t


def make_causes(recs):
    c = G.Causes([])
    c.groups = {x['nhom'] for x in recs if x['nhom'] and x['kind'] in ('KPSC', 'FIBER')}
    for x in recs:
        if x['nhom'] in c.groups and x['nn']:
            c.name_group[x['nn']][x['nhom']] += 1
    return c


def sla(t):
    """Hạn xử lý và chỉ tiêu thời gian (giờ) theo QĐ 1263."""
    if t['hen']:
        t['chi_tieu'] = 'Hẹn + %d giờ' % HEN_H
        t['han'] = t['hen'] + dt.timedelta(hours=HEN_H)
    elif t['hang']:
        t['chi_tieu'] = '%s: %d giờ' % (t['hang'], LIMIT_H[t['hang']])
        t['han'] = t['bh'] + dt.timedelta(hours=LIMIT_H[t['hang']])
    else:
        t['chi_tieu'], t['han'] = 'Chưa xác định', None
    if t['ht']:
        ref = t['hen'] if t['hen'] else t['bh']
        t['time'] = max(0.0, (t['ht'] - ref).total_seconds() / 3600) if t['hen'] else (t['ht'] - ref).total_seconds() / 3600
    else:
        t['time'] = None


def consolidate(recs):
    causes = make_causes(recs)
    # Loại KH (K01, CH…) -> hạng: học từ các dòng có ID phân loại; chỉ dùng mã có >= 95% cùng một hạng
    lk = collections.defaultdict(collections.Counter)
    for x in recs:
        if x['loai'] and x['hang'][2] == 'ID phân loại':
            lk[x['loai']][x['hang'][0]] += 1
    loai_map = {}
    for k, c in lk.items():
        h, n = c.most_common(1)[0]
        if n >= 0.95 * sum(c.values()) and n >= 20:
            loai_map[k] = h
    groups, id_conf = group_tickets(recs)
    tickets, vung_only, old = [], [], 0
    for rows in groups:
        t = build_ticket(rows, causes)
        if not t['hang']:
            lo = next((x['loai'] for x in rows if x['loai'] in loai_map), '')
            if lo:
                t['hang'], t['pid'], t['hang_from'] = loai_map[lo], G.HANG_TO_PID[loai_map[lo]], 'Suy theo loại KH ' + lo
        if t['bh'] < DATA_FROM:
            old += 1
            continue
        if t['vung_only']:
            vung_only.append(t)
            continue
        tickets.append(t)
    # bổ sung ID thuê bao <-> mã thuê bao từ các phiếu có cả hai (cùng tỉnh)
    tb_by_ma, ma_by_tb = {}, {}
    for t in tickets:
        if t['tb'] and t['ma_tb']:
            tb_by_ma.setdefault((t['prov'], t['ma_tb']), t['tb'])
            ma_by_tb.setdefault((t['prov'], t['tb']), t['ma_tb'])
    n_tb = n_ma = 0
    for t in tickets:
        if not t['tb'] and t['ma_tb'] and (t['prov'], t['ma_tb']) in tb_by_ma:
            t['tb'], t['tb_from'] = tb_by_ma[(t['prov'], t['ma_tb'])], 'Phiếu khác cùng mã thuê bao'
            n_tb += 1
        if not t['ma_tb'] and t['tb'] and (t['prov'], t['tb']) in ma_by_tb:
            t['ma_tb'], t['ma_tb_from'] = ma_by_tb[(t['prov'], t['tb'])], 'Phiếu khác cùng ID thuê bao'
            n_ma += 1
    for t in tickets + vung_only:
        sla(t)
    stat = {'phieu': len(tickets), 'ngoai_tap_chinh': len(vung_only), 'bao_hong_truoc_2026': old,
            'bo_sung_id_thue_bao': n_tb, 'bo_sung_ma_thue_bao': n_ma}
    return tickets, vung_only, id_conf, stat


# ---------------------------------------------------------------- cuốn chiếu theo tháng
FLAGS = ['ton_dau', 'tn', 'hc', 'hc_dung', 'hc_qua', 'ton_trong', 'ton_qua', 'ton_cuoi']


def month_flags(t, start, cut):
    """Cờ 1/0 của phiếu trong kỳ [start, cut]. Tồn đầu kỳ = chưa HT tại mốc chốt kỳ trước (start - 1 giây)."""
    prev = start - dt.timedelta(seconds=1)
    bh, ht, han = t['bh'], t['ht'], t['han']
    f = dict.fromkeys(FLAGS, 0)
    f['sla_unknown'] = 0
    if bh <= prev and (ht is None or ht > prev):
        f['ton_dau'] = 1
    if start <= bh <= cut:
        f['tn'] = 1
    if ht is not None and start <= ht <= cut:
        f['hc'] = 1
        if han is None:
            f['sla_unknown'] = 1
        elif ht <= han:
            f['hc_dung'] = 1
        else:
            f['hc_qua'] = 1
    if bh <= cut and (ht is None or ht > cut):
        f['ton_cuoi'] = 1
        if han is None:
            f['sla_unknown'] = 1
        elif han >= cut:
            f['ton_trong'] = 1
        else:
            f['ton_qua'] = 1
    if f['hc']:
        f['tinh_trang'] = 'Hoàn công đúng hạn' if f['hc_dung'] else 'Hoàn công quá hạn' if f['hc_qua'] else 'Hoàn công chưa xác định SLA'
    elif f['ton_cuoi']:
        f['tinh_trang'] = 'Tồn trong hạn' if f['ton_trong'] else 'Tồn quá hạn' if f['ton_qua'] else 'Tồn chưa xác định SLA'
    else:
        f['tinh_trang'] = ''
    f['time'] = t['time'] if f['hc'] else None
    f['dat'] = 'Đạt' if f['hc_dung'] or f['ton_trong'] else ('Không đạt' if f['hc_qua'] or f['ton_qua'] else '')
    return f


def summarize(items, key):
    """items: list of (ticket, flags). Trả về {đơn vị: chỉ tiêu} + 'Toàn quốc'."""
    agg = collections.defaultdict(lambda: collections.Counter())
    for t, f in items:
        for k in (key(t), 'Toàn quốc'):
            a = agg[k]
            for fl in FLAGS + ['sla_unknown']:
                a[fl] += f[fl]
            if f['hc'] and t['time'] is not None:
                if t['time'] > 0:
                    a['time_sum'] += t['time']
                    a['time_n'] += 1
                else:
                    a['time0'] += 1
    out = {}
    for k, a in agg.items():
        den = a['hc'] + a['ton_cuoi']
        out[k] = dict(a, ty_le=(100.0 * a['hc_dung'] / den) if den else None,
                      time_tb=(a['time_sum'] / a['time_n']) if a['time_n'] else None,
                      can_doi=a['ton_dau'] + a['tn'] - a['hc'] - a['ton_cuoi'])
    return out


# ---------------------------------------------------------------- xuất Excel
TEN_TINH = {'AGG': 'An Giang', 'BNH': 'Bắc Ninh', 'CBG': 'Cao Bằng', 'CMU': 'Cà Mau', 'CTO': 'Cần Thơ', 'DBN': 'Điện Biên',
            'DLK': 'Đắk Lắk', 'DNG': 'Đà Nẵng', 'DNI': 'Đồng Nai', 'DTP': 'Đồng Tháp', 'GLI': 'Gia Lai', 'HCM': 'TP.HCM',
            'HNI': 'Hà Nội', 'HPG': 'Hải Phòng', 'HTH': 'Hà Tĩnh', 'HUE': 'Huế', 'HYN': 'Hưng Yên', 'KHA': 'Khánh Hòa',
            'LCI': 'Lào Cai', 'LCU': 'Lai Châu', 'LDG': 'Lâm Đồng', 'LSN': 'Lạng Sơn', 'NAN': 'Nghệ An', 'NBH': 'Ninh Bình',
            'PTO': 'Phú Thọ', 'QNH': 'Quảng Ninh', 'QNI': 'Quảng Ngãi', 'QTI': 'Quảng Trị', 'SLA': 'Sơn La', 'THA': 'Thanh Hóa',
            'TNH': 'Tây Ninh', 'TNN': 'Thái Nguyên', 'TQG': 'Tuyên Quang', 'VLG': 'Vĩnh Long'}
assert set(TEN_TINH) == G.CODES34

# (tiêu đề, hàm lấy giá trị, kiểu, gốc/bổ sung)
def _d(k):
    return lambda t, f: t.get(k)


FULL_COLS = [
    ('ID báo hỏng', lambda t, f: t['id'], 's', 0), ('ID thuê bao', _d('tb'), 's', 0), ('Mã báo hỏng', _d('ma_bh'), 's', 0),
    ('Mã thuê bao', _d('ma_tb'), 's', 0), ('Mã tỉnh gốc', _d('pgoc'), 's', 0),
    ('Đơn vị', lambda t, f: TEN_TINH[t['prov']], 's', 1), ('Dịch vụ', lambda t, f: 'FIBER', 's', 0),
    ('Trạng thái báo hỏng gốc', _d('tt'), 's', 0), ('Ngày báo hỏng', _d('bh'), 'd', 0),
    ('Ngày hoàn thành sau đối soát', _d('ht'), 'd', 1), ('Hẹn sửa từ', _d('htu'), 'd', 0), ('Hẹn sửa đến', _d('hden'), 'd', 0),
    ('Hạng khách hàng', lambda t, f: t['hang'] or 'Chưa xác định', 's', 1), ('Chỉ tiêu thời gian', _d('chi_tieu'), 's', 1),
    ('Hạn xử lý', _d('han'), 'd', 1), ('Time (giờ)', lambda t, f: f['time'], 'n', 1),
    ('Tình trạng sau lọc trùng', lambda t, f: f['tinh_trang'], 's', 1), ('Đạt / Không đạt', lambda t, f: f['dat'], 's', 1),
    ('Tồn đầu kỳ (1/0)', lambda t, f: f['ton_dau'], 'i', 1), ('Tiếp nhận trong kỳ (1/0)', lambda t, f: f['tn'], 'i', 1),
    ('Hoàn công trong kỳ (1/0)', lambda t, f: f['hc'], 'i', 1), ('HC đúng hạn (1/0)', lambda t, f: f['hc_dung'], 'i', 1),
    ('HC quá hạn (1/0)', lambda t, f: f['hc_qua'], 'i', 1), ('Tồn trong hạn (1/0)', lambda t, f: f['ton_trong'], 'i', 1),
    ('Tồn quá hạn (1/0)', lambda t, f: f['ton_qua'], 'i', 1), ('Tồn cuối kỳ (1/0)', lambda t, f: f['ton_cuoi'], 'i', 1),
    ('Nhóm nguyên nhân', _d('nhom'), 's', 0), ('Nguyên nhân', _d('nn_all'), 's', 0), ('Lý do tồn', _d('lydo'), 's', 0),
    ('Đơn vị giao phiếu', _d('giao'), 's', 0), ('Đơn vị nhận phiếu', _d('nhan'), 's', 0),
    ('Nguồn dữ liệu', lambda t, f: '; '.join(t['sources']), 's', 1), ('Nguồn bổ sung ID thuê bao', _d('tb_from'), 's', 1),
    ('Nguồn bổ sung ngày hoàn thành', _d('ht_from'), 's', 1), ('Số dòng cùng ID', _d('rows'), 'i', 1),
    ('Ghi chú lọc trùng', lambda t, f: '; '.join(t['notes']), 's', 1),
    ('Mã tỉnh mới', _d('prov'), 's', 1), ('Căn cứ hạng KH', _d('hang_from'), 's', 1),
]
SHORT = ['ID báo hỏng', 'ID thuê bao', 'Mã báo hỏng', 'Mã thuê bao', 'Đơn vị', 'Ngày báo hỏng', 'Ngày hoàn thành sau đối soát',
         'Hẹn sửa đến', 'Hạng khách hàng', 'Hạn xử lý', 'Time (giờ)', 'Tình trạng sau lọc trùng', 'Nhóm nguyên nhân', 'Nguyên nhân']
TON_COLS = SHORT + ['Hẹn sửa từ', 'Chỉ tiêu thời gian', 'Lý do tồn', 'Đơn vị giao phiếu', 'Mã tỉnh mới']
SUM_COLS = [('Tồn đầu kỳ', 'ton_dau'), ('Tiếp nhận', 'tn'), ('Hoàn công', 'hc'), ('HC đúng hạn', 'hc_dung'), ('HC quá hạn', 'hc_qua'),
            ('Tồn cuối kỳ', 'ton_cuoi'), ('Tồn trong hạn', 'ton_trong'), ('Tồn quá hạn', 'ton_qua'), ('Tỷ lệ đạt (%)', 'ty_le'),
            ('Time TB (giờ)', 'time_tb'), ('Số HC Time = 0', 'time0'), ('Số chưa xác định SLA', 'sla_unknown'),
            ('Kiểm tra cân đối (đầu + TN − HC − cuối)', 'can_doi')]
RULES = [
    ('Phạm vi', 'Dịch vụ Fiber (băng rộng cố định); bỏ DTCD, MyTV, IMS, MESH, TSL, CAM. Chỉ phiếu báo hỏng từ 01/01/2026.'),
    ('Khóa', 'BAOHONG_ID. ID là số thứ tự riêng của từng tỉnh cũ: cùng ID khác tỉnh (34 tỉnh mới) là phiếu khác; cùng tỉnh mới mà ngày báo hỏng lệch > 3 ngày cũng tách phiếu và ghi sheet Kiểm tra ID và mã. Không lọc trùng theo thuê bao.'),
    ('Dòng đại diện', 'Nguồn chính mới nhất có ngày HT hợp lệ (ngày HT muộn nhất trong cùng nguồn, ngày giao muộn nhất); nếu chưa có ngày HT thì nguồn chính mới nhất. Ô thiếu bổ sung từ các dòng cùng ID, ưu tiên nguồn mới.'),
    ('Báo cáo vùng, KPSC T12', 'Tập phiếu T12 hình thành từ IPCC và 18001166 (và các file XLDV lọc trùng từ hai nguồn này). Báo cáo vùng chỉ dùng lấy ngày hoàn thành; KPSC T12 dùng đối soát ngày HT và bổ sung ID thuê bao, mã báo hỏng, hạng KH. ID chỉ có ở hai nguồn này đưa vào sheet Đối soát ID ngoài tập chính, không thêm vào tập chính.'),
    ('Ngày hoàn thành', 'Lấy ngày HT của dòng đại diện; nếu mọi nguồn chính thiếu thì lấy báo cáo vùng (ghép NGAY_HT + GIO_HT), rồi KPSC T12. Ngày HT trước ngày báo hỏng bị loại. Giá trị khác nhau giữa nguồn ghi ở Ghi chú lọc trùng. Không suy ngày HT từ trạng thái.'),
    ('Hạng KH (QĐ 1263)', 'ID phân loại 1,2,3→DA; 4,6,7→DB; 8,17→DC; 9–12→CA; 13–16→CB. Thiếu ID: hạng CA/CB/DA/DB/DC trong OneBSS; L01/L11/L21→CA; mã loại KH khác (K01, CH…) suy theo hạng chiếm ≥95% các phiếu có ID phân loại cùng mã; cá nhân khác→CB; doanh nghiệp→DC. Thiếu căn cứ: Chưa xác định.'),
    ('Chỉ tiêu', 'CA 6 giờ, CB 12 giờ, DA 4 giờ, DB 5 giờ, DC 6 giờ. Có hẹn (Hẹn sửa đến, trống lấy Hẹn sửa từ): hạn = hẹn + 2 giờ, Time = MAX(0; HT − hẹn). Không hẹn: hạn = ngày báo hỏng + chỉ tiêu, Time = HT − ngày báo hỏng. Hẹn trước ngày báo hỏng quá 1 ngày hoặc sau quá 90 ngày là hẹn sai, không dùng.'),
    ('Trạng thái tại mốc chốt', 'HC đúng hạn: HT ≤ mốc chốt và ≤ hạn. HC quá hạn: HT ≤ mốc chốt và > hạn. Tồn: báo hỏng ≤ mốc chốt, chưa HT hoặc HT sau mốc chốt; trong hạn nếu hạn ≥ mốc chốt.'),
    ('Công thức', 'Tỷ lệ đạt = HC đúng hạn / (Hoàn công + Tồn cuối kỳ). Time TB = tổng Time của HC có Time > 0 / số HC có Time > 0. Cân đối: Tồn đầu + Tiếp nhận − Hoàn công = Tồn cuối.'),
    ('Mốc chốt', 'T9: 30/09/2026 23:59:59; T10: 31/10/2026 23:59:59; T11: 30/11/2026 23:59:59; T12: theo tham số --moc-t12.'),
]


class XW:
    """Bọc xlsxwriter: định dạng chung."""

    def __init__(self, path):
        import xlsxwriter
        self.wb = xlsxwriter.Workbook(path, {'constant_memory': True, 'strings_to_numbers': False})
        w = self.wb
        self.h0 = w.add_format({'bold': True, 'bg_color': '#DDEBF7', 'border': 1, 'text_wrap': True, 'valign': 'top'})
        self.h1 = w.add_format({'bold': True, 'bg_color': '#E4DFEC', 'border': 1, 'text_wrap': True, 'valign': 'top'})
        self.fd = w.add_format({'num_format': 'dd/mm/yyyy hh:mm:ss'})
        self.fn = w.add_format({'num_format': '0.00'})
        self.ft = w.add_format({'num_format': '@'})
        self.title = w.add_format({'bold': True, 'font_size': 13})
        self.red = w.add_format({'bg_color': '#F8CBAD'})
        self.green = w.add_format({'bg_color': '#E2EFDA'})

    def table(self, name, headers, rows, kinds=None, orig=None, widths=None, status_col=None):
        ws = self.wb.add_worksheet(name[:31])
        kinds = kinds or ['s'] * len(headers)
        for j, h in enumerate(headers):
            ws.write_string(0, j, h, self.h1 if orig and not orig[j] else self.h0)
            ws.set_column(j, j, (widths or {}).get(h, 20 if kinds[j] == 'd' else 14))
        n = 0
        for i, r in enumerate(rows, start=1):
            n = i
            for j, v in enumerate(r):
                if v is None or v == '':
                    continue
                k = kinds[j]
                if k == 'd':
                    ws.write_datetime(i, j, v, self.fd)
                elif k == 'n':
                    ws.write_number(i, j, round(v, 2), self.fn)
                elif k == 'i':
                    ws.write_number(i, j, v)
                else:
                    ws.write_string(i, j, str(v))
        ws.freeze_panes(1, 0)
        ws.autofilter(0, 0, max(n, 1), len(headers) - 1)
        if status_col is not None and n:
            c = chr(65 + status_col) if status_col < 26 else 'A' + chr(65 + status_col - 26)
            rng = (1, 0, n, len(headers) - 1)
            ws.conditional_format(*rng, {'type': 'formula', 'criteria': '=$%s2="Tồn quá hạn"' % c, 'format': self.red})
            ws.conditional_format(*rng, {'type': 'formula', 'criteria': '=$%s2="Hoàn công đúng hạn"' % c, 'format': self.green})
        return ws

    def close(self):
        self.wb.close()


def ticket_rows(items, cols):
    idx = [next(i for i, c in enumerate(FULL_COLS) if c[0] == h) for h in cols]
    for t, f in items:
        yield [FULL_COLS[i][1](t, f) for i in idx]


def write_ticket_sheet(x, name, items, cols):
    kinds = [next(c[2] for c in FULL_COLS if c[0] == h) for h in cols]
    orig = [not next(c[3] for c in FULL_COLS if c[0] == h) for h in cols]
    st = cols.index('Tình trạng sau lọc trùng') if 'Tình trạng sau lọc trùng' in cols else None
    x.table(name, cols, ticket_rows(items, cols), kinds, orig, {'Nguồn dữ liệu': 40, 'Ghi chú lọc trùng': 40, 'Nguyên nhân': 30},
            status_col=st)


def summary_rows(sm):
    keys = sorted([k for k in sm if k != 'Toàn quốc'], key=lambda k: TEN_TINH.get(k, k)) + ['Toàn quốc']
    for k in keys:
        a = sm[k]
        yield [TEN_TINH.get(k, k), k if k != 'Toàn quốc' else ''] + [a.get(c) for _, c in SUM_COLS]


def write_month(path, label, start, cut, tickets, id_conf, log, stat, vung_only=None):
    items = []
    for t in tickets:
        f = month_flags(t, start, cut)
        if f['ton_dau'] or f['tn'] or f['hc'] or f['ton_cuoi']:
            items.append((t, f))
    items.sort(key=lambda z: (z[0]['prov'], z[0]['bh']))
    sm = summarize(items, lambda t: t['prov'])
    x = XW(path)
    hdr = ['Đơn vị', 'Mã tỉnh'] + [c for c, _ in SUM_COLS]
    x.table('Tổng hợp', hdr, summary_rows(sm), ['s', 's'] + ['i'] * 8 + ['n', 'n', 'i', 'i', 'i'], [1] * len(hdr),
            {'Đơn vị': 16})
    allc = [c[0] for c in FULL_COLS]
    write_ticket_sheet(x, 'Lọc trùng hoàn chỉnh', items, allc)
    for name, key, cols in (('Tồn đầu kỳ', 'ton_dau', SHORT), ('Tiếp nhận', 'tn', SHORT), ('Hoàn công', 'hc', SHORT),
                            ('Tồn cuối kỳ', 'ton_cuoi', TON_COLS), ('Tồn trong hạn', 'ton_trong', TON_COLS),
                            ('Tồn quá hạn', 'ton_qua', TON_COLS), ('Tồn chuyển tiếp', 'ton_cuoi', TON_COLS)):
        write_ticket_sheet(x, name, [z for z in items if z[1][key]], cols)
    # Đối soát ngày hoàn thành: phiếu HC trong kỳ có >= 2 nguồn ngày HT, hoặc ngày HT lấy từ báo cáo vùng, hoặc có ghi chú
    labs = ['Fiber T9.10.11', 'KPSC', 'Báo cáo vùng', 'IPCC', '18001166', 'XLDV lọc trùng']
    hdr = ['ID báo hỏng', 'Mã tỉnh mới', 'Ngày báo hỏng'] + ['Ngày HT ' + l for l in labs] + \
        ['Ngày HT sau đối soát', 'Nguồn ngày HT', 'Ghi chú ngày HT']

    def ds_rows():
        for t, f in items:
            if not f['hc'] and not t['ht']:
                continue
            if len(t['ht_src']) < 2 and 'vùng' not in t['ht_from'].lower() and not t.get('ht_conflict'):
                continue
            yield [t['id'], t['prov'], t['bh']] + [t['ht_src'].get(l) for l in labs] + \
                [t['ht'], t['ht_from'], '; '.join(n for n in t['notes'] if 'HT' in n)]
    x.table('Đối soát ngày hoàn thành', hdr, ds_rows(), ['s', 's', 'd'] + ['d'] * len(labs) + ['d', 's', 's'],
            [1, 1, 1] + [1] * len(labs) + [0, 0, 0], {'Nguồn ngày HT': 40, 'Ghi chú ngày HT': 50})
    # Kiểm tra ID và mã
    miss = collections.Counter()
    for t, f in items:
        for k, lab in (('tb', 'Thiếu ID thuê bao'), ('ma_bh', 'Thiếu mã báo hỏng'), ('ma_tb', 'Thiếu mã thuê bao'),
                       ('hang', 'Thiếu hạng KH (chưa xác định)')):
            if not t[k]:
                miss[lab] += 1
        if f['sla_unknown']:
            miss['Chưa xác định SLA'] += 1
    ids_kt = {(r[0], r[1]) for r in id_conf}

    def kt_rows():
        for lab, n in [('Số phiếu trong kỳ', len(items))] + sorted(miss.items()):
            yield ['THỐNG KÊ', '', lab, n]
        for rid, prov, msg in id_conf:
            yield [rid, prov, 'Xung đột ID', msg]
        for t, f in items:
            issues = [n for n in t['notes'] if n.startswith('Xung đột') or n.startswith('Hẹn không hợp lệ') or 'trước ngày báo hỏng' in n]
            if not t['hang']:
                issues.append('Chưa xác định hạng KH')
            if f['sla_unknown']:
                issues.append('Chưa xác định SLA')
            if issues and (t['id'], t['prov']) not in ids_kt:
                yield [t['id'], t['prov'], 'Phiếu', '; '.join(issues)]
    x.table('Kiểm tra ID và mã', ['ID báo hỏng', 'Mã tỉnh mới', 'Loại', 'Nội dung / số lượng'], kt_rows(),
            ['s', 's', 's', 's'], None, {'Nội dung / số lượng': 90})
    if vung_only is not None:
        vi = []
        for t in vung_only:
            if t['bh'] <= cut:
                vi.append((t, month_flags(t, start, cut)))
        cols = ['ID báo hỏng', 'Mã thuê bao', 'Đơn vị', 'Mã tỉnh gốc', 'Ngày báo hỏng', 'Ngày hoàn thành sau đối soát', 'Hẹn sửa đến',
                'Hạng khách hàng', 'Hạn xử lý', 'Time (giờ)', 'Tình trạng sau lọc trùng', 'Nguyên nhân', 'Nguồn dữ liệu']
        write_ticket_sheet(x, 'Đối soát ID ngoài tập chính', vi, cols)
    nk = [[a, b, c, d] for a, b, c, d in log] + [['', '', '', ''], ['TỔNG', '', '', json.dumps(stat, ensure_ascii=False)]]
    x.table('Nhật ký lọc trùng', ['File', 'Sheet', 'Số dòng', 'Kết quả'], nk, None, None, {'File': 45, 'Kết quả': 100})
    x.table('Quy tắc', ['Nội dung', 'Diễn giải'], RULES + [('Kỳ', '%s: %s → %s' % (label, G.fmt(start), G.fmt(cut)))], None, None,
            {'Nội dung': 22, 'Diễn giải': 140})
    x.close()
    return sm, len(items)


def write_total(path, months, tickets):
    x = XW(path)
    hdr = ['Tháng', 'Tồn đầu kỳ', 'Tiếp nhận', 'Hoàn công', 'HC đúng hạn', 'HC quá hạn', 'Tồn cuối kỳ', 'Tồn trong hạn',
           'Tồn quá hạn', 'Tỷ lệ đạt (%)', 'Time TB (giờ)', 'Mốc chốt']
    keys = ['ton_dau', 'tn', 'hc', 'hc_dung', 'hc_qua', 'ton_cuoi', 'ton_trong', 'ton_qua', 'ty_le', 'time_tb']
    x.table('Tổng hợp 4 tháng', hdr, ([m['label']] + [m['sm']['Toàn quốc'].get(k) for k in keys] + [G.fmt(m['cut'])] for m in months),
            ['s'] + ['i'] * 8 + ['n', 'n', 's'], [1] * len(hdr))
    hdr2 = ['Đơn vị', 'Mã tỉnh']
    for m in months:
        hdr2 += ['%s %s' % (m['label'], c) for c in ('Tồn đầu kỳ', 'Tiếp nhận', 'Hoàn công', 'HC đúng hạn', 'Tồn cuối kỳ',
                                                    'Tồn quá hạn', 'Tỷ lệ đạt (%)', 'Time TB (giờ)')]
    k2 = ['ton_dau', 'tn', 'hc', 'hc_dung', 'ton_cuoi', 'ton_qua', 'ty_le', 'time_tb']

    def prow():
        for p in sorted(TEN_TINH, key=lambda k: TEN_TINH[k]) + ['Toàn quốc']:
            r = [TEN_TINH.get(p, p), p if p != 'Toàn quốc' else '']
            for m in months:
                a = m['sm'].get(p, {})
                r += [a.get(k) for k in k2]
            yield r
    x.table('Theo tỉnh', hdr2, prow(), ['s', 's'] + (['i'] * 6 + ['n', 'n']) * len(months), [1] * len(hdr2))
    last = months[-1]
    items = []
    for t in tickets:
        f = month_flags(t, last['start'], last['cut'])
        if f['ton_cuoi']:
            items.append((t, f))
    items.sort(key=lambda z: (z[0]['prov'], z[0]['bh']))
    write_ticket_sheet(x, 'Tồn lũy kế ' + last['cut'].strftime('%d.%m %H.%M'), items, TON_COLS)
    x.table('Quy tắc', ['Nội dung', 'Diễn giải'], RULES + [('Tồn lũy kế', 'Không cộng tồn cuối kỳ 4 tháng; tồn lũy kế là tồn tại mốc chốt T12.')],
            None, None, {'Nội dung': 22, 'Diễn giải': 140})
    x.close()


# ---------------------------------------------------------------- bổ sung báo cáo vùng vào sheet IPCC, 18001166
VUNG_ADD = ['NGAY_HT', 'GIO_HT']


def write_bo_sung(src, path, by_key):
    """Sheet IPCC và 18001166 của file OneBSS, thêm cột lấy từ sheet báo cáo vùng cùng file (theo BAOHONG_ID + tỉnh + ngày báo hỏng)
    và ngày HT sau đối soát toàn bộ nguồn."""
    sheets = {n: (h, rows) for n, h, rows in read_book(src)}
    vn = next((n for n in sheets if 'vùng' in n.lower()), None)
    vung = {}
    if vn:
        h, rows = sheets[vn]
        ix = {c: i for i, c in enumerate(h)}
        for r in rows:
            prov = G.OLD_TO_NEW.get(clean(r[ix['TEN_PHANVUNG']]))
            bh = pdate(clean(r[ix['NGAY_BH']]) + ' ' + clean(r[ix['GIO_BH']]))
            vung[(clean(r[ix['BAOHONG_ID']]), prov, bh)] = {c: clean(r[ix[c]]) for c in VUNG_ADD if c in ix}
    x = XW(path)
    stat = {}
    for n in sheets:
        if n == vn:
            continue
        h, rows = sheets[n]
        ix = {c: i for i, c in enumerate(h)}
        if 'BAOHONG_ID' not in ix or 'NGAY_BH' not in ix:
            continue
        add = ['BC vùng: ' + c for c in VUNG_ADD] + ['NGAY_HT sau bổ sung', 'Nguồn NGAY_HT', 'Ghi chú bổ sung']
        st = collections.Counter()

        def out_rows():
            for r in rows:
                rid, prov = clean(r[ix['BAOHONG_ID']]), G.OLD_TO_NEW.get(clean(r[ix['TEN_PHANVUNG']]))
                bh = pdate(r[ix['NGAY_BH']])
                v = vung.get((rid, prov, bh), {})
                t = by_key.get((rid, prov, bh))
                own_ht = pdate(r[ix['NGAY_HT']]) if 'NGAY_HT' in ix else None
                note = []
                ht_v = pdate((v.get('NGAY_HT', '') + ' ' + v.get('GIO_HT', '')).strip()) if v else None
                if v:
                    st['khớp báo cáo vùng'] += 1
                if own_ht is None and ht_v:
                    st['thiếu NGAY_HT, bổ sung từ BC vùng'] += 1
                    note.append('Bổ sung NGAY_HT từ BC vùng')
                elif own_ht and ht_v and abs((own_ht - ht_v).total_seconds()) > 60:
                    st['NGAY_HT lệch BC vùng'] += 1
                    note.append('NGAY_HT lệch BC vùng (%s)' % G.fmt(ht_v))
                ht_f = t['ht'] if t else (own_ht or ht_v)
                src = t['ht_from'] if t else ('Sheet ' + n if own_ht else 'Báo cáo vùng' if ht_v else '')
                if own_ht is None and ht_v is None and t and t['ht']:
                    st['bổ sung NGAY_HT từ KPSC/file khác'] += 1
                    note.append('Bổ sung NGAY_HT từ ' + t['ht_from'].split(' (')[0])
                if ht_f is None:
                    st['chưa có ngày HT ở mọi nguồn'] += 1
                yield [r[i] for i in range(len(h))] + [v.get(c, '') for c in VUNG_ADD] + \
                    [ht_f, src, '; '.join(note)]
        base = [str(c) for c in h]
        kinds = ['x'] * len(base) + ['s'] * len(VUNG_ADD) + ['d', 's', 's']
        orig = [1] * len(base) + [0] * (len(VUNG_ADD) + 3)
        ws_rows = out_rows()
        ws = x.wb.add_worksheet(n[:31])
        for j, c in enumerate(base + add):
            ws.write_string(0, j, c, x.h0 if orig[j] else x.h1)
            ws.set_column(j, j, 18)
        i = 0
        for i, rr in enumerate(ws_rows, start=1):
            for j, v in enumerate(rr):
                if v is None or v == '':
                    continue
                if kinds[j] == 'd' or isinstance(v, dt.datetime):
                    ws.write_datetime(i, j, v, x.fd)
                elif isinstance(v, (int, float)) and not isinstance(v, bool) and kinds[j] == 'x' and base[j] not in ('BAOHONG_ID',):
                    ws.write_number(i, j, v)
                else:
                    ws.write_string(i, j, clean(v) if not isinstance(v, str) else v)
        ws.freeze_panes(1, 0)
        ws.autofilter(0, 0, max(i, 1), len(base + add) - 1)
        stat[n] = dict(st, so_dong=len(rows))
    x.table('Tóm tắt', ['Sheet', 'Nội dung', 'Số dòng'],
            ([n, k, v] for n, s in stat.items() for k, v in s.items()), ['s', 's', 'i'], None, {'Nội dung': 45})
    x.close()
    return stat


# ---------------------------------------------------------------- dữ liệu dashboard (ẩn danh)
def write_dashboard(tickets, out_path, rieng, data_ms, label, files_note):
    base = json.load(gzip.open(out_path, 'rt', encoding='utf-8')) if os.path.exists(out_path) else None
    old_id = {}
    if base:
        for r in base['aoa'][1:]:
            old_id[(r[3].split('_')[0], r[6])] = r[3]
    priv_path, priv = G.load_private(rieng)
    key = priv['secret'].encode()
    old_sub = priv.get('sub', {})

    def hsub(s):
        return hmac.new(key, s.encode(), hashlib.sha256).hexdigest()[:20]
    tickets = sorted(tickets, key=lambda t: (t['bh'], t['prov'], t['id']))
    used, rows, subs, stat = set(), [], {}, collections.Counter()
    pending = []
    for t in tickets:
        bs = G.fmt(t['bh'])
        rid = old_id.get((t['id'], bs))
        if rid and rid not in used:
            stat['giu_id_cu'] += 1
        else:
            rid = None
        pending.append([t, rid])
        if rid:
            used.add(rid)
    for p in pending:
        t, rid = p
        if not rid:
            rid = t['id']
            if rid in used:
                cand, n = t['id'] + '_' + t['prov'], 2
                while cand in used:
                    cand, n = '%s_%s%d' % (t['id'], t['prov'], n), n + 1
                rid = cand
                stat['id_tach_tinh'] += 1
            used.add(rid)
            p[1] = rid
    for t, rid in pending:
        ht = t['ht']
        rows.append(['Hoàn thành' if ht else 'Tồn', 'FIBER', t['prov'], rid, t['ma_bh'], t['tt'], G.fmt(t['bh']), G.fmt(ht),
                     G.fmt(t['htu']), G.fmt(t['hden']), '%.2f' % ((ht - t['bh']).total_seconds() / 3600) if ht else '',
                     t['nhom'], t['nn'], t['pid'], '', ''])
        if t['ma_tb']:
            subs[rid] = hsub(t['prov'] + ':' + t['ma_tb'])
        elif t['tb']:
            subs[rid] = hsub('kpsc:' + t['pgoc'] + ':' + t['tb'])
        elif rid in old_sub:
            subs[rid] = old_sub[rid]
    assert len(used) == len(rows)
    pos = {r[3]: i for i, r in enumerate(rows)}
    # báo hỏng lặp 7 ngày
    li_lap, li_loai = G.HEADERS.index(G.LAP_COL), G.HEADERS.index(G.LOAI_COL)
    by_sub = collections.defaultdict(list)
    for rid, h in subs.items():
        by_sub[h].append(pos[rid])
    for lst in by_sub.values():
        if len(lst) < 2:
            continue
        tt = [(G.pdate(rows[i][6]), G.pdate(rows[i][7]), i) for i in lst]
        for bh, _, i in tt:
            best = None
            for _, ht2, j in tt:
                if j == i or ht2 is None or ht2 > bh:
                    continue
                if (bh - ht2).total_seconds() <= G.REPEAT_HOURS * 3600 and (best is None or ht2 > best[0]):
                    best = (ht2, j)
            if best:
                rows[i][li_lap] = rows[best[1]][3]
                stat['bao_hong_lap'] += 1
    onu_path = os.path.join(rieng, 'chung-loai-theo-thue-bao.json.gz')
    if os.path.exists(onu_path):
        onu = json.load(gzip.open(onu_path, 'rt', encoding='utf-8'))['map']
        for rid, h in subs.items():
            if onu.get(h):
                rows[pos[rid]][li_loai] = onu[h]
                stat['co_chung_loai'] += 1
    out = {'v': 2, 'kind': 'total', 'fileName': 'Dữ liệu XLDV Fiber T9–T12/2026 (lọc trùng lại toàn bộ)', 'sheetName': 'Data',
           'rowOffset': 0, 'colOffset': 0, 'aoa': [G.HEADERS] + rows, 'dd': [], 'src': [data_ms] * len(rows),
           'files': [{'id': 'loc-trung-t9-t12-%d' % int(time.time()), 'name': label, 'dataDate': data_ms,
                      'uploadedAt': int(time.time() * 1000), 'note': files_note}],
           'dataDate': data_ms}
    with gzip.open(out_path, 'wt', encoding='utf-8', compresslevel=9) as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
    G.ghi_phien_ban(out_path, data_ms, len(rows))
    priv['sub'] = subs
    with gzip.open(priv_path, 'wt', encoding='utf-8') as f:
        json.dump(priv, f, separators=(',', ':'))
    stat['so_phieu'] = len(rows)
    stat['co_khoa_thue_bao'] = len(subs)
    return dict(stat)


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('files', nargs='+', help='Các file nguồn theo thứ tự thời gian (cũ -> mới)')
    ap.add_argument('--rieng', required=True, help='Thư mục riêng (ngoài repo): khóa thuê bao, bảng chủng loại ONU')
    ap.add_argument('--excel', required=True, help='Thư mục xuất file Excel (có mã thuê bao, không đưa lên repo)')
    ap.add_argument('--moc-t12', required=True, help='Mốc chốt T12, dd/mm/yyyy HH:MM:SS')
    ap.add_argument('--ngay-du-lieu', required=True, help='Ngày dữ liệu của dashboard (dd/mm/yyyy)')
    ap.add_argument('--bo-sung', default='', help='File OneBSS (bc vùng + IPCC + 18001166) cần bổ sung thông tin từ báo cáo vùng')
    ap.add_argument('--ra', default=G.DATA)
    ap.add_argument('--cache', default='')
    a = ap.parse_args()
    cut12 = dt.datetime.strptime(a.moc_t12, '%d/%m/%Y %H:%M:%S')
    data_ms = int(dt.datetime.strptime(a.ngay_du_lieu, '%d/%m/%Y').replace(tzinfo=G.TZ).timestamp() * 1000)
    os.makedirs(a.excel, exist_ok=True)
    if a.cache and os.path.exists(a.cache):
        recs, log = pickle.load(open(a.cache, 'rb'))
    else:
        recs, log = load_sources(a.files)
        if a.cache:
            pickle.dump((recs, log), open(a.cache, 'wb'))
    tickets, vung_only, id_conf, stat = consolidate(recs)
    stat['so_dong_nguon'] = len(recs)
    print('Gộp:', stat, flush=True)
    months = []
    for m, label, start, cut in ((9, 'T9', dt.datetime(2026, 9, 1), dt.datetime(2026, 9, 30, 23, 59, 59)),
                                 (10, 'T10', dt.datetime(2026, 10, 1), dt.datetime(2026, 10, 31, 23, 59, 59)),
                                 (11, 'T11', dt.datetime(2026, 11, 1), dt.datetime(2026, 11, 30, 23, 59, 59)),
                                 (12, 'T12', dt.datetime(2026, 12, 1), cut12)):
        name = 'XLDV_FIBER_T%02d_2026%s.xlsx' % (m, '_DEN_' + cut12.strftime('%d.%m') if m == 12 else '')
        sm, n = write_month(os.path.join(a.excel, name), label, start, cut, tickets, id_conf, log, stat,
                            vung_only if m == 12 else None)
        months.append({'label': label, 'start': start, 'cut': cut, 'sm': sm, 'file': name, 'n': n})
        print(label, n, {k: (round(v, 2) if isinstance(v, float) else v) for k, v in sm['Toàn quốc'].items()}, flush=True)
    write_total(os.path.join(a.excel, 'TONG_HOP_XLDV_FIBER_T9_T12_2026.xlsx'), months, tickets)
    res = {'gop': stat, 'thang': [{k: v for k, v in m.items() if k != 'sm'} | {'toan_quoc': m['sm']['Toàn quốc']} for m in months]}
    if a.bo_sung:
        by_key = {(t['id'], t['prov'], t['bh']): t for t in tickets}
        nm = os.path.splitext(os.path.basename(a.bo_sung))[0] + '_IPCC_18001166_bo_sung_bc_vung.xlsx'
        res['bo_sung'] = write_bo_sung(a.bo_sung, os.path.join(a.excel, nm), by_key)
        print('Bổ sung:', res['bo_sung'], flush=True)
    label = 'Lọc trùng lại T9–T12 (9 nguồn đến %s, ẩn danh)' % cut12.strftime('%H:%M %d/%m/%Y')
    res['dashboard'] = write_dashboard(tickets, a.ra, a.rieng, data_ms, label, '')
    print('Dashboard:', res['dashboard'])
    json.dump(res, open(os.path.join(a.excel, 'ket_qua.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)


if __name__ == '__main__':
    main()
