# 임시: SEIBro 응답 모양 확인용 (확인 뒤 지움)
import requests, re
URL = "https://seibro.or.kr/websquare/engine/proworks/callServletService.jsp"
H = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/126 Safari/537.36",
     "Content-Type": 'application/xml; charset="UTF-8"', "Referer": "https://seibro.or.kr/websquare/control.jsp?w2xPath=/IPORTAL/user/ovsSec/BIP_CNTS10013V.xml&menuNo=921"}
s = requests.Session()
r0 = s.get("https://seibro.or.kr/websquare/control.jsp?w2xPath=/IPORTAL/user/ovsSec/BIP_CNTS10013V.xml&menuNo=921", headers={"User-Agent": H["User-Agent"]}, timeout=30)
print("page", r0.status_code, len(r0.text))
x = s.get("https://seibro.or.kr/IPORTAL/user/ovsSec/BIP_CNTS10013V.xml", headers={"User-Agent": H["User-Agent"]}, timeout=30)
print("xml", x.status_code, len(x.text))
for m in sorted(set(re.findall(r'action[=:]\s*["\']?(\w+)', x.text)))[:40]: print(" action", m)
for m in sorted(set(re.findall(r'task[=:]\s*["\']?([\w.]+)', x.text)))[:20]: print(" task", m)
for m in sorted(set(re.findall(r'<(\w+) value=', x.text)))[:60]: print(" param", m)
i = x.text.find("reqParam"); print(x.text[max(0,i-500):i+2500])
def call(action, **p):
    q = {"MENU_NO": "921", "W2XPATH": "/IPORTAL/user/ovsSec/BIP_CNTS10013V.xml", "PG_START": "1", "PG_END": "50", "S_COUNTRY": "US", **p}
    body = f'<reqParam action="{action}" task="ksd.safe.bip.cnts.OvsSec.process.OvsSecIsinPTask">' + "".join(f'<{k} value="{v}"/>' for k, v in q.items()) + "</reqParam>"
    r = s.post(URL, data=body.encode(), headers=H, timeout=30)
    print("==", action, p, r.status_code, len(r.text)); print(r.text[:1500])
call("getImptFrcurStkSetlAmtList", START_DT="20261216", END_DT="20261218", S_TYPE="2", D_TYPE="4")
call("getImptFrcurStkSetlAmtList", START_DT="20261201", END_DT="20261218", S_TYPE="1", D_TYPE="1")
call("getImptFrcurStkCusRemaList", START_DT="20261217", END_DT="20261217", S_TYPE="1")
