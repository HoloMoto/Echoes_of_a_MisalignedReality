# -*- coding: utf-8 -*-
import re
import sys

IMG_MD_RE = re.compile(r'^!\[(.*?)\]\((.+?)\)$')
HR_RE = re.compile(r'^-{3,}$')
SCENE_MARK_RE = re.compile(r'^[ー―─-]{3,}$')
SCENE_BREAK_HTML = '                <p class="scene-break">ーーーー</p>\n\n'
RUBY_RE = re.compile(r'[（(]([^（(）)\n]{1,120})[）)]')
RUBY_CORE_RE = re.compile(r'[一-龥々〆ヵヶァ-ヶーA-Za-zＡ-Ｚａ-ｚ0-9０-９]')
RUBY_HIRA_RE = re.compile(r'[ぁ-ん]')


def html_escape(text):
    return (
        text.replace('&', '&amp;')
        .replace('<', '&lt;')
        .replace('>', '&gt;')
        .replace('"', '&quot;')
    )


def ruby_base_start(text, end, min_pos=0):
    if end > min_pos and re.match(r'[A-Za-z0-9.?!\'"]', text[end - 1]):
        i = end
        while i > min_pos:
            ch = text[i - 1]
            if re.match(r'[A-Za-z0-9]', ch):
                i -= 1
            elif ch in " -',.:;/?!\"" and i - 1 > min_pos and re.match(r'[A-Za-z0-9]', text[i - 2]):
                i -= 1
            else:
                break
        if i < end:
            return i
    i = end
    while i > min_pos and RUBY_CORE_RE.match(text[i - 1]):
        i -= 1
    while i > min_pos and RUBY_HIRA_RE.match(text[i - 1]):
        j = i - 1
        while j > min_pos and RUBY_HIRA_RE.match(text[j - 1]):
            j -= 1
        hira = text[j:i]
        if (
            j > min_pos
            and re.match(r'[一-龥々〆ヵヶ]', text[j - 1])
            and len(hira) <= 3
            and not re.search(r'[のにはがをへともやたてでし]', hira)
        ):
            i = j
            while i > min_pos and RUBY_CORE_RE.match(text[i - 1]):
                i -= 1
            continue
        break
    return i


def apply_ruby(text):
    out = []
    pos = 0
    for match in RUBY_RE.finditer(text):
        gloss = match.group(1).strip()
        if not gloss:
            continue
        segment = text[pos:match.start()]
        pipe_pos = max(segment.rfind('｜'), segment.rfind('|'))
        has_pipe = pipe_pos != -1 and not re.search(r'[（(）)]', segment[pipe_pos + 1:])
        if not has_pipe and ('。' in gloss or len(gloss) > 60):
            continue
        if has_pipe:
            start = pos + pipe_pos + 1
            emit_end = pos + pipe_pos
        else:
            start = ruby_base_start(text, match.start(), pos)
            emit_end = start
        if start >= match.start():
            continue
        out.append(text[pos:emit_end])
        out.append(
            '<ruby>{}<rt>{}</rt></ruby>'.format(
                html_escape(text[start:match.start()]),
                html_escape(gloss),
            )
        )
        pos = match.end()
    out.append(text[pos:])
    return ''.join(out)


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
            html_para = ('<br>\n                '.join(apply_ruby(line) for line in para_lines))
            out.append('                <p>{}</p>\n\n'.format(html_para))
    return ''.join(out)


if __name__ == '__main__':
    path = sys.argv[1] if len(sys.argv) > 1 else 'Story/1AnesthesiaAwareness/4.md'
    out_path = sys.argv[2] if len(sys.argv) > 2 else 'webPage/ep4_body.txt'
    html = md_to_episode_html(path)
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(html)
