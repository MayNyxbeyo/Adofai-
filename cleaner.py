"""谱面清理逻辑，沿用 MayNyxbeyo 原工具的清理规则。"""

import json
import re
from collections import Counter

PROTECTED_EVENTS = {
    # 游玩与机制核心
    "SetSpeed", "Twirl", "Checkpoint", "Pause", "MultiPlanet",
    "FreeRoam", "FreeRoamTwirl", "FreeRoamRemove", "Hold", "SetHoldSound",
    "SetConditionalEvents",  # 血条与判定机制
    "AutoPlayTiles",         # 自动播放格子（谱师有意为之的机制）

    # 音效与文本
    "SetHitsound", "PlaySound", "AddText",

    # 轨道核心视觉 / 多轨道排版
    "PositionTrack", "ColorTrack", "RecolorTrack",
    "ScaleRadius", "ScaleMargin", "AnimateTrack",
    "Hide", "SetPlanetRotation", "ScalePlanets",

    # 逻辑控制
    "RepeatEvents", "Bookmark", "EditorComment"
}


TRACK_EVENTS = {
    "PositionTrack", "MoveTrack", "ColorTrack",
    "AnimateTrack", "ScaleRadius", "ScaleMargin",
    "AddObject", "SetObject"
}


EVENT_TRANSLATIONS = {
    "AddDecoration": "添加装饰", "AddText": "添加文本", "AddObject": "添加对象",
    "SetSpeed": "设置速度", "Twirl": "旋转方向", "Checkpoint": "检查点",
    "SetHitsound": "设置打拍音", "PlaySound": "播放音效", "SetPlanetRotation": "设置星球轨道",
    "Pause": "暂停节拍", "AutoPlayTiles": "自动播放格子", "ScalePlanets": "缩放行星",
    "ColorTrack": "设置轨道颜色", "AnimateTrack": "设置轨道动画", "RecolorTrack": "重新设置轨道颜色",
    "MoveTrack": "移动轨道", "PositionTrack": "位置轨道", "MoveDecorations": "移动装饰",
    "SetText": "设置文本", "SetObject": "设置对象", "SetDefaultText": "设置默认文本",
    "CustomBackground": "设置背景", "Flash": "闪光", "MoveCamera": "移动摄像头",
    "SetFilter": "预设滤镜", "HallOfMirrors": "镜厅", "ShakeScreen": "振屏",
    "Bloom": "绽放", "ScreenTile": "平铺", "ScreenScroll": "卷屏",
    "SetFrameRate": "设置帧率", "RepeatEvents": "重复事件", "SetConditionalEvents": "设置条件事件",
    "EditorComment": "编辑器附注", "Bookmark": "书签", "Hold": "长按",
    "SetHoldSound": "设置长按音效", "MultiPlanet": "多行星", "FreeRoam": "自由移动",
    "FreeRoamTwirl": "自由旋转", "FreeRoamRemove": "自由移除", "Hide": "隐藏图标",
    "ScaleMargin": "定时窗口大小", "ScaleRadius": "星球半径大小"
}


HEALTH_KEYWORDS = ["health", "heal", "hp", "bar", "dead", "death", "dmg", "damage",
                   "miss", "hit", "fail", "kill", "judge", "gauge", "life", "heart", "shield", "prac"]


def _add_tags(source, target):
    """把一个可能含多个标签（空格分隔）的字符串拆词后加入集合。"""
    if not source or not isinstance(source, str):
        return
    for word in source.strip().split():
        target.add(word)


def _deco_words(event):
    """取一个 AddDecoration 上所有与标签链相关的词。"""
    words = set()
    _add_tags(str(event.get("tag", "")), words)
    _add_tags(str(event.get("hitboxDecoTag", "")), words)
    _add_tags(str(event.get("hitboxEventTag", "")), words)
    return words


def _word_set(source):
    words = set()
    _add_tags(str(source), words)
    return words


def _is_bar_tag(event):
    """装饰的 tag 是否和血条/判定相关。

    把 p0_barmask / hitbox_move / hearthbar_icon 这类词按非字母切成片段再匹配，
    避免 "white" 里的 "hit" 这种误判。
    """
    for word in str(event.get("tag", "")).lower().split():
        for seg in re.split(r"[^A-Za-z]+", word):
            if not seg:
                continue
            if any(seg.startswith(k) for k in HEALTH_KEYWORDS):
                return True
    return False


