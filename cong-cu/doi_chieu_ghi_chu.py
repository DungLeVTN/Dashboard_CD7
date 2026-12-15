#!/usr/bin/env python3
"""Đối chiếu nguyên nhân đã ghi trên phiếu với ghi chú xử lý của kỹ thuật.

Ghi chú là văn bản tự do (có thể có tên, số điện thoại) nên KHÔNG đưa lên repo. Công cụ này chỉ ghi kết quả
đối chiếu vào cột "Đối chiếu ghi chú" của du-lieu/tong-hop.json.gz, dạng "<kết quả>|<dấu hiệu>|<từ khóa>":

  dung     Nguyên nhân khớp dấu hiệu trong ghi chú
  sai      Ghi chú nêu dấu hiệu thuộc nhóm khác (ví dụ ghi chú "thay modem", nguyên nhân "Hỗ trợ KT")
  chung    Nguyên nhân ghi dạng "khác" trong khi ghi chú nêu cụ thể (nên chọn nguyên nhân cụ thể)
  thieu    Phiếu đã hoàn thành nhưng không có nguyên nhân
  gcchung  Ghi chú chỉ ghi "ok", "xong", "đã xử lý"… không nêu nguyên nhân
  khonggc  Không có ghi chú
  khac     Nguyên nhân thuộc danh mục tỉnh tự bổ sung, không đối chiếu được

Dấu hiệu (chủ đề) là một trong các khóa của TOPICS; từ khóa là đoạn chữ (không dấu) khớp trong ghi chú.
Quy tắc này giống hệt XL.doiChieu trong index.html: sửa ở đây thì sửa cả ở đó.

Cách dùng (bổ sung cho dữ liệu đã có từ các file gốc có ghi chú):
    python3 cong-cu/doi_chieu_ghi_chu.py KPSC_full_T10.xlsx KPSC_T_11_full_1.Fiber.xlsx onebss.xlsx ...
File nhận: KPSC (baohong_id, ngay_bh, ghichu), chi tiết XLDV (ID báo hỏng, Ngày báo hỏng, Ghi chú),
OneBSS (BAOHONG_ID, NGAY_BH, NGUYENHAN_SUA "[mã] Tên - | ngày giờ: ghi chú").
"""
import argparse
import collections
import datetime as dt
import gzip
import json
import os
import re
import unicodedata

DC_COL = 'Đối chiếu ghi chú'

TOPICS = [
    ('NV', r'dut|duc (day|cap)|chuyen cap|bao duong|ngam hoa|day (tb|thue bao)|day thue bao|\bdtb\b|cap quang|suy hao|mang xong|'
           r'splitter|\bspl\b|tu hop|hop cap|\bhop\b|connector|conector|\bfast|duong day|'
           r'(lai|thay|keo|chay|noi|han|ha|treo) ?(lai )?(day|cap)|day (hu|hong|xau|bi|dut|gay|gap|lo|chung|yeu)|'
           r'(hu|hong|loi|gay|gap|xu ly|sua) ?(lai )?(day|cap)|chuot|kien can|moi noi|day nhay|pigtail|\bodf\b|\bpon\b|'
           r'uplink|\btruc\b(?! trac)|\bs[12]\b|cat (day|cap)|dien luc|cay (do|nga|gay)|pha hoai|\btrom\b|cot dien|xe (cau|tai)|chay day'),
    ('TB', r'\btreo\b|nguon|adapt|modem|\bmd\b|\bont\b|\bonu\b|\bstb\b|dau thu|smartbox|router|cuc phat|(thay|doi|hong|hu|loi|treo|reset|rs|khoi dong) ?(lai )?(thiet bi|tbi)|thiet bi (hong|hu|treo|loi|dau cuoi)|\btbi\b|\btbdc\b|'
           r'\bset\b|reset|khoi dong|\brs\b|igate|i-gate|\bmesh\b|qua nhiet|hdmi|remote|dieu khien|xgpon|set danh|chap chon'),
    ('WIFI', r'wi-?fi|\bwf\b|song (yeu|kem|khong)|phu song|mat khau|\bpass|doi mk|\bmk\b|bang tang|\b5g\b|\b2[.,]4'),
    ('LAN', r'\blan\b|switch|may tinh|\bpc\b|laptop|tivi|\btv\b|camera|thiet bi (cua )?(kh|khach)|kh tu (trang bi|mua|lap)|'
            r'(tu|tv) (bi )?(hu|hong)'),
    ('MANG', r'\bolt\b|\bcard\b|\bbras\b|\bbng\b|(loi|su co) he thong|dien rong|\btram\b|man-?e|\bcore\b|\bdns\b|radius|bang thong|'
             r'quoc te|truyen dan|trung ke|\bsw\b|nghen'),
    ('CFG', r'pppoe|cgnat|cau hinh|profile|\bip\b|mo port|\bnat\b|vlan|cai (dat|lai)|config|khai bao|firmware|\bfw\b|\bacs\b|'
            r'nang cap phan mem|\bupfw|update'),
    ('KH', r'dich chuyen|di doi|di chuyen|doi (vi tri|cho)|chua biet|huong dan|no cuoc|khoa cuoc|cat cuoc|tam ngung|\bkh tu\b|tu keo|'
           r'bao nham|(kh|khach|khach hang) (yeu cau|yc|nho|doi|muon) ?(thay|doi|chuyen|lap|nang|di|keo|them|cai|lam)|\bkhyc\b|'
           r'doi goi|thanh ly|chua dong cuoc|(kh|khach|khach hang) (tu )?(cam|rut|tat|thao|go|don|sua|cat|doi)\b|cam nham|tu tot|da tot'),
    ('HT', r'ho tro|\bhtkt\b|\bhtkh\b|tu van|giai thich'),
    ('PHY', r'\boff\b|\blos\b|down quang|mat (tin hieu|t/h|th\b|quang)|khong (co )?(tin hieu|quang)|bao do|den do|nhay do|tin hieu do'),
]
TOPICS = [(k, re.compile(v)) for k, v in TOPICS]
WEAK = {'HT'}   # chỉ dùng để xác nhận khớp, không đủ để kết luận sai nhóm


