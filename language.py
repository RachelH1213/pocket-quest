"""What the game says in its own voice, in each language it has.

Not the story. The chapter's prose, its menus and the station's own paperwork
are in `pocketquest.py` and `records.py`, and they are English. What is here
is the furniture: the panel's labels, the box a question is typed into, and
what comes back when a key is not on the menu. A player picks a language on
the title screen and this is what changes.

**Why furniture first.** The translation is the long half and the plumbing is
the short one, and the plumbing is what makes the translation data entry
instead of a second program. Every string the game speaks in its own voice is
behind `say` now, with both languages present and a test that says so, so
adding a third language -- or the chapter itself -- is adding rows.

**What a Chinese player sees until the chapter is translated.** Their panel,
their prompts and their refusals in Chinese, and the paper in English. The
title screen says that outright rather than letting them find out, which is
what a language setting that is not finished has to do. There is a reading
where this is not a half-measure at all and is the right end state -- the
station is a machine that prints English, and the panel is the only thing in
the room talking *to* the player -- and it is written up as an open question
in `docs/PROJECT.md` rather than decided here.

Keys are lower case English phrases rather than names like `MSG_NAME_PROMPT`.
They are read in the file that uses them, next to the thing they label, and a
key that reads as the sentence it stands for cannot be wired to the wrong
place quietly.
"""

import os

# The order is the order the title screen offers them in, so English first:
# the chapter is written in it and the paper is printed in it.
LANGUAGES = ("en", "zh")

NAMES = {"en": "ENGLISH", "zh": "中文"}

# What `say` answers with until somebody chooses. `POCKETQUEST_LANGUAGE` is
# for development and for a stand that should come up in one language without
# anybody choosing; the title screen overrides it, because a visitor's own
# choice outranks a setting made the night before.
chosen = (
    os.environ.get("POCKETQUEST_LANGUAGE")
    if os.environ.get("POCKETQUEST_LANGUAGE") in LANGUAGES
    else "en"
)


def choose(code):
    """Pick a language for everything after this. Unknown codes change nothing."""
    global chosen
    if code in LANGUAGES:
        chosen = code
    return chosen


def say(key, **fill):
    """One of the game's own lines, in the language in force.

    `fill` is interpolated, so a line can carry a name or a list of letters
    without this file knowing which. A missing key is a programming mistake
    and raises: a panel label that silently became the string `'coins'` is
    worse than a stack trace in a test run.

    A few of these are several lines -- a paragraph wraps differently in each
    language, so where it breaks belongs with the words and not with the
    layout. Those come back as a list, formatted line by line.
    """
    said = SAYS[key][chosen]
    if isinstance(said, list):
        return [line.format(**fill) for line in said]
    return said.format(**fill)


# ------------------------------------------------------- the chapter's words
#
# The table above is the furniture: the panel's labels, the box a question is
# typed into, the refusals. The chapter's own prose is the long half and lives
# beside the chapter, one file per language, because 5,400 characters of it in
# here would bury the twelve lines of furniture it sits next to.
CHAPTERS = {"zh": "chapter_zh"}


def of_the_chapter(table, key, written):
    """The chapter's own words, in the language that was picked.

    `written` is what the author wrote, in English, and is what comes back
    when there is no translation. A missing line is then an English line on a
    Chinese receipt, which is wrong and is not a crash in front of anybody; a
    test holds every id in both files, so the gap is found here rather than
    there.
    """
    where = CHAPTERS.get(chosen)
    if where is None:
        return written
    import importlib

    return getattr(importlib.import_module(where), table).get(key, written)


def for_the_page():
    """The words the browser screen draws, as a dict it can be handed.

    The page is JavaScript and cannot call `say`, so the labels travel with
    the state. Keys are the page's own field names rather than these keys,
    because the page is the thing reading them.
    """
    return {
        "pocketQuest": say("pocket quest"),
        "player": say("player"),
        "coins": say("coins"),
        "papers": say("papers"),
        "youAreIn": say("you are in"),
        "youWantTo": say("you want to"),
        "printing": say("printing now"),
        "paper": say("paper out of the slot"),
        "leaveIt": say("leave it button"),
        "notRunning": say("not running"),
    }


