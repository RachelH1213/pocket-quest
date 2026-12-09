"""Everything the arena says, in each language it has.

`arena_rules.py` knows `fire` and `burst` and `sly` as identifiers and never
shows one to a player. This file is where an identifier becomes a word, and
where a round that has been settled becomes a sentence about it.

It follows `language.py`: one table, both languages side by side, and
`language.chosen` deciding which is read. Keeping both in one row is what
makes a missing translation visible -- a test walks the table and fails on a
row with only one language in it.

Nothing here decides anything. A sentence about a round is written from what
the rules already did.
"""

import arena_rules as rules
import language

# ------------------------------------------------------------------ names

NAMES = {
    "fire": {"zh": "火", "en": "FIRE"},
    "water": {"zh": "水", "en": "WATER"},
    "grass": {"zh": "草", "en": "GRASS"},
    "small": {"zh": "小", "en": "SMALL"},
    "medium": {"zh": "中", "en": "MEDIUM"},
    "large": {"zh": "大", "en": "LARGE"},
    "hot": {"zh": "暴躁", "en": "HOT-HEADED"},
    "steady": {"zh": "沉稳", "en": "STEADY"},
    "sly": {"zh": "狡猾", "en": "SLY"},
    "burst": {"zh": "爆发", "en": "BURST"},
    "drain": {"zh": "吸取", "en": "DRAIN"},
    "pierce": {"zh": "穿刺", "en": "PIERCE"},
    "venom": {"zh": "剧毒", "en": "VENOM"},
    "heal": {"zh": "治愈", "en": "HEAL"},
    "mirror": {"zh": "反射", "en": "MIRROR"},
    "charge": {"zh": "聚气", "en": "CHARGE"},
    "guard": {"zh": "防御", "en": "GUARD"},
    "strike": {"zh": "攻击", "en": "STRIKE"},
    "special": {"zh": "绝招", "en": "SPECIAL"},
    # the station's own three, which have a name in each language
    "blaze": {"zh": "烈焰", "en": "BLAZE"},
    "old shell": {"zh": "老壳", "en": "OLD SHELL"},
    "clover": {"zh": "三叶", "en": "CLOVER"},
}

# The name on the credits, one per language, kept here alone so it is changed in one place.
MAKER = {"zh": "黄新钥 Rachel", "en": "Rachel Huang"}

