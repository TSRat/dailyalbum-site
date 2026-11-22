"""Render the four edition/language homepages from one maintained template."""
from datetime import date
from pathlib import Path
import argparse
import os
from html import escape
from english_typography import format_english_document

ROOT = Path(__file__).resolve().parents[1]
# Inline the small app mark so embedded browsers do not need a separate image request.
import base64
APP_ICON_URI = "data:image/png;base64," + base64.b64encode((ROOT / "assets/app-icon-96.png").read_bytes()).decode("ascii")

# A reload starts the homepage at its first screen; ordinary anchor visits stay native.
RELOAD_START_SCRIPT = """<script>
    (() => {
      const navigation = performance.getEntriesByType('navigation')[0];
      if (navigation?.type !== 'reload') return;
      const previousRestoration = history.scrollRestoration;
      history.scrollRestoration = 'manual';
      if (location.hash) history.replaceState(history.state, '', location.pathname + location.search);
      const reset = () => window.scrollTo({ top: 0, left: 0, behavior: 'instant' });
      reset();
      addEventListener('pageshow', () => {
        reset();
        requestAnimationFrame(() => {
          reset();
          history.scrollRestoration = previousRestoration;
        });
      }, { once: true });
    })();
  </script>"""

COPY = {'zh': {'lang': 'zh-Hans',
        'brand': '每日专辑！',
        'title': '留点偶然，听张专辑',
        'description': '从你选择的榜单中随机发现一张专辑，在常用音乐平台聆听，再留下自己的评分与短评。',
        'nav': ['使用方式', '专辑与记录', '常见问题'],
        'support': '支持',
        'language': 'English',
        'skip': '跳到正文',
        'kicker': '专辑发现与聆听记录',
        'headline': '留点偶然。<br><em>听张专辑。</em>',
        'intro': '下一张听什么？从你选择的榜单里，随机遇见一张专辑。去熟悉的音乐平台聆听，再留下属于自己的感受。',
        'cta': '看看怎么用',
        'status': 'App Store 首发准备中',
        'release': '查看发行状态',
        'scene_label': '一次聆听，从这里开始',
        'today': '今日专辑',
        'sample': '一张，留给今天。',
        'sample_sub': '从已启用的榜单中发现',
        'sample_tag': '完整专辑 慢慢听',
        'swap': '换一张',
        'scene_steps': ['发现', '聆听', '记录'],
        'caption': '聆听流程示意 按当前功能简化呈现',
        'platform_label': '本版支持的音乐平台',
        'platform_note': '音乐在所选平台播放，曲库与订阅要求以平台为准。',
        'ritual_kicker': '从选择，到听见',
        'ritual_title': '把下一张交给偶然，<br>把感受留给自己。',
        'ritual_intro': '先决定从哪里出发，之后的聆听按你的节奏来。',
        'steps': [['选一份想探索的榜单', '启用感兴趣的专辑榜单，App 会从你选择的范围中随机推荐专辑。', '选择范围'],
                  ['遇见一张，慢慢听完', '前往常用音乐平台聆听。没听完的专辑会留到第二天；听完后，也可以再听一张。', '跟随自己的节奏'],
                  ['听过以后，留下你的判断', '听完后手动标记听过，可以评分，也可以暂时留空。标记后，还能写下私人短评。', '记录自己的感受']],
        'journal_kicker': '专辑与记录',
        'journal_title': '听过的专辑，<br>慢慢成为你的收藏。',
        'journal_intro': '从今日专辑开始，沿着榜单继续探索。听过之后，在统计里回看自己的记录。',
        'journal_items': [['今日', '从已启用的榜单中发现今天的专辑。'],
                          ['排行榜', '按各榜单的原始顺序浏览专辑。'],
                          ['统计', '回看聆听历史和本周、本月的基础统计。']],
        'journal_art_title': '属于你的聆听手记',
        'journal_art_sub': '专辑 / 评分 / 短评',
        'journal_art_note': '每一次认真听见，都可以留下。',
        'data_kicker': '记录的去向，由你决定',
        'data_title': '不必注册。<br>从自己的设备开始。',
        'data_body': '聆听历史、评分与短评默认保存在设备上，没有账号同步。你可以主动导出完整备份，也可以导出 CSV，整理或分析自己的记录。',
        'data_detail': '完整备份可用于恢复；CSV 用于阅读与分析，不能恢复。',
        'privacy': '隐私说明',
        'backup': '备份与使用帮助',
        'faq_kicker': '开始之前',
        'faq_title': '你可能还想知道',
        'faq': [['可以在哪些平台听？', '本版支持 {providers}。从专辑页面打开所选平台，听完后回到 App 记录。曲库和播放条件以各平台为准。'],
                ['推荐会根据我的播放历史变化吗？', 'App 从你启用的专辑榜单中随机推荐，不读取音乐平台的播放历史。你在 App 中标记听过的专辑，会从后续的每日推荐中排除。'],
                ['今天没有听完怎么办？', '没听完的专辑会留到第二天，可以继续听。聆听记录由你手动保存，评分可以留空。']],
        'download_question': '现在可以下载吗？',
        'download_answer': '公开版正在准备首发。正式上架后，下载链接会出现在发行状态一栏。',
        'closing_kicker': '发行进度',
        'closing_title': '下一张，<br>等你来听。',
        'closing_body': '面向 iPhone 和 iPad 的公开版尚未开放下载。正式上架后，此处会提供本版的 App Store 链接。',
        'sources': '榜单与资料来源',
        'contact': '联系作者',
        'creator': 'TSRat 的独立作品',
        'footer': ['隐私', '支持', '来源']},
 'en': {'lang': 'en',
        'brand': 'Daily!Album',
        'title': 'A little chance. A whole album.',
        'description': 'Discover a random album from the lists you choose, listen on your usual music '
                       'service, and keep your own ratings and short reviews.',
        'nav': ['How it works', 'Albums & records', 'Questions'],
        'support': 'Support',
        'language': '中文',
        'skip': 'Skip to content',
        'kicker': 'Album discovery & listening journal',
        'headline': 'A little chance.<br><em>A whole album.</em>',
        'intro': 'What will you listen to next? Discover a random album from the lists you choose. Listen on '
                 'your usual music service, then write down what stayed with you.',
        'cta': 'See how it works',
        'status': 'Preparing for App Store release',
        'release': 'Release status',
        'scene_label': 'A listening session starts here',
        'today': 'Today’s album',
        'sample': 'One record.<br>Time to listen.',
        'sample_sub': 'Drawn from your enabled lists',
        'sample_tag': 'A whole album At your pace',
        'swap': 'Swap album',
        'scene_steps': ['Discover', 'Listen', 'Record'],
        'caption': 'Listening flow A simplified illustration',
        'platform_label': 'Supported music services',
        'platform_note': 'Music plays on the service you choose. Catalogues and subscription requirements vary.',
        'ritual_kicker': 'From choosing to listening',
        'ritual_title': 'Let chance choose the record.<br>Make up your own mind.',
        'ritual_intro': 'Choose your starting point, then listen at your own pace.',
        'steps': [['Choose a list to explore',
                   'Enable the album lists that interest you. The app picks albums at random from the lists '
                   'you choose.',
                   'Choose your lists'],
                  ['Find one. Hear the whole thing.',
                   'Open the album on your usual music service. An unfinished album carries over to the next '
                   'day. Once you finish, you can listen to another.',
                   'Listen at your pace'],
                  ['Keep your own listening journal',
                   'After listening, mark the album as heard. Add a rating if you like, or leave it blank. '
                   'You can then write a private short review.',
                   'Record your listen']],
        'journal_kicker': 'Albums & records',
        'journal_title': 'Every album heard.<br> A collection of your own.',
        'journal_intro': 'Start with today’s album. Explore a list in its original order, then revisit your listening history and weekly or monthly stats.',
        'journal_items': [['Today', 'Discover today’s album from your enabled lists.'],
                          ['Rankings', 'Browse albums in each list’s original order.'],
                          ['Statistics', 'Revisit your listening history and weekly or monthly stats.']],
        'journal_art_title': 'Your listening journal',
        'journal_art_sub': 'ALBUM / RATING / REVIEW',
        'journal_art_note': 'A place for what stays with you.',
        'data_kicker': 'Your records, your choice',
        'data_title': 'No account needed.<br>Start on your own device.',
        'data_body': 'Listening history, ratings, and short reviews stay on your device by default, with no '
                     'account sync. Export a full backup to keep a copy, or a CSV to organise and analyse '
                     'your records.',
        'data_detail': 'Full backups can be restored. CSV is for reading and analysis and cannot be '
                       'restored.',
        'privacy': 'Privacy information',
        'backup': 'Backup & usage help',
        'faq_kicker': 'Before you begin',
        'faq_title': 'A few things to know',
        'faq': [['Which music services can I use?',
                 'This edition supports {providers}. Open an album on the service you choose, then return '
                 'to the app to log your listen. Each service sets its own catalogue and playback requirements.'],
                ['Does it use my playback history?',
                 'The app picks albums at random from your enabled lists. It does not read your music '
                 'service’s playback history. Albums you mark as heard in the app are excluded from future '
                 'daily picks.'],
                ['What if I haven’t finished today’s album?',
                 'An unfinished album carries over to the next day, so you can keep listening. You save your '
                 'listening records manually, and ratings are optional.']],
        'download_question': 'Can I download it now?',
        'download_answer': 'The first public release is in preparation. Once the app is available, the '
                           'download link will appear in the release status section.',
        'closing_kicker': 'Release status',
        'closing_title': 'Your next record<br>is out there.',
        'closing_body': 'The public app for iPhone and iPad is not available to download yet. This section will link to this edition on the App Store once it is available.',
        'sources': 'Album lists & sources',
        'contact': 'Contact the creator',
        'creator': 'An independent project by TSRat',
        'footer': ['Privacy', 'Support', 'Sources']}}