# ------------------------------------------------------------------ the panel

SAYS = {
    # The header, and the three lines under the map. `player`, `coins` and
    # `papers` are column labels and are kept short in both: they share 44
    # columns with the number beside them.
    "pocket quest": {"en": "POCKET QUEST", "zh": "口袋任务"},
    "player": {"en": "PLAYER", "zh": "玩家"},
    "coins": {"en": "COINS", "zh": "硬币"},
    "papers": {"en": "PAPERS", "zh": "纸"},
    "you are in": {"en": "YOU ARE IN", "zh": "你在"},
    "you want to": {"en": "YOU WANT TO", "zh": "你要"},

    # ------------------------------------------------------------ the opening
    "the lost signal": {"en": "THE LOST SIGNAL", "zh": "失联的信号"},
    "what this is": {
        "en": [
            "A STATION THAT PRINTS WHAT IT",
            "THINKS HAPPENED. ONE SHIFT,",
            "AND ABOUT TWENTY MINUTES.",
            "",
            "THE STORY COMES OUT OF THE",
            "PRINTER. THIS SCREEN IS THE",
            "PANEL BESIDE IT.",
        ],
        "zh": [
            "一个把它以为发生过的事",
            "打印出来的车站。一个班，",
            "大约二十分钟。",
            "",
            "故事从打印机里出来。",
            "这屏幕只是旁边的面板。",
        ],
    },
    # The one line in here that is the same in both, on purpose: it is read
    # before anybody has picked, so it has to be legible to a reader of either.
    "pick a language": {"en": "LANGUAGE / 语言", "zh": "LANGUAGE / 语言"},
    # Said in Chinese only, and said on the title screen rather than left to
    # be found out at the printer. It used to say the paper was still English,
    # which was true until 2026-12-06 and is now true of half the paper: the
    # story is translated and the station's own forms are not, on purpose --
    # see the top of `chapter_zh.py`. Saying which half is the whole point of
    # saying anything here at all.
    "paper is english for now": {
        "en": "",
        "zh": "（故事是中文的；车站印出来的单据是英文的。）",
    },
    "begin": {"en": "BEGIN", "zh": "开始"},

    # The first paper of every run, and the one the chapter does not write:
    # it is the game telling the player how to read the rest, which is this
    # file's business rather than `chapter_zh.py`'s. It can be translated at
    # all only because it is printed after the language has been picked --
    # the card before it, `receipts.screen_card`, goes out of `play` before
    # anybody has chosen, and stays English for that reason and not another.
    "a card from the printer": {
        "en": "A CARD, FROM THE PRINTER",
        "zh": "打印机给你的一张卡",
    },
    "pocket quest card": {"en": "POCKET QUEST", "zh": "口袋任务"},
    "what the card says": {
        "en": [
            "THE STORY PRINTS HERE.",
            "",
            "THE SCREEN IS A MAP, A CLOCK,",
            "AND WHAT YOU CAN DO. NOTHING",
            "ELSE HAPPENS ON IT.",
            "",
            "YOU CAME IN LOOKING FOR 016.",
            "FIND THEM.",
            "",
            "TAKE EVERY PIECE OF PAPER.",
            "READ IT BEFORE YOU CHOOSE.",
        ],
        "zh": [
            "故事从这里印出来。",
            "",
            "屏幕是地图、时钟，和你能做",
            "什么。别的事都不在上面发生。",
            "",
            "你是进来找 016 的。",
            "把他们找到。",
            "",
            "每一张纸都收好。",
            "做选择之前先读它。",
        ],
    },

    # ----------------------------------------------------------- the questions
    "i have it": {"en": "I HAVE IT", "zh": "拿到了"},
    "your name": {"en": "YOUR NAME", "zh": "你的名字"},
    "that is right": {"en": "{name} is right", "zh": "{name} 没错"},
    "type it again": {"en": "type it again", "zh": "重新输入"},
    "leave it": {
        "en": "enter on its own to leave it",
        "zh": "直接回车就是不填",
    },
    "printing": {"en": ">> PRINTING: {what}", "zh": ">> 正在打印：{what}"},
    # The wait with no length to it. `printing` knows how many seconds the
    # paper takes; the narrator writing a scene is eight seconds on the Pi and
    # has been twenty-four, and nothing can say which in advance. Said in the
    # station's own voice because it is true of the station: this is the one
    # page it composes rather than prints from stock.
    "the station is writing": {
        "en": "THE STATION IS WRITING THIS ONE ITSELF",
        "zh": "本站正在自己撰写这一页",
    },
    "start again": {"en": "START AGAIN", "zh": "再来一局"},
    "stop": {"en": "STOP", "zh": "结束"},

    # The page draws these; the terminal has its own wording for the same
    # things. `web.Browser.show` sends them as state, because the page is
    # JavaScript and cannot call into this file.
    "printing now": {"en": "PRINTING", "zh": "\u6b63\u5728\u6253\u5370"},
    "paper out of the slot": {"en": "PAPER", "zh": "\u7eb8"},
    "leave it button": {"en": "LEAVE IT", "zh": "\u4e0d\u586b"},
    "not running": {
        "en": "the game is not running.",
        "zh": "\u6e38\u620f\u6ca1\u6709\u5728\u8fd0\u884c\u3002",
    },

    # ------------------------------------------------------------ the refusals
    #
    # Every refusal says something. A key that was not on the menu used to be
    # swallowed in silence, which is indistinguishable from the game having
    # frozen -- see `hardware.Keyboard.wait_for_choice`.
    "a letter": {"en": "a letter: {letters}.", "zh": "按一个字母：{letters}。"},
    "not a word": {
        "en": "a letter here, not a word.",
        "zh": "这里按一个字母，不是一个词。",
    },
    "no such letter": {
        "en": "no {typed} here. {letters}.",
        "zh": "这里没有 {typed}。{letters}。",
    },
    "already took that": {
        "en": "you already took that one.",
        "zh": "这张你已经拿过了。",
    },
    "already did that": {"en": "you already did.", "zh": "你已经做过了。"},
    "they know to wait": {
        "en": "said. they know to wait.",
        "zh": "说了。他们知道要等。",
    },
    "no coins left": {"en": "no coins left.", "zh": "没有硬币了。"},
    "left it": {"en": "left it.", "zh": "没填。"},
    "does not know that": {
        "en": "the station does not know that one.",
        "zh": "车站不认识这个。",
    },
    "out of paper": {"en": 'THE PRINTER IS OUT OF PAPER', "zh": "\u6253\u5370\u673a\u6ca1\u7eb8\u4e86"},
    # The roll ending part-way through a sheet, which is a different thing to
    # say: there is paper in the player's hand, and it is no use to them.
    "half a sheet": {
        "en": "HALF A SHEET — IT WILL PRINT AGAIN",
        "zh": "这张只印了一半，会重新印一次",
    },
    "there is paper now": {"en": 'THERE IS PAPER IN IT NOW', "zh": "\u7eb8\u5df2\u7ecf\u88c5\u597d\u4e86"},
    "somebody": {"en": 'SOMEBODY', "zh": "\u67d0\u4eba"},
    "not that code": {"en": 'not that code.', "zh": "\u4e0d\u662f\u8fd9\u4e2a\u7f16\u7801\u3002"},
    "does not have that": {
        "en": "the station does not have that.",
        "zh": "车站没有这个。",
    },
}
