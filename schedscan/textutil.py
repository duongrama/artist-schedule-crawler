"""Chuẩn hoá chữ tiếng Việt và các bộ lọc: đúng người (name_ok), đúng tháng (month_ok), ngày đăng (post_ok)."""
import re
import unicodedata

EN_MONTHS = "january february march april may june july august september october november december".split()
KEYWORDS = ("lich", "schedule", "calendar")

# Từ chức năng được phép đứng ngay trước/sau tên (không phải một phần tên người khác)
ALLOW = set(
    "cua si ca nghe trinh lich thang cung va voi nha ban chi anh em co ong ba update updated schedule nam ngay "
    "tai la den gap by of the and with nhe nhoe moi ve cho tu tren hen hop hom ra mat show live dien su kien "
    "concert tour new official fanpage team fc fandom".split()
)


def unacc(s):
    """Bỏ dấu, viết thường (giữ dấu câu)."""
    s = unicodedata.normalize("NFD", s.replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn").lower()


def norm(s):
    """Bỏ dấu, viết thường, chỉ giữ a-z0-9 và khoảng trắng."""
    return re.sub(r"[^a-z0-9 ]", "", unacc(s))


def tokens(s):
    return re.findall(r"\w+", s)


def name_ok(raw, name):
    """True nếu `name` xuất hiện nguyên cụm trong `raw` và không phải một phần tên người khác.

    - Từ ngay trước tên phải là từ chức năng (của, lịch, tháng...) hoặc không có.
    - Từ ngay sau tên không được viết hoa (trừ khi là từ chức năng hoặc hashtag trùng tên).
    - Hashtag viết liền (#KhanhLinh) được chấp nhận nếu khớp đúng cả tên.
    """
    T = tokens(raw)
    N = [norm(w) for w in tokens(name)]
    Tn = [norm(w) for w in T]
    if not N:
        return False
    ns = "".join(N)
    if len(N) > 1 and ns in Tn:
        return True
    for i in range(len(Tn) - len(N) + 1):
        if Tn[i:i + len(N)] != N:
            continue
        if i > 0 and Tn[i - 1].isalpha() and Tn[i - 1] not in ALLOW:
            continue
        j = i + len(N)
        if j < len(T):
            nx = T[j]
            if nx[:1].isupper() and nx.isalpha() and Tn[j] not in ALLOW and Tn[j] != ns:
                continue
        return True
    return False


class MonthFilter:
    """Bộ lọc theo tháng/năm đích."""

    def __init__(self, month, year):
        self.month, self.year = int(month), int(year)
        self.prev = (self.month - 2) % 12 + 1
        self.prev_year = self.year if self.month > 1 else self.year - 1
        m, y, en = self.month, self.year, EN_MONTHS[self.month - 1]
        self.en = en
        self.dec = re.compile(
            rf"thang\s*(\d{{1,2}}\s*[-–&,/va ]+\s*)?0?{m}(?!\d)"
            rf"|\bt0?{m}\b"
            rf"|(?<!\d)0?{m}\s*[/.\-]\s*{y}"
            rf"|\b\d{{1,2}}\s*[-–]\s*0?{m}\s*/\s*{y}"
            rf"|{en}|\b{en[:3]}\b"
        )
        self.date_re = re.compile(rf"(?<!\d)(\d{{1,2}})(?:\s*[-–&]\s*(\d{{1,2}}))?\s*[./]\s*0?{m}(?!\d)")

    def month_ok(self, raw):
        """Tiêu đề nhắc tới tháng đích; nếu có ghi năm thì phải là năm đích."""
        u = unacc(raw)
        yrs = set(re.findall(r"(?<!\d)(20[12]\d)(?!\d)", u))
        if yrs and str(self.year) not in yrs:
            return False
        return bool(self.dec.search(u))

    def post_ok(self, ts_list):
        """Ngày đăng thuộc tháng đích hoặc tháng liền trước. Không đọc được ngày -> True (để duyệt tay)."""
        for t in ts_list:
            m = re.search(r"(20\d\d)-(\d\d)-\d\d", t)
            if m:
                y, mo = int(m.group(1)), int(m.group(2))
            else:
                m = re.search(r"\d{1,2} ([A-Z][a-z]+) (20\d\d)", t)
                if not m or m.group(1).lower() not in EN_MONTHS:
                    continue
                y, mo = int(m.group(2)), EN_MONTHS.index(m.group(1).lower()) + 1
            return (y, mo) in ((self.year, self.month), (self.prev_year, self.prev))
        return True


def title_has_keyword(t_norm):
    return any(k in t_norm for k in KEYWORDS)