SAYS = {
    # ---- what a temper and a special do, as printed on a card
    "hot does": {"zh": "攻击多 1 点伤害", "en": "strikes hit 1 harder"},
    "steady does": {"zh": "挡住攻击时反震 1 点", "en": "blocking a strike hits back for 1"},
    "sly does": {"zh": "攻击被挡住时不扣气", "en": "a blocked strike costs no energy"},
    "burst does": {"zh": "8 点伤害，对方防御则减半", "en": "8 damage, halved by a guard"},
    "drain does": {"zh": "4 点伤害，自己回同样多的血；对方防御则减半", "en": "4 damage, heals you as much; halved by a guard"},
    "pierce does": {"zh": "5 点伤害，无视防御", "en": "5 damage, straight through a guard"},
    "venom does": {"zh": "之后每回合对方掉 2 点血", "en": "they lose 2 HP every round after"},
    "heal does": {"zh": "回 6 点血", "en": "heals 6 HP"},
    "mirror does": {"zh": "这回合打向你的伤害全部弹回去",
                    "en": "sends this round's damage back"},
    "examples fire": {"zh": "火锅、太阳、辣椒", "en": "hotpot, sun, chili"},
    "examples water": {"zh": "台风、冰块、鲸鱼", "en": "typhoon, ice, whale"},
    "examples grass": {"zh": "仙人掌、西瓜、竹子", "en": "cactus, melon, bamboo"},

    # ---- places and people
    # The game's name, since 2026-12-07, and WORDLINGS in Chinese too (Rachel, round 15).
    # "Arena" and 擂台 stay the words for the place where the fights happen.
    "arena": {"zh": "WORDLINGS", "en": "WORDLINGS"},
    "tab title": {"zh": "Wordlings", "en": "Wordlings"},
    "loading": {"zh": "加载中…", "en": "LOADING..."},
    "rank 0": {"zh": "第一名", "en": "1ST PLACE"},
    "rank 1": {"zh": "第二名", "en": "2ND PLACE"},
    "rank 2": {"zh": "第三名", "en": "3RD PLACE"},
    "you": {"zh": "你", "en": "YOU"},
    "champion": {"zh": "擂主", "en": "CHAMP"},
    "beats": {"zh": "克", "en": "beats"},
    "fight it first": {"zh": "第一个对手|点开看看", "en": "FIRST FOE|tap to look"},
    "seat role 0": {"zh": "{rank}|擂主", "en": "{rank}|champion"},
    "seat role 1": {"zh": "{rank}|第二个对手", "en": "{rank}|second foe"},
    "seat role 2": {"zh": "{rank}|第一个对手", "en": "{rank}|first foe"},
    "inspect says": {"zh": "{name}性格{temper}：{temper_does}。绝招{special}：{special_does}。",
                     "en": "{name} is {temper}: {temper_does}. Its special, {special}: {special_does}."},
    "held": {"zh": "守住擂台 {n} 次", "en": "held its seat {n} times"},
    "hp": {"zh": "血", "en": "HP"},
    "atk": {"zh": "攻击", "en": "STRIKE"},
    "open qi": {"zh": "开场气", "en": "START ENERGY"},
    "size": {"zh": "体型", "en": "SIZE"},
    "temper": {"zh": "性格", "en": "TEMPER"},
    "special": {"zh": "绝招", "en": "SPECIAL"},
    "shiny": {"zh": "✦ 闪亮", "en": "✦ SHINY"},
    "poisoned": {"zh": "中毒", "en": "POISONED"},
    "close": {"zh": "关闭", "en": "CLOSE"},
    "back to title": {"zh": "回到标题", "en": "BACK TO TITLE"},
    "sound on": {"zh": "声音 开", "en": "SOUND ON"},
    "sound off": {"zh": "声音 关", "en": "SOUND OFF"},
    "other language": {"zh": "English", "en": "中文"},
    "printing": {"zh": "纸正在出来，在打印机那边。", "en": "PAPER IS COMING OUT OF THE PRINTER."},
    "leave run": {"zh": "离开这一局？", "en": "LEAVE THIS RUN?"},
    "yes": {"zh": "是", "en": "YES"},
    "no": {"zh": "否", "en": "NO"},
    "look at": {"zh": "看卡片", "en": "LOOK AT THE CARD OF"},
    # ---- the settings menu (the gear in the top bar) and the help card (? or H, any time); the page draws both itself
    "settings": {"zh": "设置", "en": "SETTINGS"},
    "music": {"zh": "音乐", "en": "MUSIC"},
    "effects": {"zh": "音效", "en": "SOUND EFFECTS"},
    "on": {"zh": "开", "en": "ON"},
    "off": {"zh": "关", "en": "OFF"},
    "language row": {"zh": "语言", "en": "LANGUAGE"},
    "english": {"zh": "English", "en": "English"},
    "chinese": {"zh": "中文", "en": "中文"},
    "on the title": {"zh": "在标题画面切换", "en": "on the title screen"},
    "how to play row": {"zh": "玩法", "en": "HOW TO PLAY"},
    "full screen row": {"zh": "全屏", "en": "FULL SCREEN"},
    "show": {"zh": "打开", "en": "OPEN"},
    "help elements": {"zh": "属性相克", "en": "ELEMENTS"},
    "help edge": {"zh": "克制的一方伤害 +{n}", "en": "the stronger element hits +{n}"},
    "help moves": {"zh": "招式", "en": "MOVES"},
    "help controls": {"zh": "按键", "en": "CONTROLS"},
    "help tempers": {"zh": "性格", "en": "TEMPERS"},
    "help specials": {"zh": "绝招", "en": "SPECIALS"},
    "help more": {"zh": "更多", "en": "MORE"},
    # the three numbers on every card, the first line of the fourth page
    "help card": {"zh": "卡上数字", "en": "ON A CARD"},
    "legend hp": {"zh": "血", "en": "HP"},
    "legend atk": {"zh": "攻击伤害", "en": "strike damage"},
    "legend qi": {"zh": "开场气", "en": "starting energy"},
    # what a sly foe does that nothing else does: its line on the help card says it
    "sly hides": {"zh": "；有时藏起要出的招：？？？", "en": "; sometimes hides its move: ? ? ?"},
    # the fourth page: the things a first fight never explains
    "help weather": {"zh": "天气", "en": "WEATHER"},
    "help weather does": {"zh": "烈日、下雨或大风，让对应属性的攻击 +1。", "en": "Sunny, rainy or windy gives its element +1."},
    "help shiny": {"zh": "闪光", "en": "SHINY"},
    "help shiny does": {"zh": "大约 {odds} 个词出一只，多 {n} 点血。", "en": "About one word in {odds}; it has {n} more HP."},
    "help secret": {"zh": "彩蛋", "en": "SECRET"},
    "help secret does": {"zh": "有些词是彩蛋，孵出来一定闪光。", "en": "A few secret words always hatch shiny."},
    "help titles": {"zh": "称号", "en": "TITLES"},
    "help titles does": {"zh": "用特别的方式赢，就能得到一个。", "en": "Win in a special way to earn one."},
    "ctl choose": {"zh": "选招", "en": "choose"},
    "ctl confirm": {"zh": "确定", "en": "confirm"},
    "ctl skip": {"zh": "跳过 / 关闭", "en": "skip / close"},
    "ctl help": {"zh": "帮助", "en": "help"},
    "ctl back to title": {"zh": "回到标题", "en": "back to title"},
    "ctl full screen": {"zh": "全屏", "en": "full screen"},
    "ctl reprint": {"zh": "重印卡片", "en": "reprint"},
    "ctl collection": {"zh": "图鉴", "en": "collection"},
    # a card printed again: a torn or lost one, or a second to take home when the first is pinned on the board
    "print card": {"zh": "打印卡片", "en": "PRINT CARD"},
    "reprint card": {"zh": "再打一张", "en": "REPRINT CARD"},
    "printed": {"zh": "已打印", "en": "PRINTED"},
    "key p": {"zh": "P", "en": "P"},
    "key c": {"zh": "C", "en": "C"},
    # tap to explain: what a chip, an icon or a number on a plate or a card means, in a small bubble
    "explain poisoned": {"zh": "每回合掉 {n} 点血，直到打完", "en": "loses {n} HP every round, to the end of the fight"},
    "explain energy": {"zh": "攻击要 1 点，绝招要 {max} 点；蓄力加 1", "en": "a strike costs 1, the special costs {max}; charge adds 1"},
    "explain element": {"zh": "{a}克{b}：打它时多打 {n} 点", "en": "{a} beats {b}: +{n} on every hit against it"},
    "explain wheel head": {"zh": "属性相克", "en": "ELEMENTS"},
    "explain wheel": {"zh": "火克草，草克水，水克火：多打 {n} 点", "en": "Fire beats Grass beats Water beats Fire: +{n}"},
    "explain ladder head": {"zh": "擂台", "en": "THE LADDER"},
    "explain ladder": {"zh": "先打第三名，再打第二名，最后第一名；打赢可以停下占位", "en": "beat 3rd, 2nd, then 1st; stop after a win to keep the seat"},
    "explain hp": {"zh": "被打到 0 就输了", "en": "at 0 the fight is lost"},
    "explain atk": {"zh": "一次攻击打掉对方几点血", "en": "the damage of one strike"},
    "explain qi": {"zh": "开场时有几点气", "en": "energy at the start of a fight"},
    # the keys a button answers to, on a small keycap at its left: a keyboard's own labels, the same in both languages
    "key enter": {"zh": "ENTER", "en": "ENTER"},
    "key esc": {"zh": "ESC", "en": "ESC"},
    "key back": {"zh": "←", "en": "←"},
    "key next": {"zh": "→", "en": "→"},
    "waiting": {"zh": "连不上游戏，正在重连…", "en": "CONNECTION LOST. RECONNECTING…"},

    # ---- the frame round a visit: the title, how to play, nobody there, the end
    "tagline": {"zh": "打一个词，孵一只怪兽，坐上王座。", "en": "Type a word. Hatch a monster. Take the throne."},
    # the title's small foot line, the same in both languages (the 8px letters are ASCII)
    "press start": {"zh": "按任意键开始", "en": "PRESS START"},
    "how to play": {"zh": "玩法 {n}/{of}", "en": "HOW TO PLAY {n}/{of}"},
    "howto hatch": {"zh": "打任何一个词：孵出怪兽，卡片当场打印。",
                    "en": "Type any word. A monster hatches and its card prints."},
    "howto ring": {"zh": "{a}克{b}，{b}克{c}，{c}克{a}。",
                   "en": "{a} beats {b}. {b} beats {c}. {c} beats {a}."},
    "howto podium": {"zh": "打败擂主，坐上它的位子。一路打到第一！",
                     "en": "Beat a champion to take its seat. Climb to 1st!"},
    "howto fight": {"zh": "先看气泡，再选：聚气、防御、攻击或绝招。",
                    "en": "Read the bubble, then pick: Charge, Guard, Strike or Special."},
    "howto energy": {"zh": "攻击花 1 点气，聚气得 1 点气。", "en": "Strike costs 1 energy. Charge gives 1."},
    "howto plain fight": {"zh": "气泡说它要做什么 → 你选一个键", "en": "the bubble says its move -> you pick a key"},
    "howto example": {"zh": "老虎", "en": "TIGER"},
    "howto plain hatch": {"zh": "词 → 蛋 → 怪兽 → 打印的卡片", "en": "word -> egg -> monster -> printed card"},
    "next": {"zh": "下一步", "en": "NEXT"},
    "shout special": {"zh": "【{special}】", "en": "{special}!"},
    "energy": {"zh": "气", "en": "ENERGY"},
    "skip": {"zh": "跳过", "en": "SKIP"},
    "back": {"zh": "上一步", "en": "BACK"},
    "lets go": {"zh": "开始！", "en": "LET'S GO!"},
    "still there": {"zh": "还在吗？", "en": "STILL THERE?"},
    "still note": {"zh": "按任意键继续，不然就回到开头。", "en": "Press anything to keep playing, or it starts over."},
    "still here": {"zh": "我还在", "en": "I'M HERE"},
    "thanks": {"zh": "谢谢游玩", "en": "THANKS FOR PLAYING"},
    "at the printer": {"zh": "你的卡片和战绩在打印机那边。", "en": "Your card and result are at the printer."},
    "no printer": {"zh": "每个词都会孵出新怪兽！", "en": "Each word hatches a new creature!"},
    # the game's last word in the box under the stage
    "goodbye": {"zh": "再输入一个新词，孵出另一只 Wordling 吧。",
                "en": "Type a new word to hatch another Wordling."},
    # who made it, one small dim line at the foot of the goodbye; the name is MAKER's (the fonts are credited in the README)
    "credits": {"zh": "制作：{maker}", "en": "Made by {maker}"},
    "play again": {"zh": "再玩一次", "en": "PLAY AGAIN"},
    "the end": {"zh": "好了", "en": "DONE"},
    "back in": {"zh": "{n} 秒后回到开头", "en": "back to the start in {n} s"},

    # ---- before a fight
    "lobby hint": {
        "zh": "{rank}是{its}，{want}克{its}。想一个像「{want}」的词，比如{examples}。",
        "en": "{rank} is {its}. {want} beats {its}. Type a word that feels like "
              "{want}: {examples}.",
    },
    "type a word": {"zh": "打一个词，什么都行", "en": "type a word, any word"},
    "summon": {"zh": "召唤", "en": "SUMMON"},
    "word blocked": {"zh": "这个词孵不出来，换一个试试吧。", "en": "That word won't hatch. Try another one."},
    "no word": {"zh": "先打一个词。贝果、台风、你室友的名字，都行。",
                "en": "Type a word first. Bagel, typhoon, your roommate's name."},
    "word used": {"zh": "「{word}」已经被召唤过了，换一个词。",
                  "en": "\"{word}\" has been summoned already. Try another word."},
    "hatching": {"zh": "「{word}」正在孵化…", "en": "\"{word}\" is hatching…"},
    "it is shiny": {"zh": "是闪亮的！大约八只里才有一只。",
                    "en": "A shiny one! About one word in eight."},
    "collection": {"zh": "图鉴", "en": "COLLECTION"},
    "collection head": {"zh": "图鉴 {n}", "en": "COLLECTION {n}"},
    # beside it, only when there are any: how many are shiny, how many secret
    "count shiny": {"zh": "★ 闪光 {n}", "en": "★ SHINY {n}"},
    "count secret": {"zh": "★★ 彩蛋 {n}", "en": "★★ SECRET {n}"},
    "collection empty": {"zh": "还没有词兽。打一个词，孵出第一只吧。", "en": "No Wordlings yet. Type a word to hatch the first one."},
    "collection kept": {"zh": "在这里孵出的每一只词兽，都会收进这本图鉴。", "en": "Every Wordling hatched here is kept in this book."},
    "collection say": {"zh": "这个摊位孵出的每一只，最新的在前。点一张看卡片。", "en": "Every Wordling hatched here, newest first. Pick one to see its card."},
    "collection back": {"zh": "返回", "en": "BACK"},
    "page prev": {"zh": "上一页", "en": "PREV"},
    "page next": {"zh": "下一页", "en": "NEXT"},
    "mark shiny": {"zh": "★", "en": "★"},
    "mark secret": {"zh": "★★", "en": "★★"},
    "origin house": {"zh": "驻场", "en": "house champ"},     # as short as "a visitor's": it fits the strip
    "origin house full": {"zh": "驻场擂主。", "en": "One of the house champions."},
    "origin visitor": {"zh": "观众孵出|{at}", "en": "visitor|{at}"},
    "origin visitor full": {"zh": "观众在 {at} 孵出。", "en": "Hatched by a visitor at {at}."},
    "origin someone": {"zh": "观众孵出", "en": "a visitor's"},
    "number": {"zh": "No.{n}", "en": "No.{n}"},
    "rarity shiny": {"zh": "★ 闪光", "en": "★ SHINY"},
    "rarity secret": {"zh": "★★ 彩蛋", "en": "★★ SECRET"},
    "secret word": {"zh": "彩蛋词！", "en": "A secret word!"},
    "it is secret": {"zh": "彩蛋词！它一定是闪亮的。", "en": "A secret word! It always hatches shiny."},
    "shiny does": {"zh": "闪亮的怪兽多 {n} 点血。", "en": "A shiny creature has {n} more HP."},
    "seat does": {"zh": "它坐在擂台上，比挑战者多 {n} 点血。",
                  "en": "Sitting on a seat gives it {n} more HP."},
    "the model chose": {"zh": "模型觉得「{word}」是{element}属性。",
                        "en": "The model read \"{word}\" as {element}."},
    "the program chose": {"zh": "模型没有回答，这一只是程序自己拼的。",
                          "en": "The model did not answer; the program made this one."},
    "go": {"zh": "出发", "en": "GO"},
    "go note": {"zh": "去打{rank}", "en": "to {rank}"},
    "challenge": {"zh": "挑战{rank}", "en": "CHALLENGE {rank}"},
    "you beat it": {"zh": "你的{mine}克它的{its}：你每一下多打 {n} 点。",
                    "en": "Your {mine} beats its {its}: every hit of yours does {n} more."},
    "it beats you": {"zh": "它的{its}克你的{mine}：它每一下多打 {n} 点，小心。",
                     "en": "Its {its} beats your {mine}: every hit of its does {n} more."},
    "no edge": {"zh": "{mine}和{its}互不相克。", "en": "{mine} and {its}: no advantage."},
    "its numbers": {"zh": "血 {hp}，攻 {atk}，{temper}（{does}）",
                    "en": "HP {hp}, STRIKE {atk}, {temper} ({does})"},
    "its special": {"zh": "它的绝招 {special}", "en": "ITS SPECIAL, {special}"},
    "it is sly": {"zh": "它很狡猾：每隔一回合，你看不到它要出什么。",
                  "en": "It is sly: every other round you cannot see its move."},
    "you now": {"zh": "你现在 血 {hp}/{max}，开场气 {qi}。",
                "en": "You have HP {hp}/{max} and start with {qi} energy."},
    "fight": {"zh": "开打", "en": "FIGHT"},

    # ---- a round, before it is played
    "will strike": {"zh": "要攻击 {n}", "en": "STRIKE {n}"},
    "will strike long": {"zh": "{name}要攻击你（{n} 点）。", "en": "{name} will strike you for {n}."},
    "will charge": {"zh": "要聚气", "en": "CHARGE"},
    "will charge long": {"zh": "{name}要聚气，这回合不打你。",
                         "en": "{name} will charge, and not hit you this round."},
    "will guard": {"zh": "要防御", "en": "GUARD"},
    "will guard long": {"zh": "{name}要防御。", "en": "{name} will guard."},
    "will special": {"zh": "要放【{special}】", "en": "{special}!"},
    "will special long": {"zh": "{name}要放绝招【{special}】：{does}。",
                          "en": "{name} will use {special}: {does}."},
    "hidden": {"zh": "？？？", "en": "? ? ?"},
    "hidden long": {"zh": "{name}很狡猾，这回合看不出它要干什么。",
                    "en": "{name} is sly. You cannot see its move this round."},
    "warn first": {"zh": "看它头上的气泡，再选你的招。",
                   "en": "Read the bubble over its head, then pick your move."},
    "warn sudden": {"zh": "这回合打完，擂台开始缩小！",
                    "en": "After this round the ring starts to shrink!"},
    "warn shrinking": {"zh": "擂台在缩小：每回合双方各掉 {n} 点血。",
                       "en": "The ring is shrinking: both lose {n} HP a round."},
    "needs 1": {"zh": "要有 1 点气", "en": "needs 1 energy"},
    "needs 3": {"zh": "要攒满 3 点气", "en": "needs 3 energy"},
    "note charge": {"zh": "攒 1 点气", "en": "+1 energy"},
    "note guard": {"zh": "挡住攻击", "en": "blocks a strike"},
    "note strike": {"zh": "花 1 点气", "en": "costs 1 energy"},
    "note special": {"zh": "花 3 点气", "en": "costs 3 energy"},     # the how-to page's key; a fight's button says its "go" line

    # ---- under the SPECIAL button: what its special does, in a few words
    "go burst": {"zh": "全力一击", "en": "one big hit"},
    "go drain": {"zh": "打它并回血", "en": "hit and heal"},
    "go pierce": {"zh": "一枪扎过去", "en": "a hit no guard stops"},
    "go venom": {"zh": "让它中毒", "en": "poison it"},
    "go heal": {"zh": "回 6 点血", "en": "heal 6"},
    "go mirror": {"zh": "弹回打向你的伤害", "en": "send damage back"},

    # ---- a round, as it is played: one line per thing that happened
    "did charge": {"zh": "{name}聚气，气 +1。", "en": "{name} charges: +1 energy."},
    "did guard": {"zh": "{name}防御。", "en": "{name} guards."},
    "did strike": {"zh": "{name}攻击，打掉 {n} 点血。", "en": "{name} strikes for {n}."},
    "strike blocked": {"zh": "{name}攻击，被挡住了。", "en": "{name} strikes, but it is blocked."},
    "strike reflected": {"zh": "{name}攻击，被弹了回来，自己掉 {n} 点血。",
                         "en": "{name} strikes, and {n} comes back."},
    "gained qi": {"zh": "{name}借力，气 +1。", "en": "{name} takes +1 energy from the block."},
    "recoiled": {"zh": "{name}反震，打掉 {n} 点血。", "en": "{name} hits back for {n}."},
    "did heal": {"zh": "{name}使出【{special}】，回 {n} 点血。", "en": "{name} uses {special} and heals {n}."},
    "heal wasted": {"zh": "{name}使出【{special}】，血本来就是满的。",
                    "en": "{name} uses {special}, but is already at full HP."},
    "did mirror": {"zh": "{name}使出【{special}】。", "en": "{name} uses {special}."},
    "mirror wasted": {"zh": "{name}使出【{special}】，没东西可弹。",
                      "en": "{name} uses {special}, with nothing to send back."},
    "did venom": {"zh": "{name}使出【{special}】，{victim}中毒。",
                  "en": "{name} uses {special}: {victim} is poisoned."},
    "venom mirrored": {"zh": "{name}使出【{special}】，毒到了自己。",
                       "en": "{name} uses {special}, and poisons itself."},
    "did special": {"zh": "{name}使出【{special}】，打掉 {n} 点血。", "en": "{name} uses {special} for {n}."},
    "special mirrored": {"zh": "{name}使出【{special}】打 {n} 点，被弹了回来。",
                         "en": "{name} uses {special} for {n}, and it comes back."},
    "drained": {"zh": "{name}回 {n} 点血。", "en": "{name} heals {n}."},
    "leeched": {"zh": "{name}吸回 {n} 点血。", "en": "{name} drinks back {n}."},
    "poison ticks": {"zh": "{name}毒发，掉 {n} 点血。", "en": "{name} takes {n} from poison."},
    "ring shrinks": {"zh": "擂台缩小，双方各掉 {n} 点血。",
                     "en": "The ring shrinks: both lose {n} HP."},
    "both down": {"zh": "同时倒下。平手算擂主赢。",
                  "en": "Both down. A tie goes to the champion."},

    # ---- what the round meant for the player
    "you blocked": {"zh": "✓ 你挡住了。", "en": "✓ You blocked it."},
    "you bounced strike": {"zh": "✓ 你把它的攻击弹了回去。", "en": "✓ You sent its strike back."},
    "you traded": {"zh": "对打：你掉了 {its} 点，它掉了 {mine} 点。",
                   "en": "A trade: you lost {its}, it lost {mine}."},
    "you were open": {"zh": "✗ 它打你的时候你没防，掉了 {n} 点血。",
                      "en": "✗ It struck and you had no guard up: -{n} HP."},
    "you bounced special": {"zh": "✓ 你把它的绝招弹了回去。", "en": "✓ You sent its special back."},
    "you were poisoned": {"zh": "✗ 你中毒了，之后每回合掉 {n} 点血。",
                          "en": "✗ You are poisoned: -{n} HP every round."},
    "you took special": {"zh": "✗ 挨了它的绝招，掉了 {n} 点血。",
                         "en": "✗ Its special hit you: -{n} HP."},
    "you were blocked": {"zh": "✗ 你的攻击被它挡住了。", "en": "✗ It blocked your strike."},
    "you hit open": {"zh": "✓ 趁它聚气，你打中了。", "en": "✓ You hit it while it charged."},
    "you guarded nothing": {"zh": "它没打你，这回合白防了。",
                            "en": "It did not strike; your guard was wasted."},

    # ---- words that fly off a creature, and the big ones across the stage
    "float edge": {"zh": "克制！", "en": "SUPER!"},
    "float blocked": {"zh": "挡住！", "en": "BLOCKED!"},
    "float bounced": {"zh": "弹回！", "en": "SENT BACK!"},
    "float pierced": {"zh": "防不住！", "en": "NO GUARD!"},
    "float halved": {"zh": "挡掉一半", "en": "HALVED"},
    "float qi": {"zh": "气 +1", "en": "+1 ENERGY"},
    "float poisoned": {"zh": "中毒", "en": "POISONED"},
    "float no target": {"zh": "没东西可弹", "en": "NOTHING TO SEND BACK"},
    "float full": {"zh": "血是满的", "en": "FULL HP"},
    "banner won": {"zh": "胜利！", "en": "YOU WIN!"},
    "banner lost": {"zh": "倒下了…", "en": "DOWN…"},
    "banner shrink": {"zh": "擂台缩小！", "en": "THE RING SHRINKS!"},

    # ---- after a win
    "you beat rank": {"zh": "打赢了{rank}！", "en": "YOU BEAT {rank}!"},
    "rested": {"zh": "歇了一口气，回了 {n} 点血。现在 血 {hp}/{max}。",
               "en": "A breath: +{n} HP. You are at HP {hp}/{max}."},
    "rested full": {"zh": "歇了一口气。血本来就是满的：{hp}/{max}。",
                    "en": "A breath. Your HP was already full: {hp}/{max}."},
    "pick a reward": {"zh": "选一个奖励，这一趟都带着：",
                      "en": "Pick a reward. It lasts this run:"},
    "reward mend": {"zh": "回 5 点血", "en": "HEAL 5"},
    "reward mend note": {"zh": "血 {a} → {b}", "en": "HP {a} → {b}"},
    "reward sharpen": {"zh": "攻击 +1", "en": "STRIKE +1"},
    "reward sharpen note": {"zh": "攻击 {a} → {b}", "en": "strike {a} → {b}"},
    "reward toughen": {"zh": "血量上限 +3", "en": "MAX HP +3"},
    "reward toughen note": {"zh": "上限 {a} → {b}", "en": "max {a} → {b}"},
    "reward focus": {"zh": "开场多 1 点气", "en": "START ENERGY +1"},
    "reward focus note": {"zh": "开场气 {a} → {b}", "en": "start {a} → {b}"},
    "reward thorns": {"zh": "荆棘", "en": "THORNS"},
    "reward thorns note": {"zh": "挡住攻击时，对方扎掉 {b} 点血", "en": "a strike you block costs the striker {b} HP"},
    "reward leech": {"zh": "吸血", "en": "LEECH"},
    "reward leech note": {"zh": "每次攻击打中，回 {b} 点血", "en": "every strike that lands heals you {b}"},
    "stop or go": {"zh": "收手，还是继续？", "en": "STOP HERE, OR GO ON?"},
    "above is": {"zh": "下一个对手|{rank}", "en": "NEXT FOE|{rank}"},
    "your element beats": {"zh": "你的属性克它。", "en": "Your element beats it."},
    "its element beats": {"zh": "它的属性克你，会比较难打。",
                          "en": "Its element beats yours. This will be harder."},
    "neither beats": {"zh": "你和它互不相克。", "en": "Neither element has the advantage."},
    "you have": {"zh": "你现在 血 {hp}/{max}，攻击 {atk}。",
                 "en": "You have HP {hp}/{max} and strike for {atk}."},
    "stop": {"zh": "收手，占住{rank}", "en": "STOP: TAKE {rank}"},
    "stop note": {"zh": "名次到手", "en": "the seat is yours"},
    "go on": {"zh": "继续打{rank}", "en": "GO ON: FIGHT {rank}"},
    "go on note": {"zh": "输了就什么都没有", "en": "lose, and you keep nothing"},

    # ---- endings
    "took the top": {"zh": "登顶！", "en": "TO THE TOP!"},
    "took rank": {"zh": "占住了{rank}！", "en": "YOU TOOK {rank}!"},
    "title": {"zh": "称号：{title}", "en": "TITLE: {title}"},
    "on the stage now": {"zh": "「{name}」现在站在台上，下一个人要来打它。{out}掉出了擂台。",
                         "en": "\"{name}\" stands on the stage now, and the next visitor "
                               "has to beat it. {out} is off the ladder."},
    "grew a crown": {"zh": "它长出了一顶王冠。", "en": "It has grown a crown."},
    "lost to": {"zh": "输给了{rank}", "en": "LOST TO {rank}"},
    "why": {"zh": "为什么输了", "en": "WHY"},
    "again": {"zh": "再召唤一只", "en": "SUMMON ANOTHER"},
    "again note": {"zh": "用过的词不能再用", "en": "a word works only once"},

    # ---- the panels as cards, each line short enough for one row.
    # "♥" is drawn as the pixel heart and "→" as the pixel arrow by the page.
    "seat tag": {"zh": "守擂加成", "en": "SEAT BONUS"},
    # what a temper or a special does, as one whole short thought on one row of a card
    "hot line": {"zh": "攻击多打 1 点", "en": "strikes hit 1 harder"},
    "steady line": {"zh": "挡住攻击时反震 1 点", "en": "blocking a strike hits back 1"},
    "sly line": {"zh": "攻击被挡住也不扣气", "en": "a blocked strike costs no energy"},
    "burst line": {"zh": "打 8 点，被防御时打 4 点", "en": "deals 8, or 4 through a guard"},
    "drain line": {"zh": "打 4 点，自己回 4 点血", "en": "deals 4 and heals you 4"},
    "pierce line": {"zh": "打 5 点，防御挡不住", "en": "deals 5, straight through a guard"},
    "venom line": {"zh": "对方之后每回合掉 2 点血", "en": "the foe loses 2 HP each round"},
    "heal line": {"zh": "回 6 点血", "en": "heals you 6 HP"},
    "mirror line": {"zh": "把这回合的伤害弹回去", "en": "sends the round's damage back"},
    "seat short": {"zh": "守着{rank}，+{n} 血", "en": "+{n} HP for holding {rank}"},
    "vs its hits": {"zh": "它每一下多打 {n} 点", "en": "its hits do {n} more"},
    "vs your hits": {"zh": "你每一下多打 {n} 点", "en": "your hits do {n} more"},
    "vs no edge": {"zh": "互不相克", "en": "no advantage either way"},
    # the challenge screen: one card a side, its stats under labels, what its special and temper do in a few words
    "stat hp": {"zh": "生命", "en": "HP"},
    "stat strike": {"zh": "攻击", "en": "STRIKE"},
    "stat special": {"zh": "绝招", "en": "SPECIAL"},
    "stat temper": {"zh": "脾气", "en": "TEMPER"},
    "burst card": {"zh": "打 8 点，被防御时 4 点", "en": "8 damage, 4 through a guard"},
    "drain card": {"zh": "打 4 点，自己回 4 点血", "en": "4 damage, heals itself 4"},
    "pierce card": {"zh": "打 5 点，防御挡不住", "en": "5 damage, ignores a guard"},
    "venom card": {"zh": "对方每回合掉 2 点血", "en": "foe loses 2 HP a round"},
    "heal card": {"zh": "自己回 6 点血", "en": "heals itself 6 HP"},
    "mirror card": {"zh": "把这回合的伤害弹回去", "en": "reflects the round's damage"},
    "hot card": {"zh": "攻击多打 1 点", "en": "strikes hit 1 harder"},
    "steady card": {"zh": "挡住攻击时反震 1 点", "en": "a blocked strike hits back 1"},
    "sly card": {"zh": "攻击被挡住也不扣气", "en": "no energy lost when blocked"},
    "edge yours": {"zh": "{a}克{b}：你每一下多打 {n} 点。", "en": "{a} beats {b}: your hits do +{n}."},
    "edge theirs": {"zh": "{a}克{b}：它每一下多打 {n} 点。", "en": "{a} beats {b}: its hits do +{n}."},
    "edge none": {"zh": "{a}和{b}互不相克。", "en": "{a} and {b}: no advantage."},
    "sly short": {"zh": "每隔一回合藏起它的招", "en": "every other round its move is hidden"},
    "vs its tricks": {"zh": "{name}：★{special}，{special_does}；{temper}，{temper_does}。",
                      "en": "{name}: ★{special}, {special_does}; {temper}, {temper_does}."},
    "you now short": {"zh": "你现在 ♥{hp}/{max}，开场有 {qi} 点气。", "en": "You have ♥{hp}/{max} and start with {qi} energy."},
    "rested short": {"zh": "休息 +{n} 血，现\u2060在\u00a0{hp}/{max}", "en": "Rested +{n} HP, now\u00a0{hp}/{max}"},   # "now" never alone at a line's end
    "rested full short": {"zh": "血是满的 {hp}/{max}", "en": "Full HP {hp}/{max}"},
    "pick short": {"zh": "选一个奖励，这一趟都带着。", "en": "Pick a reward. It lasts this run."},
    "reward mend note short": {"zh": "血 {a} → {b}", "en": "HP {a} → {b}"},
    "reward sharpen note short": {"zh": "攻击打 {b} 点", "en": "strikes deal {b}"},
    "reward toughen note short": {"zh": "血量上限变成 {b}", "en": "max HP becomes {b}"},
    "reward focus note short": {"zh": "开场就有 {b} 点气", "en": "begin fights with {b}"},
    "reward thorns note short": {"zh": "挡住时对方掉 {b} 血", "en": "blocked foes take {b}"},
    "reward leech note short": {"zh": "打中时回 {b} 血", "en": "hits heal you {b}"},
    # under the card, in the box below the stage: its element, then what its temper and special do
    "card say": {"zh": "{element}属性。{temper}：{temper_line}。★{special}：{special_line}。",
                 "en": "{element}. {temper}: {temper_line}. ★{special}: {special_line}."},
    "stop or go short": {"zh": "{odds}你现在 ♥{hp}/{max}，攻击 {atk}。", "en": "{odds} You have ♥{hp}/{max} and strike for {atk}."},
    "on the stage short": {"zh": "「{name}」守在台上了。{out}掉了下去。", "en": "\"{name}\" holds the seat now. {out} is off the ladder."},
    "after a seat": {"zh": "它会一直守着，直到有人打败它。", "en": "It holds the seat until someone beats it."},
    "after a loss": {"zh": "每个词都是一只新怪兽，再试一个吧。", "en": "Every word makes a new creature. Try another one."},
    "you tag": {"zh": "新", "en": "NEW"},
    "tip element": {"zh": "试试{want}属性的词：{examples}。", "en": "Try a {want} word: {examples}."},
    "tip no edge": {"zh": "{want}属性的词打它更狠：{examples}。", "en": "A {want} word hits it harder: {examples}."},
    "tip open": {"zh": "气泡写着攻击时，按防御。", "en": "When the bubble says Strike, press Guard."},
    "tip special": {"zh": "它放【{special}】时按防御。", "en": "When it uses {special}, press Guard."},
    "tip pierce": {"zh": "【{special}】无视防御：抢先打它。", "en": "{special} goes through a guard: hit it first."},
    "tip poison": {"zh": "中了毒：要速战速决。", "en": "Poisoned: end the fight fast."},
    "tip blocked": {"zh": "它防御时别攻击。", "en": "Do not strike when it guards."},
    "tip sudden": {"zh": "擂台会缩小：早点出手。", "en": "The ring shrinks: hit hard early."},
    "title champion": {"zh": "冠军", "en": "CHAMPION"},
    "title untouched": {"zh": "毫发无伤", "en": "UNTOUCHABLE"},
    "title comeback": {"zh": "绝地翻盘", "en": "COMEBACK KID"},
    "title lightning": {"zh": "闪电战", "en": "LIGHTNING"},
    "title underdog": {"zh": "逆风翻盘", "en": "UNDERDOG"},
    "title poisoner": {"zh": "毒师", "en": "POISONER"},
    "title wall": {"zh": "铁壁", "en": "IRON WALL"},
    "title showoff": {"zh": "爱现", "en": "SHOW-OFF"},
    "title reckless": {"zh": "莽夫", "en": "BERSERKER"},
    "title hoarder": {"zh": "守财奴", "en": "HOARDER"},
    "title marathon": {"zh": "马拉松", "en": "MARATHON"},
    "title lucky": {"zh": "天选之子", "en": "LUCKY STAR"},
    "title codebreaker": {"zh": "解密者", "en": "CODEBREAKER"},
    "title pacifist": {"zh": "和平主义者", "en": "PACIFIST"},
    "title enough": {"zh": "见好就收", "en": "WISE ONE"},
    "title went for it": {"zh": "放手一搏", "en": "ALL IN"},
    "title one round": {"zh": "初来乍到", "en": "FIRST STEPS"},
    "why champion": {"zh": "{n} 连胜，坐上了第一名。", "en": "Won {n} fights and took the top seat."},
    "why untouched": {"zh": "赢了 {n} 场，一下都没被打中。", "en": "Won {n} fights and was never hit."},
    "why comeback": {"zh": "只剩 {n} 点血还赢了。", "en": "Won a fight with only {n} HP left."},
    "why lightning": {"zh": "{n} 回合就赢下一场。", "en": "Won a fight in just {n} rounds."},
    "why underdog": {"zh": "属性被克，照样赢了。", "en": "Beat a foe whose element beats yours."},
    "why poisoner": {"zh": "让对手中毒 {n} 次。", "en": "Poisoned a foe {n} times."},
    "why wall": {"zh": "挡下了 {n} 次攻击。", "en": "Blocked {n} strikes."},
    "why showoff": {"zh": "放了 {n} 次大招。", "en": "Used {n} specials."},
    "why reckless": {"zh": "打了 {n} 回合，一次都没防御。", "en": "Fought {n} rounds and never guarded."},
    "why hoarder": {"zh": "蓄力了 {n} 次。", "en": "Charged {n} times."},
    "why marathon": {"zh": "擂台缩小了还在打，共 {n} 回合。", "en": "Fought on as the ring shrank: {n} rounds."},
    "why lucky": {"zh": "孵出了一只闪光怪兽。", "en": "Hatched a shiny creature."},
    "why codebreaker": {"zh": "找到了一个秘密词。", "en": "Found a secret word."},
    "why pacifist": {"zh": "{n} 回合，一次都没出手就输了。", "en": "Lost after {n} rounds without striking once."},
    "why enough": {"zh": "赢了 {n} 场，在领先时停下。", "en": "Won {n} and stopped while ahead."},
    "why went for it": {"zh": "赢了 {n} 场，继续挑战，输了。", "en": "Won {n}, went on, and lost it all."},
    "why one round": {"zh": "输掉了第一场。下次一定行！", "en": "Lost the first fight. Next time!"},
    "hint champion": {"zh": "坐上第一名。", "en": "Take the top seat."},
    "hint untouched": {"zh": "赢一场，一下都别被打中。", "en": "Win a fight without being hit."},
    "hint comeback": {"zh": "只剩 2 点血或更少时赢下一场。", "en": "Win a fight with 2 HP or less."},
    "hint lightning": {"zh": "3 回合内赢下一场。", "en": "Win a fight in 3 rounds or fewer."},
    "hint underdog": {"zh": "打赢一个克你属性的对手。", "en": "Beat a foe whose element beats yours."},
    "hint poisoner": {"zh": "让对手中毒。", "en": "Poison a foe."},
    "hint wall": {"zh": "挡下 4 次攻击。", "en": "Block 4 strikes."},
    "hint showoff": {"zh": "放 3 次大招。", "en": "Use 3 specials."},
    "hint reckless": {"zh": "打 3 回合以上，一次都不防御。", "en": "Fight 3+ rounds and never guard."},
    "hint hoarder": {"zh": "蓄力 6 次。", "en": "Charge 6 times."},
    "hint marathon": {"zh": "打到擂台缩小。", "en": "Fight until the ring shrinks."},
    "hint lucky": {"zh": "孵出一只闪光怪兽。", "en": "Hatch a shiny creature."},
    "hint codebreaker": {"zh": "找到一个秘密词。", "en": "Find a secret word."},
    "hint pacifist": {"zh": "一次都不出手，然后输掉。", "en": "Lose without striking once."},
    "hint enough": {"zh": "赢了以后选择停下。", "en": "Stop while you are ahead."},
    "hint went for it": {"zh": "赢了以后继续挑战，然后输掉。", "en": "Go on after a win, and lose."},
    "hint one round": {"zh": "输掉第一场。", "en": "Lose the first fight."},
    "weather clear": {"zh": "平静", "en": "CLEAR"},
    "weather sunny": {"zh": "烈日", "en": "SUNNY"},
    "weather rainy": {"zh": "下雨", "en": "RAINY"},
    "weather windy": {"zh": "大风", "en": "WINDY"},
    "weather does clear": {"zh": "谁都没有加成", "en": "no boost for anyone"},
    "weather does sunny": {"zh": "火属性攻击 +1", "en": "Fire strikes +1"},
    "weather does rainy": {"zh": "水属性攻击 +1", "en": "Water strikes +1"},
    "weather does windy": {"zh": "草属性攻击 +1", "en": "Grass strikes +1"},
    "weather tag sunny": {"zh": "火 +1", "en": "FIRE +1"},
    "weather tag rainy": {"zh": "水 +1", "en": "WATER +1"},
    "weather tag windy": {"zh": "草 +1", "en": "GRASS +1"},
    "weather line": {"zh": "天气{weather}：{does}。", "en": "Weather {weather}: {does}."},
    "titles found": {"zh": "已获称号 {n}/{of}", "en": "TITLES FOUND {n}/{of}"},
    "title earned": {"zh": "你的称号", "en": "YOUR TITLE"},
    "title new": {"zh": "新!", "en": "NEW!"},
    "title hook": {"zh": "一共有 {of} 个称号。再玩一局，赢下一个！", "en": "{of} titles to find. Play again for another one!"},
    "title hook new": {"zh": "发现新称号！{hook}", "en": "New title found! {hook}"},
    "title locked": {"zh": "???", "en": "???"},
    "titles tab": {"zh": "称号 {n}/{of}", "en": "TITLES {n}/{of}"},
    "creatures tab": {"zh": "怪兽 {n}", "en": "WORDLINGS {n}"},
    "titles say": {"zh": "这台机器上得到过的称号。锁着的会告诉你怎么拿到。", "en": "Every title found on this stand. A locked one says how to earn it."},
    "key tab": {"zh": "TAB", "en": "TAB"},
    "titles head": {"zh": "已获称号 {n}/{of}", "en": "TITLES FOUND {n}/{of}"},

    # ---- why a run was lost
    "why its element": {
        "zh": "它是{its}，正好克你的{mine}，它每一下多打 {n} 点。"
              "下次打一个像「{want}」的词（{examples}）。",
        "en": "It is {its}, which beats your {mine}: every hit did {n} more. "
              "Next time type a word that feels like {want} ({examples}).",
    },
    "why no edge": {
        "zh": "你和它互不相克。打一个像「{want}」的词（{examples}），你每一下能多打 {n} 点。",
        "en": "Neither element had the advantage. A word that feels like {want} "
              "({examples}) would hit {n} harder every time.",
    },
    "why open": {
        "zh": "它攻击的时候你有 {times} 次没防，一共掉了 {lost} 点血。"
              "看到「要攻击」就按防御，还能白赚 1 点气。",
        "en": "{times} of its strikes found you without a guard, for {lost} HP. "
              "When the bubble says STRIKE, press GUARD: it even earns 1 energy.",
    },
    "why special": {
        "zh": "它的绝招【{special}】打掉了你 {lost} 点血。它攒满 3 点气就会放，{advice}。",
        "en": "Its special, {special}, cost you {lost} HP. It comes at 3 energy: {advice}.",
    },
    "advice pierce": {"zh": "穿刺防不住，只能抢在它攒满之前多打它",
                      "en": "no guard stops PIERCE, so hit it before it gets there"},
    "advice guard": {"zh": "看到「要放」就按防御，伤害减半",
                     "en": "guard when you see it coming and it is halved"},
    "why poison": {"zh": "你中了毒，每回合掉 {n} 点血。中毒以后拖得越久越亏，要抢着打。",
                   "en": "You were poisoned, {n} HP a round. Once poisoned, a long "
                         "fight is a lost one: hit fast."},
    "why blocked": {
        "zh": "你有 {times} 次攻击打在它的防御上，白花了气，还送了它 1 点气。"
              "看到「要防御」时，聚气更划算。",
        "en": "{times} of your strikes hit its guard: energy spent, and 1 handed "
              "to it. When the bubble says GUARD, charge instead.",
    },
    "why sudden": {
        "zh": "拖到了第 {round} 回合，擂台开始缩小，每回合双方各掉 {n} 点血，"
              "同时倒下算擂主赢。别拖，趁它聚气的时候打它。",
        "en": "It ran to round {round}, when the ring shrinks and both lose {n} HP "
              "a round, and a tie goes to the champion. Do not wait: hit it while "
              "it charges.",
    },
    "why seat": {"zh": "擂主坐在台上，比挑战者多 {n} 点血。",
                 "en": "A champion on its seat has {n} more HP than a challenger."},

    # ---- on paper
    "paper by model": {"zh": "由这台机器里的模型想出来", "en": "IMAGINED BY THE MODEL IN THIS BOX"},
    "paper by program": {"zh": "模型没回答，程序拼的", "en": "MODEL SILENT. MADE BY PROGRAM"},
    "paper element": {"zh": "属性 {element}（克{beats}）", "en": "{element}  beats {beats}"},
    "paper size": {"zh": "体型 {size}", "en": "SIZE {size}"},
    "paper numbers": {"zh": "血 {hp}  攻 {atk}  开场气 {qi}", "en": "HP {hp}  STRIKE {atk}  ENERGY {qi}"},
    "paper temper": {"zh": "性格 {temper}：{does}", "en": "{temper}: {does}"},
    "paper special": {"zh": "绝招 {special}：{does}", "en": "{special}: {does}"},
    "paper shiny": {"zh": "闪亮：多 {n} 点血", "en": "SHINY: {n} MORE HP"},
    "paper result": {"zh": "结 果", "en": "RESULT"},
    "paper took top": {"zh": "登  顶", "en": "TO THE TOP"},
    "paper took rank": {"zh": "占住了{rank}", "en": "TOOK {rank}"},
    "paper no seat": {"zh": "没有名次", "en": "NO SEAT THIS TIME"},
    "printer trouble": {"zh": "打印机没有回应，这次没有纸条。游戏继续。", "en": "The printer did not answer, so no paper this time. The game goes on."},
    "printer no paper": {"zh": "打印机没纸了，这次没有纸条。游戏继续。", "en": "The printer is out of paper, so no paper this time. The game goes on."},
    "printer ran out": {"zh": "纸用完了，这张没打完。游戏继续。", "en": "The paper ran out part-way, so this sheet is short. The game goes on."},
    "paper so close": {"zh": "差一点点。再孵一个词吧。", "en": "So close. Hatch another word."},
    "paper lost to": {"zh": "输给了{rank}的 {name}", "en": "LOST TO {name}, {rank}"},
    "paper next": {"zh": "你的怪兽留在台上，等下一位来打。",
                   "en": "Your creature is on the stage now. The next visitor has to beat it."},
    "paper out": {"zh": "{name}掉出了擂台。", "en": "{name} is off the ladder."},
    "paper keep": {"zh": "这张纸是你的了。", "en": "This paper is yours to keep."},
    # the board card: a second copy of a seated creature's card, pinned on the stand's ladder board
    "paper pin yours": {"zh": "把你的卡钉到擂台板的{rank}上。", "en": "Pin your card on the board at {rank}."},
    "paper house": {"zh": "驻场擂主", "en": "HOUSE CHAMPION"},
    "paper seated at": {"zh": "{at} 坐上这个位置", "en": "TOOK THE SEAT AT {at}"},
    "paper for the board": {"zh": "钉 到 擂 台 板 上", "en": "FOR THE BOARD"},
}


