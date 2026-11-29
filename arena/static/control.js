(() => {
  'use strict';

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));
  const localeKey = 'arena:locale';
  const messages = {
    zh: {
      skip: '跳到主要内容', adminConsole: '管理控制台', privateAdmin: '私有管理会话', loginTitle: '重新验证', loginLead: '使用管理凭据建立会话。验证码和恢复码仅用于本次请求，不会保存。', identifier: '登录标识', password: '密码', otp: '一次性验证码', recoveryCode: '恢复码', signIn: '登录', workspace: '工作区', records: '记录管理', parameters: 'A/B 参数', siteSettings: '站点设置', audit: '审计链', operations: '运行状态', logout: '退出登录', refresh: '刷新', reauthRequired: '需重新验证', confirmChange: '确认变更', otpOptional: '一次性验证码（如启用）', recoveryOptional: '恢复码（可选）', cancel: '取消', confirm: '确认',
      recordSearch: '搜索记录', searchPlaceholder: '搜索昵称、模型、ID 或任意记录字段', search: '搜索', previous: '上一页', next: '下一页', page: '第', of: '页，共', noRecords: '没有匹配记录。', edit: '编辑', delete: '删除', recompute: '重算', save: '保存', add: '添加', remove: '移除', back: '返回列表', recordsTitle: '记录管理', recordsKicker: '挑战数据', parametersTitle: 'A/B 参数配置', parametersKicker: '版本化规则', siteTitle: '站点设置', siteKicker: '运行配置', auditTitle: '审计链', auditKicker: '完整性与操作记录', operationsTitle: '运行状态', operationsKicker: '房间、会话与安全',
      versions: '参数版本', currentVersion: '当前版本', rollback: '回滚到此版本', confirmRollback: '回滚会创建一个新的参数版本，不会改写历史记录。', parameterWarning: 'L5 阈值、评分公式、权重和自定义刻度会影响后续挑战。保存前请检查公式与等级锚点；操作将创建不可变版本，并要求重新验证。', chartTitle: '自定义等级刻度', formula: '评分公式', l5Warning: 'L5 与评分公式属于高影响参数；变更后只影响新挑战。', baseTitle: '有效公开基址', baseSource: '基址来源', invitePreview: '邀请链接预览', watchPreview: '观战链接预览', siteNotice: '配置已保存。', noBase: '尚未配置',
      editRecordWarning: '将按完整记录内容提交编辑，并写入审计链。', deleteRecordWarning: '此操作将删除记录并写入审计链。', recomputeWarning: '将用该记录保存的逐步数据重算，不会重新运行引擎。', terminateWarning: '将立即终止该房间。', revokeWarning: '将撤销此管理会话。', saveParametersWarning: '请确认 L5 参数、评分公式和自定义刻度，之后需要再次验证。', saveSiteWarning: '将立即保存站点配置；基址变化只影响新生成的链接。', logoutWarning: '确认退出当前管理会话。', changed: '更改已保存。', actionFailed: '操作失败，请检查输入并重试。', loginFailed: '登录失败，请核对凭据。', sessionExpired: '管理会话已过期，请重新验证。', loadFailed: '读取数据失败。', noAudit: '暂无审计记录。', noItems: '暂无数据。', current: '当前', waiting: '等待中', active: '活跃',
      labels: {
        nickname: '玩家昵称', model_name: '模型名称（模型自报，未验证）', mode: '续战模式', room_id: '房间 ID', round_id: '轮次 ID', challenge_no: '挑战编号', reached_level: '到达等级', highest_clear_at: '最高通关轮次', first_clear_at: '首次通关轮次', average_score: '全场平均分', games_count: '对局数', latest_at: '最近更新', highlight: '单条高亮', performance: '自定义表现刻度（非官方 Elo）', performance_label: '表现刻度说明', performance_scale: '表现刻度类型', insufficient: '样本不足', parameter_id: '参数版本 ID', snapshot: '参数快照', details: '详细记录', recomputed_from: '重算来源', passed_levels: '已通过等级', rank_average_score: '排名均分（剔除 L5 虚高）', l5_effective_moves: 'L5 有效着法', l5_accuracy: 'L5 准确率', l5_cp_loss: 'L5 CP 损失', performance_formula: '表现公式', report_pledge: '自报声明',
        levels: '等级配置', name: '名称', opponent: '对手', elo: 'Elo 目标', limit_strength: '限制棋力', think_ms: '思考时限（毫秒）', depth: '搜索深度', threads: '线程数', random_bot: '随机对手', skill: '棋力等级', nodes_per_ms: '每毫秒节点数', hash_mb: '哈希内存（MB）', bo3: '三局两胜规则', wins_to_advance: '晋级胜局数', losses_to_end: '结束负局数', draws_to_end: '和棋结束数', max_plies: '最大半回合数', weights: '评分权重', accuracy: '准确度权重', legal: '合法率权重', result: '结果权重', effective_min: '有效着法下限', effective_max: '有效着法上限', legal_threshold: '合法率阈值', legal_penalty: '合法率惩罚', l5_anchor: 'L5 锚点', anchors: '等级锚点', min_effective_l5: 'L5 最少有效着法', cp_coefficient: 'CP 系数', scale: '准确率刻度', decay: '衰减率', offset: '偏移量', window: '统计窗口', min_weight: '最小权重', harmonic_floor: '调和下限', precision: '精度', judge: 'Judge 引擎', mate_cp: '将杀 CP', default_mode: '默认模式', engine_identity: '引擎身份', version: '版本', sha256: 'SHA-256', seed: '随机种子',
        public_base_url: '公开基址', effective_base: '有效基址', base_source: '基址来源', engine_concurrency: '引擎并发数', task_queue_limit: '任务队列上限', engine_timeout_seconds: '引擎超时（秒）', task_lease_seconds: '任务租约（秒）', task_retry_limit: '任务重试上限', worker_poll_seconds: '工作轮询间隔（秒）', db_pool_size: '数据库连接池', db_pool_timeout: '连接池超时（秒）', db_connect_timeout: '数据库连接超时（秒）', sqlite_busy_timeout_ms: 'SQLite 忙等超时（毫秒）', sse_poll_seconds: 'SSE 轮询间隔（秒）', sse_heartbeat_seconds: 'SSE 心跳间隔（秒）', watcher_ttl_seconds: '观战租约（秒）', move_timeout_seconds: '着法超时（秒）', move_max_chars: '着法字符上限', body_max_bytes: '请求体上限（字节）', public_rate_window: '公开接口限流窗口', public_rate_limit: '公开接口限流上限', create_rate_limit: '建房限流', join_rate_limit: '加入限流', move_rate_limit: '走棋限流', login_rate_limit: '登录限流', login_rate_window: '登录限流窗口', login_fail_threshold: '登录失败阈值', login_backoff_base: '登录退避基数', login_lock_seconds: '登录锁定时长（秒）', login_max_backoff: '最大退避（秒）', login_min_delay_seconds: '最小登录延时（秒）', login_jitter_seconds: '延时抖动（秒）', session_idle_seconds: '会话空闲期限（秒）', session_absolute_seconds: '会话绝对期限（秒）', max_admin_sessions: '管理会话上限', confirmation_ttl_seconds: '确认有效期（秒）', csrf_ttl_seconds: 'CSRF 有效期（秒）', totp_enabled: '启用 TOTP', csp_enabled: '启用 CSP', trusted_proxy_cidrs: '可信代理 CIDR', admin_ip_allowlist: '管理 IP 白名单', min_secret_length: '密钥最小长度', min_secret_entropy: '密钥最小熵', https_required: '要求 HTTPS', hsts_seconds: 'HSTS 时长（秒）', coop_coep: '启用 COOP/COEP', control_path: '管理入口路径', login_identifier_enabled: '启用登录标识', login_alerts: '登录告警', rate_retention_seconds: '限流记录保留（秒）', events_retention_seconds: '事件保留（秒）', engine_hash_mb: '引擎哈希（MB）',
        id: 'ID', created_at: '创建时间', actor: '操作者', action: '操作', object_id: '对象 ID', before: '变更前', after: '变更后', previous_hmac: '前序 HMAC', entry_hmac: '本条 HMAC', status: '状态', ip: 'IP', last_seen: '最后活动', expires_at: '过期时间', session_id: '会话 ID', security: '安全状态', rooms: '房间', sessions: '会话', invite_url: '邀请链接', watch_url: '观战链接',
        active_rooms: '活跃房间', watchers: '观战者', page: '页码', page_size: '每页条数', total: '总数', digest: '摘要', revision: '修订号', snapshot: '参数快照', current: '当前'
      }
    },
    en: {
      skip: 'Skip to main content', adminConsole: 'Admin console', privateAdmin: 'Private admin session', loginTitle: 'Re-authenticate', loginLead: 'Use admin credentials. OTP and recovery codes are used for this request only and are never saved.', identifier: 'Login identifier', password: 'Password', otp: 'One-time code', recoveryCode: 'Recovery code', signIn: 'Sign in', workspace: 'Workspace', records: 'Records', parameters: 'A/B parameters', siteSettings: 'Site settings', audit: 'Audit chain', operations: 'Operations', logout: 'Sign out', refresh: 'Refresh', reauthRequired: 'Re-authentication required', confirmChange: 'Confirm change', otpOptional: 'One-time code (if enabled)', recoveryOptional: 'Recovery code (optional)', cancel: 'Cancel', confirm: 'Confirm',
      recordSearch: 'Search records', searchPlaceholder: 'Search nickname, model, ID, or any record field', search: 'Search', previous: 'Previous', next: 'Next', page: 'Page', of: 'of', noRecords: 'No matching records.', edit: 'Edit', delete: 'Delete', recompute: 'Recompute', save: 'Save', add: 'Add', remove: 'Remove', back: 'Back to records', recordsTitle: 'Record management', recordsKicker: 'Challenge data', parametersTitle: 'A/B parameters', parametersKicker: 'Versioned rules', siteTitle: 'Site settings', siteKicker: 'Runtime configuration', auditTitle: 'Audit chain', auditKicker: 'Integrity and activity', operationsTitle: 'Operations', operationsKicker: 'Rooms, sessions, and security',
      versions: 'Parameter versions', currentVersion: 'Current version', rollback: 'Roll back to this version', confirmRollback: 'Rollback creates a new parameter version and does not rewrite historical records.', parameterWarning: 'Level 5 thresholds, scoring formulas, weights, and custom scales affect future challenges. Review formulas and level anchors before saving; a new immutable version is created and re-authentication is required.', chartTitle: 'Custom level scale', formula: 'Scoring formula', l5Warning: 'Level 5 and scoring formulas are high-impact settings; changes apply to new challenges only.', baseTitle: 'Effective public base', baseSource: 'Base source', invitePreview: 'Invitation preview', watchPreview: 'Spectator preview', siteNotice: 'Settings saved.', noBase: 'Not configured',
      editRecordWarning: 'The complete record will be submitted and recorded in the audit chain.', deleteRecordWarning: 'This deletes the record and adds an audit entry.', recomputeWarning: 'Recompute from saved per-move data without rerunning the engine.', terminateWarning: 'Terminate this room immediately.', revokeWarning: 'Revoke this admin session.', saveParametersWarning: 'Review Level 5 settings, scoring formulas, and custom scale. Re-authentication is required.', saveSiteWarning: 'Save site settings immediately. A base change affects newly generated links only.', logoutWarning: 'Confirm sign out from the current admin session.', changed: 'Changes saved.', actionFailed: 'Action failed. Check the input and try again.', loginFailed: 'Sign-in failed. Check the credentials.', sessionExpired: 'Admin session expired. Re-authenticate.', loadFailed: 'Could not load data.', noAudit: 'No audit entries.', noItems: 'No data.', current: 'Current', waiting: 'Waiting', active: 'Active',
      labels: {
        nickname: 'Player nickname', model_name: 'Model name (self-reported, unverified)', mode: 'Continuation mode', room_id: 'Room ID', round_id: 'Round ID', challenge_no: 'Challenge number', reached_level: 'Reached level', highest_clear_at: 'Highest clear round', first_clear_at: 'First clear round', average_score: 'Overall average score', games_count: 'Games', latest_at: 'Latest update', highlight: 'Single highlight', performance: 'Custom performance scale (not official Elo)', performance_label: 'Performance scale label', performance_scale: 'Scale type', insufficient: 'Insufficient sample', parameter_id: 'Parameter version ID', snapshot: 'Parameter snapshot', details: 'Details', recomputed_from: 'Recomputed from', passed_levels: 'Levels passed', rank_average_score: 'Ranking average (excludes L5 inflation)', l5_effective_moves: 'L5 effective moves', l5_accuracy: 'L5 accuracy', l5_cp_loss: 'L5 CP loss', performance_formula: 'Performance formula',
        levels: 'Level settings', name: 'Name', opponent: 'Opponent', elo: 'Target Elo', limit_strength: 'Limit strength', think_ms: 'Think limit (ms)', depth: 'Search depth', threads: 'Threads', random_bot: 'Random opponent', skill: 'Skill level', nodes_per_ms: 'Nodes per ms', hash_mb: 'Hash memory (MB)', bo3: 'Best-of-three rules', wins_to_advance: 'Wins to advance', losses_to_end: 'Losses to end', draws_to_end: 'Draws to end', max_plies: 'Maximum half-moves', weights: 'Score weights', accuracy: 'Accuracy weight', legal: 'Legality weight', result: 'Result weight', effective_min: 'Minimum effective moves', effective_max: 'Maximum effective moves', legal_threshold: 'Legality threshold', legal_penalty: 'Legality penalty', l5_anchor: 'L5 anchor', anchors: 'Level anchors', min_effective_l5: 'Minimum L5 effective moves', cp_coefficient: 'CP coefficient', scale: 'Accuracy scale', decay: 'Decay', offset: 'Offset', window: 'Window', min_weight: 'Minimum weight', harmonic_floor: 'Harmonic floor', precision: 'Precision', judge: 'Judge engine', mate_cp: 'Mate CP', default_mode: 'Default mode', engine_identity: 'Engine identity', version: 'Version', sha256: 'SHA-256', seed: 'Random seed',
        public_base_url: 'Public base URL', effective_base: 'Effective base', base_source: 'Base source', engine_concurrency: 'Engine concurrency', task_queue_limit: 'Task queue limit', engine_timeout_seconds: 'Engine timeout (s)', task_lease_seconds: 'Task lease (s)', task_retry_limit: 'Task retry limit', worker_poll_seconds: 'Worker poll (s)', db_pool_size: 'Database pool size', db_pool_timeout: 'Pool timeout (s)', db_connect_timeout: 'Connect timeout (s)', sqlite_busy_timeout_ms: 'SQLite busy timeout (ms)', sse_poll_seconds: 'SSE polling (s)', sse_heartbeat_seconds: 'SSE heartbeat (s)', watcher_ttl_seconds: 'Watcher lease (s)', move_timeout_seconds: 'Move timeout (s)', move_max_chars: 'Move character limit', body_max_bytes: 'Request body limit (bytes)', public_rate_window: 'Public rate window', public_rate_limit: 'Public rate limit', create_rate_limit: 'Create rate limit', join_rate_limit: 'Join rate limit', move_rate_limit: 'Move rate limit', login_rate_limit: 'Login rate limit', login_rate_window: 'Login rate window', login_fail_threshold: 'Login failure threshold', login_backoff_base: 'Login backoff base', login_lock_seconds: 'Login lock duration (s)', login_max_backoff: 'Maximum backoff (s)', login_min_delay_seconds: 'Minimum login delay (s)', login_jitter_seconds: 'Login jitter (s)', session_idle_seconds: 'Session idle timeout (s)', session_absolute_seconds: 'Session absolute timeout (s)', max_admin_sessions: 'Maximum admin sessions', confirmation_ttl_seconds: 'Confirmation lifetime (s)', csrf_ttl_seconds: 'CSRF lifetime (s)', totp_enabled: 'Enable TOTP', csp_enabled: 'Enable CSP', trusted_proxy_cidrs: 'Trusted proxy CIDRs', admin_ip_allowlist: 'Admin IP allowlist', min_secret_length: 'Minimum secret length', min_secret_entropy: 'Minimum secret entropy', https_required: 'Require HTTPS', hsts_seconds: 'HSTS duration (s)', coop_coep: 'Enable COOP/COEP', control_path: 'Admin route', login_identifier_enabled: 'Enable login identifier', login_alerts: 'Login alerts', rate_retention_seconds: 'Rate-limit retention (s)', events_retention_seconds: 'Event retention (s)', engine_hash_mb: 'Engine hash memory (MB)',
        id: 'ID', created_at: 'Created', actor: 'Actor', action: 'Action', object_id: 'Object ID', before: 'Before', after: 'After', previous_hmac: 'Previous HMAC', entry_hmac: 'Entry HMAC', status: 'Status', ip: 'IP', last_seen: 'Last seen', expires_at: 'Expires', session_id: 'Session ID', security: 'Security state', rooms: 'Rooms', sessions: 'Sessions', invite_url: 'Invitation link', watch_url: 'Spectator link', active_rooms: 'Active rooms', watchers: 'Watchers', page: 'Page', page_size: 'Page size', total: 'Total', digest: 'Digest', revision: 'Revision'
      }
    },
    ja: {
      skip: '本文へ移動', adminConsole: '管理コンソール', privateAdmin: '管理セッション', loginTitle: '再認証', loginLead: '管理者の認証情報を入力してください。OTP と復旧コードは保存されません。', identifier: 'ログイン ID', password: 'パスワード', otp: 'ワンタイムコード', recoveryCode: '復旧コード', signIn: 'ログイン', workspace: 'ワークスペース', records: '記録管理', parameters: 'A/B パラメータ', siteSettings: 'サイト設定', audit: '監査チェーン', operations: '運用状況', logout: 'ログアウト', refresh: '更新', reauthRequired: '再認証が必要です', confirmChange: '変更を確認', otpOptional: 'ワンタイムコード（有効時）', recoveryOptional: '復旧コード（任意）', cancel: 'キャンセル', confirm: '確認', recordSearch: '記録を検索', searchPlaceholder: '名前、モデル、ID、全フィールドを検索', search: '検索', previous: '前へ', next: '次へ', page: 'ページ', of: '/', noRecords: '一致する記録はありません。', edit: '編集', delete: '削除', recompute: '再計算', save: '保存', add: '追加', remove: '削除', back: '一覧へ戻る', recordsTitle: '記録管理', recordsKicker: 'チャレンジデータ', parametersTitle: 'A/B パラメータ', parametersKicker: 'バージョン管理されたルール', siteTitle: 'サイト設定', siteKicker: '実行設定', auditTitle: '監査チェーン', auditKicker: '完全性と操作履歴', operationsTitle: '運用状況', operationsKicker: 'ルーム・セッション・セキュリティ',
      versions: 'パラメータ版', currentVersion: '現在の版', rollback: 'この版へ戻す', confirmRollback: 'ロールバックは新しいパラメータ版を作成し、過去の記録は変更しません。', parameterWarning: 'レベル5の閾値、スコア式、重み、カスタム目盛りは今後のチャレンジに影響します。保存前に数式とレベルアンカーを確認してください。再認証が必要です。', chartTitle: 'カスタムレベル目盛り', formula: 'スコア式', l5Warning: 'レベル5とスコア式は影響度の高い設定です。変更は新しいチャレンジに適用されます。', baseTitle: '有効な公開ベース', baseSource: 'ベースの取得元', invitePreview: '招待リンクのプレビュー', watchPreview: '観戦リンクのプレビュー', siteNotice: '設定を保存しました。', noBase: '未設定',
      editRecordWarning: '記録全体を送信し、監査チェーンに追加します。', deleteRecordWarning: '記録を削除し監査記録を追加します。', recomputeWarning: 'エンジンを再実行せず、保存済みの手データから再計算します。', terminateWarning: 'このルームを直ちに終了します。', revokeWarning: 'この管理セッションを無効にします。', saveParametersWarning: 'レベル5、スコア式、カスタム目盛りを確認してください。再認証が必要です。', saveSiteWarning: 'サイト設定を保存します。ベースの変更は新しいリンクにのみ適用されます。', logoutWarning: '現在の管理セッションからログアウトします。', changed: '変更を保存しました。', actionFailed: '操作に失敗しました。入力を確認してください。', loginFailed: 'ログインできません。認証情報を確認してください。', sessionExpired: '管理セッションの期限が切れました。再認証してください。', loadFailed: 'データを読み込めません。', noAudit: '監査記録はありません。', noItems: 'データはありません。', current: '現在', waiting: '待機中', active: 'アクティブ',
      labels: { nickname: 'プレイヤー名', model_name: 'モデル名（自己申告・未検証）', mode: '継続モード', room_id: 'ルーム ID', round_id: 'ラウンド ID', challenge_no: 'チャレンジ番号', reached_level: '到達レベル', highest_clear_at: '最高クリアラウンド', first_clear_at: '初回クリアラウンド', average_score: '全体平均点', games_count: '対局数', latest_at: '最終更新', highlight: '単一ハイライト', performance: 'カスタム成績目盛り（公式 Elo ではない）', performance_label: '成績目盛りの説明', performance_scale: '目盛り種別', insufficient: 'サンプル不足', parameter_id: 'パラメータ版 ID', snapshot: 'パラメータスナップショット', details: '詳細', recomputed_from: '再計算元', passed_levels: '通過レベル', rank_average_score: '順位平均（L5 の影響を除外）', l5_effective_moves: 'L5 有効手', l5_accuracy: 'L5 精度', l5_cp_loss: 'L5 CP 損失', performance_formula: '成績式', levels: 'レベル設定', name: '名前', opponent: '対戦相手', elo: '目標 Elo', limit_strength: '棋力制限', think_ms: '思考時間（ms）', depth: '探索深度', threads: 'スレッド', random_bot: 'ランダム対戦相手', skill: '棋力', nodes_per_ms: '毎ミリ秒ノード', hash_mb: 'ハッシュ（MB）', bo3: '三番勝負ルール', wins_to_advance: '昇格勝数', losses_to_end: '終了敗数', draws_to_end: '引き分け終了数', max_plies: '最大半手数', weights: 'スコア重み', accuracy: '精度重み', legal: '合法率重み', result: '結果重み', effective_min: '有効手の最小値', effective_max: '有効手の最大値', legal_threshold: '合法率閾値', legal_penalty: '合法率ペナルティ', l5_anchor: 'L5 アンカー', anchors: 'レベルアンカー', min_effective_l5: 'L5 有効手の最小数', cp_coefficient: 'CP 係数', scale: '精度スケール', decay: '減衰率', offset: 'オフセット', window: '窓幅', min_weight: '最小重み', harmonic_floor: '調和下限', precision: '精度桁', judge: 'Judge エンジン', mate_cp: '詰み CP', default_mode: 'デフォルトモード', engine_identity: 'エンジン識別情報', version: 'バージョン', sha256: 'SHA-256', seed: '乱数シード', public_base_url: '公開ベース URL', effective_base: '有効ベース', base_source: 'ベース取得元', engine_concurrency: 'エンジン並列数', task_queue_limit: 'タスクキュー上限', engine_timeout_seconds: 'エンジンタイムアウト（秒）', task_lease_seconds: 'タスクリース（秒）', task_retry_limit: 'タスク再試行上限', worker_poll_seconds: 'ワーカーポーリング（秒）', db_pool_size: 'DB 接続プール', db_pool_timeout: 'プール待ち時間（秒）', db_connect_timeout: 'DB 接続タイムアウト（秒）', sqlite_busy_timeout_ms: 'SQLite busy timeout（ms）', sse_poll_seconds: 'SSE ポーリング（秒）', sse_heartbeat_seconds: 'SSE ハートビート（秒）', watcher_ttl_seconds: '観戦リース（秒）', move_timeout_seconds: '着手タイムアウト（秒）', move_max_chars: '着手文字上限', body_max_bytes: 'リクエスト上限（bytes）', public_rate_window: '公開 API 制限時間', public_rate_limit: '公開 API 上限', create_rate_limit: '作成上限', join_rate_limit: '参加上限', move_rate_limit: '着手上限', login_rate_limit: 'ログイン上限', login_rate_window: 'ログイン制限時間', login_fail_threshold: 'ログイン失敗閾値', login_backoff_base: 'ログイン待機基数', login_lock_seconds: 'ログインロック時間', login_max_backoff: '最大待機時間', login_min_delay_seconds: '最小遅延', login_jitter_seconds: '遅延ジッター', session_idle_seconds: 'セッションアイドル期限', session_absolute_seconds: 'セッション絶対期限', max_admin_sessions: '管理セッション上限', confirmation_ttl_seconds: '確認期限', csrf_ttl_seconds: 'CSRF 期限', totp_enabled: 'TOTP を有効化', csp_enabled: 'CSP を有効化', trusted_proxy_cidrs: '信頼するプロキシ CIDR', admin_ip_allowlist: '管理 IP 許可リスト', min_secret_length: '秘密鍵の最小長', min_secret_entropy: '秘密鍵の最小エントロピー', https_required: 'HTTPS 必須', hsts_seconds: 'HSTS 期間', coop_coep: 'COOP/COEP を有効化', control_path: '管理ルート', login_identifier_enabled: 'ログイン ID を有効化', login_alerts: 'ログイン通知', rate_retention_seconds: 'レート記録保持期間', events_retention_seconds: 'イベント保持期間', engine_hash_mb: 'エンジンハッシュ（MB）', id: 'ID', created_at: '作成日時', actor: '実行者', action: '操作', object_id: '対象 ID', before: '変更前', after: '変更後', previous_hmac: '前 HMAC', entry_hmac: 'この HMAC', status: '状態', ip: 'IP', last_seen: '最終アクセス', expires_at: '有効期限', session_id: 'セッション ID', security: 'セキュリティ状態', rooms: 'ルーム', sessions: 'セッション', invite_url: '招待リンク', watch_url: '観戦リンク', active_rooms: '稼働ルーム', watchers: '観戦者', page: 'ページ', page_size: 'ページサイズ', total: '合計', digest: 'ダイジェスト', revision: 'リビジョン' }
    },
    ko: {
      skip: '본문으로 이동', adminConsole: '관리 콘솔', privateAdmin: '비공개 관리 세션', loginTitle: '재인증', loginLead: '관리자 인증 정보를 사용하세요. OTP와 복구 코드는 이번 요청에만 사용되며 저장되지 않습니다.', identifier: '로그인 ID', password: '비밀번호', otp: '일회용 코드', recoveryCode: '복구 코드', signIn: '로그인', workspace: '작업 공간', records: '기록 관리', parameters: 'A/B 매개변수', siteSettings: '사이트 설정', audit: '감사 체인', operations: '운영 상태', logout: '로그아웃', refresh: '새로고침', reauthRequired: '재인증 필요', confirmChange: '변경 확인', otpOptional: '일회용 코드(활성화 시)', recoveryOptional: '복구 코드(선택)', cancel: '취소', confirm: '확인', recordSearch: '기록 검색', searchPlaceholder: '닉네임, 모델, ID 또는 모든 기록 필드 검색', search: '검색', previous: '이전', next: '다음', page: '페이지', of: '/', noRecords: '일치하는 기록이 없습니다.', edit: '수정', delete: '삭제', recompute: '재계산', save: '저장', add: '추가', remove: '제거', back: '목록으로', recordsTitle: '기록 관리', recordsKicker: '챌린지 데이터', parametersTitle: 'A/B 매개변수', parametersKicker: '버전 관리 규칙', siteTitle: '사이트 설정', siteKicker: '런타임 구성', auditTitle: '감사 체인', auditKicker: '무결성과 활동 기록', operationsTitle: '운영 상태', operationsKicker: '룸·세션·보안',
      versions: '매개변수 버전', currentVersion: '현재 버전', rollback: '이 버전으로 롤백', confirmRollback: '롤백은 새 매개변수 버전을 만들며 과거 기록은 변경하지 않습니다.', parameterWarning: '레벨 5 임계값, 점수 공식, 가중치 및 사용자 지정 눈금은 향후 챌린지에 영향을 줍니다. 공식과 레벨 기준점을 확인하고 저장하세요. 재인증이 필요합니다.', chartTitle: '사용자 지정 레벨 눈금', formula: '점수 공식', l5Warning: '레벨 5 및 점수 공식은 영향이 큰 설정이며 새 챌린지에 적용됩니다.', baseTitle: '유효 공개 기본 주소', baseSource: '기본 주소 출처', invitePreview: '초대 링크 미리보기', watchPreview: '관전 링크 미리보기', siteNotice: '설정을 저장했습니다.', noBase: '설정되지 않음',
      editRecordWarning: '전체 기록을 제출하고 감사 체인에 기록합니다.', deleteRecordWarning: '기록을 삭제하고 감사 항목을 추가합니다.', recomputeWarning: '엔진 재실행 없이 저장된 착수 데이터로 재계산합니다.', terminateWarning: '이 룸을 즉시 종료합니다.', revokeWarning: '이 관리자 세션을 취소합니다.', saveParametersWarning: '레벨 5 설정, 점수 공식 및 사용자 지정 눈금을 확인하세요. 재인증이 필요합니다.', saveSiteWarning: '사이트 설정을 저장합니다. 기본 주소 변경은 새로 생성되는 링크에만 적용됩니다.', logoutWarning: '현재 관리자 세션에서 로그아웃합니다.', changed: '변경 사항을 저장했습니다.', actionFailed: '작업 실패. 입력을 확인하고 다시 시도하세요.', loginFailed: '로그인 실패. 인증 정보를 확인하세요.', sessionExpired: '관리자 세션이 만료되었습니다. 재인증하세요.', loadFailed: '데이터를 불러올 수 없습니다.', noAudit: '감사 기록이 없습니다.', noItems: '데이터가 없습니다.', current: '현재', waiting: '대기 중', active: '활성',
      labels: { nickname: '플레이어 닉네임', model_name: '모델 이름(자기 보고, 미검증)', mode: '이어하기 모드', room_id: '룸 ID', round_id: '라운드 ID', challenge_no: '챌린지 번호', reached_level: '도달 레벨', highest_clear_at: '최고 클리어 라운드', first_clear_at: '첫 클리어 라운드', average_score: '전체 평균 점수', games_count: '게임 수', latest_at: '최근 업데이트', highlight: '단일 강조', performance: '사용자 지정 성과 눈금(공식 Elo 아님)', performance_label: '성과 눈금 설명', performance_scale: '눈금 유형', insufficient: '표본 부족', parameter_id: '매개변수 버전 ID', snapshot: '매개변수 스냅샷', details: '세부 기록', recomputed_from: '재계산 원본', passed_levels: '통과 레벨', rank_average_score: '순위 평균(L5 과대평가 제외)', l5_effective_moves: 'L5 유효 수', l5_accuracy: 'L5 정확도', l5_cp_loss: 'L5 CP 손실', performance_formula: '성과 공식', levels: '레벨 설정', name: '이름', opponent: '상대', elo: '목표 Elo', limit_strength: '기력 제한', think_ms: '생각 시간(ms)', depth: '탐색 깊이', threads: '스레드 수', random_bot: '무작위 상대', skill: '기력 레벨', nodes_per_ms: '밀리초당 노드', hash_mb: '해시 메모리(MB)', bo3: '3판 규칙', wins_to_advance: '진급 승수', losses_to_end: '종료 패수', draws_to_end: '무승부 종료 수', max_plies: '최대 반수', weights: '점수 가중치', accuracy: '정확도 가중치', legal: '합법률 가중치', result: '결과 가중치', effective_min: '유효 수 최소', effective_max: '유효 수 최대', legal_threshold: '합법률 임계값', legal_penalty: '합법률 페널티', l5_anchor: 'L5 기준점', anchors: '레벨 기준점', min_effective_l5: 'L5 유효 수 최소', cp_coefficient: 'CP 계수', scale: '정확도 스케일', decay: '감쇠', offset: '오프셋', window: '윈도우', min_weight: '최소 가중치', harmonic_floor: '조화 하한', precision: '정밀도', judge: 'Judge 엔진', mate_cp: '메이트 CP', default_mode: '기본 모드', engine_identity: '엔진 식별 정보', version: '버전', sha256: 'SHA-256', seed: '난수 시드', public_base_url: '공개 기본 URL', effective_base: '유효 기본 주소', base_source: '기본 주소 출처', engine_concurrency: '엔진 동시성', task_queue_limit: '작업 큐 제한', engine_timeout_seconds: '엔진 타임아웃(초)', task_lease_seconds: '작업 임대(초)', task_retry_limit: '작업 재시도 제한', worker_poll_seconds: '워커 폴링(초)', db_pool_size: 'DB 풀 크기', db_pool_timeout: '풀 타임아웃(초)', db_connect_timeout: 'DB 연결 타임아웃(초)', sqlite_busy_timeout_ms: 'SQLite busy timeout(ms)', sse_poll_seconds: 'SSE 폴링(초)', sse_heartbeat_seconds: 'SSE 하트비트(초)', watcher_ttl_seconds: '관전자 임대(초)', move_timeout_seconds: '착수 타임아웃(초)', move_max_chars: '착수 문자 제한', body_max_bytes: '요청 본문 제한(bytes)', public_rate_window: '공개 요청 제한 구간', public_rate_limit: '공개 요청 제한', create_rate_limit: '생성 제한', join_rate_limit: '참가 제한', move_rate_limit: '착수 제한', login_rate_limit: '로그인 제한', login_rate_window: '로그인 제한 구간', login_fail_threshold: '로그인 실패 임계값', login_backoff_base: '로그인 대기 기본값', login_lock_seconds: '로그인 잠금(초)', login_max_backoff: '최대 대기(초)', login_min_delay_seconds: '최소 지연(초)', login_jitter_seconds: '지연 지터(초)', session_idle_seconds: '세션 유휴 만료(초)', session_absolute_seconds: '세션 절대 만료(초)', max_admin_sessions: '관리 세션 제한', confirmation_ttl_seconds: '확인 유효기간(초)', csrf_ttl_seconds: 'CSRF 유효기간(초)', totp_enabled: 'TOTP 활성화', csp_enabled: 'CSP 활성화', trusted_proxy_cidrs: '신뢰 프록시 CIDR', admin_ip_allowlist: '관리 IP 허용 목록', min_secret_length: '최소 비밀 길이', min_secret_entropy: '최소 비밀 엔트로피', https_required: 'HTTPS 필수', hsts_seconds: 'HSTS 기간(초)', coop_coep: 'COOP/COEP 활성화', control_path: '관리 경로', login_identifier_enabled: '로그인 ID 활성화', login_alerts: '로그인 알림', rate_retention_seconds: '제한 기록 보관(초)', events_retention_seconds: '이벤트 보관(초)', engine_hash_mb: '엔진 해시(MB)', id: 'ID', created_at: '생성 시간', actor: '행위자', action: '작업', object_id: '객체 ID', before: '이전', after: '이후', previous_hmac: '이전 HMAC', entry_hmac: '항목 HMAC', status: '상태', ip: 'IP', last_seen: '마지막 활동', expires_at: '만료', session_id: '세션 ID', security: '보안 상태', rooms: '룸', sessions: '세션', invite_url: '초대 링크', watch_url: '관전 링크', active_rooms: '활성 룸', watchers: '관전자', page: '페이지', page_size: '페이지 크기', total: '합계', digest: '다이제스트', revision: '개정' }
    }
  };

  const operationalCopy = {
    zh: { terminate: '终止', lockOperations: '锁定写操作', unlockOperations: '解除写操作锁定', maintenanceOn: '进入维护状态', maintenanceOff: '退出维护状态', recoveryGenerate: '重新生成恢复码', recoveryWarning: '生成新恢复码将使此前恢复码失效。请在当前页面妥善记录新码；页面不会保存这些码。', operationsWarning: '将变更系统运维状态，并记入审计链。', integrity: '审计完整性验证', recoveryTitle: '新恢复码（仅本次显示）' },
    en: { terminate: 'Terminate', lockOperations: 'Lock writes', unlockOperations: 'Unlock writes', maintenanceOn: 'Enable maintenance', maintenanceOff: 'Disable maintenance', recoveryGenerate: 'Regenerate recovery codes', recoveryWarning: 'New recovery codes invalidate previous codes. Record the new codes now; this page does not persist them.', operationsWarning: 'This changes the operating state and adds an audit entry.', integrity: 'Audit integrity verification', recoveryTitle: 'New recovery codes (shown once)' },
    ja: { terminate: '終了', lockOperations: '書き込みをロック', unlockOperations: 'ロック解除', maintenanceOn: 'メンテナンス開始', maintenanceOff: 'メンテナンス終了', recoveryGenerate: '復旧コードを再生成', recoveryWarning: '以前の復旧コードは無効になります。新しいコードを今記録してください。ページには保存しません。', operationsWarning: '運用状態を変更し監査チェーンに記録します。', integrity: '監査完全性の検証', recoveryTitle: '新しい復旧コード（今回のみ表示）' },
    ko: { terminate: '종료', lockOperations: '쓰기 잠금', unlockOperations: '쓰기 잠금 해제', maintenanceOn: '유지보수 시작', maintenanceOff: '유지보수 종료', recoveryGenerate: '복구 코드 재생성', recoveryWarning: '기존 복구 코드는 무효화됩니다. 새 코드를 지금 기록하세요. 페이지에 저장하지 않습니다.', operationsWarning: '운영 상태를 변경하고 감사 체인에 기록합니다.', integrity: '감사 무결성 검증', recoveryTitle: '새 복구 코드(이번만 표시)' }
  };
  Object.keys(operationalCopy).forEach(language => Object.assign(messages[language], operationalCopy[language]));
  Object.assign(messages.zh.labels, { path_prefix_aliases: '路径前缀别名', agent_http_timeout_seconds: 'AI HTTP 超时（秒）', agent_poll_seconds: 'AI 轮询间隔（秒）', argon_time_cost: 'Argon2 时间成本', argon_memory_cost: 'Argon2 内存成本（KiB）', argon_parallelism: 'Argon2 并行度', recovery_code_count: '恢复码数量', totp_valid_window: 'TOTP 有效时间窗口', auth_hash_concurrency: '认证哈希并发数', watch_cookie_seconds: '观战 Cookie 有效期（秒）', loss_scale: 'CP 损失刻度', accuracy_weight: '准确率权重', loss_weight: 'CP 损失权重', absolute_until: '会话绝对到期', id_hash: '会话摘要', locked: '锁定状态', maintenance: '维护状态', valid: '验证通过', count: '条目数', broken_at: '断链位置', expected: '预期摘要', actual: '实际摘要', epoch: '凭据代次', login_locks: '登录锁定记录', audit: '审计状态' });

  const searchModeCopy = {
    zh: {
      label: '搜索模式', native: 'native — 原生时间/多线程（新默认）', fixed_work: 'fixed_work — 固定工作量',
      nativeNotice: 'think_ms 为真实 UCI movetime（毫秒），threads 实际生效；depth 也是搜索上限，时间或深度先触发者结束。结果受机器性能、负载和线程调度影响，跨机器或负载可能不同分。nodes_per_ms 仅用于 fixed_work。',
      fixedNotice: '使用 think_ms × nodes_per_ms 节点预算与 depth 上限，单线程执行。旧快照缺少 search_mode 时沿用 fixed_work；编辑其他字段时保留缺键。',
      thinkLabel: '思考时限 think_ms（毫秒）', depthLabel: '搜索深度上限', threadsLabel: '线程数', nodesLabel: '每毫秒节点数（仅 fixed_work）',
      nativeThink: 'native：真实 movetime 毫秒；与 depth 上限先到先结束。', fixedThink: 'fixed_work：乘以 nodes_per_ms 得到节点预算。',
      nativeThreads: 'native：正整数线程数实际生效，允许多线程。', fixedThreads: 'fixed_work：采用单线程固定节点预算。'
    },
    en: {
      label: 'Search mode', native: 'native — timed/multithreaded (new default)', fixed_work: 'fixed_work — fixed work',
      nativeNotice: 'think_ms is the real UCI movetime in milliseconds and threads takes effect. depth is also a limit; the first time or depth limit reached ends the search. Hardware, load and thread scheduling can change results and scores. nodes_per_ms is used only by fixed_work.',
      fixedNotice: 'Uses a think_ms × nodes_per_ms node budget and a depth limit with one thread. Older snapshots without search_mode retain fixed_work; editing other fields preserves the absent key.',
      thinkLabel: 'Think limit think_ms (milliseconds)', depthLabel: 'Search depth limit', threadsLabel: 'Threads', nodesLabel: 'Nodes per ms (fixed_work only)',
      nativeThink: 'native: real movetime in milliseconds; the first time or depth limit ends the search.', fixedThink: 'fixed_work: multiplied by nodes_per_ms to produce the node budget.',
      nativeThreads: 'native: a positive integer thread count takes effect; multiple threads are supported.', fixedThreads: 'fixed_work: a single thread uses the fixed node budget.'
    },
    ja: {
      label: '探索モード', native: 'native — 時間制限・複数スレッド（新規既定）', fixed_work: 'fixed_work — 固定作業量',
      nativeNotice: 'think_ms は実際の UCI movetime（ミリ秒）で、threads も有効です。depth も上限であり、時間または深度の先に達した制限で終了します。機器性能、負荷、スレッドの実行順により結果や点数が変わります。nodes_per_ms は fixed_work のみで使用します。',
      fixedNotice: 'think_ms × nodes_per_ms のノード予算と depth 上限を単一スレッドで使用します。search_mode のない旧スナップショットは fixed_work を継承し、他の項目の編集ではキーを追加しません。',
      thinkLabel: '思考時間 think_ms（ミリ秒）', depthLabel: '探索深度上限', threadsLabel: 'スレッド数', nodesLabel: '毎ミリ秒ノード（fixed_work のみ）',
      nativeThink: 'native：実際の movetime ミリ秒。時間または深度の上限に先に達した時点で終了します。', fixedThink: 'fixed_work：nodes_per_ms を掛けてノード予算にします。',
      nativeThreads: 'native：正の整数のスレッド数が有効で、複数スレッドを使用できます。', fixedThreads: 'fixed_work：単一スレッドで固定ノード予算を使用します。'
    },
    ko: {
      label: '탐색 모드', native: 'native — 시간 제한/다중 스레드(새 기본값)', fixed_work: 'fixed_work — 고정 작업량',
      nativeNotice: 'think_ms는 실제 UCI movetime(밀리초)이며 threads도 적용됩니다. depth도 상한이며 시간이나 깊이 중 먼저 도달한 제한에서 종료합니다. 하드웨어 성능, 부하, 스레드 스케줄링에 따라 결과와 점수가 달라질 수 있습니다. nodes_per_ms는 fixed_work에서만 사용합니다.',
      fixedNotice: 'think_ms × nodes_per_ms 노드 예산과 depth 상한을 단일 스레드로 사용합니다. search_mode가 없는 이전 스냅샷은 fixed_work를 유지하며 다른 필드 편집 시 누락된 키를 추가하지 않습니다.',
      thinkLabel: '생각 시간 think_ms(밀리초)', depthLabel: '탐색 깊이 상한', threadsLabel: '스레드 수', nodesLabel: '밀리초당 노드(fixed_work 전용)',
      nativeThink: 'native: 실제 movetime 밀리초이며 시간 또는 깊이 상한 중 먼저 도달한 제한에서 종료합니다.', fixedThink: 'fixed_work: nodes_per_ms와 곱하여 노드 예산을 계산합니다.',
      nativeThreads: 'native: 양의 정수 스레드 수가 적용되며 다중 스레드를 지원합니다.', fixedThreads: 'fixed_work: 단일 스레드로 고정 노드 예산을 사용합니다.'
    }
  };
  Object.keys(searchModeCopy).forEach(language => Object.assign(messages[language].labels, {
    search_mode: searchModeCopy[language].label,
    think_ms: searchModeCopy[language].thinkLabel,
    depth: searchModeCopy[language].depthLabel,
    threads: searchModeCopy[language].threadsLabel,
    nodes_per_ms: searchModeCopy[language].nodesLabel
  }));

  let locale = 'zh';
  try { locale = localStorage.getItem(localeKey) || 'zh'; } catch (_) { locale = 'zh'; }
  if (!messages[locale]) locale = 'zh';
  const t = key => messages[locale][key] || messages.zh[key] || key;
  const label = key => (messages[locale].labels && messages[locale].labels[key]) || (messages.zh.labels && messages.zh.labels[key]) || String(key);
  let root = (document.body.dataset.controlUrl || '').replace(/\/+$/, '');
  const state = { section: 'records', page: 1, pageSize: 20, query: '', csrf: '', data: null, versions: [], draft: null, editor: null, pending: null, sectionData: null };
  const reservedKeys = new Set(['__proto__', 'prototype', 'constructor']);

  function applyLocale() {
    document.documentElement.lang = ({ zh: 'zh-CN', en: 'en', ja: 'ja', ko: 'ko' })[locale];
    $$('[data-i18n]').forEach(node => { node.textContent = t(node.dataset.i18n); });
    $$('[data-locale]').forEach(button => button.setAttribute('aria-pressed', String(button.dataset.locale === locale)));
    updateSectionHeading();
    if (state.sectionData) renderSection(state.section, state.sectionData);
  }

  function updateSectionHeading() {
    const values = {
      records: ['recordsKicker', 'recordsTitle'], parameters: ['parametersKicker', 'parametersTitle'], site: ['siteKicker', 'siteTitle'], audit: ['auditKicker', 'auditTitle'], operations: ['operationsKicker', 'operationsTitle']
    };
    const selected = values[state.section] || values.records;
    $('#section-kicker').textContent = t(selected[0]);
    $('#section-title').textContent = t(selected[1]);
    $$('.admin-tabs button').forEach(button => {
      if (button.dataset.section === state.section) button.setAttribute('aria-current', 'page');
      else button.removeAttribute('aria-current');
    });
  }

  function clone(value) { return JSON.parse(JSON.stringify(value)); }

  async function requestJson(url, options = {}) {
    const response = await fetch(url, {
      credentials: 'same-origin',
      ...options,
      headers: { Accept: 'application/json', ...(options.headers || {}) }
    });
    let payload = {};
    try { payload = await response.json(); } catch (_) { payload = {}; }
    if (!response.ok) {
      const detail = typeof payload.detail === 'string' ? payload.detail.slice(0, 1000) : typeof payload.message === 'string' ? payload.message.slice(0, 1000) : `HTTP ${response.status}`;
      const error = new Error(detail);
      error.status = response.status;
      throw error;
    }
    if (payload.csrf) state.csrf = String(payload.csrf);
    return payload;
  }

  function showLogin(message = '') {
    $('#admin-view').hidden = true;
    $('#login-view').hidden = false;
    $('#login-status').textContent = message;
  }

  function setStatus(message, kind = '') {
    const node = $('#admin-status');
    node.textContent = message;
    node.dataset.kind = kind;
  }

  function textNode(parent, tag, text, className = '') {
    const node = document.createElement(tag);
    node.textContent = text === null || text === undefined || text === '' ? t('noBase') : String(text);
    if (className) node.className = className;
    parent.append(node);
    return node;
  }

  function valueText(value) {
    if (value === null || value === undefined || value === '') return '—';
    if (typeof value === 'object') {
      try { return JSON.stringify(value); } catch (_) { return '[unavailable]'; }
    }
    return String(value);
  }

  function appendValue(parent, value) {
    if (value && typeof value === 'object') {
      const details = document.createElement('details');
      const summary = document.createElement('summary');
      summary.textContent = Array.isArray(value) ? `${value.length} items` : '{…}';
      const pre = document.createElement('pre');
      pre.className = 'data-preview';
      pre.textContent = valueText(value);
      details.append(summary, pre);
      parent.append(details);
    } else parent.textContent = valueText(value);
  }

  function createTable(items, columns, options = {}) {
    const wrap = document.createElement('div');
    wrap.className = 'admin-table-wrap';
    const table = document.createElement('table');
    table.className = 'admin-table';
    const head = document.createElement('thead');
    const headerRow = document.createElement('tr');
    columns.forEach(key => textNode(headerRow, 'th', label(key)));
    if (options.actions) textNode(headerRow, 'th', t('edit'));
    head.append(headerRow);
    const body = document.createElement('tbody');
    items.forEach((item, index) => {
      const row = document.createElement('tr');
      columns.forEach(key => {
        const cell = document.createElement('td');
        appendValue(cell, item && item[key]);
        row.append(cell);
      });
      if (options.actions) {
        const cell = document.createElement('td');
        cell.className = 'row-actions';
        options.actions(item, index, cell);
        row.append(cell);
      }
      body.append(row);
    });
    table.append(head, body);
    wrap.append(table);
    return wrap;
  }

  function makeActionButton(parent, caption, className, action) {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = className || 'quiet-button';
    button.textContent = caption;
    button.addEventListener('click', action);
    parent.append(button);
    return button;
  }

  function pager(container, page, pageSize, total, onChange) {
    const row = document.createElement('div');
    row.className = 'pagination-row';
    const totalPages = Math.max(1, Math.ceil((Number(total) || 0) / (Number(pageSize) || 20)));
    textNode(row, 'span', `${t('page')} ${page} ${t('of')} ${totalPages}`, 'page-indicator');
    const actions = document.createElement('div');
    actions.className = 'pagination-actions';
    const prev = makeActionButton(actions, t('previous'), 'quiet-button', () => onChange(Math.max(1, page - 1)));
    prev.disabled = page <= 1;
    const next = makeActionButton(actions, t('next'), 'quiet-button', () => onChange(Math.min(totalPages, page + 1)));
    next.disabled = page >= totalPages;
    row.append(actions);
    container.append(row);
  }

  function searchToolbar(onSearch, initial = '') {
    const toolbar = document.createElement('div');
    toolbar.className = 'admin-toolbar';
    const labelNode = document.createElement('label');
    labelNode.className = 'filter-field wide';
    textNode(labelNode, 'span', t('recordSearch'));
    const input = document.createElement('input');
    input.type = 'search';
    input.className = 'text-input';
    input.maxLength = 160;
    input.placeholder = t('searchPlaceholder');
    input.value = initial;
    labelNode.append(input);
    const button = makeActionButton(toolbar, t('search'), 'quiet-button', () => onSearch(input.value.trim()));
    button.classList.add('admin-search-button');
    input.addEventListener('keydown', event => { if (event.key === 'Enter') { event.preventDefault(); onSearch(input.value.trim()); } });
    toolbar.append(labelNode);
    return { toolbar, input };
  }

  function renderRecords(data) {
    const host = $('#admin-section-content');
    host.replaceChildren();
    const toolbar = searchToolbar(query => {
      state.query = query;
      state.page = 1;
      loadSection('records');
    }, state.query);
    host.append(toolbar.toolbar);
    const items = Array.isArray(data.items) ? data.items : [];
    if (!items.length) textNode(host, 'p', t('noRecords'), 'field-hint');
    else {
      const preferred = ['id', 'room_id', 'round_id', 'model_name', 'nickname', 'challenge_no', 'reached_level', 'highest_clear_at', 'first_clear_at', 'average_score', 'games_count', 'latest_at', 'highlight', 'performance', 'insufficient', 'parameter_id', 'snapshot', 'details', 'recomputed_from'];
      const keys = Array.from(new Set([...preferred.filter(key => items.some(item => Object.hasOwn(item, key))), ...Object.keys(items[0]).filter(key => !preferred.includes(key))]));
      const table = createTable(items, keys, { actions: (item, _index, cell) => {
        makeActionButton(cell, t('edit'), 'quiet-button', () => editRecord(item));
        makeActionButton(cell, t('delete'), 'danger-button', () => openConfirmation('record_delete', { id: item.id }, t('deleteRecordWarning')));
        makeActionButton(cell, t('recompute'), 'quiet-button', () => openConfirmation('record_recompute', { id: item.id }, t('recomputeWarning'), async () => { await loadSection('records'); }));
      } });
      host.append(table);
    }
    pager(host, Number(data.page) || state.page, Number(data.page_size) || 20, Number(data.total) || 0, page => { state.page = page; loadSection('records'); });
  }

  function safePath(path) { return path.every(part => !reservedKeys.has(String(part))); }

  function setAtPath(rootValue, path, value) {
    if (!safePath(path) || !path.length) return;
    let currentValue = rootValue;
    for (let i = 0; i < path.length - 1; i += 1) {
      if (!currentValue || typeof currentValue !== 'object') return;
      currentValue = currentValue[path[i]];
    }
    if (currentValue && typeof currentValue === 'object') currentValue[path[path.length - 1]] = value;
  }

  function removeAtPath(rootValue, path) {
    if (!safePath(path) || !path.length) return;
    let currentValue = rootValue;
    for (let i = 0; i < path.length - 1; i += 1) currentValue = currentValue && currentValue[path[i]];
    if (Array.isArray(currentValue)) currentValue.splice(Number(path[path.length - 1]), 1);
    else if (currentValue && typeof currentValue === 'object') delete currentValue[path[path.length - 1]];
  }

  function getAtPath(rootValue, path) {
    if (!safePath(path)) return undefined;
    let currentValue = rootValue;
    for (const part of path) currentValue = currentValue && currentValue[part];
    return currentValue;
  }

  function newArraySample(array) {
    if (!array.length) return '';
    return clone(array[0]);
  }

  function searchSnapshot(draft, path) {
    for (let length = path.length - 1; length >= 0; length -= 1) {
      const candidate = length ? getAtPath(draft, path.slice(0, length)) : draft;
      if (candidate && Array.isArray(candidate.levels) && candidate.judge) return candidate;
    }
    return null;
  }

  function renderEditorTree(container, draft, onChange) {
    container.replaceChildren();
    const root = document.createElement('div');
    root.className = 'editor-tree';
    if (Array.isArray(draft && draft.levels) && draft.judge && !Object.hasOwn(draft, 'search_mode')) {
      renderEditorNode(root, 'search_mode', undefined, ['search_mode'], draft, onChange);
    }
    Object.keys(draft || {}).filter(key => !reservedKeys.has(key) && key !== 'id').forEach(key => renderEditorNode(root, key, draft[key], [key], draft, onChange));
    container.append(root);
  }

  function renderEditorNode(parent, key, value, path, draft, onChange) {
    if (!safePath(path)) return;
    if (key === 'search_mode') {
      const copy = searchModeCopy[locale];
      const field = document.createElement('label');
      field.className = 'editor-field';
      textNode(field, 'span', copy.label);
      const select = document.createElement('select');
      select.className = 'select-input';
      select.setAttribute('aria-label', copy.label);
      ['native', 'fixed_work'].forEach(mode => {
        const option = document.createElement('option');
        option.value = mode;
        option.textContent = copy[mode];
        select.append(option);
      });
      select.value = value === 'native' ? 'native' : 'fixed_work';
      select.addEventListener('change', () => {
        setAtPath(draft, path, select.value);
        onChange();
      });
      field.append(select);
      textNode(field, 'span', value === 'native' ? copy.nativeNotice : copy.fixedNotice, 'field-hint');
      parent.append(field);
      return;
    }
    if (Array.isArray(value)) {
      const group = document.createElement('fieldset');
      group.className = 'editor-group';
      textNode(group, 'legend', `${label(key)} · ${value.length}`);
      value.forEach((item, index) => {
        const block = document.createElement('div');
        block.className = 'array-item';
        const head = document.createElement('div');
        head.className = 'array-item-head';
        textNode(head, 'span', `${label(key)} ${index + 1}`);
        const remove = makeActionButton(head, t('remove'), 'danger-button', () => {
          removeAtPath(draft, [...path, index]);
          onChange();
        });
        remove.setAttribute('aria-label', `${t('remove')} ${label(key)} ${index + 1}`);
        block.append(head);
        renderEditorNode(block, String(index), item, [...path, index], draft, onChange);
        group.append(block);
      });
      const add = makeActionButton(group, `+ ${t('add')}`, 'quiet-button array-add', () => {
        const target = getAtPath(draft, path);
        if (Array.isArray(target)) target.push(newArraySample(target));
        onChange();
      });
      add.setAttribute('aria-label', `${t('add')} ${label(key)}`);
      parent.append(group);
      return;
    }
    if (value && typeof value === 'object') {
      const group = document.createElement('fieldset');
      group.className = 'editor-group';
      textNode(group, 'legend', label(key));
      const children = document.createElement('div');
      children.className = 'editor-children';
      if (Array.isArray(value.levels) && value.judge && !Object.hasOwn(value, 'search_mode')) {
        renderEditorNode(children, 'search_mode', undefined, [...path, 'search_mode'], draft, onChange);
      }
      Object.keys(value).filter(child => !reservedKeys.has(child)).forEach(child => renderEditorNode(children, child, value[child], [...path, child], draft, onChange));
      group.append(children);
      parent.append(group);
      return;
    }
    const field = document.createElement('label');
    field.className = 'editor-field';
    const fieldName = textNode(field, 'span', label(key));
    const input = document.createElement(typeof value === 'string' && value.length > 180 ? 'textarea' : 'input');
    if (typeof value === 'boolean') {
      field.classList.add('checkbox-field');
      input.type = 'checkbox';
      input.checked = value;
      input.addEventListener('change', () => { setAtPath(draft, path, input.checked); onChange(); });
    } else {
      input.type = typeof value === 'number' || (value === null && new Set(['elo', 'highest_clear_at', 'first_clear_at', 'performance']).has(key)) ? 'number' : 'text';
      if (input.type === 'number') input.step = 'any';
      if (key === 'threads') { input.step = '1'; input.min = '1'; }
      input.value = value === null || value === undefined ? '' : String(value);
      const commit = () => {
        const next = input.type === 'number' ? (input.value === '' ? null : Number(input.value)) : value === null && input.value === '' ? null : input.value;
        setAtPath(draft, path, next);
      };
      input.addEventListener('change', commit);
      input.addEventListener('input', commit);
    }
    input.setAttribute('aria-label', label(key));
    field.append(input);
    const snapshot = searchSnapshot(draft, path);
    if (snapshot && ['think_ms', 'depth', 'threads', 'nodes_per_ms'].includes(key)) {
      const copy = searchModeCopy[locale];
      const native = snapshot.search_mode === 'native';
      const hints = {
        think_ms: native ? copy.nativeThink : copy.fixedThink,
        depth: native ? copy.nativeThink : copy.fixedNotice,
        threads: native ? copy.nativeThreads : copy.fixedThreads,
        nodes_per_ms: native ? copy.nativeNotice : copy.fixedNotice
      };
      textNode(field, 'span', hints[key], 'field-hint');
    }
    parent.append(field);
  }

  function startEditor(title, initial, onSave, warning, options = {}) {
    const host = $('#admin-section-content');
    host.replaceChildren();
    const head = document.createElement('div');
    head.className = 'editor-toolbar';
    makeActionButton(head, t('back'), 'quiet-button', () => renderSection(state.section, state.sectionData));
    textNode(head, 'strong', title);
    host.append(head);
    if (warning) textNode(host, 'p', warning, 'editor-warning');
    const editor = document.createElement('div');
    host.append(editor);
    state.draft = clone(initial || {});
    state.editor = editor;
    const rerender = () => renderEditorTree(editor, state.draft, rerender);
    rerender();
    const actions = document.createElement('div');
    actions.className = 'editor-actions';
    makeActionButton(actions, t('save'), 'primary-button', () => onSave(state.draft));
    if (options.extra) options.extra(actions);
    host.append(actions);
  }

  function editRecord(item) {
    const editable = state.sectionData && Array.isArray(state.sectionData.editable_fields) ? new Set(state.sectionData.editable_fields) : null;
    const changes = Object.fromEntries(Object.entries(clone(item)).filter(([key]) => key !== 'id' && (!editable || editable.has(key))));
    startEditor(`${t('edit')} · ${String(item.id ?? '')}`, changes, draft => {
      openConfirmation('record_edit', { id: item.id, changes: clone(draft) }, t('editRecordWarning'), async () => { state.page = Number(state.sectionData && state.sectionData.page) || state.page; await loadSection('records'); });
    }, t('editRecordWarning'));
  }

  function normalizeParameters(data) {
    const primary = data.parameters && typeof data.parameters === 'object' ? data.parameters : data.current && typeof data.current === 'object' ? data.current : {};
    if (primary.snapshot && typeof primary.snapshot === 'object') return primary.snapshot;
    if (data.current && data.current.snapshot && typeof data.current.snapshot === 'object') return data.current.snapshot;
    return primary;
  }

  function renderParameterChart(host, parameters) {
    const section = document.createElement('section');
    section.className = 'parameter-chart';
    textNode(section, 'h3', t('chartTitle'));
    const points = [];
    const levels = Array.isArray(parameters.levels) ? parameters.levels : [];
    const anchors = Array.isArray(parameters.anchors) ? parameters.anchors : [];
    if (anchors.length) anchors.forEach((value, index) => points.push({ name: levels[index] && levels[index].name || `L${index + 1}`, value: Number(value) }));
    else levels.forEach((item, index) => { if (item.elo !== null && item.elo !== undefined && item.elo !== '') points.push({ name: item.name || `L${index + 1}`, value: Number(item.elo) }); });
    if (parameters.l5_anchor !== undefined && parameters.l5_anchor !== null) points.push({ name: levels[4] && levels[4].name || 'L5', value: Number(parameters.l5_anchor) });
    const numeric = points.map(point => point.value).filter(Number.isFinite);
    const min = numeric.length ? Math.min(...numeric) : 0;
    const max = numeric.length ? Math.max(...numeric) : 1;
    const namespace = 'http://www.w3.org/2000/svg';
    const axis = document.createElementNS(namespace, 'svg');
    axis.setAttribute('class', 'parameter-scale-svg');
    axis.setAttribute('viewBox', '0 0 700 100');
    axis.setAttribute('role', 'img');
    axis.setAttribute('aria-label', t('chartTitle'));
    const line = document.createElementNS(namespace, 'line');
    line.setAttribute('x1', '24'); line.setAttribute('x2', '676');
    line.setAttribute('y1', '35'); line.setAttribute('y2', '35');
    axis.append(line);
    points.filter(point => Number.isFinite(point.value)).forEach((point, index) => {
      const x = max === min ? 350 : 36 + ((point.value - min) / (max - min)) * 628;
      const group = document.createElementNS(namespace, 'g');
      const circle = document.createElementNS(namespace, 'circle');
      circle.setAttribute('cx', String(x)); circle.setAttribute('cy', '35'); circle.setAttribute('r', '5');
      const text = document.createElementNS(namespace, 'text');
      text.setAttribute('x', String(x)); text.setAttribute('y', String(index % 2 ? 84 : 62));
      text.setAttribute('text-anchor', 'middle');
      text.textContent = `${point.name}: ${point.value}`;
      group.append(circle, text);
      axis.append(group);
    });
    section.append(axis);
    host.append(section);
  }

  function versionLabel(version) {
    const id = version && typeof version === 'object' ? version.id ?? version.version ?? '' : version;
    const digest = version && typeof version === 'object' ? version.digest : '';
    const created = version && typeof version === 'object' ? version.created_at : '';
    return `${id}${digest ? ` · ${String(digest).slice(0, 10)}` : ''}${created ? ` · ${new Date(Number(created) * 1000).toLocaleString(document.documentElement.lang)}` : ''}`;
  }

  function addParameterVersions(host, data) {
    const versions = Array.isArray(data.versions) ? data.versions : [];
    state.versions = versions;
    if (!versions.length) return;
    const block = document.createElement('section');
    block.className = 'operations-section';
    textNode(block, 'h2', t('versions'));
    const chips = document.createElement('div');
    chips.className = 'version-list';
    versions.forEach(version => {
      const chip = document.createElement('span');
      chip.className = 'version-chip';
      chip.textContent = versionLabel(version);
      chips.append(chip);
    });
    block.append(chips);
    const toolbar = document.createElement('div');
    toolbar.className = 'editor-toolbar';
    const selectLabel = document.createElement('label');
    selectLabel.className = 'filter-field';
    textNode(selectLabel, 'span', t('versions'));
    const select = document.createElement('select');
    select.className = 'select-input';
    versions.forEach(version => {
      const option = document.createElement('option');
      option.value = String(version && typeof version === 'object' ? version.id ?? version.version ?? '' : version);
      option.textContent = versionLabel(version);
      select.append(option);
    });
    selectLabel.append(select);
    toolbar.append(selectLabel);
    makeActionButton(toolbar, t('rollback'), 'quiet-button', () => {
      const versionId = Number(select.value);
      openConfirmation('parameters_rollback', { version_id: versionId }, t('confirmRollback'), async () => loadSection('parameters'));
    });
    block.append(toolbar);
    host.append(block);
  }

  function renderParameters(data) {
    const host = $('#admin-section-content');
    host.replaceChildren();
    textNode(host, 'p', t('parameterWarning'), 'editor-warning');
    const parameters = normalizeParameters(data);
    const chart = document.createElement('div');
    host.append(chart);
    addParameterVersions(host, data);
    const editor = document.createElement('div');
    host.append(editor);
    const draft = clone(parameters);
    const updateChart = () => { chart.replaceChildren(); renderParameterChart(chart, draft); };
    const rerender = () => { renderEditorTree(editor, draft, rerender); updateChart(); };
    editor.addEventListener('input', updateChart);
    editor.addEventListener('change', updateChart);
    rerender();
    const actions = document.createElement('div');
    actions.className = 'editor-actions';
    makeActionButton(actions, t('save'), 'primary-button', () => openConfirmation('parameters_save', { parameters: clone(draft) }, t('saveParametersWarning'), async () => loadSection('parameters')));
    host.append(actions);
  }

  function renderBaseSummary(host, data) {
    const block = document.createElement('section');
    block.className = 'operations-section';
    textNode(block, 'h2', t('baseTitle'));
    const effective = data.effective_base || (data.site && data.site.public_base_url) || t('noBase');
    const source = data.base_source || t('noBase');
    const fields = [['effective_base', effective], ['base_source', source]];
    fields.forEach(([key, value]) => {
      const row = document.createElement('div');
      row.className = 'json-leaf';
      textNode(row, 'span', label(key));
      textNode(row, 'span', value);
      block.append(row);
    });
    const preview = data.invite_preview && typeof data.invite_preview === 'object' ? data.invite_preview : {};
    [['invitePreview', preview.invite_url], ['watchPreview', preview.watch_url]].forEach(([heading, url]) => {
      const row = document.createElement('div');
      row.className = 'json-leaf';
      textNode(row, 'span', t(heading));
      textNode(row, 'span', url || t('noBase'));
      block.append(row);
    });
    host.append(block);
  }

  function renderSite(data) {
    const host = $('#admin-section-content');
    host.replaceChildren();
    renderBaseSummary(host, data);
    if (data.notice) textNode(host, 'p', data.notice, 'inline-status');
    const site = data.site && typeof data.site === 'object' ? data.site : {};
    const editor = document.createElement('div');
    host.append(editor);
    const draft = clone(site);
    const rerender = () => renderEditorTree(editor, draft, rerender);
    rerender();
    const actions = document.createElement('div');
    actions.className = 'editor-actions';
    makeActionButton(actions, t('save'), 'primary-button', () => openConfirmation('site_save', { site: clone(draft) }, t('saveSiteWarning'), async result => {
      if (result && result.notice) setStatus(String(result.notice), 'success');
      if (result && typeof result.control_url === 'string' && result.control_url.startsWith('/') && !result.control_url.startsWith('//')) {
        root = result.control_url.replace(/[/]+$/, '');
        document.body.dataset.controlUrl = root;
        history.replaceState(null, '', root);
      }
      await loadSection('site');
    }));
    host.append(actions);
  }

  function renderAudit(data) {
    const host = $('#admin-section-content');
    host.replaceChildren();
    const items = Array.isArray(data.items) ? data.items : [];
    if (data.integrity !== undefined) {
      const integrity = document.createElement('section');
      integrity.className = 'operations-section';
      textNode(integrity, 'h2', t('integrity'));
      renderReadOnlyTree(integrity, data.integrity);
      host.append(integrity);
    }
    if (!items.length) { textNode(host, 'p', t('noAudit'), 'field-hint'); return; }
    const container = document.createElement('div');
    container.className = 'admin-table-wrap';
    items.forEach(item => {
      const entry = document.createElement('article');
      entry.className = 'audit-entry';
      const head = document.createElement('div');
      head.className = 'audit-head';
      textNode(head, 'strong', `${item.action || '—'} · ${item.actor || '—'}`);
      textNode(head, 'span', valueText(item.created_at));
      textNode(head, 'span', `${label('object_id')}: ${valueText(item.object_id)}`);
      entry.append(head);
      const hmac = document.createElement('div');
      hmac.className = 'json-leaf';
      textNode(hmac, 'span', label('previous_hmac'));
      textNode(hmac, 'span', item.previous_hmac || '—');
      const digest = document.createElement('div');
      digest.className = 'json-leaf';
      textNode(digest, 'span', label('entry_hmac'));
      textNode(digest, 'span', item.entry_hmac || '—');
      entry.append(hmac, digest);
      [['before', item.before], ['after', item.after]].forEach(([key, value]) => {
        const title = document.createElement('div');
        title.className = 'audit-head';
        textNode(title, 'strong', label(key));
        const pre = document.createElement('pre');
        pre.textContent = valueText(value);
        entry.append(title, pre);
      });
      container.append(entry);
    });
    host.append(container);
    pager(host, Number(data.page) || state.page, Number(data.page_size) || 20, Number(data.total) || items.length, page => { state.page = page; loadSection('audit'); });
  }

  function renderOperations(data) {
    const host = $('#admin-section-content');
    host.replaceChildren();
    const operations = data.operations && typeof data.operations === 'object' ? data.operations : data;
    const rooms = Array.isArray(data.rooms) ? data.rooms : Array.isArray(operations.rooms) ? operations.rooms : [];
    const sessions = Array.isArray(data.sessions) ? data.sessions : Array.isArray(operations.sessions) ? operations.sessions : [];
    const security = data.security ?? operations.security;
    const actions = document.createElement('div');
    actions.className = 'editor-actions';
    const refreshOperations = async () => loadSection('operations');
    makeActionButton(actions, t(operations.locked ? 'unlockOperations' : 'lockOperations'), 'quiet-button', () => openConfirmation(operations.locked ? 'operations_unlock' : 'operations_lock', {}, t('operationsWarning'), refreshOperations));
    makeActionButton(actions, t(operations.locked ? 'maintenanceOff' : 'maintenanceOn'), 'quiet-button', () => openConfirmation('maintenance_set', { locked: !operations.locked }, t('operationsWarning'), refreshOperations));
    makeActionButton(actions, t('recoveryGenerate'), 'danger-button', () => openConfirmation('recovery_generate', {}, t('recoveryWarning'), async result => {
      await loadSection('operations');
      const codes = Array.isArray(result.recovery_codes) ? result.recovery_codes : [];
      const display = document.createElement('section');
      display.className = 'operations-section';
      textNode(display, 'h2', t('recoveryTitle'));
      const output = document.createElement('pre');
      output.className = 'data-preview';
      output.textContent = codes.map(String).join('\n');
      display.append(output);
      $('#admin-section-content').prepend(display);
    }));
    host.append(actions);
    const roomSection = document.createElement('section');
    roomSection.className = 'operations-section';
    textNode(roomSection, 'h2', label('rooms'));
    if (rooms.length) {
      roomSection.append(createTable(rooms, Object.keys(rooms[0]), { actions: (item, _index, cell) => {
        makeActionButton(cell, t('terminate'), 'danger-button', () => openConfirmation('room_terminate', { room_id: item.id || item.room_id }, t('terminateWarning'), async () => loadSection('operations')));
      } }));
    } else textNode(roomSection, 'p', t('noItems'), 'field-hint');
    host.append(roomSection);
    const sessionSection = document.createElement('section');
    sessionSection.className = 'operations-section';
    textNode(sessionSection, 'h2', label('sessions'));
    if (sessions.length) {
      sessionSection.append(createTable(sessions, Object.keys(sessions[0]), { actions: (item, _index, cell) => {
        makeActionButton(cell, t('delete'), 'danger-button', () => openConfirmation('session_revoke', { session_id: item.id || item.session_id }, t('revokeWarning'), async () => loadSection('operations')));
      } }));
    } else textNode(sessionSection, 'p', t('noItems'), 'field-hint');
    host.append(sessionSection);
    const securitySection = document.createElement('section');
    securitySection.className = 'operations-section';
    textNode(securitySection, 'h2', label('security'));
    if (security && typeof security === 'object') renderReadOnlyTree(securitySection, security);
    else textNode(securitySection, 'p', t('noItems'), 'field-hint');
    host.append(securitySection);
  }

  function renderReadOnlyTree(parent, value, key = '') {
    if (Array.isArray(value)) {
      const group = document.createElement('section');
      group.className = 'operations-section';
      if (key) textNode(group, 'h3', label(key));
      value.forEach((item, index) => renderReadOnlyTree(group, item, String(index + 1)));
      parent.append(group);
      return;
    }
    if (value && typeof value === 'object') {
      Object.keys(value).filter(child => !reservedKeys.has(child)).forEach(child => renderReadOnlyTree(parent, value[child], child));
      return;
    }
    const row = document.createElement('div');
    row.className = 'json-leaf';
    textNode(row, 'span', key ? label(key) : '—');
    textNode(row, 'span', valueText(value));
    parent.append(row);
  }

  function renderSection(section, data) {
    state.section = section;
    state.sectionData = data;
    updateSectionHeading();
    $('#admin-view').hidden = false;
    $('#login-view').hidden = true;
    if (section === 'records') renderRecords(data);
    else if (section === 'parameters') renderParameters(data);
    else if (section === 'site') renderSite(data);
    else if (section === 'audit') renderAudit(data);
    else if (section === 'operations') renderOperations(data);
  }

  async function loadSection(section = state.section) {
    state.section = section;
    updateSectionHeading();
    setStatus(t('refresh'));
    const query = new URLSearchParams({ section, page: String(state.page), q: state.query });
    try {
      const data = await requestJson(`${root}/data?${query}`);
      state.pageSize = Number(data.page_size) || state.pageSize;
      state.page = Number(data.page) || state.page;
      renderSection(section, data);
      setStatus(data.notice || '', data.notice ? 'success' : '');
    } catch (error) {
      if (error.status === 401 || error.status === 403) showLogin(t('sessionExpired'));
      else setStatus(t('loadFailed'), 'error');
    }
  }

  function openConfirmation(action, payload, warning, after) {
    state.pending = { action, payload, after };
    $('#confirm-warning').textContent = warning || t('confirmChange');
    $('#confirm-error').textContent = '';
    $('#confirm-password').value = '';
    $('#confirm-otp').value = '';
    $('#confirm-recovery').value = '';
    $('#confirm-dialog').showModal();
    $('#confirm-password').focus();
  }

  async function submitConfirmedAction(event) {
    event.preventDefault();
    if (!state.pending) return;
    const submit = $('#confirm-submit');
    submit.disabled = true;
    $('#confirm-error').textContent = '';
    const credentials = {
      action: state.pending.action,
      password: $('#confirm-password').value,
      otp: $('#confirm-otp').value,
      recovery_code: $('#confirm-recovery').value
    };
    try {
      const auth = await requestJson(`${root}/confirm`, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': state.csrf }, body: JSON.stringify(credentials) });
      const actionBody = { ...state.pending.payload, action: state.pending.action, confirmation: auth.confirmation };
      const result = await requestJson(`${root}/action`, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': state.csrf }, body: JSON.stringify(actionBody) });
      const after = state.pending.after;
      $('#confirm-dialog').close();
      state.pending = null;
      $('#confirm-password').value = '';
      $('#confirm-otp').value = '';
      $('#confirm-recovery').value = '';
      setStatus(result.notice || t('changed'), 'success');
      if (after) await after(result);
      else await loadSection(state.section);
      if (credentials.action === 'logout') showLogin('');
    } catch (error) {
      $('#confirm-error').textContent = `${t('actionFailed')} ${error.message || ''}`;
    } finally {
      $('#confirm-password').value = '';
      $('#confirm-otp').value = '';
      $('#confirm-recovery').value = '';
      credentials.password = ''; credentials.otp = ''; credentials.recovery_code = '';
      submit.disabled = false;
    }
  }

  async function submitLogin(event) {
    event.preventDefault();
    const button = $('#login-form button[type="submit"]');
    button.disabled = true;
    $('#login-status').textContent = '';
    const payload = {
      password: $('#login-password').value,
      otp: $('#login-otp').value,
      recovery_code: $('#login-recovery').value,
      identifier: $('#login-identifier').value
    };
    try {
      const result = await requestJson(root, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
      if (result.csrf) state.csrf = String(result.csrf);
      $('#login-password').value = '';
      $('#login-otp').value = '';
      $('#login-recovery').value = '';
      window.location.reload();
    } catch (_) { $('#login-status').textContent = t('loginFailed'); }
    finally {
      $('#login-password').value = '';
      $('#login-otp').value = '';
      $('#login-recovery').value = '';
      payload.password = ''; payload.otp = ''; payload.recovery_code = '';
      button.disabled = false;
    }
  }

  $$('[data-locale]').forEach(button => button.addEventListener('click', () => {
    locale = button.dataset.locale;
    try { localStorage.setItem(localeKey, locale); } catch (_) { /* Locale still applies in memory. */ }
    applyLocale();
  }));
  $$('.admin-tabs [data-section]').forEach(button => button.addEventListener('click', () => {
    state.page = 1;
    state.query = '';
    loadSection(button.dataset.section);
  }));
  $('#reload-section').addEventListener('click', () => loadSection(state.section));
  $('#login-form').addEventListener('submit', submitLogin);
  $('#confirm-form').addEventListener('submit', submitConfirmedAction);
  $('#confirm-cancel').addEventListener('click', () => { state.pending = null; $('#confirm-dialog').close(); });
  $('#confirm-dialog').addEventListener('close', () => {
    $('#confirm-password').value = '';
    $('#confirm-otp').value = '';
    $('#confirm-recovery').value = '';
  });
  $('#logout-button').addEventListener('click', () => openConfirmation('logout', {}, t('logoutWarning'), async () => showLogin('')));

  applyLocale();
  if (!root) showLogin(t('sessionExpired'));
  else loadSection('records');
})();
