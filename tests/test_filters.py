"""Chạy: python -m unittest discover -s tests"""
import unittest

from schedscan.crawl import build_query
from schedscan.realname import extract_candidates
from schedscan.textutil import MonthFilter, name_ok


class NameOk(unittest.TestCase):
    def test_reject_part_of_other_name(self):
        self.assertFalse(name_ok("Lịch trình tháng 12 của Châu Kha Vũ: quay phim", "Vũ"))
        self.assertFalse(name_ok("LỊCH TRÌNH THÁNG 12 - KHOI VU", "Vũ"))
        self.assertFalse(name_ok("Tổng hợp lịch trình Tháng 12 của Vũ Trụ Say Hi", "Vũ"))
        self.assertFalse(name_ok("CẬP NHẬT LỊCH THÁNG 12 CỦA PHÙNG KHÁNH LINH", "Khánh Linh"))
        self.assertFalse(name_ok("Lịch tháng 12 #PhungKhanhLinh", "Khánh Linh"))

    def test_accept(self):
        self.assertTrue(name_ok("Lịch trình tháng 12 của Vũ nha", "Vũ"))
        self.assertTrue(name_ok("CẬP NHẬT LỊCH TRÌNH THÁNG 12 - BÙI CÔNG NAM Lịch", "Bùi Công Nam"))
        self.assertTrue(name_ok("Lịch tháng 12 của Muộii #Muoii", "Muộii"))
        self.assertTrue(name_ok("Lịch trình tháng 12 #KhanhLinh", "Khánh Linh"))


class Month(unittest.TestCase):
    def setUp(self):
        self.dec = MonthFilter(12, 2026)
        self.jan = MonthFilter(1, 2027)

    def test_month_ok(self):
        self.assertTrue(self.dec.month_ok("LỊCH TRÌNH THÁNG 12 - BÙI CÔNG NAM"))
        self.assertTrue(self.dec.month_ok("Lịch trình Kay Trần tháng 11-12/2026"))
        self.assertTrue(self.dec.month_ok("December schedule 2026"))
        self.assertTrue(self.dec.month_ok("Lịch trình T12 nè"))
        self.assertFalse(self.dec.month_ok("Lịch trình tháng 11/2026 của Pháp Kiều"))
        self.assertFalse(self.dec.month_ok("Lịch tháng 12/2025 của X"))
        self.assertTrue(self.jan.month_ok("LỊCH TRÌNH THÁNG 1 - X"))
        self.assertTrue(self.jan.month_ok("January schedule 2027"))
        self.assertFalse(self.jan.month_ok("Lịch trình tháng 12/2026"))

    def test_post_ok(self):
        self.assertTrue(self.dec.post_ok(["Sunday 1 November 2026 at 14:42"]))
        self.assertTrue(self.dec.post_ok(["2026-12-02T10:00:00Z"]))
        self.assertFalse(self.dec.post_ok(["2025-12-07T13:03:53.000Z"]))
        self.assertFalse(self.dec.post_ok(["Friday 29 November 2024 at 11:29"]))
        self.assertTrue(self.dec.post_ok([]))
        self.assertTrue(self.jan.post_ok(["2026-12-30T10:00:00Z"]))

    def test_date_re(self):
        got = [m.group(0) for m in self.dec.date_re.finditer("05.12 show; 24-26/12 concert; 3/11 no")]
        self.assertEqual(got, ["05.12", "24-26/12"])


class RealName(unittest.TestCase):
    def test_extract(self):
        self.assertEqual(dict(extract_candidates("Muộii có tên thật là Hồ Võ Thanh Thảo, sinh năm 2003")),
                         {"Hồ Võ Thanh Thảo": 1})
        self.assertEqual(dict(extract_candidates("Tên thật của Sơn Tùng là Nguyễn Thanh Tùng.")),
                         {"Nguyễn Thanh Tùng": 1})
        self.assertEqual(dict(extract_candidates("bắt đầu phần được đánh giá tên thật là gì")), {})
        self.assertEqual(dict(extract_candidates("Tên khai sinh: Trần Minh Hiếu Ca sĩ")), {"Trần Minh Hiếu": 1})
        self.assertEqual(dict(extract_candidates("Tên thật: Hà Nội")), {})


class Query(unittest.TestCase):
    def test_build(self):
        r = {"Nghệ sĩ": "Muộii", "Facebook": "https://facebook.com/x"}
        self.assertEqual(build_query("name", r, {}, 12, 2026), "Muộii lịch trình tháng 12")
        self.assertEqual(build_query("fb", r, {}, 12, 2026), "https://facebook.com/x lịch trình tháng 12 năm 2026")
        self.assertIsNone(build_query("real", r, {}, 12, 2026))
        self.assertEqual(build_query("real", r, {"Muộii": "Hồ Võ Thanh Thảo"}, 1, 2027),
                         "Hồ Võ Thanh Thảo lịch trình tháng 1")


if __name__ == "__main__":
    unittest.main()
