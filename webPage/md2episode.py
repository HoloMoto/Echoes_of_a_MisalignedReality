# -*- coding: utf-8 -*-
import re
import sys

IMG_MD_RE = re.compile(r'^!\[(.*?)\]\((.+?)\)$')
HR_RE = re.compile(r'^-{3,}$')
SCENE_MARK_RE = re.compile(r'^[ー―─-]{3,}$')
SCENE_BREAK_HTML = '                <p class="scene-break">ーーーー</p>\n\n'


def html_escape(text):
    return (
        text.replace('&', '&amp;')
        .replace('<', '&lt;')
        .replace('>', '&gt;')
        .replace('"', '&quot;')
    )


def illust_html(alt, src):
    filename = src.replace('\\', '/').split('/')[-1]
    return (
        '                <figure class="episode-illust">\n'
        '                    <img src="images/{}" alt="{}">\n'
        '                </figure>\n\n'.format(filename, html_escape(alt))
    )


def md_to_episode_html(path):
    with open(path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    out = []
    i = 0
    pending_break = False
    blank_run = 0

    def emit_break():
        if out and (not out[-1].startswith('                <p class="scene-break">')):
            out.append(SCENE_BREAK_HTML)

    while i < len(lines):
        line = lines[i]
        stripped = line.rstrip()
        if stripped == '':
            blank_run += 1
            if blank_run >= 2:
                pending_break = True
            i += 1
            continue
        if stripped.startswith('Episode ') and ':' in stripped:
            i += 1
            continue
        if HR_RE.match(stripped.strip()) or SCENE_MARK_RE.match(stripped.strip()):
            pending_break = True
            blank_run = 0
            i += 1
            if pending_break:
                emit_break()
                pending_break = False
            continue
        if pending_break:
            emit_break()
            pending_break = False
        blank_run = 0
        img_m = IMG_MD_RE.match(stripped)
        if img_m:
            out.append(illust_html(img_m.group(1), img_m.group(2)))
            i += 1
            continue
        if stripped.startswith('## '):
            title = stripped[3:].strip()
            out.append('<div class="chapter-break">\n<h2>{}</h2>\n</div>\n\n'.format(title))
            i += 1
            continue
        if stripped.startswith('# ') and not stripped.startswith('## '):
            title = stripped[2:].strip()
            out.append('<div class="chapter-break">\n<h2>{}</h2>\n</div>\n\n'.format(title))
            i += 1
            continue
        if re.match(r'^\d{4}年', stripped) and ' ' in stripped:
            out.append('<p class="chapter-date">{}</p>\n\n'.format(stripped))
            i += 1
            continue
        para_lines = []
        while i < len(lines):
            l = lines[i]
            s = l.rstrip()
            if s == '' or HR_RE.match(s.strip()) or SCENE_MARK_RE.match(s.strip()):
                break
            if s.startswith('## ') or (s.startswith('# ') and not s.startswith('## ')):
                break
            if IMG_MD_RE.match(s):
                break
            if re.match(r'^\d{4}年', s) and ' ' in s and not para_lines:
                break
            para_lines.append(s)
            i += 1
        if para_lines:
            html_para = ('<br>\n                '.join(para_lines))
            out.append('                <p>{}</p>\n\n'.format(html_para))
    return ''.join(out)


if __name__ == '__main__':
    path = sys.argv[1] if len(sys.argv) > 1 else 'Story/1AnesthesiaAwareness/4.md'
    out_path = sys.argv[2] if len(sys.argv) > 2 else 'webPage/ep4_body.txt'
    html = md_to_episode_html(path)
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(html)