def name(identifier):
    """The word for one of the rules' identifiers."""
    return NAMES[identifier][language.chosen]


def say(key, **fill):
    """One of the arena's own lines, in the language in force."""
    return SAYS[key][language.chosen].format(**fill)


def credits():
    """The credits line, with the maker's name as this language writes it."""
    return say("credits", maker=MAKER[language.chosen])


def name_of(card):
    """What a creature is called: its word, or the station's name for its own."""
    if card.get("station"):
        return name(card["word"])
    return card["name"].upper()     # as its card shows it, in a sentence too ("LAVA will guard")


def rank(seat):
    return say(f"rank {seat}")


def does(identifier):
    return say(f"{identifier} does")


def for_the_page():
    """The words the page draws without being told, as a dict it can be handed.

    The page is JavaScript and cannot call `say`. Almost everything it shows
    arrives already written, inside the message that asks for it; these are
    the few it has to produce on its own, in the middle of an animation.
    """
    keys = ("float edge", "float blocked", "float bounced", "float pierced",
            "float halved", "float qi", "float poisoned", "float no target",
            "float full", "hp", "poisoned", "you", "champion", "close",
            "back to title", "sound on", "sound off", "other language", "arena",
            "beats", "fight it first", "printing", "leave run", "look at", "waiting", "tab title", "energy",
            "key enter", "key esc", "key back", "key next", "key tab", "key p", "key c")
    words = {key.replace(" ", "_"): say(key) for key in keys}
    words["elements"] = {element: name(element) for element in rules.ELEMENTS}
    words["ranks"] = [rank(seat) for seat in range(3)]
    words["language"] = language.chosen
    words["menu"] = {key.replace(" ", "_"): say(key) for key in (
        "settings", "music", "effects", "on", "off", "language row", "english", "chinese", "on the title",
        "how to play row", "full screen row", "collection", "show", "back to title", "leave run", "yes", "no", "go", "close")}
    words["menu"]["foot"] = credits()   # the maker, and nothing else: no version number anywhere a player looks
    words["help"] = help_card()
    words["tips"] = explained()
    return words


