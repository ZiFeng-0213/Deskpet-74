# -*- coding: utf-8 -*-
"""所有文案集中在这里，想改字只改这个文件，不用碰逻辑。

【重要】标着「原样保留」的几组是从旧版 main.py 里一个字一个字搬过来的，
       改了就会和你原来的桌宠说话不一样，别动。
新增的文案随便改，多一条少一条都没关系，代码会随机抽。
"""

# ==================== 原样保留：点击桌宠（勿改） ====================
CLICK_LINES = [
    "打扰人的时候你最好有事",
    "？",
    "不在，勿扰，有事请联系工作室账号",
    "别敲门，快递外卖放门口就好",
    "要钱的话现金在仓库里，进门的时候记得脱鞋",
]

# ==================== 原样保留：看书按钮（勿改） ====================
BOOK_LINE = "【齐斯同意了你的看书申请，并热心地替你打开了《无限诡异游戏》】"

# ==================== 原样保留：占卜的 5 条硬币（勿改） ====================
FORTUNES = [
    "神明的硬币正面朝上，看来今天会是个好日子。",
    "神明的硬币反面朝上，如你所见，哪怕是神也不一定有好运气。",
    "神明的硬币立在了桌面上，顺着桌布的凹陷滚到桌角才停下，着实难得。",
    "上帝不掷骰子，神明也不抛硬币，命运本就既定，何须问天地鬼神。",
    "神明翻了翻口袋，没有硬币；翻了翻桌布，没有硬币；翻了翻身后的黑暗，得出一个结论：硬币不见了。",
]

# ==================== 下面是新增文案，随便改 ====================

# ---------- 窗口标题 ----------
TIMER_TITLE = "倒计时"
MEMO_TITLE = "笔记本"
REMIND_TITLE = "提醒"
FORTUNE_TITLE = "今日运势 · {date}"

# ---------- 按钮 / 选项 ----------
BTN_START = "开始"
BTN_PAUSE = "暂停"
BTN_RESUME = "继续"
BTN_FINISH_EARLY = "提前完成"
BTN_END = "结束"
BTN_ABORT = "放弃"
BTN_ADD = "添加"
BTN_TOGGLE = "启用/停用"
BTN_DELETE = "删除"
BTN_NEW = "新建"
BTN_PIN = "置顶"
BTN_OK = "知道了。"

MODE_COUNTDOWN = "倒计时（分钟）"
MODE_CLOCK = "到点时刻"
REPEAT_ONCE = "仅一次"
REPEAT_DAILY = "每天"
REPEAT_WEEKLY = "每周"
REPEAT_WEEKDAY = "工作日"

# ---------- 占位提示 ----------
TIMER_NAME_PLACEHOLDER = "这件事叫什么？"
MEMO_SEARCH_PLACEHOLDER = "搜一下…"
MEMO_TITLE_PLACEHOLDER = "标题"
MEMO_BODY_PLACEHOLDER = "写点什么"
REMIND_TEXT_PLACEHOLDER = "要提醒什么？"

# ---------- 番茄钟 ----------
TIMER_START = [
    "计时开始",
    "我会在这里盯着你的",
]
TIMER_EARLY = [
    "难道是偷工减料了？",
    "许愿一个同样效率的助手（^ ^）",
    "真是难得",
    "还算不错",
]
TIMER_DUE = [
    "意料之内",
    "人的可靠性往往与时间观念成正比",
    "先撤了，你继续",
]
TIMER_DUE_BODY = "{name}｜到点了，超时还在计时。"
TIMER_DUE_HINT = "时间到了，还在计时。"
TIMER_NOW = "现在 {time}"
TIMER_CLOCK_PREVIEW = "到 {time}"
TIMER_OVERTIME = "超时 +{time}"
TIMER_OVERTIME_END = "超时 {n} 分。"
TIMER_ABORT = "还有提前暂停环节？"
TIMER_NEED_NAME = "你不起名字我计什么？"

# ---------- 日志 ----------
MEMO_EMPTY = "日志是空的"
MEMO_SAVED = "已保存"
MEMO_DELETE_CONFIRM = "确认进行删除？"
MEMO_UNNAMED = "未命名"

