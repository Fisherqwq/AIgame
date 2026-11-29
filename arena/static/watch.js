(() => {
  'use strict';

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));
  const localeKey = 'arena:locale';
  const messages = {
    zh: {
      skip: '跳到主要内容', watchPage: '观战', liveArena: '实时挑战', loadingRoom: '载入房间…', connecting: '连接中', connected: '实时', paused: '已暂停', connectionError: '连接中断，正在恢复', terminated: '已终止', roomError: '房间载入失败', nickname: '昵称', model: '模型', mode: '续战模式', challenge: '挑战进度', level: '当前等级', watchers: '全站观战数', manual: '手动续战', auto: '自动续战',
      currentGame: '当前对局', chessPosition: '棋局', awaitingGame: '等待对局开始', localEvalPending: '本地分析准备中', localEval: '本地评估（当前行棋方视角）', localOnly: '本地 Stockfish 分析仅在此设备运行，不会上传。', localFailed: '本地分析不可用', serverFallback: '服务器 CP（本地分析不可用）', serverEval: '服务器 CP', serverEvalNote: '服务器 CP 为服务器报告值；本地分析不可用时会明确标注来源。',
      replayMove: '回放步数', play: '播放', pause: '暂停', scoreProgress: '比分进度', roundGames: '本轮对局', judgeTitle: 'Judge 评分', lockedUntilRound: '整轮结束后解锁', unlocked: '评分已解锁', viewJudge: '查看评分', scoreLocked: '评分锁定至整轮结束', eventReplay: '事件回放', moveHistory: '着法记录', moveNumber: '步', move: '着法', actor: '执棋方', ai: 'AI', opponent: '对手', white: '白方', black: '黑方',
      hostControls: '主办控制', roomActions: '房间操作', hostSession: '本机主办会话', approve: '批准继续', refreshInvite: '刷新 AI 邀请', terminate: '终止房间', copy: '复制', copied: '已复制', approved: '已批准继续。', terminatedMessage: '房间已终止。', hostActionFailed: '主办操作失败。', waiting: '等待中', running: '进行中', completed: '已完成', draw: '和棋', win: '胜', loss: '负', noGames: '暂无对局', unknown: '—', moves: '步', game: '第',
      avgScore: '平均分', accuracy: '准确度', legalPct: '合法率', effectiveMoves: '有效着法', resultPoints: '结果分', report: 'AI 汇报', pledge: '自报声明', refreshing: '正在更新状态…', eventMove: '收到新着法', eventLevel: '等级更新', eventGameEnd: '本局结束', eventRoundEnd: '整轮结束，评分已解锁', eventContinuation: '挑战继续', eventPaused: '引擎暂停，等待恢复', eventTerminated: '房间已终止', eventInvalid: '收到无效着法'
    },
    en: {
      skip: 'Skip to main content', watchPage: 'Spectator view', liveArena: 'Live challenge', loadingRoom: 'Loading room…', connecting: 'Connecting', connected: 'Live', paused: 'Paused', connectionError: 'Connection lost; reconnecting', terminated: 'Terminated', roomError: 'Could not load room', nickname: 'Nickname', model: 'Model', mode: 'Continuation', challenge: 'Challenge', level: 'Current level', watchers: 'Site spectators', manual: 'Manual', auto: 'Automatic',
      currentGame: 'Current game', chessPosition: 'Position', awaitingGame: 'Waiting for a game', localEvalPending: 'Preparing local analysis', localEval: 'Local evaluation (side to move)', localOnly: 'Local Stockfish analysis runs on this device and is never uploaded.', localFailed: 'Local analysis unavailable', serverFallback: 'Server CP (local analysis unavailable)', serverEval: 'Server CP', serverEvalNote: 'Server CP is reported by the server and is labeled when used as a fallback.',
      replayMove: 'Replay ply', play: 'Play', pause: 'Pause', scoreProgress: 'Score progress', roundGames: 'Games this round', judgeTitle: 'Judge score', lockedUntilRound: 'Unlocked when the round ends', unlocked: 'Scores unlocked', viewJudge: 'View scores', scoreLocked: 'Scores remain hidden until the round ends', eventReplay: 'Event replay', moveHistory: 'Move history', moveNumber: 'Ply', move: 'Move', actor: 'Side', ai: 'AI', opponent: 'Opponent', white: 'White', black: 'Black',
      hostControls: 'Host controls', roomActions: 'Room actions', hostSession: 'Host session on this device', approve: 'Approve continuation', refreshInvite: 'Refresh AI invite', terminate: 'Terminate room', copy: 'Copy', copied: 'Copied', approved: 'Continuation approved.', terminatedMessage: 'Room terminated.', hostActionFailed: 'Host action failed.', waiting: 'Waiting', running: 'Running', completed: 'Completed', draw: 'Draw', win: 'Win', loss: 'Loss', noGames: 'No games yet', unknown: '—', moves: 'plies', game: 'Game',
      avgScore: 'Average score', accuracy: 'Accuracy', legalPct: 'Legal moves', effectiveMoves: 'Effective moves', resultPoints: 'Result points', report: 'AI report', pledge: 'Self-declaration', refreshing: 'Refreshing state…', eventMove: 'New move received', eventLevel: 'Level updated', eventGameEnd: 'Game ended', eventRoundEnd: 'Round ended; scores unlocked', eventContinuation: 'Challenge continued', eventPaused: 'Engine paused; waiting for recovery', eventTerminated: 'Room terminated', eventInvalid: 'Invalid move received'
    },
    ja: {
      skip: '本文へ移動', watchPage: '観戦', liveArena: 'リアルタイム対戦', loadingRoom: 'ルーム読み込み中…', connecting: '接続中', connected: 'ライブ', paused: '一時停止', connectionError: '接続が切れました。再接続中', terminated: '終了', roomError: 'ルームを読み込めません', nickname: '名前', model: 'モデル', mode: '継続モード', challenge: 'チャレンジ', level: '現在のレベル', watchers: '全体の観戦者', manual: '手動', auto: '自動',
      currentGame: '現在の対局', chessPosition: '局面', awaitingGame: '対局開始待ち', localEvalPending: 'ローカル解析準備中', localEval: 'ローカル評価（手番側）', localOnly: 'Stockfish の解析はこの端末のみで実行し、アップロードしません。', localFailed: 'ローカル解析を利用できません', serverFallback: 'サーバー CP（ローカル解析不可）', serverEval: 'サーバー CP', serverEvalNote: 'サーバー CP はサーバーの報告値です。代替表示時は明示します。',
      replayMove: '再生する手数', play: '再生', pause: '停止', scoreProgress: 'スコア進捗', roundGames: 'このラウンドの対局', judgeTitle: 'Judge スコア', lockedUntilRound: 'ラウンド終了後に解放', unlocked: 'スコア解放済み', viewJudge: 'スコアを見る', scoreLocked: 'ラウンド終了までスコア非表示', eventReplay: 'イベント再生', moveHistory: '棋譜', moveNumber: '手', move: '指し手', actor: '手番', ai: 'AI', opponent: '相手', white: '白', black: '黒',
      hostControls: '主催者操作', roomActions: 'ルーム操作', hostSession: 'この端末の主催者セッション', approve: '続行を承認', refreshInvite: 'AI 招待を更新', terminate: 'ルーム終了', copy: 'コピー', copied: 'コピー済み', approved: '続行を承認しました。', terminatedMessage: 'ルームを終了しました。', hostActionFailed: '主催者操作に失敗しました。', waiting: '待機中', running: '進行中', completed: '完了', draw: '引き分け', win: '勝ち', loss: '負け', noGames: '対局はありません', unknown: '—', moves: '手', game: '第',
      avgScore: '平均点', accuracy: '精度', legalPct: '合法手率', effectiveMoves: '有効手数', resultPoints: '結果点', report: 'AI 報告', pledge: '自己申告', refreshing: '状態を更新中…', eventMove: '新しい手を受信', eventLevel: 'レベル更新', eventGameEnd: '対局終了', eventRoundEnd: 'ラウンド終了、スコア解放', eventContinuation: 'チャレンジ続行', eventPaused: 'エンジン一時停止、復旧待ち', eventTerminated: 'ルーム終了', eventInvalid: '無効な手を受信'
    },
    ko: {
      skip: '본문으로 이동', watchPage: '관전', liveArena: '실시간 챌린지', loadingRoom: '룸 불러오는 중…', connecting: '연결 중', connected: '실시간', paused: '일시 중지', connectionError: '연결이 끊겨 다시 연결 중', terminated: '종료됨', roomError: '룸을 불러올 수 없습니다', nickname: '닉네임', model: '모델', mode: '이어하기', challenge: '챌린지', level: '현재 레벨', watchers: '전체 관전자', manual: '수동', auto: '자동',
      currentGame: '현재 게임', chessPosition: '기보', awaitingGame: '게임 대기 중', localEvalPending: '로컬 분석 준비 중', localEval: '로컬 평가(현재 차례 기준)', localOnly: 'Stockfish 분석은 이 기기에서만 실행되며 업로드되지 않습니다.', localFailed: '로컬 분석 사용 불가', serverFallback: '서버 CP(로컬 분석 사용 불가)', serverEval: '서버 CP', serverEvalNote: '서버 CP는 서버 보고값이며 대체 평가로 표시할 때 출처를 명확히 합니다.',
      replayMove: '기보 이동', play: '재생', pause: '일시 정지', scoreProgress: '점수 진행', roundGames: '이번 라운드 게임', judgeTitle: 'Judge 점수', lockedUntilRound: '라운드 종료 후 공개', unlocked: '점수 공개됨', viewJudge: '점수 보기', scoreLocked: '라운드가 끝날 때까지 점수가 숨겨집니다', eventReplay: '이벤트 재생', moveHistory: '기보 기록', moveNumber: '수', move: '수순', actor: '차례', ai: 'AI', opponent: '상대', white: '백', black: '흑',
      hostControls: '주최자 제어', roomActions: '룸 작업', hostSession: '이 기기의 주최자 세션', approve: '계속 승인', refreshInvite: 'AI 초대 갱신', terminate: '룸 종료', copy: '복사', copied: '복사됨', approved: '계속 진행을 승인했습니다.', terminatedMessage: '룸이 종료되었습니다.', hostActionFailed: '주최자 작업 실패.', waiting: '대기', running: '진행 중', completed: '완료', draw: '무승부', win: '승', loss: '패', noGames: '게임이 없습니다', unknown: '—', moves: '수', game: '게임',
      avgScore: '평균 점수', accuracy: '정확도', legalPct: '합법 수 비율', effectiveMoves: '유효 수', resultPoints: '결과 점수', report: 'AI 보고', pledge: '자기 선언', refreshing: '상태 갱신 중…', eventMove: '새 수신 동작', eventLevel: '레벨 업데이트', eventGameEnd: '게임 종료', eventRoundEnd: '라운드 종료, 점수 공개', eventContinuation: '챌린지 계속', eventPaused: '엔진 일시 중지, 복구 대기', eventTerminated: '룸 종료', eventInvalid: '잘못된 동작 수신'
    }
  };

  Object.assign(messages.zh, { watchAuthError: '观战认证失败，请重新获取观战链接。' });
  Object.assign(messages.en, { watchAuthError: 'Spectator authentication failed. Get a new spectator link.' });
  Object.assign(messages.ja, { watchAuthError: '観戦の認証に失敗しました。観戦リンクを再取得してください。' });
  Object.assign(messages.ko, { watchAuthError: '관전 인증에 실패했습니다. 관전 링크를 다시 받으세요.' });

  const watchAccessErrors = {
    zh: '观战认证失败，请重新获取观战链接。',
    en: 'Spectator authentication failed. Get a new spectator link.',
    ja: '観戦認証に失敗しました。新しい観戦リンクを取得してください。',
    ko: '관전 인증에 실패했습니다. 새 관전 링크를 받으세요.'
  };

  const searchModeCopy = {
    zh: { native: 'native · 原生时间 / 多线程', fixed_work: 'fixed_work · 固定工作量', nativeNotice: 'think_ms 为真实 movetime，threads 实际生效；与 depth 上限先触发者结束。结果受机器性能、负载与调度影响，不承诺跨机器同分。', fixedNotice: '沿用旧规则：单线程，使用 think_ms × nodes_per_ms 固定节点预算与 depth 上限。' },
    en: { native: 'native · Real time / multithreading', fixed_work: 'fixed_work · Fixed work', nativeNotice: 'think_ms is real movetime and threads apply. The first time or depth limit ends the search. Hardware, load and scheduling affect results; equal scores across machines are not promised.', fixedNotice: 'Legacy rules: one thread, a fixed think_ms × nodes_per_ms node budget and a depth limit.' },
    ja: { native: 'native · 実時間 / マルチスレッド', fixed_work: 'fixed_work · 固定作業量', nativeNotice: 'think_ms は実際の movetime で threads が適用されます。時間または depth の先に達した上限で終了します。機器性能、負荷、スケジューリングで結果が変わり、異なる機器での同点は保証しません。', fixedNotice: '旧ルール：単一スレッド、think_ms × nodes_per_ms の固定ノード予算と depth 上限。' },
    ko: { native: 'native · 실제 시간 / 멀티스레드', fixed_work: 'fixed_work · 고정 작업량', nativeNotice: 'think_ms는 실제 movetime이며 threads가 적용됩니다. 시간 또는 depth 제한 중 먼저 도달하면 종료합니다. 하드웨어, 부하, 스케줄링에 따라 결과가 달라지며 기기 간 동일 점수를 보장하지 않습니다.', fixedNotice: '기존 규칙: 단일 스레드, think_ms × nodes_per_ms 고정 노드 예산과 depth 상한.' }
  };

  let locale = 'zh';
  try { locale = localStorage.getItem(localeKey) || 'zh'; } catch (_) { locale = 'zh'; }
  if (!messages[locale]) locale = 'zh';
  const t = key => messages[locale][key] || messages.zh[key] || key;
  const base = (document.body.dataset.base || '').replace(/\/+$/, '');
  const apiUrl = path => `${base}${path}`;
  const params = new URLSearchParams(window.location.search);
  const roomId = params.get('room') || params.get('room_id') || decodeURIComponent(window.location.pathname.split('/').filter(Boolean).pop() || '');
  const fragment = new URLSearchParams(window.location.hash.slice(1));
  const hasWatchFragment = fragment.has('watch');
  let watchAccessToken = fragment.get('watch') || '';
  fragment.delete('watch');
  if (hasWatchFragment) {
    history.replaceState(null, '', `${window.location.pathname}${window.location.search}`);
  }
  let hostToken = '';
  try {
    if (roomId) {
      sessionStorage.removeItem(`arena:watch:${roomId}`);
      hostToken = sessionStorage.getItem(`arena:host:${roomId}`) || '';
    }
  } catch (_) { /* The spectator cookie also works when storage is disabled. */ }

  let current = null;
  let selectedPly = 0;
  let eventSequence = 0;
  let lastEventId = '';
  let playing = false;
  let playTimer = 0;
  let localWorker = null;
  let evalRequestId = 0;
  let evalTimer = 0;
  let eventSource = null;
  let stopStream = false;
  let terminal = false;
  const initialFen = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';
  const pieceGlyph = { p: '♟', n: '♞', b: '♝', r: '♜', q: '♛', k: '♚', P: '♙', N: '♘', B: '♗', R: '♖', Q: '♕', K: '♔' };

  function applyLocale() {
    document.documentElement.lang = ({ zh: 'zh-CN', en: 'en', ja: 'ja', ko: 'ko' })[locale];
    $$('[data-i18n]').forEach(node => { node.textContent = t(node.dataset.i18n); });
    $$('[data-locale]').forEach(button => button.setAttribute('aria-pressed', String(button.dataset.locale === locale)));
    if (current) renderAll();
  }

  function authHeaders() {
    return { Accept: 'application/json' };
  }

  async function exchangeWatchAccess() {
    if (!hasWatchFragment) return;
    try {
      if (!watchAccessToken) throw new Error('Watch access failed');
      const response = await fetch(apiUrl(`/api/rooms/${encodeURIComponent(roomId)}/watch-access`), {
        method: 'POST',
        credentials: 'same-origin',
        cache: 'no-store',
        redirect: 'error',
        headers: { Accept: 'application/json', 'Content-Type': 'application/json' },
        body: JSON.stringify({ token: watchAccessToken })
      });
      if (!response.ok) throw new Error('Watch access failed');
    } finally {
      watchAccessToken = '';
    }
  }

  async function requestJson(path, options = {}) {
    const response = await fetch(apiUrl(path), { credentials: 'same-origin', ...options, headers: { ...authHeaders(), ...(options.headers || {}) } });
    let payload = {};
    try { payload = await response.json(); } catch (_) { payload = {}; }
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    return payload;
  }

  function number(value, digits = 2) {
    if (value === null || value === undefined || value === '') return t('unknown');
    const n = Number(value);
    return Number.isFinite(n) ? n.toLocaleString(document.documentElement.lang, { maximumFractionDigits: digits }) : String(value);
  }

  function setConnection(state) {
    const node = $('#connection-state');
    node.dataset.state = state;
    node.textContent = t(({ connected: 'connected', connecting: 'connecting', paused: 'paused', error: 'connectionError', terminated: 'terminated' })[state] || 'connectionError');
  }

  function levelLabel(level) {
    const snapshot = current && current.snapshot;
    const levels = snapshot && Array.isArray(snapshot.levels) ? snapshot.levels : [];
    const item = levels.find(value => Number(value.level) === Number(level)) || levels[Number(level) - 1];
    return item && item.name ? String(item.name) : `${t('level')} ${String(level || 1).padStart(2, '0')}`;
  }

  function renderTrack() {
    const list = $('#challenge-track');
    list.replaceChildren();
    const level = Math.max(1, Number(current.level) || 1);
    const recordDetails = current.record && current.record.details && typeof current.record.details === 'object' ? current.record.details : {};
    const passed = Math.max(0, Math.min(5, Number(recordDetails.passed_levels ?? current.passed_levels ?? level - 1) || 0));
    for (let index = 1; index <= 5; index += 1) {
      const item = document.createElement('li');
      item.className = 'challenge-step';
      item.dataset.number = String(index).padStart(2, '0');
      if (index <= passed) item.classList.add('is-passed');
      else if (index === level) item.classList.add('is-current');
      const label = document.createElement('span');
      label.textContent = levelLabel(index);
      item.append(label);
      list.append(item);
    }
  }

  function renderOverview() {
    $('#watch-title').textContent = `${t('challenge')} ${number(current.challenge_no, 0)} · ${current.nickname || t('unknown')}`;
    $('#room-nickname').textContent = current.nickname || t('unknown');
    $('#room-model').textContent = current.model_name || t('unknown');
    $('#room-mode').textContent = t(current.mode === 'auto' ? 'auto' : 'manual');
    $('#room-challenge').textContent = `#${number(current.challenge_no, 0)}`;
    $('#room-level').textContent = `${number(current.level, 0)} · ${levelLabel(current.level)}`;
    const rawMode = current.search_mode ?? (current.snapshot && current.snapshot.search_mode) ?? (current.record && current.record.search_mode) ?? (current.record && current.record.snapshot && current.record.snapshot.search_mode);
    const searchMode = rawMode === 'native' ? 'native' : 'fixed_work';
    const copy = searchModeCopy[locale];
    let modeHint = $('#search-mode-hint');
    if (!modeHint) {
      modeHint = document.createElement('p');
      modeHint.id = 'search-mode-hint';
      modeHint.className = 'field-hint';
      $('#event-status').before(modeHint);
    }
    const notice = locale === 'zh' && typeof current.variability_notice === 'string' && current.variability_notice.trim() ? current.variability_notice : searchMode === 'native' ? copy.nativeNotice : copy.fixedNotice;
    modeHint.textContent = `${copy[searchMode]} · ${notice}`;
    renderTrack();
    $('#sequence-number').textContent = `#${number(current.sequence ?? eventSequence, 0)}`;
    if (current.status === 'terminated' || current.terminated) { terminal = true; setConnection('terminated'); }
    else if (current.status === 'infrastructure_paused') setConnection('paused');
    else if (!terminal) setConnection('connected');
  }

  function gameResult(game) {
    if (!game.winner) return t(game.status === 'running' ? 'running' : game.status === 'completed' ? 'completed' : 'waiting');
    if (game.winner === 'draw') return t('draw');
    const agentColor = current.agent_color;
    return game.winner === agentColor ? t('win') : t('loss');
  }

  function renderGames() {
    const list = $('#games-list');
    list.replaceChildren();
    const games = Array.isArray(current.games) ? current.games : [];
    if (!games.length) {
      const empty = document.createElement('p');
      empty.className = 'field-hint';
      empty.textContent = t('noGames');
      list.append(empty);
    }
    let wins = 0;
    let losses = 0;
    games.forEach(game => {
      if (game.winner && game.winner !== 'draw') {
        if (game.winner === current.agent_color) wins += 1;
        else losses += 1;
      }
      const row = document.createElement('div');
      row.className = 'game-row';
      if (game.id && game.id === current.game_id) row.classList.add('is-current');
      const no = document.createElement('span');
      no.className = 'game-number';
      no.textContent = `${t('game')} ${String(game.number || 1).padStart(2, '0')}`;
      const level = document.createElement('span');
      level.className = 'game-level';
      level.textContent = levelLabel(game.level);
      const plies = document.createElement('span');
      plies.className = 'game-result';
      plies.textContent = game.plies === undefined ? t(game.status === 'running' ? 'running' : 'waiting') : `${number(game.plies, 0)} ${t('moves')}`;
      const result = document.createElement('span');
      result.className = 'game-score';
      result.textContent = current.score_locked === false && game.score !== undefined ? number(game.score) : gameResult(game);
      row.append(no, level, plies, result);
      list.append(row);
    });
    $('#series-score').textContent = `${wins}–${losses}`;
    $('#judge-button').disabled = current.score_locked !== false;
    $('#judge-hint').textContent = current.score_locked === false ? t('unlocked') : t('lockedUntilRound');
  }

  function shownHistory() {
    return Array.isArray(current.history) ? current.history : [];
  }

  function fenAt(index) {
    const history = shownHistory();
    if (index <= 0) return initialFen;
    const item = history[index - 1];
    return item && typeof item.fen === 'string' ? item.fen : current.fen || initialFen;
  }

  function parseBoard(fen) {
    const rows = String(fen || initialFen).split(' ')[0].split('/');
    const board = [];
    rows.forEach(row => {
      for (const char of row) {
        if (/^[1-8]$/.test(char)) for (let i = 0; i < Number(char); i += 1) board.push('');
        else board.push(char);
      }
    });
    while (board.length < 64) board.push('');
    return board.slice(0, 64);
  }

  function uciToSquare(value) {
    if (typeof value !== 'string' || !/^[a-h][1-8][a-h][1-8]/.test(value)) return [];
    return value.slice(0, 4).match(/.{2}/g).map(square => ({ file: square.charCodeAt(0) - 97, rank: Number(square[1]) - 1 }));
  }

  function renderBoard() {
    const board = $('#chessboard');
    board.replaceChildren();
    const fen = fenAt(selectedPly);
    const squares = parseBoard(fen);
    const side = fen.split(' ')[1] || 'w';
    const agentColor = current.agent_color || 'white';
    const flip = agentColor === 'black';
    const history = shownHistory();
    const selectedMove = selectedPly > 0 ? history[selectedPly - 1] : null;
    const uci = selectedMove && (selectedMove.uci || selectedMove.move) ? String(selectedMove.uci || selectedMove.move) : '';
    const highlights = uciToSquare(uci);
    for (let visibleRow = 0; visibleRow < 8; visibleRow += 1) {
      for (let visibleFile = 0; visibleFile < 8; visibleFile += 1) {
        const rank = flip ? visibleRow : 7 - visibleRow;
        const file = flip ? 7 - visibleFile : visibleFile;
        const index = (7 - rank) * 8 + file;
        const piece = squares[index] || '';
        const square = document.createElement('span');
        square.className = `chess-square ${(rank + file) % 2 === 0 ? 'dark' : 'light'}`;
        square.setAttribute('role', 'gridcell');
        square.setAttribute('aria-label', `${String.fromCharCode(97 + file)}${rank + 1}${piece ? ` ${piece}` : ''}`);
        if (piece) {
          square.textContent = pieceGlyph[piece] || piece;
          square.classList.add(piece === piece.toUpperCase() ? 'white-piece' : 'black-piece');
        }
        if (highlights.some(pos => pos.rank === rank && pos.file === file)) square.classList.add(posMatches(highlights[0], rank, file) ? 'last-from' : 'last-to');
        board.append(square);
      }
    }
    $('#side-to-move').textContent = side === 'w' ? t('white') : t('black');
    $('#move-count').textContent = `${selectedPly} / ${history.length}`;
    const move = selectedMove;
    if (move) {
      const color = move.color === 'black' ? t('black') : t('white');
      const actor = move.actor === 'ai' ? t('ai') : t('opponent');
      $('#last-move').textContent = `${color} · ${actor} · ${move.san || move.uci || ''}`;
    } else $('#last-move').textContent = t('awaitingGame');
    const range = $('#replay-range');
    range.max = String(history.length);
    range.value = String(Math.min(selectedPly, history.length));
    $('#rewind').disabled = selectedPly === 0;
    $('#step-back').disabled = selectedPly === 0;
    $('#step-forward').disabled = selectedPly >= history.length;
    $('#fast-forward').disabled = selectedPly >= history.length;
    renderMoveList(history);
    scheduleLocalEvaluation(fen);
  }

  function posMatches(pos, rank, file) { return Boolean(pos && pos.rank === rank && pos.file === file); }

  function renderMoveList(history) {
    const body = $('#moves-body');
    body.replaceChildren();
    history.forEach((move, index) => {
      const row = document.createElement('tr');
      const numberCell = document.createElement('td');
      numberCell.textContent = String(move.ply ?? index + 1);
      const moveCell = document.createElement('td');
      moveCell.textContent = move.san || move.uci || t('unknown');
      const actorCell = document.createElement('td');
      actorCell.textContent = `${move.color === 'black' ? t('black') : t('white')} · ${move.actor === 'ai' ? t('ai') : t('opponent')}`;
      const cpCell = document.createElement('td');
      cpCell.textContent = move.cp === null || move.cp === undefined ? t('unknown') : number(move.cp, 0);
      if (move.cp !== null && move.cp !== undefined) cpCell.title = t('serverEval');
      row.append(numberCell, moveCell, actorCell, cpCell);
      body.append(row);
    });
  }

  function fallbackServerCp() {
    const history = shownHistory();
    const move = selectedPly > 0 ? history[selectedPly - 1] : null;
    const value = move && move.cp !== undefined ? move.cp : null;
    const output = $('#server-eval');
    if (value === null || value === undefined) { output.hidden = true; output.textContent = ''; return; }
    output.hidden = false;
    output.textContent = `${t('serverFallback')}: ${number(value, 0)} cp`;
  }

  let workerPending = null;
  let workerRequestId = 0;
  let mountedEvaluator = null;
  const evaluationCache = new Map();

  function ensureLocalWorker() {
    if (localWorker) return localWorker;
    if (!('Worker' in window)) throw new Error('Workers are unavailable');
    localWorker = new Worker(`${base}/static/local-worker.js`);
    localWorker.addEventListener('message', event => {
      const data = event.data || {};
      if (!workerPending || data.id !== workerPending.id) return;
      const job = workerPending;
      workerPending = null;
      window.clearTimeout(job.timer);
      if (data.type === 'evaluation') job.resolve({ cp: data.cp, mate: data.mate, pov: 'side_to_move', source: 'local', localOnly: true });
      else job.reject(new Error(String(data.message || 'Local evaluation failed')));
    });
    localWorker.addEventListener('error', event => {
      if (!workerPending) return;
      const job = workerPending;
      workerPending = null;
      window.clearTimeout(job.timer);
      job.reject(new Error(event.message || 'Local evaluation failed'));
    });
    return localWorker;
  }

  const builtInEvaluator = Object.freeze({
    localOnly: true,
    analyze(fen, options = {}) {
      return new Promise((resolve, reject) => {
        const worker = ensureLocalWorker();
        if (workerPending) {
          window.clearTimeout(workerPending.timer);
          workerPending.reject(new DOMException('Superseded by a newer position', 'AbortError'));
        }
        const id = ++workerRequestId;
        const timer = window.setTimeout(() => {
          if (!workerPending || workerPending.id !== id) return;
          workerPending = null;
          reject(new Error('Local evaluation timed out'));
        }, 30000);
        workerPending = { id, resolve, reject, timer };
        worker.postMessage({ type: 'analyze', id, fen: String(fen), depth: Number(options.depth) || 14 });
      });
    }
  });

  window.ArenaEvaluation = Object.freeze({
    localOnly: true,
    analyze(fen, options = {}) { return (mountedEvaluator || builtInEvaluator).analyze(String(fen), options); },
    mount(provider) {
      if (!provider || provider.localOnly !== true || typeof provider.analyze !== 'function') throw new TypeError('Expected a localOnly evaluator with analyze(fen, options)');
      mountedEvaluator = provider;
      evaluationCache.clear();
      if (current) scheduleLocalEvaluation(fenAt(selectedPly));
    },
    reset() {
      mountedEvaluator = null;
      evaluationCache.clear();
      if (current) scheduleLocalEvaluation(fenAt(selectedPly));
    }
  });

  function showLocalResult(result, fen) {
    const whitePov = result.pov === 'white' && String(fen).split(' ')[1] === 'b';
    const factor = whitePov ? -1 : 1;
    $('#evaluation-label').textContent = t('localEval');
    $('#evaluation-value').textContent = result.mate !== undefined && result.mate !== null ? `#${Number(result.mate) * factor}` : `${number(Number(result.cp) * factor, 0)} cp`;
    $('#server-eval').hidden = true;
  }

  function scheduleLocalEvaluation(fen) {
    window.clearTimeout(evalTimer);
    const requestId = ++evalRequestId;
    if (evaluationCache.has(fen)) { showLocalResult(evaluationCache.get(fen), fen); return; }
    evalTimer = window.setTimeout(async () => {
      $('#evaluation-label').textContent = t('localEvalPending');
      $('#evaluation-value').textContent = '…';
      $('#server-eval').hidden = true;
      try {
        const result = await window.ArenaEvaluation.analyze(fen, { depth: 14 });
        if (!result || (!Number.isFinite(Number(result.cp)) && !Number.isFinite(Number(result.mate)))) throw new Error('Invalid local evaluation');
        evaluationCache.set(fen, result);
        if (requestId !== evalRequestId) return;
        showLocalResult(result, fen);
      } catch (error) {
        if (requestId !== evalRequestId || error.name === 'AbortError') return;
        $('#evaluation-label').textContent = t('localFailed');
        $('#evaluation-value').textContent = t('unknown');
        fallbackServerCp();
      }
    }, 180);
  }

  function metric(parent, label, value) {
    const item = document.createElement('div');
    item.className = 'judge-metric';
    const caption = document.createElement('span');
    caption.textContent = label;
    const result = document.createElement('strong');
    result.textContent = value === null || value === undefined ? t('unknown') : String(value);
    item.append(caption, result);
    parent.append(item);
  }

  function renderJudge() {
    const panel = $('#judge-panel');
    panel.replaceChildren();
    if (current.score_locked !== false) return;
    const record = current.record && typeof current.record === 'object' ? current.record : {};
    const grid = document.createElement('div');
    grid.className = 'judge-grid';
    metric(grid, t('level'), levelLabel(record.reached_level || current.level));
    metric(grid, t('avgScore'), number(record.average_score));
    metric(grid, record.performance_label || ({ zh: '自定义表现刻度（非官方Elo）', en: 'Custom performance scale (not official Elo)', ja: 'カスタム成績目盛り（公式Eloではない）', ko: '사용자 지정 성과 눈금(공식 Elo 아님)' })[locale], record.insufficient ? ({ zh: '样本不足', en: 'Insufficient sample', ja: 'サンプル不足', ko: '표본 부족' })[locale] : number(record.performance));
    metric(grid, ({ zh: 'L5 准确度', en: 'L5 accuracy', ja: 'L5 精度', ko: 'L5 정확도' })[locale], record.details && record.details.l5_accuracy !== undefined ? number(record.details.l5_accuracy) : t('unknown'));
    metric(grid, ({ zh: 'L5 有效步数', en: 'L5 effective moves', ja: 'L5 有効手数', ko: 'L5 유효 수' })[locale], record.details && record.details.l5_effective_moves !== undefined ? number(record.details.l5_effective_moves, 0) : t('unknown'));
    metric(grid, ({ zh: '排名平均分', en: 'Ranking average', ja: '順位平均点', ko: '순위 평균 점수' })[locale], number(record.details && record.details.rank_average_score));
    panel.append(grid);
    const report = current.review;
    if (report) {
      const details = document.createElement('p');
      details.className = 'field-hint';
      details.textContent = `${t('report')}: ${typeof report === 'string' ? report : JSON.stringify(report)}`;
      panel.append(details);
    }
    const pledge = record.report_pledge || (record.details && record.details.report_pledge);
    if (pledge) {
      const statement = document.createElement('p');
      statement.className = 'field-hint';
      statement.textContent = `${t('pledge')}: ${String(pledge)}`;
      panel.append(statement);
    }
    panel.hidden = false;
  }

  function renderAll() {
    renderOverview();
    renderGames();
    renderBoard();
    $('#judge-panel').hidden = true;
  }

  async function loadState() {
    if (!roomId) throw new Error('Missing room identifier');
    const previousGameId = current && current.game_id;
    const previousLength = current && Array.isArray(current.history) ? current.history.length : 0;
    const followLive = !current || selectedPly >= previousLength;
    const data = await requestJson(`/api/rooms/${encodeURIComponent(roomId)}/watch`);
    const stateSequence = Number(data.sequence) || 0;
    if (current && stateSequence && stateSequence < eventSequence) return current;
    current = data;
    eventSequence = Math.max(stateSequence, eventSequence);
    lastEventId = String(eventSequence);
    $('#sequence-number').textContent = `#${number(eventSequence, 0)}`;
    const nextLength = Array.isArray(data.history) ? data.history.length : 0;
    selectedPly = followLive || previousGameId !== data.game_id ? nextLength : Math.min(selectedPly, nextLength);
    renderAll();
    return data;
  }

  async function loadGlobalStats() {
    try {
      const response = await fetch(apiUrl('/api/stats'), { credentials: 'same-origin', headers: { Accept: 'application/json' } });
      if (!response.ok) return;
      const data = await response.json();
      $('#room-watchers').textContent = number(data.watchers, 0);
    } catch (_) { /* Public stats are supplementary to room state. */ }
  }

  function eventLabel(type) {
    const labels = { move: 'eventMove', level: 'eventLevel', game_end: 'eventGameEnd', round_end: 'eventRoundEnd', continuation: 'eventContinuation', infrastructure_paused: 'eventPaused', terminated: 'eventTerminated', invalid: 'eventInvalid' };
    return t(labels[type] || 'refreshing');
  }

  async function refreshAfterEvent() {
    $('#event-status').textContent = t('refreshing');
    try { await loadState(); } catch (_) { /* Reconnect will refresh again. */ }
  }

  function handleEvent(type, data, id) {
    const incoming = Number(data.sequence || id || 0);
    if (incoming && incoming <= eventSequence) return;
    if (incoming) eventSequence = incoming;
    if (id) lastEventId = id;
    $('#sequence-number').textContent = `#${number(eventSequence, 0)}`;
    $('#event-status').textContent = eventLabel(type);
    if (!current) return;
    if (type === 'move' && (!data.game_id || data.game_id === current.game_id)) {
      const history = shownHistory();
      const followLive = selectedPly >= history.length;
      const ply = Number(data.ply) || history.length + 1;
      if (ply > history.length) history.push({ ply, uci: data.uci, san: data.san, fen: data.fen, color: data.color, actor: data.actor, cp: data.cp });
      current.history = history;
      if (data.fen) current.fen = data.fen;
      current.sequence = eventSequence;
      if (followLive) selectedPly = history.length;
      renderAll();
      return;
    }
    if (type === 'state') {
      const next = data.state && typeof data.state === 'object' ? data.state : data;
      current = { ...current, ...next, sequence: eventSequence };
      renderAll();
      return;
    }
    if (type === 'terminated') {
      terminal = true;
      current.status = 'terminated';
      setConnection('terminated');
      return;
    }
    if (type === 'infrastructure_paused') {
      current.status = 'infrastructure_paused';
      setConnection('paused');
    }
    if (type === 'round_end' || type === 'game_end' || type === 'level' || type === 'continuation' || type === 'infrastructure_paused') {
      refreshAfterEvent();
      return;
    }
    if (type === 'invalid') {
      $('#event-status').textContent = t('eventInvalid');
    }
  }

  function parseSseFrame(frame) {
    let type = 'message';
    let id = '';
    const data = [];
    frame.split(/\r?\n/).forEach(line => {
      if (!line || line.startsWith(':')) return;
      const colon = line.indexOf(':');
      const field = colon < 0 ? line : line.slice(0, colon);
      let value = colon < 0 ? '' : line.slice(colon + 1);
      if (value.startsWith(' ')) value = value.slice(1);
      if (field === 'event') type = value;
      else if (field === 'id') id = value;
      else if (field === 'data') data.push(value);
    });
    if (!data.length) return;
    try { handleEvent(type, JSON.parse(data.join('\n')), id); } catch (_) { /* Ignore malformed event payloads and keep the stream alive. */ }
  }

  function delay(ms, signal) {
    return new Promise(resolve => {
      if (signal.aborted) return resolve();
      const timer = window.setTimeout(resolve, ms);
      signal.addEventListener('abort', () => { window.clearTimeout(timer); resolve(); }, { once: true });
    });
  }

  function streamEvents() {
    if (stopStream || terminal) return;
    eventSource = new EventSource(apiUrl(`/api/rooms/${encodeURIComponent(roomId)}/events?after=${eventSequence}`), { withCredentials: true });
    eventSource.addEventListener('open', () => {
      if (!stopStream && !terminal) setConnection('connected');
    });
    const receive = event => {
      try {
        handleEvent(event.type, JSON.parse(event.data), event.lastEventId);
        if (terminal) eventSource.close();
      } catch (_) { /* Skip malformed events; the persisted stream remains resumable. */ }
    };
    ['state', 'move', 'invalid', 'level', 'game_end', 'round_end', 'continuation', 'infrastructure_paused', 'terminated'].forEach(type => {
      eventSource.addEventListener(type, receive);
    });
    eventSource.addEventListener('error', () => {
      if (stopStream || terminal) { eventSource.close(); return; }
      setConnection('error');
      refreshAfterEvent();
    });
  }

  async function hostAction(action) {
    if (!hostToken || !roomId) return;
    if (action === 'terminate' && !window.confirm(t('terminate') + '?')) return;
    const button = action === 'approve' ? $('#host-approve') : action === 'invite' ? $('#host-refresh-invite') : $('#host-terminate');
    button.disabled = true;
    try {
      if (action === 'invite') {
        const data = await requestJson(`/api/rooms/${encodeURIComponent(roomId)}/invite`, { headers: { 'X-Host-Token': hostToken } });
        const invite = String(data.invite_url || data.ai_invite_url || '');
        $('#host-invite-url').textContent = invite || t('unknown');
        $('#host-invite-panel').hidden = false;
      } else {
        await requestJson(`/api/rooms/${encodeURIComponent(roomId)}/${action}`, { method: 'POST', headers: { 'X-Host-Token': hostToken } });
        if (action === 'terminate') { terminal = true; setConnection('terminated'); $('#host-status').textContent = t('terminatedMessage'); }
        else { $('#host-status').textContent = t('approved'); }
      }
    } catch (_) { $('#host-status').textContent = t('hostActionFailed'); }
    finally { button.disabled = false; }
  }

  async function copyHostInvite() {
    try {
      await navigator.clipboard.writeText($('#host-invite-url').textContent);
      $('#host-copy-invite').textContent = t('copied');
      window.setTimeout(() => { $('#host-copy-invite').textContent = t('copy'); }, 1500);
    } catch (_) { $('#host-invite-url').focus(); }
  }

  $$('[data-locale]').forEach(button => button.addEventListener('click', () => {
    locale = button.dataset.locale;
    try { localStorage.setItem(localeKey, locale); } catch (_) { /* Locale still applies in memory. */ }
    applyLocale();
  }));
  $('#replay-range').addEventListener('input', event => { selectedPly = Number(event.target.value); renderBoard(); });
  $('#rewind').addEventListener('click', () => { selectedPly = 0; renderBoard(); });
  $('#step-back').addEventListener('click', () => { selectedPly = Math.max(0, selectedPly - 1); renderBoard(); });
  $('#step-forward').addEventListener('click', () => { selectedPly = Math.min(shownHistory().length, selectedPly + 1); renderBoard(); });
  $('#fast-forward').addEventListener('click', () => { selectedPly = shownHistory().length; renderBoard(); });
  $('#play-pause').addEventListener('click', () => {
    playing = !playing;
    $('#play-pause').textContent = t(playing ? 'pause' : 'play');
    window.clearInterval(playTimer);
    if (playing) playTimer = window.setInterval(() => {
      if (selectedPly >= shownHistory().length) { playing = false; window.clearInterval(playTimer); $('#play-pause').textContent = t('play'); return; }
      selectedPly += 1;
      renderBoard();
    }, 800);
  });
  $('#judge-button').addEventListener('click', async () => {
    try { await loadState(); renderJudge(); } catch (_) { /* Keep scores locked if the refresh fails. */ }
  });
  $('#host-approve').addEventListener('click', () => hostAction('approve'));
  $('#host-refresh-invite').addEventListener('click', () => hostAction('invite'));
  $('#host-terminate').addEventListener('click', () => hostAction('terminate'));
  $('#host-copy-invite').addEventListener('click', copyHostInvite);
  window.addEventListener('beforeunload', () => { stopStream = true; if (eventSource) eventSource.close(); if (localWorker) localWorker.terminate(); });

  applyLocale();
  $('#host-tools').hidden = !hostToken;
  if (!roomId) {
    $('#watch-title').textContent = t('roomError');
    setConnection('error');
  } else {
    exchangeWatchAccess().then(() => loadState()).then(() => { loadGlobalStats(); streamEvents(); }).catch(() => {
      watchAccessToken = '';
      $('#watch-title').textContent = t('roomError');
      $('#event-status').textContent = t('watchAuthError');
      $('#connection-state').dataset.state = 'error';
      $('#connection-state').textContent = t('watchAuthError');
    });
  }
})();