def explained():
    """Tap to explain: for every chip, icon and number on a plate or a card, its name and one line, in the player's
    language. The page shows them in a bubble; it writes none of them itself."""
    return {
        "temper": {t: [name(t), does(t)] for t in rules.TEMPERS},
        "special": {sp: [name(sp), does(sp)] for sp in rules.SPECIALS},
        "element": {e: [name(e), say("explain element", a=name(e), b=name(rules.BEATS[e]), n=rules.EDGE)] for e in rules.ELEMENTS},
        "poisoned": [say("poisoned"), say("explain poisoned", n=rules.VENOM)],
        "energy": [say("energy"), say("explain energy", max=rules.MAX_QI)],
        "weather": {w: [say(f"weather {w}"), say(f"weather does {w}")] for w in rules.WEATHERS},
        "wheel": [say("explain wheel head"), say("explain wheel", n=rules.EDGE)],
        "ladder": [say("explain ladder head"), say("explain ladder")],
        "hp": [say("stat hp"), say("explain hp")],
        "atk": [say("stat strike"), say("explain atk")],
        "qi": [say("energy"), say("explain qi")],
    }


def help_card():
    """The help card, every word written: the wheel, the four moves, the keys, the numbers on a card; the tempers;
    the specials; and a fourth page for what a first fight never explains (weather, shiny, secret, titles).

    The moves' lines are the ones under the buttons in a fight, so the two never disagree.
    """
    wheel, element = [], "fire"
    for _ in range(4):
        wheel.append(element)
        element = rules.BEATS[element]
    return {
        "title": say("how to play row"),
        "elements": say("help elements"), "wheel": wheel, "beats": say("beats"),
        # the wheel written out: each element, the word, the one it beats
        "chain": [[a, name(a), b, name(b)] for a, b in zip(wheel, wheel[1:])],
        "edge": say("help edge", n=rules.EDGE),
        "moves": say("help moves"),
        "actions": [[act, name(act), say(note)] for act, note in (
            ("charge", "note charge"), ("guard", "note guard"), ("strike", "note strike"), ("special", "needs 3"))],
        "controls": say("help controls"),
        "keys": [["1-4", say("ctl choose")], [say("key enter"), say("ctl confirm")], [say("key esc"), say("ctl skip")],
                 ["C", say("ctl collection")], ["P", say("ctl reprint")], ["?", say("ctl help")], ["F", say("ctl full screen")], ["!", say("ctl back to title")]],
        "close": say("close"),
        # two more pages: each temper and each special in one line, the lines the game already uses for them
        "legend": [["hp", say("legend hp")], ["atk", say("legend atk")], ["qi", say("legend qi")]],
        "tabs": [say("how to play row"), say("help tempers"), say("help specials"), say("help more")],
        "tempers": [[t, name(t), does(t) + (say("sly hides") if t == "sly" else "")] for t in rules.TEMPERS],
        "more": [["card", say("help card"), plain(SPLIT.join(text for _, text in [["hp", say("legend hp")], ["atk", say("legend atk")], ["qi", say("legend qi")]]))],
                 ["sunny", say("help weather"), say("help weather does")],
                 ["shiny", say("help shiny"), say("help shiny does", odds=rules.SHINY_ODDS, n=rules.SHINY_HP)],
                 ["secret", say("help secret"), say("help secret does")],
                 ["titles", say("help titles"), say("help titles does")]],
        "specials": [[sp, name(sp), does(sp)] for sp in rules.SPECIALS],
        "page_keys": [say("key back"), say("key next")],
    }


