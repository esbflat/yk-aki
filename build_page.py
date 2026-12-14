"""空き状況 JSON から一覧ページ(1ファイルの HTML)を作る。
usage: python -X utf8 build_page.py data.json out.html [合言葉]
合言葉を渡すと、データを AES-GCM(PBKDF2 で鍵を作る)で暗号化して埋め込む。ページは合言葉を入れるまで中身を出さない。
"""
import sys, json, os, base64, datetime

HERE = os.path.dirname(os.path.abspath(__file__))


def holidays(days):
    t = open(os.path.join(HERE, 'syukujitsu.csv'), 'rb').read().decode('cp932')
    want = {d['date'] for d in days}; out = {}
    for line in t.splitlines()[1:]:
        if ',' not in line: continue
        d, name = line.split(',', 1)
        y, m, dd = d.split('/')
        iso = f'{int(y):04d}-{int(m):02d}-{int(dd):02d}'
        if iso in want: out[iso] = name.strip()
    return out


def encrypt(data, pw):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    from cryptography.hazmat.primitives import hashes
    salt, iv, it = os.urandom(16), os.urandom(12), 200000
    key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=it).derive(pw.encode())
    ct = AESGCM(key).encrypt(iv, json.dumps(data, ensure_ascii=False).encode(), None)
    b = lambda x: base64.b64encode(x).decode()
    return {'salt': b(salt), 'iv': b(iv), 'iter': it, 'ct': b(ct)}


def main(src, out, pw=None):
    data = json.load(open(src, encoding='utf-8'))
    html = open(os.path.join(HERE, 'template.html'), encoding='utf-8').read()
    hol = holidays(data['days'])
    html = html.replace('/*HOL*/{}/*HOL*/', json.dumps(hol, ensure_ascii=False))
    if pw:
        html = html.replace('/*ENC*/null/*ENC*/', json.dumps(encrypt(data, pw)))
    else:
        html = html.replace('/*DATA*/null/*DATA*/', json.dumps(data, ensure_ascii=False, separators=(',', ':')))
    open(out, 'w', encoding='utf-8').write(html)
    print(out, len(html), 'bytes', 'encrypted' if pw else 'plain', 'holidays', hol)


if __name__ == '__main__':
    main(*sys.argv[1:4])
