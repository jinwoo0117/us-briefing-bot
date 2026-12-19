# 임시: SEIBro 응답 모양 확인용 (확인 뒤 지움)
import requests, re
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/126 Safari/537.36"
for u in ["https://seibro.or.kr/", "https://seibro.or.kr/websquare/control.jsp?w2xPath=/IPORTAL/user/ovsSec/BIP_CNTS10013V.xml&menuNo=921"]:
    r = requests.get(u, headers={"User-Agent": UA}, timeout=30)
    r.encoding = "utf-8"
    t = r.text; i = t.find("<body")
    print("==", u, r.status_code, r.url, len(t))
    print(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(style|script).*?</\1>", "", t[i:] if i >= 0 else t)))[:1500])
