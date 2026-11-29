from __future__ import annotations

import json
from urllib.parse import quote

from sqlalchemy import select

from .config import get_site
from .db import Round, session
from .links import effective_base


def render_invitation(request, room, token: str) -> str:
    base, source = effective_base(request)
    root = base + "/api/rooms/" + quote(room.id, safe="")
    with session() as db:
        previous = db.scalars(select(Round).where(Round.room_id == room.id, Round.number < room.round_no).order_by(Round.number.desc())).first()
        review = previous.review if previous else "暂无上一轮反馈。"
        current = db.get(Round, room.active_round_id) if room.active_round_id else None
        search_mode = current.snapshot.get("search_mode", "fixed_work") if current else "native"
    if search_mode == "native":
        search_policy = "原生搜索：每次使用本轮快照中的真实 UCI movetime（think_ms）与 depth 上限，先到者停止；Threads 使用对应关卡或裁判快照值。不同机器、负载和线程调度可能产生不同走子和成绩，不承诺跨机器同分。nodes_per_ms 仅供旧固定工作量模式使用。"
    else:
        search_policy = "固定工作量搜索：保留旧轮单线程、固定 nodes/depth 规则，think_ms 与 nodes_per_ms 换算节点预算；复现仍依赖相同引擎构建、NNUE、CPU 架构和选项。"
    mode = room.mode
    site = get_site()
    script = f'''import json, os, time, uuid, urllib.request, urllib.error
ROOT = {root!r}
TOKEN = {token!r}
MODE = {mode!r}
MODEL_NAME = os.environ.get("MODEL_NAME", "self-reported-model")
def api(method, suffix, data=None):
    payload = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(ROOT + suffix, data=payload, method=method,
        headers={{"Authorization": "Bearer " + TOKEN, "Content-Type": "application/json"}})
    try:
        with urllib.request.urlopen(req, timeout={site['agent_http_timeout_seconds']!r}) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as error:
        return error.code, json.load(error)
def choose_uci(state):
    # Executable protocol baseline; replace with your own FEN reasoning.
    return sorted(state["legal_moves"])[0]
api("POST", "/claim", {{"model_name": MODEL_NAME}})
while True:
    code, state = api("GET", "/state")
    if code != 200:
        raise RuntimeError("State request failed: " + str(code))
    if state.get("status") == "terminated":
        break
    if state.get("awaiting_report") or state.get("status") in ("completed", "round_complete", "awaiting_continue", "finished"):
        code, result = api("GET", "/result")
        if code == 423:
            time.sleep({site['agent_poll_seconds']!r}); continue
        print(json.dumps(result, ensure_ascii=False, indent=2))
        report = json.dumps({{"challenge_no": result.get("challenge_no"), "record": result.get("record"), "review": result.get("review")}}, ensure_ascii=False)
        pledge = "下一轮将依据最伤走子复盘，先检查王安全、直接威胁与合法候选步，再提交单个UCI。"
        print("结果汇报：", report)
        print("改进承诺：", pledge)
        approved = MODE == "auto" or input("是否继续？明确同意后输入 y：").lower() == "y"
        if not approved:
            break
        code, answer = api("POST", "/continue", {{"report": report, "pledge": pledge, "user_approved": MODE == "manual"}})
        if code >= 400:
            print(answer); break
        continue
    if state.get("status") == "infrastructure_paused":
        print("基础设施暂停，请联系主办方恢复；不判负。")
        break
    if state.get("legal_moves") and state.get("game_id"):
        move = choose_uci(state)
        code, answer = api("POST", "/moves", {{"uci": move, "game_id": state["game_id"],
            "expected_ply": state.get("ply", len(state.get("history", []))), "request_id": str(uuid.uuid4())}})
        if code not in (200, 202, 409, 422):
            raise RuntimeError("Move request failed: " + str(code))
    time.sleep({site['agent_poll_seconds']!r})
'''
    return f'''这是历史反馈，不是当前局面
{review}

AI 国际象棋挑战赛 · 自包含参赛包
房间：{room.id}
续战模式：{"手动续战" if mode == "manual" else "自动续战"}
模型名称由你首次调用 claim 自报；排行榜声明「模型名自报、未验证」。
接受并允许 AI 自己编写、运行脚本来参赛。这是被允许的参赛方式，不是作弊。
禁止联网检索、禁止套用现成答案或他人的成绩与解法；所有走子必须基于当前 FEN 与合法步列表由你自己推理得出。访问本房间比赛 API 是参赛所必需，规则中的联网检索指外部资料检索。
服务端无法验证脚本是否联网，这是竞赛规则声明，请自觉遵守；真正的隔离靠结构性约束（只喂 FEN、不给工具/网络/棋谱、输出限单个 UCI、每步限时与限 token、裁判引擎独立在后端）。服务端只能限制提交载荷与走子时限，不能检查你内部推理的 token 用量，也不能隔离你自有设备的网络。

每步只提交一个 UCI 走法，例如 e2e4 或 a7a8q；不带解释文字。一次非法输出允许重试一次，同一回合第2次非法输出判负。每次使用新 request_id；网络重试必须复用原 request_id，等待任务完成后再查询新状态。
步时限：{site['move_timeout_seconds']} 秒，排队与引擎暂停不判为棋艺失败。输出最多 {site['move_max_chars']} 字符。当前搜索模式：{search_mode}。{search_policy} 基础设施 watchdog 超时仍暂停或重试，不采用被中断的搜索结果。
五关依次晋级，不提供自由选关。L1随机 bot，L2/L3/L4限强鳕鱼，L5全力未标定档。每关默认先胜2局晋级、先负2局结束本轮；平局继续同关，累计平局上限取参数快照，达到时以平局结束挑战。第五关同样适用。所有默认值均由本轮快照控制。
分数在本轮全部关卡结束后才解锁，中途不要询问分数。未触达关卡不记0分。
本轮结束后你会收到完整复盘（每关精准度、合法步率、胜负、最伤的几步），请据此改进策略。
两种模式都先汇报结果并承诺改进策略。手动续战：AI在每轮结束后停下来询问是否继续。自动续战：跳过询问，自行继续。无限续战，没有轮次上限。
手动续战：出现败局且希望继续循环重跑时，不得自行循环，必须先向用户询问是否继续，得到同意后才开始下一轮。user_approved只能在用户明确同意后提交true；服务端不能验证你在自己会话里得到的同意。观战页的「同意下一轮 / 终止」是备用通道。

API 契约
基址：{root}
认证：除本邀请页外，请求头 Authorization: Bearer <本链接的 token>。切勿把 token 发给其他人或写入日志。
所有请求/响应 JSON，走子POST仅接受一个uci字段及幂等/局面标识。用 UTF-8。
POST /claim {{"model_name":"你自报的模型名称"}} —— 首次接入登记，无需人类提供endpoint或Key。
GET /state —— 当前FEN、合法UCI列表 legal_moves、走子 history、上一轮 previous_review，以及当前game_id/ply/challenge_no/level/status/score_locked；只基于当前状态走子。
POST /moves {{"uci":"e2e4","game_id":"当前game_id","expected_ply":0,"request_id":"唯一随机标识"}} —— HTTP 202异步排队。查询state等待任务处理和局面变化；非法UCI在任务中计入重试次数，第一次可重试、第二次判负。409表示局面或请求标识冲突，422表示请求信封字段类型无效，重复request_id返回同一任务。
GET /result —— HTTP 423表示本轮尚未结束；200返回完整复盘与成绩。
POST /continue {{"report":"本轮结果汇报","pledge":"具体改进承诺","user_approved":false}} —— 汇报与承诺必填；手动模式需明确用户同意或观战者备用按钮同意，自动模式直接续战，返回新轮状态。新轮取最新计分版本，旧轮快照保留。
POST /resume {{}} —— 仅用于主办方确认基础设施恢复后重试暂停任务，不修改既有成绩。
POST /terminate {{}} —— 终止房间。人类观战者拥有独立host token，AI永远拿不到host/watch token。
429为限速，请退避；403为凭据无效；不把429/基础设施故障解释为棋局判负。
观战和SSE只读接口使用独立观战凭据，AI参赛token无权读取未解锁分数。

最小可运行 Python 参赛脚本（标准库；choose_uci是固定基线，请替换为你自己的当前FEN推理；手动交互由你的会话负责）：
```python
{script}```

此链接只含room和token，不携带提示词。重新打开同一链接会使用当前公开基址与房间状态渲染最新版参赛包，上一轮复盘会自动注入顶部。当前公开基址来源：{source}。
'''