# ------------------------------------------------------------ before a round

def intent(me, foe, theirs):
    """What the champion is about to do: a few words for the bubble over its
    head, and a sentence for the line under the stage."""
    its, who = rules.hit(foe, me), name_of(foe.card)
    if theirs == "strike":
        return say("will strike", n=its), say("will strike long", name=who, n=its)
    if theirs == "charge":
        return say("will charge"), say("will charge long", name=who)
    if theirs == "guard":
        return say("will guard"), say("will guard long", name=who)
    special = foe.card["special"]
    return (say("will special", special=name(special)),
            say("will special long", name=who, special=name(special), does=does(special)))


# Parts of one line that the screen sets apart (a rank and a role as two tags, a label and its time) are joined by
# SPLIT, which is never shown: the page splits on it, and plain() writes the parts as a sentence for the terminal.
SPLIT = "|"


def plain(text):
    return str(text).replace(SPLIT, "，" if language.chosen == "zh" else ", ")


def then(*sentences):
    """Sentences one after another in the box, each ending with its own mark: a space between them in English,
    nothing in Chinese."""
    return ("" if language.chosen == "zh" else " ").join(part for part in sentences if part)


def note(act):
    return say(f"note {act}")


def button_note(me, act):
    """Under each button: the rule of that move, the same whatever the foe intends.

    The foe's move is already on the screen; what pressing a button does against
    it is for the player to work out, from the rules the help card teaches.
    """
    if act == "special":
        return say(f"go {me.card['special']}")
    return note(act)


