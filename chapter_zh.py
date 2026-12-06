"""Chapter 01 in Chinese. The prose only -- see the note on what is not here.

`language.py` holds the furniture: the panel's labels, the box a question is
typed into, what comes back when a key is not on the menu. This file holds the
chapter, which is the long half, and it is a table rather than a program on
purpose: adding a third language is another file of the same shape and no code
at all.

**What is not translated, and why.**

*The station's own documents.* All ten `record` papers -- the gate slip, the
junction sheet, the manifest, the witness slip -- stay in English, and so does
the FOUND receipt for the glass key. This is not an unfinished job. The
station is a machine that prints English forms, and the chapter's central act
is laying two of its sheets side by side and seeing which single line differs.
Those sheets are three columns packed into 32 columns; a Chinese line on this
printer is 16 characters rather than 32, because a glyph is 24 dots against
ASCII's 12, and that layout does not survive the halving. Translating them
means redesigning them, which is a different piece of work from this one.

*Signs.* Anything the station has physically printed or screwed to a wall is
left as it printed it: the tag by the glass gate, the notice on the main exit,
the line over the keypad, the terminal's own screen text. The narrator speaks
Chinese; the station does not.

*Tokens.* `BAY 1`, `BAY 2`, `BAY 3`, `ITEM 016`, `ITEM 017` and every time on
the clock stay as they are wherever they appear, including inside a Chinese
sentence. They are the evidence the puzzle is built out of, and a bay number
that reads one way in the prose and another on the sheet is a puzzle with its
answer taken out.

The register follows the English: short sentences, flat, present tense,
nothing exclaimed. Lines are written as whole sentences rather than broken by
hand -- `receipts.wrap` folds them to the paper, and since 2026-12-06 it folds
Chinese by counting columns. A blank string is a blank line, and the leading
spaces on an indented line are kept.
"""

# Place names the station paints on its own doors keep the station's spelling,
# for the same reason the tokens do: the title of a receipt is how a player
# finds it again in the pile on the table.
TITLES = {
    "shelter_01": "失联的信号",
    "shelter_02": "长椅底下",
    "gate_01": "THE GLASS GATE",
    "gate_02": "穿过那道门",
    "desk_01": "红灯底下",
    "desk_02": "见证终端",
    "reprint_01": "重印台",
    "signed_01": "你签了字",
    "disputed_01": "已取消",
    "release_empty": "BAY 2",
    "release_01": "BAY 2",
    "walk_01": "服务通道",
    "ending_together": "外面",
    "ending_alone": "你走了出去",
    "ending_filed": "交班",
    "exit_01": "THE MAIN EXIT",
    "junction_01": "THE JUNCTION",
    "bay1_01": "BAY 1",
    "bay3_01": "BAY 3",
    "bay2_01": "BAY 2",
    "bay2_02": "隔着栅栏",
}

