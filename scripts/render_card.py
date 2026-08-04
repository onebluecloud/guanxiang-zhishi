#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""命盘卡渲染器 · 一套模板读参数出卡

用法：
    python scripts/render_card.py --stem 乙 --star 七杀 --out ./card
    python scripts/render_card.py --stem 癸 --star "天机+太阴" --out ./card --borrowed

产出按环境能力降级（见 SKILL.md「命盘卡」一节）：
    A 级  能截图        → card.png（首选）
    B 级  只能写文件    → card.html，提示用浏览器打开另存
    C 级  只能输出文本  → 卡面内容的文字版

★ 本脚本只负责「拿到组合 → 出卡」。什么时候该出卡、出几张，
   是 SKILL.md 的使用模式规则，不在这里判断。
"""
import argparse, base64, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(os.path.dirname(HERE), 'assets')

YANG = set('甲丙戊庚壬')
WUXING = {'甲': '木', '乙': '木', '丙': '火', '丁': '火', '戊': '土',
          '己': '土', '庚': '金', '辛': '金', '壬': '水', '癸': '水'}
IMAGERY = {'甲': '参天之木', '乙': '藤萝之木', '丙': '太阳之火', '丁': '灯烛之火',
           '戊': '山岳之土', '己': '田园之土', '庚': '刀剑之金', '辛': '珠玉之金',
           '壬': '江河之水', '癸': '雨露之水'}

# 主星名字体由日主天干选用，依据包内十干性情表（core/推理原则.md 十干性情节）
# （不用主星动静：动静分类无统一二分法，可靠依据只覆盖 6 颗星，且天机/廉贞两派相反）
FONT_BY_STEM = {
    '丙': ('LiuJianMaoCao', '狂草', '丙火猛烈，欺霜侮雪'),
    '壬': ('LiuJianMaoCao', '狂草', '壬水通河，能泄金气'),
    '甲': ('ZhiMangXing', '行书', '甲木参天，脱胎要火'),
    '庚': ('ZhiMangXing', '行书', '庚金刚健，得水而清'),
    '戊': ('MaShanZheng', '毛笔楷', '戊土固重，既中且正'),
    '己': ('MaShanZheng', '毛笔楷', '己土卑湿，中正蓄藏'),
    '乙': ('LongCang', '手写随形', '乙木虽柔，藤萝系甲'),
    '癸': ('LongCang', '手写随形', '癸水至弱，达于天津'),
    '丁': ('LXGWWenKai', '工整楷', '丁火柔中，内性昭融'),
    '辛': ('LXGWWenKai', '工整楷', '辛金温润，喜母而灭'),
}
NAME_SIZE = {'单峰': 150, '双峰': 128, '平缓': 104}


def lum(h):
    c = str(h or '').lstrip('#')
    if len(c) != 6:
        return 0.0
    def f(i):
        v = int(c[i:i + 2], 16) / 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(0) + 0.7152 * f(2) + 0.0722 * f(4)


def contrast(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def jitter(seed, i):
    """确定性微抖动 —— 真书法每字姿态各异，字体则整齐如印刷。
    同一张卡永远抖成同一个样，不用随机数。"""
    h = 0
    s = f'{seed}·{i}'
    for ch in s:
        h = (h * 31 + ord(ch)) % 100003
    return ((h % 61) - 30) / 10, ((h // 61 % 15) - 7) / 2, 1 + ((h // 977 % 13) - 6) / 200


def esc(s):
    return (str(s if s is not None else '')
            .replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;'))


def load_cards():
    with open(os.path.join(ASSETS, 'cards.json'), encoding='utf-8') as f:
        return json.load(f)


def find_card(cards, stem, star):
    for c in cards:
        if c['g'] == stem and c['s'] == star:
            return c
    return None


def write_fonts(outdir):
    """把 base64 字体解出来放到输出目录旁边，HTML 用相对路径引用。
    不内嵌进 HTML —— 内嵌会让每个 HTML 涨到几百 KB。"""
    p = os.path.join(ASSETS, 'fonts-b64.json')
    if not os.path.exists(p):
        return False
    with open(p, encoding='utf-8') as f:
        data = json.load(f)
    fdir = os.path.join(outdir, 'fonts')
    os.makedirs(fdir, exist_ok=True)
    for k, b64 in data.get('fonts', {}).items():
        with open(os.path.join(fdir, k + '.ttf'), 'wb') as fp:
            fp.write(base64.b64decode(b64))
    return True


def render_html(card, borrowed=False, has_fonts=True):
    v = card['v']
    stem, star, title = card['g'], card['s'], card['t']
    fam, fam_label, fam_src = FONT_BY_STEM.get(stem, ('LXGWWenKai', '工整楷', ''))
    gate = '克制闸' if v['rel'] == '比和' else ('撞闸' if v['rel'] == '相克' else '和闸')
    vol = v['vol']
    yang = stem in YANG
    size = NAME_SIZE.get(vol, 104)

    clash, harmony, quiet = gate == '撞闸', gate == '和闸', gate == '克制闸'
    # 缩略图生存闸：非撞闸 + 平缓 = 两票全低，在 feed 尺度必糊 → 上区反白补一票
    rescue = (not clash) and vol == '平缓'

    bg, ink, ac = v['bg'], v['ink'], v['ac']
    top_bg = ac if clash else (ink if rescue else bg)
    top_ink = '#F4F4F2' if clash else (bg if rescue else ink)
    line_color = 'rgba(0,0,0,.22)' if yang else 'rgba(0,0,0,.12)'
    pad = 76 if yang else 88
    row_pad = 15 if yang else 18
    border = f'border:8px solid {ink};' if harmony else ''

    # 末行强调色可读性闸：对比不足就回退墨色，改用字重强调
    use_ac = (quiet or clash) and contrast(bg, ac) >= 4.5
    acc_row = ac if use_ac else ink
    acc_w = (600 if quiet else 400) if use_ac else 600

    name_html = ''
    for i, ch in enumerate(str(title)):
        rot, dy, sc = jitter(stem + star, i)
        name_html += (f'<span style="display:inline-block;transform:rotate({rot}deg) '
                      f'translateY({dy}px) scale({sc:.3f})">{esc(ch)}</span>')

    face = ''
    if has_fonts:
        face = (f'@font-face{{font-family:"CardFont";src:url("fonts/{fam}.ttf") format("truetype");}}\n')
    name_font = '"CardFont", serif' if has_fonts else '"KaiTi","STKaiti",serif'

    cells = ''.join(
        f'<div class="row"><span class="lb">{esc(c[0])}</span>'
        f'<span class="tx">{esc(c[1])}</span>'
        f'<span class="src">{esc(c[2])}</span></div>'
        for c in card['c'])

    borrow_note = ''
    if borrowed:
        borrow_note = ('<div class="borrow">命宫无主星，借对宫论 · 借星</div>')

    return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>{esc(stem)}·{esc(star)} {esc(title)}</title>
<style>
{face}*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{background:#DCDCDC}}
.cp{{width:1080px;height:1440px;overflow:hidden;background:{bg};color:{ink};
 font-family:"MiSans","PingFang SC","Microsoft YaHei",sans-serif;display:flex;flex-direction:column;{border}}}
.top{{background:{top_bg};color:{top_ink};padding:{pad-14}px {pad}px {pad-24}px;
 {'' if clash else f'border-bottom:1px solid {line_color};'}}}
.eyebrow{{display:flex;justify-content:space-between;align-items:baseline;font-size:24px;letter-spacing:.28em;opacity:.66}}
.stem{{margin-top:{38 if yang else 44}px;font-size:34px;font-weight:600;letter-spacing:.14em;opacity:.82}}
.name{{margin-top:4px;font-family:{name_font};font-weight:400;font-size:{size}px;line-height:1.1;letter-spacing:.05em}}
.fnote{{margin-top:10px;font-size:20px;letter-spacing:.08em;opacity:.42}}
.pair{{margin-top:12px;font-size:23px;letter-spacing:.1em;opacity:.6}}
.borrow{{margin-top:12px;font-size:22px;letter-spacing:.08em;opacity:.75;
 border:1px solid currentColor;display:inline-block;padding:5px 14px}}
.reading{{margin-top:{28 if yang else 34}px;font-size:31px;line-height:1.62;opacity:.92;max-width:880px}}
.bot{{flex:1;padding:{34 if yang else 40}px {pad}px {pad-32}px;display:flex;flex-direction:column}}
.rows{{flex:1;display:flex;flex-direction:column;justify-content:space-evenly}}
.row{{display:flex;align-items:baseline;gap:26px;padding:{row_pad}px 0;border-bottom:1px solid {line_color}}}
.row:first-child{{border-top:1px solid {line_color}}}
.row:last-child .tx{{color:{acc_row};font-weight:{acc_w}}}
.lb{{width:226px;flex:none;font-size:26px;font-weight:600;opacity:.58;letter-spacing:.04em}}
.tx{{flex:1;font-size:34px;letter-spacing:.01em}}
.src{{flex:none;font-size:20px;opacity:.42;letter-spacing:.06em}}
.receipt{{margin-top:auto;padding-top:30px;display:flex;align-items:flex-end;gap:52px}}
.rz{{font-size:23px;line-height:1.9;opacity:.62}} .rz b{{font-weight:600;opacity:1}}
.gate{{margin-left:auto;text-align:right;font-size:21px;opacity:.42;line-height:1.8}}
.foot{{margin-top:26px;padding-top:18px;border-top:1px solid {line_color};
 display:flex;justify-content:space-between;font-size:21px;opacity:.45;letter-spacing:.05em}}
</style></head><body>
<div class="cp">
 <div class="top">
  <div class="eyebrow"><span>观 象 知 时</span><span>命盘卡 · 八字 × 紫微</span></div>
  <div class="stem">{esc(stem)}{WUXING.get(stem,'')} · {IMAGERY.get(stem,'')}</div>
  <div class="name">{name_html}</div>
  <div class="fnote">{fam_label}　{fam_src}</div>
  <div class="pair">干侧「{esc(card['gp'])}」 × 星侧「{esc(card['sp'])}」</div>
  {borrow_note}
  <div class="reading">{esc(card['r'])}</div>
 </div>
 <div class="bot">
  <div class="rows">{cells}</div>
  <div class="receipt">
   <div class="rz">日主 <b>{esc(stem)}{WUXING.get(stem,'')}</b>　命宫主星 <b>{esc(star)}</b><br>每一格都挂着盘面出处</div>
   <div class="gate">{esc(v['rel'])} · {gate}<br>{'阳干' if yang else '阴干'} · {esc(vol)}</div>
  </div>
  <div class="foot"><span>搜「观象知时」接着问</span><span>传统视角的倾向描述，非事实断言</span></div>
 </div>
</div></body></html>'''


def as_text(card, borrowed=False):
    v = card['v']
    L = [f"【{card['g']}{WUXING.get(card['g'],'')}·{card['s']}】{card['t']}",
         f"干侧「{card['gp']}」× 星侧「{card['sp']}」"]
    if borrowed:
        L.append('命宫无主星，借对宫论 · 借星')
    L += ['', card['r'], '']
    for c in card['c']:
        L.append(f"  {c[0]}　{c[1]}　（{c[2]}）")
    L += ['', f"{v['rel']} · {v['vol']}　每一格都挂着盘面出处",
          '传统视角的倾向描述，非事实断言']
    return '\n'.join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--stem', required=True, help='日主天干，如 乙')
    ap.add_argument('--star', required=True, help='命宫主星，双星写作 天机+太阴')
    ap.add_argument('--out', default='./card', help='输出目录')
    ap.add_argument('--borrowed', action='store_true', help='命宫空宫、借对宫主星')
    ap.add_argument('--text-only', action='store_true', help='强制只出文字版')
    a = ap.parse_args()

    cards = load_cards()
    card = find_card(cards, a.stem, a.star)
    if card is None:
        print(f'未找到组合：{a.stem}·{a.star}', file=sys.stderr)
        print('提示：双星请写成「天机+太阴」形式；空宫请用对宫主星并加 --borrowed', file=sys.stderr)
        sys.exit(2)

    if a.text_only:
        print(as_text(card, a.borrowed))
        return

    try:
        os.makedirs(a.out, exist_ok=True)
        has_fonts = write_fonts(a.out)
        html_path = os.path.join(a.out, f'{a.stem}-{a.star}.html')
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(render_html(card, a.borrowed, has_fonts))
    except OSError as e:
        # C 级：连文件都写不了
        print(f'（本环境无法写文件：{e}）\n', file=sys.stderr)
        print(as_text(card, a.borrowed))
        return

    # A 级：尝试截图
    try:
        from playwright.sync_api import sync_playwright
        png = os.path.join(a.out, f'{a.stem}-{a.star}.png')
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page(viewport={'width': 1080, 'height': 1440})
            pg.goto('file://' + os.path.abspath(html_path).replace('\\', '/'))
            pg.wait_for_timeout(600)
            pg.screenshot(path=png)
            b.close()
        print(f'PNG: {png}')
        return
    except Exception as e:
        # B 级：给 HTML
        print(f'HTML: {html_path}')
        print('（本环境未能截图，用浏览器打开该文件，右键即可另存为图片）')
        print(f'  截图不可用的原因：{type(e).__name__}')


if __name__ == '__main__':
    main()