# -------------------------------------------------------------- after a round

def lines_for(step):
    """The lines a step of a round is told in. The first is the step itself."""
    who = name_of(step["who"].card)
    kind = step["kind"]
    if kind == "charge":
        return [say("did charge", name=who)]
    if kind == "guard":
        return [say("did guard", name=who)]
    if kind == "poison":
        return [say("poison ticks", name=who, n=step["dmg"])]
    if kind == "strike":
        other = step["foe"]
        if step.get("blocked"):
            out = [say("strike blocked", name=who)]
            if step["gain"]:
                out.append(say("gained qi", name=name_of(other.card)))
            if step["back"]:
                out.append(say("recoiled", name=name_of(other.card), n=step["back"]))
            return out
        if step.get("reflected"):
            return [say("strike reflected", name=who, n=step["dmg"])]
        out = [say("did strike", name=who, n=step["dmg"])]
        if step.get("heal"):
            out.append(say("leeched", name=who, n=step["heal"]))
        return out
    special = name(step["special"])
    if step["special"] == "heal":
        if step["heal"]:
            return [say("did heal", name=who, special=special, n=step["heal"])]
        return [say("heal wasted", name=who, special=special)]
    if step["special"] == "mirror":
        return [say("mirror wasted" if step["wasted"] else "did mirror", name=who, special=special)]
    if step["special"] == "venom":
        if step["mirrored"]:
            return [say("venom mirrored", name=who, special=special)]
        return [say("did venom", name=who, special=special,
                    victim=name_of(step["poison"].card))]
    out = [say("special mirrored" if step["mirrored"] else "did special",
               name=who, special=special, n=step["dmg"])]
    if step["heal"]:
        out.append(say("drained", name=who, n=step["heal"]))
    return out