TEXT = {
    "shelter_01": [
        "下了一整夜的雨，现在停了。",
        "",
        "你旁边的睡袋是空的，而且凉了。出口那里有湿脚印，"
        "其中一道在身后拖出一条细线。",
        "",
        "杯子底下压着一张纸。",
    ],
    "shelter_02": [
        "干袜子，叠好的。在它们后面，被推到贴着墙的位置，"
        "非得找才看得见：一把玻璃切出来的钥匙。",
        "",
        "它是一个三角形。",
    ],
    "gate_01": [
        "红灯在门后面闪，而这道门没有把手。只有一个小小的三角形开口。",
        "",
        "旁边挂着一个牌子：",
        "SPARE KEY: SHELTER BENCH.",
        "",
        "门的另一边，有个很重的东西翻了过去，然后一直转下去。",
    ],
    "gate_02": [
        "门荡开，在你身后一直开着。",
        "",
        "墙里嵌着一枚硬币大小的镜头。你走过时它闪了一下，"
        "然后继续看着往下的那条路。",
        "",
        "下面，通道分岔的地方，有东西开始打印。",
    ],
    "desk_01": [
        "一台终端，顶上那盏红灯在转。",
        "",
        "没有人让它印，它自己在印。",
        "",
        "从这里有楼梯往下。正门在你右手边，顺着墙走。",
    ],
    "desk_02": [
        "光标从你到这里起就没有动过。",
        "",
        "车站的计划写着：016 今晚从正门离站。没有任何一道门动过。"
        "在有人为它签字之前，这件事不算发生过——"
        "而这栋楼里另一个人只有你。",
        "",
        "CONFIRM 016 HAS LEFT:",
        "你的出路打开，而每一道服务门就此关死。016 在它后面的那道门，"
        "也是其中之一。",
        "",
        "这个车站里，没有见证就没有东西会变。",
    ],
    "reprint_01": [
        "一个投币口，一个出票槽，和一行字：",
        "",
        "   ONE COIN, ONE COPY.",
        "",
        "车站存档过的任何一张纸，它都能再印一次。",
    ],
    "signed_01": [
        "下面某个地方，一道门落了下来。声音过了一会儿才到。",
        "",
        "正门开着。这个车站里开着的只剩下它。",
    ],
    "disputed_01": [
        "终端印了一段，停住，又印了一段。",
        "",
        "在你下面，有一道门松开了。在你身后，正门卷了下来。",
        "",
        "现在这个车站只剩一条出路，而那条路没有人下去过。",
    ],
    "release_empty": [
        "门升起来了。没有人在托着它，因为没有人被告知要去托。",
        "",
        "你还在往前走，它就又落了下去。",
        "",
        "016 在它另一边，念着你的编号。",
    ],
    "release_01": [
        "门升起一个手掌的宽度，016 在下面撑着。",
        "",
        "黄色的绑带横着塞进去，吃住了重量。",
        "",
        "他们比你慢。那只鞋的鞋底还是开的。",
    ],
    "walk_01": [
        "今晚没有人下来过。灯一段一段亮起来，刚好在你前面，"
        "又在你身后一段一段灭掉。",
        "",
        "016 说，车站印出了一个编号，他们就照着它走。"
        "他们说这话的语气，像在说一件很蠢的事。",
        "",
        "尽头有一道门。",
    ],
    "ending_together": [
        "门通向湿草地，和车站的背面。",
        "",
        "016 在台阶上坐下来，解开你的绑带，还给你。",
        "",
        "你身后，很里面的地方有什么东西合上了，车站安静了下来。",
        "",
        "   本班结束",
    ],
    "ending_alone": [
        "正门又宽又敞，走出去是九步。",
        "",
        "森林还在你离开它的地方。",
        "",
        "一行脚印穿过湿地往外去。你的。",
        "",
        "外面没有任何东西在身后拖出一条细线。",
        "",
        "你身后，车站把它的文书做完。",
        "",
        "   本班结束",
    ],
    "ending_filed": [
        "铃在你上面某处响了一下。",
        "",
        "车站里每一道门同时动了，而且动的方向都一样。然后就什么都不动了。",
        "",
        "你身后某个地方，打印机开始工作，而且印了很久。",
        "",
        "   本班结束",
    ],
    "exit_01": [
        "一道很宽的门，关着，另一边是森林，这一边没有把手。",
        "",
        "门框上拧着一张印出来的告示：",
        "",
        "   SERVICE DOORS LOCK",
        "   AT THE HANDOVER",
        "",
        "这道门自己记着一本日志。",
    ],
    "junction_01": [
        "通道在分岔的地方开阔起来，三道门对着你，每一道上面都刷着一个编号。",
        "",
        "BAY 1。BAY 2。BAY 3。",
        "",
        "三道都关着。你一道也没有进去过。",
        "",
        "一个键盘，上面一行字：",
        "OPEN WHICH?",
        "",
        "键的下面，小一号的字：",
        "CORRECTIONS NEED A WITNESS.",
        "",
        "下方的出票槽里挂着一张纸，已经印好了。",
    ],
    "bay1_01": [
        "一间储藏室。一箱一箱的收据纸，大部分是空的。",
        "",
        "墙上贴着一张纸，列着车站里每一道门，和它什么时候开。",
        "",
        "它是在今晚的任何事情发生之前印的。",
        "",
        "底下还别着一张更旧的。",
    ],
    "bay3_01": [
        "带动正门的那组齿轮还在转，没有东西要它运。",
        "",
        "今晚没有人从这里走过。灰尘说了。",
    ],
    "bay2_01": [
        "一道栅栏横在通道上，后面站着 016。",
        "",
        "「我的字条你拿到了吗？」",
        "",
        "你那条黄色绑带压在门底下，扁了。它没拦住门落下来。",
    ],
    "bay2_02": [
        "「它念出一个编号、一道门、一个时间。我以为它在告诉我出去的路。」",
        "",
        "他们没有在看栅栏。他们在看栅栏底下那条绑带。",
    ],
}

# Keyed by the scene and the position of the variant in its own `text_if`,
# because what picks a variant is a condition rather than a name.
TEXT_IF = {
    ("desk_02", 0): [
        "光标从你到这里起就没有动过。",
        "",
        "PLAN CANCELLED. 这块屏幕上已经没有东西在等一个见证人了。",
        "",
        "RELEASE THE SERVICE DOOR:",
        "它会撑住一下，不会更久。另一边得有人在下面托着，"
        "否则它就落在一条空通道上。",
    ],
    ("desk_02", 1): [
        "光标从你到这里起就没有动过。",
        "",
        "PLAN CANCELLED. 这块屏幕上已经没有东西在等一个见证人了。",
        "",
        "这个车站里还开着的东西，都在这一层下面。下面那个岔口列着所有的门。"
        "你还没有下去读过它。",
    ],
    ("desk_02", 2): [
        "光标从你到这里起就没有动过。",
        "",
        "车站的计划写着：016 今晚从正门离站。没有任何一道门动过。"
        "在有人为它签字之前，这件事不算发生过——"
        "而这栋楼里另一个人只有你。",
        "",
        "CONFIRM 016 HAS LEFT:",
        "你的出路打开，而每一道服务门就此关死。016 在它后面的那道门，"
        "也是其中之一。",
        "",
        "DISPUTE THE RECORD:",
        "这次离站被取消。你自己的出路写在同一张纸上，所以它跟着一起作废，"
        "剩下的只有那条没有人下去过的。",
        "",
        "这个车站里，没有见证就没有东西会变。",
    ],
    ("ending_filed", 0): [
        "铃在你上面响了一下。",
        "",
        "016 挽着你的手臂。车站里每一道门同时动了，而且动的方向都一样。",
        "",
        "然后打印机开始工作，在你们两个身后某个地方，而且印了很久。",
        "",
        "   本班结束",
    ],
}