def deacc(s):
    s = unicodedata.normalize('NFD', '' if s is None else str(s))
    s = re.sub('[̀-ͯ]', '', s).replace('đ', 'd').replace('Đ', 'D').lower()
    return re.sub(r'[\s ]+', ' ', s).strip()


def note_topics(note):
    d, out = deacc(note), []
    if re.search(r'\blan\b', d):
        d = re.sub(r'(day|cap|dau) (mang )?lan', 'lan', d)   # dây LAN là mạng riêng của khách hàng, không phải dây thuê bao
    for k, r in TOPICS:
        m = r.search(d)
        if m:
            out.append((k, m.group(0)))
    return out


def cause_set(nhom, nn):
    """Tập dấu hiệu phù hợp với cặp nhóm–nguyên nhân; None nếu không đối chiếu được. Kèm cờ nguyên nhân dạng 'khác'."""
    g, c = deacc(nhom), deacc(nn)
    gen = bool(re.search(r'\bkhac\b', c))
    if 'ngoai vi' in g:
        if 'bao duong' in c:
            return {'NV', 'MANG', 'PHY', 'TB'}, False
        return {'NV', 'PHY', 'MANG'}, gen
    if 'thiet bi dau cuoi' in g:
        s = {'TB', 'PHY', 'WIFI', 'CFG'}
        if 'set danh' in c or 'media' in c:
            s |= {'NV'}
        return s, gen
    if 'bat kha khang' in g:
        return {'NV', 'PHY', 'MANG', 'TB', 'KH'}, False
    if 'toa nha' in g:
        return {'NV', 'LAN', 'MANG', 'PHY'}, gen
    if 'phan doan' in g or 'vnpt net' in g or 'noi dung' in g:
        return {'MANG', 'CFG', 'NV', 'PHY'}, gen
    if ('khach hang' in g and 'su dung binh thuong' not in g) or 'phia khach' in g:
        s = {'KH', 'LAN', 'HT', 'WIFI'}
        if re.search('tu di chuyen|keo day|day', c):
            s |= {'NV', 'PHY', 'TB'}
        if re.search('trang bi|thiet bi|noi bo', c):
            s |= {'TB', 'CFG'}
        if 'cau hinh' in c:
            s |= {'CFG'}
        return s, gen
    if re.search('ho tro kt|yeu cau', g) or re.search('ho tro k|kh yeu cau', c):
        s = {'KH', 'HT', 'WIFI', 'CFG', 'LAN'}
        if 'modem' in c or 'thiet bi' in c:
            s |= {'TB'}
        return s, False
    if 'su dung binh thuong' in g:
        return {'KH', 'HT'}, False
    return None, True


def classify(nhom, nn, note, done=True):
    """-> 'kết quả|dấu hiệu|từ khóa' hoặc '' (phiếu chưa hoàn thành, chưa có nguyên nhân)."""
    note = note or ''
    nt = note_topics(note)
    if not (nn or '').strip():
        if not done:
            return ''
        return 'thieu|%s|%s' % (nt[0] if nt else ('', ''))
    if not note.strip():
        return 'khonggc||'
    if not nt:
        return 'gcchung||'
    st, gen = cause_set(nhom or '', nn)
    if st is None:
        return 'khac||'
    hit = [t for t in nt if t[0] in st]
    if hit:
        if gen:
            spec = [t for t in hit if t[0] not in WEAK]
            if not spec:      # ghi chú chỉ ghi "đã hỗ trợ": không nêu được nguyên nhân cụ thể hơn
                return 'gcchung||'
            return 'chung|%s|%s' % spec[0]
        return 'dung|%s|%s' % hit[0]
    strong = [t for t in nt if t[0] not in WEAK]
    if not strong:
        return 'gcchung||'
    return 'sai|%s|%s' % strong[0]


