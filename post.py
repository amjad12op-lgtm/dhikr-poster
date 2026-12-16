"""ذِكر. — auto poster.
Usage: python post.py <morning|evening|ayah> [--dry-run]

Picks the next APPROVED row for the slot from content.csv (or CONTENT_CSV_URL,
e.g. a Google Sheet published as CSV), renders it with template.html, pushes the
JPEG to the repo, publishes it to Instagram, and logs it in state/posted.csv.
Quran text is NEVER typed by hand: it is read verbatim from quran_quranenc_uthmani.json
by surah/ayah number.
"""
import csv, io, json, os, re, subprocess, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.abspath(__file__))
# Instagram-Login tokens (IGAA...) use graph.instagram.com; Facebook/system-user tokens (EAA...) use graph.facebook.com.
_TOK = os.environ.get('IG_ACCESS_TOKEN', '').strip()
API = 'https://graph.facebook.com/v25.0' if _TOK.startswith('EA') else 'https://graph.instagram.com/v25.0'
AR_DIGITS = str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩')
HASHTAGS = '#ذكر #أذكار #قرآن #فاذكروني_أذكركم'


def load_rows():
    url = os.environ.get('CONTENT_CSV_URL')
    data = urllib.request.urlopen(url).read().decode('utf-8-sig') if url else \
        open(os.path.join(ROOT, 'content.csv'), encoding='utf-8-sig').read()
    return list(csv.DictReader(io.StringIO(data)))


def posted_log():
    with open(os.path.join(ROOT, 'state/posted.csv'), encoding='utf-8') as f:
        return list(csv.DictReader(f))


MAX_AYAH_CHARS = 300  # longer ayat don't fit one image at a readable size, so the auto mode skips them


def auto_ayah(done):
    """Next ayah in Mushaf order (1:1, 1:2, ...) that hasn't been posted. Text is never chosen by hand."""
    q = json.load(open(os.path.join(ROOT, 'quran_quranenc_uthmani.json'), encoding='utf-8'))
    for S in q:
        for i, v in enumerate(S['verses'], 1):
            rid = f"q_{S['id']}_{i}"
            if rid not in done and len(v['text']) <= MAX_AYAH_CHARS:
                return dict(id=rid, kind='quran', slot='ayah', surah=S['id'], ayah=i)
    return None


def pick(slot, rows, log):
    if slot == 'ayah':
        done = {l['id'] for l in log if l['slot'] == 'ayah'}
        for r in rows:  # a specific approved ayah goes first
            if r['status'].strip().lower() == 'approved' and r['slot'] == 'ayah' and r['id'] not in done:
                return r
        return auto_ayah(done) if os.environ.get('AYAH_MODE', 'auto') == 'auto' else None
    # adhkar cycle forever: the approved dhikr this slot posted longest ago (never-posted first, in file order)
    ok = {'morning': ('morning', 'both'), 'evening': ('evening', 'both')}[slot]
    last = {}
    for n, l in enumerate(log):
        if l['slot'] == slot:
            last[l['id']] = n
    cands = [r for r in rows if r['status'].strip().lower() == 'approved' and r['slot'] in ok]
    return min(cands, key=lambda r: last.get(r['id'], -1)) if cands else None


THEME = {'morning': ('morning', 'أذكار الصباح'), 'evening': ('evening', 'أذكار المساء'),
         'ayah': ('night', '')}


def build(r, slot):
    theme, time_label = THEME[slot]
    if r['kind'] == 'quran':
        q = json.load(open(os.path.join(ROOT, 'quran_quranenc_uthmani.json'), encoding='utf-8'))
        s, v = int(r['surah']), int(r['ayah'])
        S = q[s - 1]
        text = S['verses'][v - 1]['text']
        ref = f"سورة {S['name']} · {v}"
        post = dict(theme=theme, time=time_label, kind='quran', text=text, ref=ref, count='')
        caption = f"{text}\n\n﴿ {ref} ﴾\n\n{HASHTAGS}"
    else:
        lab = time_label.split(' · ')[0]
        post = dict(theme=theme, time=time_label, kind='dhikr', text=r['text'], ref=r.get('ref_ar', ''),
                    count=r.get('count_ar', ''))
        extra = ' · '.join(x for x in (r.get('count_ar', ''), r.get('ref_ar', '')) if x)
        caption = f"{lab}\n\n{r['text']}" + (f"\n\n{extra}" if extra else '') + f"\n\n{HASHTAGS}"
    return post, caption


