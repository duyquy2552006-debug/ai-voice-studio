"""Test từ điển riêng khi máy đọc chữ (vi_text.normalize_vietnamese_for_tts): từ người dùng ghi luôn thắng."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import vi_text  # noqa: E402

norm = vi_text.normalize_vietnamese_for_tts

CO_TU_DIEN = [
    ("Màn hình 4K", {"4K": "bốn ca"}, "Màn hình bốn ca"),
    ("Mạng 5G nhanh", {"5G": "năm gờ"}, "Mạng năm gờ nhanh"),
    ("Mở cửa 24/7", {"24/7": "hai bốn trên bảy"}, "Mở cửa hai bốn trên bảy"),
    ("Màn 4K, 8K.", {"4K": "4 ca", "8K": "tám ca"}, "Màn 4 ca, tám ca."),  # chữ người dùng ghi không bị đọc số lần nữa
    ("Chip M4 và M4 Pro", {"M4": "em bốn", "M4 Pro": "em bốn pờ rô"}, "Chip em bốn và em bốn pờ rô"),  # khóa dài trước
    ("Giá 14K và 4K5", {"4K": "bốn ca"}, norm("Giá 14K và 4K5")),  # chỉ khớp nguyên từ
    ("Nghe <short pause> màn 4K <long pause> đi", {"4K": "bốn ca"}, "Nghe <short pause> màn bốn ca <long pause> đi"),
    ("Nặng 5-10 kg, thêm 2,5 kg", {"kg": "ký"}, "Nặng năm đến mười ký, thêm hai phẩy năm ký"),  # đơn vị, số vẫn đọc đúng
    ("Dùng AI và GPU", {"AI": "AI", "GPU": "gi pi iu"}, "Dùng AI và gi pi iu"),
    ("Thẻ <laugh> TAG0", {"TAG0": "tắc không"}, "Thẻ <laugh> tắc không"),
    # Sát thẻ cảm xúc vẫn đổi.
    ("<laugh>AI hay, AI<short pause>nhé", {}, "<laugh>ây ai hay, ây ai<short pause>nhé"),
    ("<laugh>4K<sigh>", {"4K": "bốn ca"}, "<laugh>bốn ca<sigh>"),
    # Chỉ là một mẩu của số, ngày dài hơn → đọc số như thường.
    ("Giá 2,4K", {"4K": "bốn ca"}, norm("Giá 2,4K")),
    ("ngày 24/7/2026", {"24/7": "hai bốn trên bảy"}, norm("ngày 24/7/2026")),
    ("tăng 2,5%", {"5%": "năm phần trăm nhé"}, norm("tăng 2,5%")),
    # Gạch nối sau từ đã đổi không phải dấu âm.
    ("Từ 4K-8K", {"4K": "bốn ca"}, "Từ bốn ca-tám nghìn"),
    ("Từ 4K-8K, 4K/8K", {"4K": "bốn ca", "8K": "tám ca"}, "Từ bốn ca-tám ca, bốn ca/tám ca"),
    ("5G-10km", {"5G": "năm gờ"}, "năm gờ-mười ki lô mét"),
    ("Chip M4-2024", {"M4": "em bốn"}, "Chip em bốn-2024"),
    # Khóa chỉ có chữ số: đứng riêng thì đổi, đi với đơn vị, khoảng, tiền thì đọc số.
    ("Xe 911 mới, số 911.", {"911": "chín một một"}, "Xe chín một một mới, số chín một một."),
    ("đi 911 km, 5-911 kg, $911, -911 km", {"911": "chín một một"}, norm("đi 911 km, 5-911 kg, $911, -911 km")),
    ("5-10 phút", {"10": "mười chẵn"}, norm("5-10 phút")),
    # k, đ, tr sau số luôn là tiền.
    ("vitamin K giá 50K", {"K": "ca"}, "vitamin ca giá năm mươi nghìn"),
    ("Học C++ 11", {"C++ 11": "xi cộng cộng mười một"}, "Học xi cộng cộng mười một"),  # ký tự đặc biệt trong khóa
]

KHONG_DOI = [
    "Màn hình 4K giá 1.200.000đ, giảm 30% từ 7h30 ngày 24/12/2026.",
    "Học 5-10 phút, 24/7, ở TP.HCM với AI.",
    "Nặng 2,5 kg <short pause> cao 3 m.",
]


# Gạch chéo/hai chấm: mặc định là ngày/giờ; chỉ là phân số, tỉ lệ khi có dấu hiệu rõ.
PHAN_SO = [
    ("9/10 người", "chín trên mười người"),
    ("Cứ 9/10 người chọn", "Cứ chín trên mười người chọn"),
    ("Có tới 9/10 người", "Có tới chín trên mười người"),
    ("10/10 điểm", "mười trên mười điểm"),
    ("đạt 10/10", "đạt mười trên mười"),
    ("Tỉ lệ là 1/10", "Tỉ lệ là một trên mười"),
    ("khung 9:16", "khung chín trên mười sáu"),
    ("1/12 dân số", "một phần mười hai dân số"),
    ("1/12 người dân", "một phần mười hai người dân"),
    ("3/10 diện tích", "ba phần mười diện tích"),
    ("khung 16:10", "khung mười sáu trên mười"),
    ("tăng 10%-20%", "tăng mười đến hai mươi phần trăm"),
    ("giảm 10% – 20%", "giảm mười đến hai mươi phần trăm"),
    ("giá 50k-100k", "giá năm mươi đến một trăm nghìn"),
    ("từ 500k-1tr", "từ năm trăm nghìn đến một triệu"),
    # Khác loại đơn vị: dấu gạch chỉ để ngăn 2 món, không phải khoảng.
    ("Combo 5kg - 200k", "Combo năm ki lô gam - hai trăm nghìn"),
    ("Giảm 10% - 50k phí ship", "Giảm mười phần trăm - năm mươi nghìn phí ship"),
    ("10 triệu - 1 tỷ", "mười triệu đến một tỷ"),
    ("Nhiệt độ -5°C - 10°C", "Nhiệt độ âm năm đến mười độ xê"),
    ("lãi từ -5% - 5%", "lãi từ âm năm đến năm phần trăm"),
    ("từ -10°C - -5°C", "từ âm mười đến âm năm độ xê"),
    ("1.234.567,89", "một triệu hai trăm ba mươi bốn nghìn năm trăm sáu mươi bảy phẩy tám mươi chín"),
    ("Nặng 1.200,5 tấn", "Nặng một nghìn hai trăm phẩy năm tấn"),
]

# Vẫn phải là ngày, giờ.
VAN_LA_NGAY_GIO = [
    ("Quà 20/11 và 02/09", "Quà ngày hai mươi tháng mười một và ngày hai tháng chín"),
    ("lúc 16:10", "lúc mười sáu giờ mười phút"),
    ("ngày 9/10 người ta đi", "ngày chín tháng mười người ta đi"),
    ("Sáng thứ Hai, 9/10 người dân đi bầu", "Sáng thứ Hai, ngày chín tháng mười người dân đi bầu"),
    ("Chủ nhật, 10/10 người dân đi bầu", "Chủ nhật, ngày mười tháng mười người dân đi bầu"),
    ("sáng 9/10 người đông", "sáng ngày chín tháng mười người đông"),
    ("Hôm 10/10 điểm danh", "Hôm ngày mười tháng mười điểm danh"),
    ("Đến 10/10 người Hà Nội vui", "Đến ngày mười tháng mười người Hà Nội vui"),
    ("10/10 người ta nghỉ", "ngày mười tháng mười người ta nghỉ"),
    ("1/12 người lao động", "ngày một tháng mười hai người lao động"),
    ("20/11 người thầy được nhớ", "ngày hai mươi tháng mười một người thầy được nhớ"),
    ("09/10 người dân đi bầu", "ngày chín tháng mười người dân đi bầu"),
    ("2/10 điểm bán mở cửa", "2/10 điểm bán mở cửa".replace("2/10", "ngày hai tháng mười")),
    ("khung giờ 16:10", "khung giờ mười sáu giờ mười phút"),
    ("Tỷ lệ 2/3 người", "Tỷ lệ 2/3 người"),
    ("Tỷ số 2:1", "Tỷ số 2:1"),
    ("khung 19:30", "khung mười chín giờ ba mươi phút"),
    ("đạt đỉnh lúc 16:10", "đạt đỉnh lúc mười sáu giờ mười phút"),
]


def test_phan_so_va_ngay_gio() -> None:
    sai = [f"{t!r}: {norm(t)!r} != {w!r}" for t, w in PHAN_SO + VAN_LA_NGAY_GIO if norm(t) != w]
    assert not sai, "\n".join(sai)
    assert norm("đạt 10/10", abbreviations={"10/10": "mười phẩy mười"}) == "đạt mười phẩy mười"
    print(f"[OK] {len(PHAN_SO)} ca phan so/ti le/so le, {len(VAN_LA_NGAY_GIO)} ca van la ngay gio")


def test_tu_dien_rieng() -> None:
    for text, abbr, want in CO_TU_DIEN:
        got = norm(text, abbreviations=abbr)
        assert got == want, f"{text!r} + {abbr}: {got!r} != {want!r}"
    print(f"[OK] {len(CO_TU_DIEN)} ca tu dien rieng: khoa co so, don vi, khoa dai, the nghi")


def test_khong_tu_dien_thi_nhu_cu() -> None:
    for text in KHONG_DOI:
        assert norm(text) == norm(text, abbreviations={}) == norm(text, abbreviations={"ZZZ9": "x"}), text
    assert norm(KHONG_DOI[0]) == ("Màn hình bốn nghìn giá một triệu hai trăm nghìn đồng, giảm ba mươi phần trăm từ bảy giờ "
                                  "ba mươi phút ngày hai mươi bốn tháng mười hai năm hai nghìn không trăm hai mươi sáu."), norm(KHONG_DOI[0])
    print("[OK] khong co tu dien: doc y nhu cu")


if __name__ == "__main__":
    test_tu_dien_rieng()
    test_khong_tu_dien_thi_nhu_cu()
    test_phan_so_va_ngay_gio()
    print("ALL TESTS PASSED")