RELEASE_STATUS_CHECKED = '2026-11-19'
LANDING_STYLE_VERSION = '20261119-platforms'
PAGES = [('cn/index.html','zh','cn','en/cn/'),('en/cn/index.html','en','cn','cn/'),('global/index.html','en','global','global/zh/'),('global/zh/index.html','zh','global','global/')]

# Isolated illustration labels; final wording is integrated from the Writer freeze.
DEMO_COPY = {'zh': {'captions': ['榜单选择示意', '平台跳转示意', '聆听记录示意'],
        'alts': ['榜单选择示意：Rolling Stone 与 Apple Music 榜单已启用，NME 未启用；App 从已启用的榜单中随机推荐专辑。',
                 '平台跳转示意：同一张示意专辑可前往 {services} 聆听。',
                 '聆听记录示意：手动标记听过后，可评分并写私人短评；示例评分为 8.5 / 10，短评由用户保存。'],
        'lists': '专辑榜单',
        'scope': '已启用的榜单',
        'discover': '发现一张专辑',
        'album': '今日专辑',
        'external': '前往音乐平台',
        'heard': '手动标记听过',
        'rating': '我的评分',
        'note': '私人短评',
        'placeholder': '写下这次聆听留下的想法……',
        'save': '保存',
        'saved': '短评已保存',
        'services': {'cn': ['Apple Music', '网易云音乐', 'QQ 音乐'], 'global': ['Apple Music', 'Spotify']}},
 'en': {'captions': ['List selection example', 'Listening on a music service', 'Listening record example'],
        'alts': ['List selection example: Rolling Stone and Apple Music lists are enabled; NME '
                 'is off. The app picks an album at random from the enabled lists.',
                 'External listening example: the same illustrated album can be opened in {services} for '
                 'listening.',
                 'Listening record example: after manually marking the album as heard, the user can rate it '
                 'and write a private short review. The example rating is 8.5 / 10; the user saves the '
                 'review.'],
        'lists': 'Album lists',
        'scope': 'Enabled lists',
        'discover': 'Discover an album',
        'album': 'Today’s album',
        'external': 'Open on a music service',
        'heard': 'Manually mark as heard',
        'rating': 'My rating',
        'note': 'Private short review',
        'placeholder': 'Write what stayed with you from this listen…',
        'save': 'Save',
        'saved': 'Review saved',
        'services': {'cn': ['Apple Music', 'NetEase Cloud Music', 'QQ Music'],
                     'global': ['Apple Music', 'Spotify']}}}