def render(post, out_jpg):
    tpl = open(os.path.join(ROOT, 'template.html'), encoding='utf-8').read()
    html = re.sub(r'/\*DATA\*/.*?/\*END\*/', lambda m: json.dumps(post, ensure_ascii=False), tpl, flags=re.S)
    tmp = os.path.join(ROOT, '_tmp.html'); png = out_jpg[:-4] + '.png'
    open(tmp, 'w', encoding='utf-8').write(html)
    chrome = os.environ.get('CHROME', 'google-chrome')
    for _ in range(4):  # headless Chrome sometimes captures before the last paint (blank white strip): retry
        subprocess.run([chrome, '--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars',
                        '--allow-file-access-from-files', '--window-size=1080,1350', '--virtual-time-budget=5000',
                        '--screenshot=' + png, 'file://' + tmp], check=True, capture_output=True)
        white = subprocess.check_output(['convert', png, '-crop', '1080x40+0+1310', '+repage', '-fill', 'black',
                                         '+opaque', 'white', '-format', '%[fx:mean]', 'info:']).decode()
        if float(white) == 0:
            break
    subprocess.run(['convert', png, '-quality', '93', out_jpg], check=True)
    os.remove(png); os.remove(tmp)


def git(*a):
    subprocess.run(['git', '-C', ROOT, *a], check=True)


def ig(path, params):
    params['access_token'] = os.environ['IG_ACCESS_TOKEN']
    req = urllib.request.Request(f'{API}/{path}', data=urllib.parse.urlencode(params).encode(), method='POST')
    return json.load(urllib.request.urlopen(req))


def ig_get(path, params):
    params['access_token'] = os.environ['IG_ACCESS_TOKEN']
    return json.load(urllib.request.urlopen(f'{API}/{path}?' + urllib.parse.urlencode(params)))


def main():
    slot = sys.argv[1]; dry = '--dry-run' in sys.argv
    rows, log = load_rows(), posted_log()
    r = pick(slot, rows, log)
    if not r:
        print(f'No approved, unposted content left for slot "{slot}". Nothing posted.'); return
    post, caption = build(r, slot)
    rel = f"posts/{r['id']}.jpg"
    render(post, os.path.join(ROOT, rel))
    print('Rendered', rel); print(caption)
    if dry:
        return
    git('add', rel); git('commit', '-m', f"render {r['id']}"); git('push')
    sha = subprocess.check_output(['git', '-C', ROOT, 'rev-parse', 'HEAD']).decode().strip()
    url = f"https://raw.githubusercontent.com/{os.environ['GITHUB_REPOSITORY']}/{sha}/{rel}"
    uid = os.environ['IG_USER_ID']
    c = ig(f'{uid}/media', {'image_url': url, 'caption': caption})['id']
    for _ in range(30):
        if ig_get(c, {'fields': 'status_code'}).get('status_code') == 'FINISHED':
            break
        time.sleep(5)
    media = ig(f'{uid}/media_publish', {'creation_id': c})['id']
    with open(os.path.join(ROOT, 'state/posted.csv'), 'a', encoding='utf-8') as f:
        f.write(f"{r['id']},{slot},{datetime.now(timezone.utc).isoformat(timespec='seconds')},{media}\n")
    git('add', 'state/posted.csv'); git('commit', '-m', f"posted {r['id']}"); git('push')
    print('Published', media)


if __name__ == '__main__':
    main()