# ---------- 定时提醒 ----------
REMIND_DUE = [
    "嘀嘀嘀——嘀嘀嘀——快点看提醒，不然我也有事要走的",
    "提醒一声",
    "失约不是什么好习惯",
]
REMIND_MISSED = "你不在的时候错过了 {n} 条，请查收"
REMIND_EMPTY = "没有提醒，你很相信自己的记忆里吗？"
REMIND_NEED_TEXT = "总得告诉我要通知什么吧？"
REMIND_DISABLED_TAG = "已暂停"

# ---------- 占卜 ----------
FORTUNE_AGAIN = "今天已经抽过了。神明的硬币一天只抛一次。"
FORTUNE_TOMORROW = "明天再来吧。今天的神明也累了。"

# ---------- 托盘 ----------
TRAY_TIP = "桌宠"
TRAY_SHOW = "显示桌宠"
TRAY_QUIT = "退出"

# ---------- 对局 ----------
GAME_TITLE = "🎴 对局"
GAME_LINE_NAMES = ["战线一", "战线二", "战线三"]
GAME_MY_HAND = "你的手牌"
GAME_CONFIRM_NEW = "这局还没打完，确定重开？"
GAME_RESUME = "上一局还没打完，接着来。"
GAME_DECK = "牌库 {n} 张"
GAME_OPP_HAND = "对手手牌 {n} 张"
GAME_TURN_ME = "轮到你了"
GAME_TURN_OPP = "轮到对手"
GAME_OWNER_NONE = "无主"
GAME_OWNER_ME = "你的"
GAME_OWNER_OPP = "对手的"
GAME_LOG_TITLE = "战报"
GAME_NEW = "新开一局"
GAME_RESIGN = "放弃对局"
GAME_CONFIRM_RESIGN = "确定放弃这一局？"
GAME_REVEAL = "【绝望编剧】掀开了对方的手牌：{names}"
GAME_PLACE = "上场"
GAME_EXPLODE = "自爆"
GAME_CANCEL = "取消"
GAME_RESULT_WIN = "你赢了。"
GAME_RESULT_LOSE = "你输了。"
GAME_RESULT_DRAW = "和局。"
GAME_START = [
    "你要与我博弈吗？",
    "我接受你的盛情邀请",
]
GAME_WIN = [
    "……发牌员是人？",
    "这轮不算，再来",
]
GAME_LOSE = [
    "呵呵",
    "想来这不是运气问题",
]
GAME_DRAW = [
    "果真是浪费时间",
]
GAME_TAKE_LINE = "第 {n} 条战线被拿下了。"
GAME_LINE_SCORE = "你 {a} / 对手 {b}"
GAME_LINE_LOCKED = "这条线归对手，你放不了牌"
GAME_LINE_PICK = "点这里打出选中的牌"


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====
HELP_TITLE = '❓ 对局说明'
HELP_INTRO = '下面按判定顺序排列，冲突时序号小的先算。'
HELP_SECTIONS = [('一、如何获胜', ['先占领两条战线即获胜。', '没有一人占领两条战线时对局继续；平线清空后重新争夺，直到有人占领两条战线。']),
 ('二、一回合的顺序',
  ['① 回合开始：猩红主祭先收取信仰，然后抽一张手牌（手牌上限 6）。',
   '② 打出一张牌到允许的战线，登场效果立即结算。',
   '③ 战线满 3 张立即结算：点数高者占领，平线清空、重新争夺。',
   '④ 判定胜负；未能判定时进入对手回合。']),
 ('三、底层代码',
  ['1 永生巫祭：点数永不变化，高于一切扣分、偷点、改写点数的效果。',
   '2 点数 ≤0 即摧毁：刚打出的 0 点牌不会立刻死，只有被更改至 ≤0 才会死亡。',
   '3 手牌上限 6：满手时「获得 / 复制」全部作废。',
   '4 战线归属：被占的线仅有占领者能够放入卡牌',
   '5 灵魂主宰：整局回溯到对手上一次行动之前，你自己留在场上，回合不倒退。（作者注：有时不会生效，特殊情况很多）',
   '6 堕落救世主：仅在堕落救世主存活时生效。']),
 ('四、特殊判定',
  ['黑暗审判者：审判者本体进入弃牌堆或被换入对方牌库中时，罪人标记立刻失效。',
   '死亡主宰：打出时可选「自爆」，不占战线、随机炸掉同线一张牌，存在误伤。',
   '规则：变成随机一张卡牌，并把它的复制放进手牌。',
   '绝望编剧：能看见对方手牌一次，仅此而已。']),
 ('五、操作', ['点击手牌选中，再点击战线位置出牌。', '死亡主宰会询问「上场 / 自爆」。'])]


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====
LOCK_ON = '我说我恐高你信吗。'
LOCK_OFF = '你是决定摔死我然后继承我为数不多的遗产吗？'
LOCK_TIP_LOCKED = '已锁定：重力引擎关闭'
LOCK_TIP_FREE = '未锁定：重力引擎开启'


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====
MUSIC_TITLE = '播放器'
MUSIC_EMPTY = 'music 文件夹里还没有歌曲，请手动放入音频，支持 mp3 / wav / flac / m4a / ogg。'
MUSIC_OPEN_FOLDER = '打开音乐文件夹'
MUSIC_LIST_TITLE = '播放列表'
MUSIC_MODE_LOOP = '列表循环'
MUSIC_MODE_SINGLE = '单曲循环'
MUSIC_MODE_SHUFFLE = '随机播放'
MUSIC_NOW = '现在开始播放《{name}》'
MUSIC_BAD_FILE = '无法播放该曲目'


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====
MUSIC_REFRESH = '刷新列表'


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====
WATCH_TIP_ON = '正在看着你用什么软件'
WATCH_TIP_OFF = '已关闭窥屏'
WATCH_ON_LINE = '让我看看……'
WATCH_OFF_LINE = '小气。'
WATCH_LINES = {'bilibili': ['看什么呢？', '心情不错？'],
 'youtube': ['还敢上科技？', '你要不帮我翻译两句？'],
 'zhihu': ['这种东西你也觉得有可信度？', '……万恶的论坛。'],
 'weibo': ['有什么有趣的消息吗？', '关注这东西对你有什么好处？'],
 'github': ['又开始偷别人家代码了，程序员的开源精神还真是伟大。', '准备丢掉大脑放弃思考了是吧，行。'],
 'pixiv': ['在看画。想画了？', '看了半天，手还没动。'],
 'qidian': ['你现在应该打开书架点击《无限诡异游戏》然后开始阅读', '作者更了吗就开始等'],
 'code': ['别忘了你的标点、重复变量名、括号、双引号、双等号……我的提醒是有道理的。', '跑得明白吗就跑？'],
 'game': ['祝你玩得愉快。', '不会给自己打破防了吧。'],
 'music': ['这么有氛围感？'],
 'chat': ['哟，屏幕对面是谁呢。', '真是忙碌。'],
 'design': ['看起来你很有艺术细菌，嗯，没说错。', '需要找点参考吗？'],
 'office': ['打算写多少字？'],
 'video': ['在看什么……？'],
 'files': ['记得好好给文件夹分类。'],
 'browser': ['冲浪？还是忙正事？', '记得删掉不用的标签页。'],
 'other': []}