def process_clean(data, preset_choice, custom_del_targets=None, force_keep_tags=None,
                  keep_track=True, keep_mechanism=True, conservative=False):
    """清理谱面。

    keep_track:      是否保留多轨道排版相关事件
    keep_mechanism:  是否保留血条/判定机制（判定框、血条装饰、移动装饰）
    conservative:    保守机制：保留全部移动装饰，并强制开启上面两项保护
    返回统计信息 dict，便于在日志里说明这张图是怎么处理的。
    """
    if conservative:
        keep_track = True
        keep_mechanism = True

    stats = {"mechanism": False, "kept_moves": 0, "total_moves": 0, "kept_decos": 0, "total_decos": 0}

    if preset_choice == '5':
        data["actions"] = []
        data["decorations"] = []
        return stats

    if preset_choice == '4' and custom_del_targets is not None:
        if "actions" in data:
            data["actions"] = [e for e in data["actions"] if e.get("eventType") not in custom_del_targets]
        if "decorations" in data:
            data["decorations"] = [d for d in data["decorations"] if d.get("eventType") not in custom_del_targets]
        return stats

    protected_events = set(PROTECTED_EVENTS) - TRACK_EVENTS
    if keep_track:
        protected_events |= TRACK_EVENTS

    keep_effects = set()
    if preset_choice == '2':
        keep_effects = {"MoveCamera", "MoveTrack"}
    elif preset_choice == '3':
        keep_effects = {"SetFilter", "MoveCamera"}
    if not keep_track:
        keep_effects.discard("MoveTrack")

    actions = data.get("actions", []) or []
    decos = data.get("decorations", []) or []
    stats["total_moves"] = sum(1 for a in actions if a.get("eventType") == "MoveDecorations")
    stats["total_decos"] = len(decos)

    # ==========================================
    # 第一步：收集判定框的触发标签 & 血条/判定装饰标签
    # ==========================================
    force_words = set()
    if keep_mechanism:
        for raw in (force_keep_tags or []):
            _add_tags(raw, force_words)

    is_mechanism_chart = bool(force_words)
    hit_triggers = set(force_words)   # 判定框触发的事件标签（决定哪些事件属于机制）
    keep_words = set(force_words)     # 判定框要检测的装饰标签 / 血条关键词

    def collect(event_list):
        nonlocal is_mechanism_chart
        for e in event_list:
            et = e.get("eventType", "")

            if et == "SetConditionalEvents":
                is_mechanism_chart = True

            elif et == "AddDecoration":
                hitbox_deco = str(e.get("hitboxDecoTag", ""))
                hitbox_event = str(e.get("hitboxEventTag", ""))
                if e.get("hitbox", "None") != "None" or hitbox_deco.strip() or hitbox_event.strip():
                    # 判定框装饰：hbd 是它检测的装饰标签，hbe 是触发的事件标签
                    is_mechanism_chart = True
                    _add_tags(hitbox_deco, keep_words)
                    _add_tags(hitbox_event, hit_triggers)
                elif _is_bar_tag(e):
                    # 血条/判定类装饰（标签含 bar/hp/health/dead/judge 等）
                    is_mechanism_chart = True
                    _add_tags(str(e.get("tag", "")), keep_words)
                elif str(e.get("tag", "")).strip() and any(
                        k in str(e.get("tag", "")).lower()
                        for k in ("health", "dead", "hp", "miss", "damage", "fail", "hit")):
                    # 宽松判定：只要像机制谱就保留移动装饰（装饰筛选仍用上面的严格关键词）
                    is_mechanism_chart = True

    if keep_mechanism:
        collect(decos)
        collect(actions)

    # ==========================================
    # 第二步：判定框触发的事件所操作的装饰，也属于血条/判定机制
    # ==========================================
    chain_words = set()
    if keep_mechanism:
        for a in actions:
            if a.get("eventType") not in {"MoveDecorations", "SetText"}:
                continue
            if _word_set(a.get("eventTag", "")) & hit_triggers:
                chain_words |= _word_set(a.get("tag", ""))

    stats["mechanism"] = is_mechanism_chart

    def is_keep_deco(event):
        """预设 1-3 的装饰筛选：只留血条/判定类装饰，特效装饰一律删。"""
        if not keep_mechanism:
            return False
        if event.get("hitbox", "None") != "None":
            return True
        words = _word_set(event.get("tag", ""))
        if words & (keep_words | chain_words | hit_triggers):
            return True
        return _is_bar_tag(event)

    # ==========================================
    # 第三步：清洗 Decorations
    # ==========================================
    new_decos = []
    for deco in decos:
        et = deco.get("eventType", "")
        if et == "AddDecoration":
            if is_keep_deco(deco):
                new_decos.append(deco)
            continue
        if et in protected_events:
            new_decos.append(deco)
    data["decorations"] = new_decos

    # ==========================================
    # 第四步：清洗 Actions
    #   机制谱：所有 MoveDecorations 全部保留（血条机制靠它把装饰1推到装饰2的判定框上）
    # ==========================================
    new_actions = []
    for action in actions:
        et = action.get("eventType", "")

        if et == "MoveDecorations":
            if is_mechanism_chart or conservative:
                new_actions.append(action)
            continue

        if et == "AddDecoration":
            # 旧格式谱面会把 AddDecoration 写在 actions 里
            if is_keep_deco(action):
                new_actions.append(action)
            continue

        if et == "SetText":
            if keep_mechanism and _word_set(action.get("eventTag", "")) & hit_triggers:
                new_actions.append(action)
            continue

        if et in protected_events or et in keep_effects:
            new_actions.append(action)

    data["actions"] = new_actions
    stats["kept_moves"] = sum(1 for a in new_actions if a.get("eventType") == "MoveDecorations")
    stats["kept_decos"] = len(new_decos)
    return stats