NOTE_TS = re.compile(r'\|?\s*\d{1,2}/\d{1,2}/\d{4} \d{1,2}:\d{2}(:\d{2})?:?\s*')


def strip_note(text):
    """Bỏ dấu thời gian '| 04/11/2026 11:43:' mà OneBSS chèn trước mỗi lần ghi."""
    return NOTE_TS.sub(' ', '' if text is None else str(text)).strip(' |-\n')


def note_of_cause(text):
    """'[595] Tên nguyên nhân - | 13/12/2026 21:07: ghi chú' -> 'ghi chú'."""
    s = '' if text is None else str(text)
    i = s.find(' - ')
    return strip_note(s[i + 3:]) if i >= 0 else ''


def _clean(v):
    s = '' if v is None else str(v).strip()
    return '' if s == 'None' else s


def _key_date(v):
    if isinstance(v, dt.datetime):
        return v.strftime('%d/%m/%Y %H:%M')
    s = _clean(v)
    for f in ('%d/%m/%Y %H:%M:%S', '%Y-%m-%d %H:%M:%S', '%d/%m/%Y %H:%M'):
        try:
            return dt.datetime.strptime(s, f).strftime('%d/%m/%Y %H:%M')
        except ValueError:
            pass
    return s[:16]


def notes_from_file(path):
    """{(ID báo hỏng, 'dd/mm/yyyy HH:MM'): ghi chú} từ một file nguồn."""
    import openpyxl
    out = {}
    wb = openpyxl.load_workbook(path, read_only=True)
    for ws in wb.worksheets:
        it = ws.iter_rows(values_only=True)
        try:
            h = [_clean(x) for x in next(it)]
        except StopIteration:
            continue
        ix = {c: i for i, c in enumerate(h)}
        pick = lambda *names: next((ix[n] for n in names if n in ix), None)
        iid = pick('baohong_id', 'BAOHONG_ID', 'ID báo hỏng', 'ID báo hỏng (BAOHONG_ID)')
        ibh = pick('ngay_bh', 'NGAY_BH', 'Ngày báo hỏng')
        inote = pick('ghichu', 'Ghi chú')
        icause = pick('NGUYENHAN_SUA')
        if iid is None or ibh is None or (inote is None and icause is None):
            continue
        n = 0
        for r in it:
            rid = _clean(r[iid]) if iid < len(r) else ''
            if not rid:
                continue
            note = strip_note(r[inote]) if inote is not None else note_of_cause(r[icause])
            out[(rid, _key_date(r[ibh]))] = note
            n += 1
        print('  %s / %s: %d phiếu có cột ghi chú' % (os.path.basename(path), ws.title, n))
    return out


def ap_dung(aoa, notes):
    """Ghi cột Đối chiếu ghi chú cho các dòng (aoa có dòng tiêu đề) tìm được ghi chú theo (ID gốc, ngày báo hỏng)."""
    h = aoa[0]
    if DC_COL not in h:
        h.append(DC_COL)
    ci = h.index(DC_COL)
    stat = collections.Counter()
    for r in aoa[1:]:
        while len(r) <= ci:
            r.append('')
        k = (r[3].split('_')[0], _key_date(r[6]))
        if k not in notes:
            stat['khong_co_nguon_ghi_chu'] += 1
            continue
        r[ci] = classify(r[11], r[12], notes[k], bool(r[7]))
        stat[r[ci].split('|')[0] or 'dang_xu_ly'] += 1
    return stat


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data = os.path.join(root, 'du-lieu', 'tong-hop.json.gz')
    ap = argparse.ArgumentParser()
    ap.add_argument('files', nargs='+')
    ap.add_argument('--vao', default=data)
    ap.add_argument('--ra', default=data)
    a = ap.parse_args()
    notes = {}
    for f in a.files:        # file sau thắng
        notes.update(notes_from_file(f))
    d = json.load(gzip.open(a.vao, 'rt', encoding='utf-8'))
    stat = ap_dung(d['aoa'], notes)
    with gzip.open(a.ra, 'wt', encoding='utf-8', compresslevel=9) as f:
        json.dump(d, f, ensure_ascii=False, separators=(',', ':'))
    print('Kết quả:', dict(stat))


if __name__ == '__main__':
    main()