WATCH_LONG = {'bilibili': ['还在看？', '还真是勤奋。'],
 'youtube': ['还给你看起劲了？', '小心点哦……'],
 'zhihu': ['学到什么了？'],
 'weibo': ['尝试结算你目前的微博收获……结算不出来。'],
 'code': ['还想学习我的工作态度？', '写了这么久，错误少了还是代码多了不言而喻。'],
 'game': ['玩这么久了要不借我玩玩？', '干点正事呐——'],
 'chat': ['跟谁聊天呢这么有趣？'],
 'design': ['很有创造力嘛。'],
 'office': ['写了多少字？'],
 'video': ['喔，还在看。'],
 'browser': ['怎么老上浏览器，软件不行吗？'],
 'music': ['……你还对自己挺好。']}
WATCH_IDLE = ['喂？喂——', '失物超过24小时我会报警的，请安心。']
WATCH_BACK = ['好久不见（^ ^）', '没失踪啊？']


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====
WATCH_EXTRA = {'dsh': {'now': ['又在查什么。', '说得明白吗？'], 'long': ['聊了这么久也没见你动手。']}}


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====
MUSIC_LINK_PLACEHOLDER = '粘贴音频直链（http/https，.mp3 等）'
MUSIC_ADD_LINK = '添加链接'
MUSIC_REMOVE = '移除链接'
MUSIC_ONLY_URL = '仅支持移除网络链接，本地文件请在文件夹中删除。'
MUSIC_REMOVED = '已移除。'
MUSIC_LINK_BAD = '无法识别音频直链，请确认格式'
MUSIC_LINK_NAME = '网络音频'
MUSIC_LINK_ERROR = '无法打开链接，跳下一首。'


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====
MENU_WATCH = '齐斯将会视奸你……'
MENU_LOCK = '重力关闭'


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====
SETTINGS_TITLE = '设置'
SETTINGS_OPEN = '设置…'
SETTINGS_FONT = '界面字号'
SETTINGS_FONT_HINT = '改完立即生效，进行统一修改。\n范围 10~24，默认 18。'
SETTINGS_RESET = '恢复默认'
SETTINGS_PREVIEW = '示例：这是字。'


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====
CLOSE_BTN = '关闭'
GAME_HELP_BTN = '说明'
MUSIC_PREV = '上一首'
MUSIC_PLAY = '播放'
MUSIC_PAUSE = '暂停'
MUSIC_NEXT = '下一首'
MUSIC_VOLUME = '音量'
MUSIC_URL_TAG = '[网络] '
TOOLBAR_BOOK = '阅读'
TOOLBAR_FORTUNE = '占卜'


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====
WEATHER_TITLE = '天气'
WEATHER_CITY_PH = '输入城市，例如 北京'
WEATHER_QUERY = '查询'
WEATHER_REFRESH = '刷新'
WEATHER_EMPTY = '先输入城市名。'
WEATHER_LOADING = '正在获取天气…'
WEATHER_HINT = ''
WEATHER_ERR_CITY = '没找到这个城市，换个写法试试。'
WEATHER_ERR_NET = '网络请求失败：{err}'
WEATHER_UPDATED = '已更新 · {time}'
WEATHER_CURRENT = '{temp}°C · {desc}'
WEATHER_DETAIL = '体感 {feels}°C · 湿度 {humidity}% · 风速 {wind} km/h'
WEATHER_DAY_LINE = '{date}  {desc}  {tmin}~{tmax}°C  降水 {pop}%'


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====
MATCH3_TITLE = '消消乐'
MATCH3_LEVEL = '第 {n} 关'
MATCH3_SCORE = '得分 {score} / {target}'
MATCH3_MOVES = '剩余步数 {moves}'
MATCH3_BEST = '最高纪录：第 {level} 关 · {score} 分'
MATCH3_RESTART = '重开本关'
MATCH3_NEXT = '下一关'
MATCH3_NEW = '从头开始'
MATCH3_HINT = '点一个方块，再点相邻的方块交换；三个同色连成一线就消掉。'
MATCH3_GAIN = '消除 {n} 块 · 连击 x{chain} · +{points} 分'
MATCH3_INVALID = '这样换不出三连'
MATCH3_NOMOVE = '没有可消除的组合，已自动重排'
MATCH3_WIN = '过关！点「下一关」继续'
MATCH3_LOSE = '步数用完了，点「重开本关」再试'


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====
MATCH3_UNLIMITED = '步数不限'
MATCH3_WORDS = ['Good!', 'Great!', 'Well done!', 'Excellent!', 'Amazing!', 'Unbelievable!']


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====
MENU_SHRED = '碎纸机'
MENU_SHRED_METHOD = '碎纸机销毁方式'
MENU_SHRED_RECYCLE = '移到回收站'
MENU_SHRED_DELETE = '永久删除'
SHRED_TITLE = '碎纸机'
SHRED_ON_LINE = '【齐斯拿出了他的碎纸机。】'
SHRED_OFF_LINE = '【齐斯的碎纸机凭空消失，对此他也无可奈何】'
SHRED_METHOD_RECYCLE_LINE = '看来你仍然谨慎。'
SHRED_METHOD_DELETE_LINE = '确实是一种胆大且有趣的做法（^ ^）'
SHRED_OFF_HINT = '先右键打开碎纸机模式，再把文件放进来。'
SHRED_NO_FOLDER = '你见过谁家碎纸机一次碎一本莎士比亚全集的？'
SHRED_NO_FILES = '未收到能销毁的文件'
SHRED_CONFIRM_RECYCLE = '要把这些文件移到回收站吗？\n\n{names}'
SHRED_CONFIRM_DELETE = '要永久删掉这些文件吗？\n\n{names}\n\n删掉后将无法寻回。'
SHRED_CONFIRM_OK = '销毁'
SHRED_CONFIRM_CANCEL = '取消'
SHRED_CANCEL_LINE = '【被夺走了文件的齐斯相当不悦，为此他决定……什么也不做】'
SHRED_DONE_RECYCLE = '向这{n} 个文件告别吧……'
SHRED_DONE_DELETE = '烧掉了{n} 个文件，希望你没看错……。'
SHRED_FAIL_TITLE = '碎纸机'
SHRED_FAIL_TEXT = '这些文件没处理掉：\n{names}'
SHRED_MORE = '……还有 {n} 个'


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====
QI_TAB = '齐斯的本子'
QI_BOOK_DEATH = '《死得好惨》'
QI_BOOK_QISI = '《齐斯会怎么死》'
QI_DEATH_WHO_PH = '死者'
QI_DEATH_CAUSE_PH = '死因'
QI_QISI_CAUSE_PH = '死因'
QI_ADD = '添加'
QI_DELETE = '删除'
QI_ORIGINAL_TAG = '原作'
QI_RECORD = '记录 {n}'
QI_DEATH_FORMAT = '死者：{who}\n死因：{cause}'
QI_QISI_FORMAT = '死因：{cause}'
QI_DEATH_HINT = ''
QI_QISI_HINT = ''
QI_ERR_DEATH = '勤奋程度不如一只齐斯？'
QI_ERR_QISI = '再说废话就切碎了喂猪'
QI_SAVED = '已保存'
QI_DELETE_CONFIRM = '要删除这条记录吗？'


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====
QI_DEATH_HINT_SIMPLE = ''
QI_QISI_HINT_SIMPLE = ''
QI_LOCKED_MSG = '你无法删除齐斯写下的文字'


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====
ACCOUNT_TITLE = '齐斯账户'
ACCOUNT_MENU = '齐斯账户：{balance}'
ACCOUNT_BALANCE = '当前余额：{balance}'
ACCOUNT_TODAY = '今日收入 {income} · 今日支出 {spend}'
ACCOUNT_INFO = '每天基础资金 {base}，不干扰齐斯工作时他每小时将收入 {hourly}。'
ACCOUNT_WORK = '本轮工作进度：{minutes} 分钟 / 60 分钟（满一小时 +{hourly}）'
ACCOUNT_RECORD_TITLE = '最近流水'
ACCOUNT_EMPTY = '还没有流水。'
ACCOUNT_REFRESH = '刷新'
SHOP_TITLE = '楼下超市'
SHOP_MENU = '楼下超市…'
SHOP_BALANCE = '齐斯账户：{balance}'
SHOP_INFO = '齐斯将会迅速食用购买的任何食物。'
SHOP_BUY = '购买'
SHOP_BOUGHT = '已买：{item}'
SHOP_NO_MONEY = '余额不足'
SHOP_SAY_NO_MONEY = '人都是这样的，用别人家的钱就是不心痛啊……呵呵，没钱。'
SHOP_EGG_LIMIT = '仅供早上 6:00–10:30 出售'
SHOP_EGG_CLOSED = '老板不在咯~'
SHOP_SAY_EGG_CLOSED = '鸡蛋灌饼只在早上 6:00 到 10:30 售卖，过点不候。'
SHOP_ITEM_EGG = '鸡蛋灌饼'
SHOP_ITEM_EGG_DESC = '这是早餐。'
SHOP_SAY_EGG = '还挺细心？'
SHOP_ITEM_NOODLE = '方便面'
SHOP_ITEM_NOODLE_DESC = '最速成之主食。'
SHOP_SAY_NOODLE = '这是什么口味的？'
SHOP_ITEM_CHOCOLATE = '巧克力'
SHOP_ITEM_CHOCOLATE_DESC = '香甜的零食。'
SHOP_SAY_CHOCOLATE = '巧克力……嗯。'
SHOP_ITEM_CAKE = '奶油蛋糕'
SHOP_ITEM_CAKE_DESC = '很美味的食物（^ ^）'
SHOP_SAY_CAKE = '……我看你不安好心。'
SHOP_ITEM_ROSE = '玫瑰花'
SHOP_ITEM_ROSE_DESC = '很有品位的礼物。'
SHOP_SAY_ROSE = '无事献殷勤？'
MATCH3_RECHARGE = '充值'
RECHARGE_TITLE = '消消乐充值'
RECHARGE_AMOUNT_LABEL = '很遗憾，你无法购买道具。'
RECHARGE_AMOUNT_PH = '输入金额'
RECHARGE_WHO_PAYS = '由齐斯代付'
RECHARGE_PAY = '付款'
RECHARGE_BALANCE = '齐斯账户：{balance}'
RECHARGE_INVALID = '金额要填一个正数。'
RECHARGE_NO_MONEY = '余额不够。'
RECHARGE_NO_MONEY_SAY = '钱包空空如也。'
RECHARGE_OK = '付款成功。'
RECHARGE_OK_SAY = '哈？这也要我付？'
MEAL_BREAKFAST = '早饭呢？这个点还没吃，你是想饿死我？'
MEAL_LUNCH = '午饭还没着落。你该不会又忘了吧？'
MEAL_DINNER = '晚饭不知所踪……'
MEAL_DAY = '一整天都没吃东西……确实很懂得怎么亏待别人呢……呵呵……'
MEAL_3DAYS = '你貌似在试图挑战人类生存的极限。'


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====
CONTROL_TITLE = '齐斯桌面宠物 · 总控台'
PET_PAGE_TITLE = '桌宠控制'
ACCOUNT_PAGE_TITLE = '账号'
APPEARANCE_TITLE = '外观设置'
LOGIN_TAB_LOGIN = '登录'
LOGIN_TAB_REGISTER = '注册'
LOGIN_USERNAME = '用户名'
LOGIN_PASSWORD = '密码'
LOGIN_PASSWORD2 = '确认密码'
LOGIN_REMEMBER = '记住登录'
LOGIN_SUBMIT = '登录'
REGISTER_SUBMIT = '注册'
LOGIN_FIRST_HINT = '还没有账号。注册的第一个账号会接收现有 data 里的全部数据。'
AUTH_ERR_EMPTY_USER = '用户名不能为空。'
AUTH_ERR_BAD_USER = '用户名不合法：不能包含斜杠或控制字符，最多 24 个字符。'
AUTH_ERR_USER_EXISTS = '这个用户名已经注册过了。'
AUTH_ERR_EMPTY_PASS = '密码不能为空。'
AUTH_ERR_PASS_MISMATCH = '两次输入的密码不一样。'
AUTH_ERR_BAD_LOGIN = '用户名或密码不对。'
AUTH_ERR_UNKNOWN = '操作失败，请重试。'
PET_STATUS_ON = '桌宠：运行中'
PET_STATUS_OFF = '桌宠：未启动'
PET_START = '开启桌宠'
PET_STOP = '关闭桌宠'
PET_PAGE_HINT = '关闭总控不会关掉桌宠；桌宠托盘里有「打开总控」，右键桌宠菜单里有「关闭桌宠」。'
PET_START_FAIL = '桌宠启动失败：{err}'
PET_START_MISSING = '找不到 pet_app.py，无法启动桌宠。'
ACCOUNT_LOGGED_IN = '当前账号：{username}'
ACCOUNT_DATA_DIR = '数据目录：{path}'
ACCOUNT_LOGOUT = '退出登录'
ACCOUNT_PAGE_HINT = '切换账号或退出登录会先关闭正在运行的桌宠。'
LOGOUT_CONFIRM = '退出登录会先关闭桌宠，确定吗？'
APPEARANCE_FONT_SIZE = '字号'
APPEARANCE_FONT = '字体'
APPEARANCE_FONT_DEFAULT = '默认字体'
APPEARANCE_FONT_IMPORT = '导入字体文件…'
APPEARANCE_THEME = '主题配色'
APPEARANCE_THEME_CREAM = '米白'
APPEARANCE_THEME_DARK = '深色（黑红金）'
APPEARANCE_HINT = '字号、字体和主题保存在当前账号里，立即生效；桌宠正在运行时会同步刷新。'
APPEARANCE_SAVED = '已保存并应用'
APPEARANCE_FONT_IMPORTED = '已导入字体：{family}'
APPEARANCE_FONT_FAIL = '导入失败：不是可用的字体文件。'
APPEARANCE_PREVIEW = '示例：这是字。'
MENU_CLOSE_PET = '关闭桌宠'
TRAY_OPEN_CONTROL = '打开总控'


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====
QI_DATE_TIP = '日期（必填，必须晚于上一条记录）'
QI_DATE_LINE = '日期：{date}'
QI_DATE_UNKNOWN = '未记录'
QI_DATE_ORDER = '日期必须晚于上一条记录（{date}）。'
QI_DATE_REQUIRED = '日期不能为空。'


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====
DIALOG_TITLE = '提示'
DIALOG_YES = '是'
DIALOG_NO = '否'
DIALOG_OK = '确定'