def render_operation_demo(index, locale, edition):
    d = DEMO_COPY[locale]
    label = lambda key: escape(d[key])
    services = d['services'][edition]
    alt = d['alts'][index - 1].format(services=', '.join(services))
    if index == 1:
        rows = ''.join(
            f'<div class="demo-list-row{ " is-selected" if selected else ""}">'
            f'<span>{name}</span><i class="demo-toggle"><b></b></i></div>'
            for name, selected in [('Rolling Stone', True), ('Apple Music', True), ('NME', False)]
        )
        content = (f'<div class="demo-label">{label("lists")}</div><div class="demo-lists">{rows}</div>'
                   f'<div class="demo-scope"><span>{label("scope")}</span><i>→</i><strong>{label("discover")}</strong></div>')
    elif index == 2:
        destinations = ''.join(f'<div class="demo-service"><span>{escape(name)}</span><i>↗</i></div>' for name in services)
        content = (f'<div class="demo-album"><div class="demo-cover"><i></i><b></b></div><span>{label("album")}</span></div>'
                   f'<span class="demo-handoff">→</span><div class="demo-destinations"><div class="demo-label">{label("external")}</div>{destinations}</div>')
    else:
        content = (f'<div class="demo-heard"><i>✓</i><span>{label("heard")}</span></div>'
                   f'<div class="demo-record-fields"><div class="demo-rating"><span class="demo-label">{label("rating")}</span><strong>8.5<small>/ 10</small></strong></div>'
                   f'<div class="demo-note"><span class="demo-label">{label("note")}</span><span class="demo-note-field">{label("placeholder")}</span></div></div>'
                   f'<div class="demo-save"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 3h12l4 4v14H3V3h2Zm2 0v7h10V3M7 21v-7h10v7"/></svg><strong>{label("saved")}</strong></div>')
    return (f'<figure class="operation-demo operation-demo-{index}" role="img" aria-label="{escape(alt, quote=True)}">'
            f'<div class="demo-drawing" aria-hidden="true">{content}</div>'
            f'<figcaption aria-hidden="true">{escape(d["captions"][index - 1])}</figcaption></figure>')