# What the player can do. These are the panel's, not the paper's -- the
# receipt has carried no menu since 2026-12-02 -- so they are read on the
# screen and nowhere else. Keyed by the English, which is the label itself:
# the same words mean the same thing in every scene that uses them.
LABELS = {
    "READ THE PAPER": "读那张纸",
    "SEARCH THE SHELTER": "翻一翻这个棚子",
    "FOLLOW THE FOOTPRINTS": "顺着脚印走",
    "TAKE THE KEY": "拿走钥匙",
    "TAKE ANOTHER COPY (1 COIN)": "再要一份（1 枚硬币）",
    "BACK TO THE CUP": "回到杯子那里",
    "USE THE GLASS KEY": "用那把玻璃钥匙",
    "TRY THE OPENING": "试试那个开口",
    "GO BACK TO THE SHELTER": "回棚子去",
    "TEAR OFF THE SLIP": "撕下那张小票",
    "GO ON TO THE RED LIGHT": "继续往红灯那边走",
    "TEAR OFF WHAT IT PRINTED": "撕下它印出来的东西",
    "GO TO THE MAIN EXIT": "去正门",
    "GO DOWN TO THE JUNCTION": "下去到岔口",
    "STEP UP TO THE TERMINAL": "走到终端前面",
    "REPRINT SOMETHING (1 COIN)": "重印一张（1 枚硬币）",
    "BACK UP TO THE GLASS GATE": "回到 THE GLASS GATE",
    "SIGN IT: 016 HAS LEFT": "签字：016 已经离站",
    "DISPUTE IT": "提出异议",
    "RELEASE THE SERVICE DOOR": "放开那道服务门",
    "GO DOWN AND FIND 016": "下去找 016",
    "GO BACK": "回去",
    "TAKE THE WITNESS SLIP": "拿走见证单",
    "TAKE IT BACK": "把它拿回来",
    "WALK OUT": "走出去",
    "TAKE THE CANCELLED PLAN": "拿走那份作废的计划",
    "GO DOWN FOR 016": "下去接 016",
    "TELL THEM THE PLAN": "把计划告诉他们",
    "GO, BOTH OF YOU": "你们两个一起走",
    "OPEN IT": "把它打开",
    "TAKE THE LOG": "拿走那本日志",
    "GO BACK TO THE RED LIGHT": "回红灯那里",
    "TEAR OFF THE SHEET": "撕下那张纸",
    "TYPE A BAY NUMBER": "输入一个 BAY 编号",
    "GO BACK UP TO THE RED LIGHT": "上去回到红灯那里",
    "TELL THE JUNCTION WHICH ORDER HAPPENED": "告诉岔口哪一条指令发生过",
    "TAKE THE SCHEDULE": "拿走那张时刻表",
    "TAKE THE OLD ONE": "拿走更旧的那张",
    "BACK TO THE JUNCTION": "回到岔口",
    "ASK THE DOOR WHAT HAPPENED": "问这道门发生过什么",
    "TELL THEM YOU WILL BE BACK": "告诉他们你会回来",
    "ASK WHY THEY CAME DOWN HERE": "问他们为什么下到这里来",
    "GO BACK UP": "上去",
}

# The box a chapter question is typed into. The panel's own boxes are in
# `language.py`; this one is the junction's, and it belongs to the chapter.
PROMPTS = {
    "OPEN WHICH BAY": "打开哪一个 BAY",
}
HINTS = {
    "bay 1, bay 2 or bay 3": "bay 1、bay 2 或 bay 3",
}

# The one piece of paper in the chapter a person wrote. Everything else on the
# table was printed by the station, and the station prints English -- which is
# the whole reason this sheet is worth translating and those are not.
PAPERS = {
    "note_016": {
        "name": "016 的字条",
        "lines": [
            "你终于睡着了。",
            "干袜子给你留下了。",
            "",
            "我去看看那盏红灯。",
            "你醒了就到那里找我。",
            "",
            "你的绑带还绑着我的鞋，",
            "没散。",
        ],
        "signature": "016",
    },
}
