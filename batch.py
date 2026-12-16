"""Render a ready-to-schedule batch for manual scheduling in the Instagram app.
Usage: python batch.py <start YYYY-MM-DD> <days> <outdir>
Uses the same picking rules as post.py and appends to state/posted.csv so the next batch continues."""
import os, sys, csv
from datetime import date, timedelta
import post

TIMES = [('morning', '06-30', '6:30 ص'), ('evening', '17-00', '5:00 م'), ('ayah', '21-00', '9:00 م')]


def main():
    start = date.fromisoformat(sys.argv[1]); days = int(sys.argv[2]); out = os.path.abspath(sys.argv[3])
    rows, log = post.load_rows(), post.posted_log()
    index = []
    for d in range(days):
        day = start + timedelta(days=d)
        folder = os.path.join(out, day.isoformat()); os.makedirs(folder, exist_ok=True)
        for slot, hhmm, label in TIMES:
            r = post.pick(slot, rows, log)
            if not r:
                continue
            p, caption = post.build(r, slot)
            name = f"{hhmm}_{slot}"
            post.render(p, os.path.join(folder, name + '.jpg'))
            open(os.path.join(folder, name + '_caption.txt'), 'w', encoding='utf-8').write(caption)
            log.append({'id': r['id'], 'slot': slot})
            index.append([day.isoformat(), label, slot, f"{day.isoformat()}/{name}.jpg", caption, r['id']])
            print(day, slot, r['id'], flush=True)
    with open(os.path.join(out, 'schedule.csv'), 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(['date', 'time', 'slot', 'image', 'caption']); w.writerows([i[:5] for i in index])
    with open(os.path.join(post.ROOT, 'state/posted.csv'), 'a', encoding='utf-8') as f:
        for d, _, slot, _, _, rid in index:
            f.write(f"{rid},{slot},{d},batch\n")


main()