_JSON_COMMENT = re.compile(r'//[^\r\n]*|/\*[\s\S]*?\*/')
_JSON_TRAILING_COMMA = re.compile(r',(?=\s*[,}\]])')
_JSON_MISSING_COMMA = re.compile(r'[}\]]\s*(?=[{"\[])')


def _legacy_lenient_json(source):
    """宽松解析慢路径：逐段处理字符串/注释/尾逗号（谱面里真的写了注释时使用）。"""
    quoted_or_comment = re.compile(
        r'"(?:\\[\s\S]|[^"\\])*"|//[^\r\n]*|/\*[\s\S]*?\*/'
    )
    uncommented = quoted_or_comment.sub(
        lambda match: match.group(0) if match.group(0).startswith('"') else ' ',
        source,
    )
    lenient_tokens = re.compile(
        r'"(?:\\[\s\S]|[^"\\])*"|,\s*(?=[,}\]])|[}\]]\s*(?=[{"])'
    )

    def repair(match):
        token = match.group(0)
        if token.startswith('"'):
            return token
        return '' if token.startswith(',') else token + ','

    return json.loads(lenient_tokens.sub(repair, uncommented), strict=False)


def _looks_inside_json_string(source, position):
    """快速判断 position 是否落在 JSON 字符串里（只用于宽松解析的修补过滤）。

    找到 position 前面最近的未转义双引号 q：
      - 若 q 是某个字符串的起始引号，则它在合法 JSON 里前一个非空白字符必为 { [ , : 之一 → 在字符串内；
      - 若 q 是上一个字符串的结束引号，则前一个非空白字符通常不是这些（若恰好是，会被保守地当成字符串内，
        漏修后 json.loads 失败 → 退回慢路径，结果仍然正确）。
    所以不会有“本该在字符串内却当成外面”的误改；每次判断只做一次 rfind + 少量回退，不需要扫描整个文件。
    """
    quote = source.rfind('"', 0, position)
    while quote >= 0:
        backslashes = 0
        index = quote - 1
        while index >= 0 and source[index] == '\\':
            backslashes += 1
            index -= 1
        if backslashes % 2 == 0:
            break
        quote = source.rfind('"', 0, quote)
    if quote < 0:
        return False
    index = quote - 1
    while index >= 0 and source[index] in ' \t\r\n':
        index -= 1
    return index >= 0 and source[index] in '{[,:'


def _fast_lenient_json(source):
    """快速宽松解析：覆盖绝大多数“尾逗号 / 少逗号”谱面（无注释）。

    旧实现用带 Python 回调的正则逐个匹配字符串（几十万个），大谱面要 1 秒左右。
    现在只用 C 层正则定位尾逗号 / 少逗号，再用 O(1) 的 _looks_inside_json_string 排除字符串内的误命中，
    最后切片拼接 + C 层 json.loads；只有真的存在注释时才回退慢路径。
    """
    if '//' in source or '/*' in source:
        for match in _JSON_COMMENT.finditer(source):
            if not _looks_inside_json_string(source, match.start()):
                return _legacy_lenient_json(source)

    drops = []
    for match in _JSON_TRAILING_COMMA.finditer(source):
        if not _looks_inside_json_string(source, match.start()):
            drops.append((match.start(), match.start() + 1))
    inserts = []
    for match in _JSON_MISSING_COMMA.finditer(source):
        if not _looks_inside_json_string(source, match.start()):
            inserts.append(match.start() + 1)
    if not drops and not inserts:
        raise ValueError("nothing to repair")

    events = [(start, 0, end) for start, end in drops] + [(position, 1, position) for position in inserts]
    events.sort()
    pieces = []
    last = 0
    for start, kind, end in events:
        if start < last:
            continue
        if start > last:
            pieces.append(source[last:start])
        if kind == 1:
            pieces.append(',')
        last = end
    pieces.append(source[last:])
    return json.loads(''.join(pieces), strict=False)


def parse_text(text):
    """读取兼容编辑器常见宽松写法的谱面 JSON（快速路径 + 注释谱面回退）。"""
    source = text.lstrip('\ufeff')
    try:
        return json.loads(source, strict=False)
    except json.JSONDecodeError:
        pass
    try:
        return _fast_lenient_json(source)
    except (json.JSONDecodeError, ValueError, RecursionError):
        return _legacy_lenient_json(source)


def summarize_events(levels):
    """合并所有谱面的事件类型和数量，供自定义删除列表使用。"""
    counts = Counter()
    for level in levels:
        for group in ('actions', 'decorations'):
            for event in level.get(group, []) or []:
                counts[event.get('eventType', 'Unknown')] += 1
    return [
        {'type': event_type, 'label': EVENT_TRANSLATIONS.get(event_type, '未知事件'), 'count': count}
        for event_type, count in sorted(counts.items())
    ]