# Deliberately neutral placeholders; no real album or artist metadata.
LIBRARY_ITEMS = range(1, 7)

def render_library(locale, edition):
    zh = locale == 'zh'
    labels = ['今日', '排行榜', '统计'] if zh else ['Today', 'Rankings', 'Statistics']
    leads = ['遇见今天的专辑', '沿着榜单继续探索', '回看自己的聆听'] if zh else ['Meet today’s album', 'Follow a list', 'Look back at your listening']
    descriptions = [
        '从已启用的榜单中遇见一张专辑，去常用平台聆听，再手动留下记录。',
        '保留每份榜单的原始顺序，找到下一张想听的。',
        '回看聆听历史，查看本周、本月的完成次数、评分与估算聆听时长。',
    ] if zh else [
        'Discover an album from your enabled lists, listen on your usual service, then record your listen.',
        'Browse each list in its original order to find what to hear next.',
        'Revisit your listening history and explore weekly or monthly completions, ratings and estimated listening time.',
    ]
    icons = [
        '<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5"/>',
        '<path d="M9 5h12M9 12h12M9 19h12M3 5h1M3 12h1M3 19h1"/>',
        '<path d="M4 3v17h17M8 15v-4m5 4V6m5 9V9"/>',
    ]
    keys = ['today', 'rankings', 'stats']
    tabs = ''.join(f'<a class="library-tab" id="library-tab-{key}" href="#library-{key}"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" aria-hidden="true">{icon}</svg><span><strong>{label}</strong><span>{lead}</span></span><span class="library-tab-index" aria-hidden="true">0{i}</span></a>' for i,(key,label,lead,icon) in enumerate(zip(keys,labels,leads,icons),1))
    demo = '视图示意' if zh else 'View illustration'
    albums = [(f'专辑 {i:02}' if zh else f'Album {i:02}', '音乐家' if zh else 'Artist') for i in LIBRARY_ITEMS]
    title, artist = albums[0]
    services = ''.join(f'<span>{escape(name)}</span>' for name in DEMO_COPY[locale]['services'][edition])
    today_body = (
        f'<div class="library-today-album"><div class="library-art library-art-1" aria-hidden="true"><i></i></div>'
        f'<div><p class="library-today-label">{"今日专辑" if zh else "Today’s album"}</p><h4>{escape(title)}</h4><p>{escape(artist)}</p>'
        f'<span class="library-today-source">{"来自已启用的榜单" if zh else "From your enabled lists"}</span></div></div>'
        f'<div class="library-today-listening"><h4>{"前往音乐平台" if zh else "Open on a music service"}</h4><div class="library-service-tags" aria-label="{"聆听平台示意" if zh else "Illustrated listening services"}">{services}</div></div>'
        f'<div class="library-today-record"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/></svg>'
        f'<div><h4>{"听过之后，手动记录" if zh else "Record it after listening"}</h4><p>{"标记听过 可选评分 私人短评" if zh else "Mark as heard Optional rating Private review"}</p></div></div>'
    )
    ranking = ''.join(f'<li><span class="library-rank">{i:02}</span><div class="library-art library-art-{i}" aria-hidden="true"><i></i></div><div><h4>{escape(name)}</h4><p>{escape(person)}</p></div></li>' for i,(name,person) in enumerate(albums,1))
    ranking_body = f'<div class="library-list-label"><strong>{"示例榜单" if zh else "Example list"}</strong><span>{"按榜单原始顺序排列" if zh else "In the list’s original order"}</span></div><ol class="library-ranking">{ranking}</ol>'
    stat_labels = ['完成次数', '不同专辑', '平均评分', '估算聆听时长'] if zh else ['Completions', 'Unique&nbsp;albums', 'Average&nbsp;rating', 'Estimated&nbsp;time']
    stats = ''.join(f'<div><dt>{label}</dt><dd>—</dd></div>' for label in stat_labels)
    periods = ['本周', '本月'] if zh else ['This week', 'This month']
    ranges = f'<div class="library-stat-ranges" aria-label="{"统计时段示意" if zh else "Illustrated statistics periods"}"><span class="is-current">{periods[0]}</span><span>{periods[1]}</span></div>'
    days = ['一', '二', '三', '四', '五', '六', '日'] if zh else ['M', 'T', 'W', 'T', 'F', 'S', 'S']
    ticks = ''.join(f'<span><i></i>{day}</span>' for day in days)
    activity = f'<div class="library-activity"><h4>{"聆听走势" if zh else "Listening activity"}</h4><div class="library-activity-chart" aria-label="{"每周聆听走势占位示意" if zh else "Weekly listening activity placeholder"}">{ticks}</div></div>'
    history = f'<div class="library-history"><h4>{"聆听历史" if zh else "Listening history"}</h4><div><div class="library-art library-art-1" aria-hidden="true"><i></i></div><p><strong>{escape(title)}</strong><span>{escape(artist)}</span></p><span>— / 10</span></div></div>'
    note = f'<div class="library-stat-note"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="M4 20V4m0 16h16M8 14l4-5 4 2 4-7"/></svg><p>{"从一次聆听开始，记录会逐渐累积。" if zh else "It starts with one listen. Your records grow from there."}</p></div>'
    stats_body = f'{ranges}<dl class="library-totals library-basic-totals">{stats}</dl>{activity}{history}{note}'
    panels = ''.join(f'<section class="library-panel" id="library-{key}" aria-labelledby="library-title-{key}"><header class="library-panel-heading"><h3 id="library-title-{key}">{label}</h3><span>{demo}</span></header><p class="library-panel-description">{desc}</p>{body}</section>' for key,label,desc,body in zip(keys,labels,descriptions,[today_body,ranking_body,stats_body]))
    return f'<div class="library-layout"><div class="library-tabs" aria-label="{"主要页面" if zh else "Main app views"}">{tabs}</div><div class="library-views">{panels}</div></div>'