# ===== 以下由 merge_texts.py 自动追加（原有内容未改动）=====
TRAIL_MENU = '超级帅气邪神专属故障大拖尾'

# ---------- 工作室 ----------
STUDIO_BUTTON = "工作室"
STUDIO_TITLE = "齐斯的工作室"
STUDIO_SUBTITLE = "标本制作委托 · 啊？我约齐斯？"
STUDIO_TAB_ORDERS = "定制委托"
STUDIO_TAB_DONE = "已完成"
STUDIO_ACTIVE_HEADING = "进行中的订单"
STUDIO_FORM_HEADING = "客户委托"
STUDIO_CLIENT = "客户"
STUDIO_CLIENT_PH = "客户名字（可留空）"
STUDIO_WORK_TITLE = "工作内容"
STUDIO_WORK_TITLE_PH = "例如：狐狸标本剥制/蝴蝶展翅标本"
STUDIO_WORK_DESC = "要求"
STUDIO_WORK_DESC_PH = "姿态、保存方式、交付细节等……"
STUDIO_DURATION = "所需时间"
STUDIO_MINUTES_SUFFIX = " 分钟"
STUDIO_WAGE = "报酬"
STUDIO_CAP = "报酬上限：{cap}（按 ¥{rate:.0f}/小时计算）"
STUDIO_ASSIGN = "发送订单"
STUDIO_FORM_LOCKED = "当前订单进行中，完成后才会开放下一单。"
STUDIO_ERR_TITLE = "【齐斯看着意义不明的订单，皱了皱眉头表示不解】"
STUDIO_ERR_TIME = "【根本没有这种工期】"
STUDIO_ERR_WAGE = "【请不要让齐斯倒贴钱，也请不要倒贴齐斯过多的钱（上限：{cap}）】"
STUDIO_ERR_BUSY = "【齐斯忙碌中，无法接单】"
STUDIO_STARTED = "订单已接下：《{title}》，预计 {minutes} 分钟后完成。"
STUDIO_START_SAY = "确认接单，{minutes} 分钟后交付，别催……别催TwT。"
STUDIO_SETTLED_LINE = "订单「{title}」完成，报酬 {wage} 已结算。"
STUDIO_WORKING_CLICK = "在忙，勿扰。"
STUDIO_WATCH_LOCKED = "工作期间无法开启窥屏"
STUDIO_WATCH_LOCKED_LINE = "【齐斯此时无暇顾及你的屏幕】"
STUDIO_ACTIVE_CLIENT = "客户：{client}"
STUDIO_ACTIVE_META = "所需时间：{minutes} 分钟 · 报酬：{wage}（完工结算）"
STUDIO_ACTIVE_DESC = "要求：{desc}"
STUDIO_REMAINING = "剩余时间：{time}"
STUDIO_WAIT_SETTLE = "时间到了，等待结算……"
STUDIO_DONE_COUNT = "已完成订单 {n} 单"
STUDIO_DONE_EMPTY = "还没有完成的订单。"
STUDIO_DONE_TITLE = "《{title}》"
STUDIO_DONE_META = "客户：{client} · 报酬：{wage} · 用时：{minutes} 分钟"
STUDIO_DONE_TIME = "完成时间：{time}"
STUDIO_DONE_DESC = "要求：{desc}"
STUDIO_FINISHED_STATUS = "订单《{title}》完成，报酬 {wage} 已结算到账户。"

# ---------- 桌宠对话输入框 ----------
PET_CHAT_PLACEHOLDER = "和齐斯说点什么，按回车发送"
PET_CHAT_REPLIES = [
    "嗯。",
    "好的。",
    "知道了。",
    "然后呢？",
    "你话真多。",
    "行吧。",
]
PET_CHAT_GLITCH_WORDS = ["诡异游戏", "主神", "系统","邪神","规则"]
PET_CHAT_GLITCH_LINE = "……你知道你被消音了吗？"
PET_CHAT_GAOKAO_WORDS = ["高考"]
PET_CHAT_GAOKAO_LINE = "高考加油"