def explain(me, foe, tally):
    """Why a run was lost, as the things the player could do differently.

    A loss with no reason attached was the first complaint anybody made about
    this game. Every line here is counted from the fight that was just lost.
    """
    out, mine, its = [], me.card["element"], foe.card["element"]
    want = rules.counter_of(its)
    if rules.edge(foe, me):
        out.append(say("why its element", its=name(its), mine=name(mine), n=rules.EDGE,
                       want=name(want), examples=say(f"examples {want}")))
    elif not rules.edge(me, foe):
        out.append(say("why no edge", want=name(want), n=rules.EDGE,
                       examples=say(f"examples {want}")))
    if tally["hits"]:
        out.append(say("why open", times=tally["hits"], lost=tally["lost"]))
    if tally["big"]:
        special = foe.card["special"]
        out.append(say("why special", special=name(special), lost=tally["big"],
                       advice=say("advice pierce" if special == "pierce" else "advice guard")))
    if tally["poisoned"]:
        out.append(say("why poison", n=rules.VENOM))
    if tally["wasted"]:
        out.append(say("why blocked", times=tally["wasted"]))
    if tally["sudden"]:
        out.append(say("why sudden", round=rules.SUDDEN, n=rules.SQUEEZE))
    if foe.seat_hp:
        out.append(say("why seat", n=foe.seat_hp))
    return out


def tips(me, foe, tally):
    """The two things that matter most about a lost run, each one
    short line with the picture that leads it: what beats what, or an icon."""
    out, mine, its = [], me.card["element"], foe.card["element"]
    want = rules.counter_of(its)
    if rules.edge(foe, me):
        out.append({"beats": [its, mine], "text": say("tip element", want=name(want), examples=say(f"examples {want}"))})
    elif not rules.edge(me, foe):
        out.append({"beats": [want, its], "text": say("tip no edge", want=name(want), examples=say(f"examples {want}"))})
    if tally["hits"]:
        out.append({"icon": "guard", "text": say("tip open")})
    if tally["big"]:
        special = foe.card["special"]
        out.append({"icon": "special", "text": say("tip pierce" if special == "pierce" else "tip special", special=name(special))})
    if tally["poisoned"]:
        out.append({"icon": "heart", "text": say("tip poison")})
    if tally["wasted"]:
        out.append({"icon": "strike", "text": say("tip blocked")})
    if tally["sudden"]:
        out.append({"icon": "charge", "text": say("tip sudden")})
    return out[:2]