def render(path, locale, edition, other):
    c=COPY[locale]; zh=locale=='zh'; brand='每日专辑！' if edition=='cn' else 'Daily!Album'
    checked_label = '最近核对' if zh else 'Last checked'
    checked = date.fromisoformat(RELEASE_STATUS_CHECKED)
    checked_date = (f'{checked.year} 年 {checked.month} 月 {checked.day} 日' if zh
                    else f'{checked:%B} {checked.day}, {checked.year}')
    relative=lambda p: os.path.relpath(ROOT/p,(ROOT/path).parent).replace(os.sep,'/')
    platforms=DEMO_COPY[locale]['services'][edition]
    conjunction = ', and ' if len(platforms) > 2 else ' and '
    providers = '、'.join(platforms) if zh else conjunction.join((', '.join(platforms[:-1]), platforms[-1]))
    urls=['https://music.apple.com/', 'https://music.163.com/', 'https://y.qq.com/'] if edition=='cn' else ['https://music.apple.com/', 'https://open.spotify.com/']
    arrow='<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 15 15 5M5 5h10v10"/></svg>'
    external_label='官网（在新标签页打开）' if zh else ' official website (opens in a new tab)'
    platform_markup=''.join(f'<a href="{url}" target="_blank" rel="noopener noreferrer" aria-label="{label}{external_label}">{label}{arrow}</a>' for label,url in zip(platforms,urls))
    nav=''.join(f'<a href="#{i}">{v}</a>' for i,v in zip(['ritual','journal','questions'],c['nav']))
    nav += ''.join(f'<a href="{page}/">{label}</a>' for page,label in zip(['privacy','support','sources'],c['footer']))
    steps=''.join(f'<article class="ritual-step"><span class="step-index" aria-hidden="true">0{i}</span><div class="step-content"><p class="step-label">{tag}</p><h3>{title}</h3><p class="step-body">{body}</p>{render_operation_demo(i, locale, edition)}</div></article>' for i,(title,body,tag) in enumerate(c['steps'],1))
    journal=render_library(locale, edition)
    faq_items = [(question, answer.format(providers=providers)) for question, answer in c['faq']]
    release_link = f'<a href="#release">{c["release"]}</a>'
    faq_items.append((c['download_question'], f'{c["download_answer"]} {release_link}'))
    faq = ''.join(f'<details><summary>{question}<span aria-hidden="true">+</span></summary>'
                  f'<p>{answer}</p></details>' for question, answer in faq_items)
    footer=''.join(f'<a href="{p}/">{label}</a>' for p,label in zip(['privacy','support','sources'],c['footer']))
    filing='<a href="https://beian.miit.gov.cn/">鄂ICP备2026052475号-2</a>' if edition=='cn' else ''
    return format_english_document(f'''<!doctype html>
<html lang="{c['lang']}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  {RELOAD_START_SCRIPT}
  <meta name="description" content="{brand} — {c['description']}">
  <meta name="theme-color" content="#0d161c">
  <title>{brand}{'' if zh else ' '}{c['title']}</title>
  <link rel="stylesheet" href="{relative('styles.css')}?v={LANDING_STYLE_VERSION}">
  <link rel="icon" type="image/png" sizes="16x16" href="{relative('favicon-16.png')}?v=20261106-r22">
<link rel="icon" type="image/png" sizes="32x32" href="{relative('favicon-32.png')}?v=20261106-r22">
<link rel="icon" type="image/svg+xml" sizes="any" href="{relative('favicon.svg')}?v=20261106-r22">
  <link rel="alternate" hreflang="{'en' if zh else 'zh-Hans'}" href="{relative(other)}/">
  <link rel="stylesheet" href="{relative('assets/motion.css')}?v=20261104-handoff">
  <script defer src="{relative('assets/motion.js')}?v=20261105-scroll-holds"></script>
  <script defer src="{relative('assets/pinned.js')}?v=20261105-scroll-holds"></script>
  <script defer src="{relative('assets/end-pages.js')}?v=20261104-motion"></script>
</head>
<body class="promo-page">
  <a class="skip-link" href="#main">{c['skip']}</a>
  <div class="opening">
    <header class="shell site-header">
      <a class="wordmark" href="./"><img src="{APP_ICON_URI}" alt="" width="32" height="32">{brand}</a>
      <div class="header-navigation"><nav class="nav" aria-label="{'主导航' if zh else 'Main navigation'}">{nav}</nav><a class="language-link" href="{relative(other)}/" lang="{'en' if zh else 'zh-Hans'}" hreflang="{'en' if zh else 'zh-Hans'}">{c['language']}</a></div>
    </header>
  </div>
  <main id="main"><div class="opening hero-opening">
      <section class="shell promo-hero" aria-labelledby="hero-title">
        <div class="hero-copy"><p class="eyebrow">{c['kicker']}</p><h1 id="hero-title">{c['headline']}</h1><p class="hero-lede">{c['intro']}</p><div class="hero-actions"><a class="action-link" href="#ritual">{c['cta']}<span aria-hidden="true">↗</span></a><a class="release-link" href="#release">{c['release']}<span aria-hidden="true">↓</span></a></div><p class="release-note"><span aria-hidden="true"></span>{c['status']}</p></div>
        <figure class="listening-scene"><div class="scene-heading"><span>{c['scene_label']}</span><span aria-hidden="true">DA / 01</span></div><div class="scene-art" aria-hidden="true"><div class="vinyl"><div class="vinyl-label"><i></i></div></div><div class="listening-sheet"><div class="sheet-header"><span>{c['today']}</span><span>↗</span></div><div class="album-art"><div class="art-orbit"></div><div class="art-sun"></div><span>A SIDE<br>OF CHANCE</span></div><h2>{c['sample']}</h2><p>{c['sample_sub']}</p><div class="sheet-foot"><span>{c['sample_tag']}</span><span>↻</span></div></div></div><figcaption><ol>{''.join(f'<li>{s}</li>' for s in c['scene_steps'])}</ol></figcaption></figure>
      </section>
      <div class="platform-band"><div class="shell platform-inner"><p>{c['platform_label']}</p><div>{platform_markup}</div><p>{c['platform_note']}</p></div></div>
  </div>
      <section id="ritual" class="shell ritual-section" aria-labelledby="ritual-title"><div class="section-intro"><p class="eyebrow">{c['ritual_kicker']}</p><h2 id="ritual-title">{c['ritual_title']}</h2><p>{c['ritual_intro']}</p></div><div class="ritual-steps">{steps}</div></section>
      <section id="journal" class="journal-section library-section" aria-labelledby="journal-title"><div class="shell library-inner"><header class="library-heading"><div><p class="eyebrow">{c['journal_kicker']}</p><h2 id="journal-title">{c['journal_title']}</h2></div><p>{c['journal_intro']}</p></header>{journal}</div></section>
      <section class="shell data-section" aria-labelledby="data-title"><div><p class="eyebrow">{c['data_kicker']}</p><h2 id="data-title">{c['data_title']}</h2></div><div class="data-copy"><p>{c['data_body']}</p><p class="data-detail">{c['data_detail']}</p><div class="inline-links"><a href="privacy/">{c['privacy']} ↗</a><a href="support/">{c['backup']} ↗</a></div></div></section>
      <section id="questions" class="shell faq-section" aria-labelledby="faq-title"><div><p class="eyebrow">{c['faq_kicker']}</p><h2 id="faq-title">{c['faq_title']}</h2></div><div class="faq-list">{faq}</div></section>
      <section id="release" class="release-section" aria-labelledby="release-title"><div class="shell release-grid"><div><p class="eyebrow">{c['closing_kicker']}</p><h2 id="release-title">{c['closing_title']}</h2></div><div><p class="status-label">{c['status']}</p><p>{c['closing_body']}</p><p class="release-reviewed">{checked_label} <time datetime="{RELEASE_STATUS_CHECKED}">{checked_date}</time></p><div class="inline-links"><a href="sources/">{c['sources']} ↗</a><a href="support/">{c['contact']} ↗</a></div></div></div></section>
    </main>
  <footer class="site-footer"><div class="shell"><div class="footer-brand"><a class="wordmark" href="./"><img src="{APP_ICON_URI}" alt="" width="32" height="32">{brand}</a><p>{c['creator']}</p></div><div class="footer-inner"><span>© 2026 {brand}</span><nav aria-label="{'页脚' if zh else 'Footer'}">{footer}</nav>{filing}</div></div><a class="creator-signature shell" href="https://tsrat.github.io/My-Website/THE-LIVING-ATLAS/" aria-label="TSRat"><img src="{relative('assets/tsrat-logo.png')}" alt="TSRat" width="1104" height="293" loading="lazy"></a></footer>
</body>
</html>
''', style_version=LANDING_STYLE_VERSION)


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--check',action='store_true'); args=parser.parse_args()
    stale=[]
    for path,locale,edition,other in PAGES:
        text=render(path,locale,edition,other)
        if args.check:
            if (ROOT/path).read_text()!=text: stale.append(path)
        else: (ROOT/path).write_text(text)
    if stale: raise SystemExit('Generated pages are stale: '+', '.join(stale))
    print('Four landing pages '+('match the source template.' if args.check else 'generated.'))
if __name__=='__main__': main()
