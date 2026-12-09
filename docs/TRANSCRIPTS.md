# Transcripts: how the model was directed

The course asks for a record of *how* the model was directed: the prompts, the
corrections and the dead ends. This page is that record for the key moments of
the project.

**What this is.** Every quotation below is something I typed (or dictated) to
Claude in Claude Code, copied from the session logs, with the date it was
said. Most are in Chinese, which is how I work; an English version follows
each. A few obvious dictation slips in names are corrected; nothing else is changed. Under each one is what
happened next and the commit where it landed.

**What this is not.** The raw session logs are not published. They run to
several hundred megabytes, and they contain things that must not be public: a
home WiFi password, network addresses, and other people's names. The logs are
kept on my machine and I can show any part of them in person.

## 1. Starting from the syllabus

> **16 September 2026.** "read the syllabus and tell me 我的project可以做什么
> 我已经买了raspberry pi 5 4gb"
>
> *Read the syllabus and tell me what my project could be. I have already
> bought a Raspberry Pi 5, 4 GB.*

The first session was a conversation about ideas, not code. On 30 September I
pasted in a description of Pocket Quest, an adventure printed on receipts, and
the repository was created. First commit: `5794140`.

## 2. The printer, on the desk

> **6 October 2026.** "打印机到了" … "先不管明天讲什么 我打印机已经接到电脑了
> 为什么找不到" … "打出来了"
>
> *The printer has arrived. … Never mind tomorrow's pitch, the printer is
> plugged into my computer, why can't it be found? … It printed.*

This is what working on hardware with a model looks like: short reports of
what is in front of me, and the model working out what to try. The printer
could not be found because its bulk OUT endpoint is `0x03`, not the `0x01`
the library assumes. That afternoon is why `hardware.py` exists.

## 3. Dropping the arcade buttons

> **11 November 2026.** "我在想要不要保留街机按钮 因为目前只有两个
> 但是如果要输入key怎么办 我在想可以不可以改成用电脑键盘
> 然后屏幕上出现必要的信息"
>
> *I'm wondering whether to keep the arcade buttons. There are only two. What
> if the player has to type something? Could it use the computer's keyboard,
> with only the necessary information on a screen?*

A design decision that came from me and changed the hardware: two buttons
cannot take a typed name. The buttons were removed and the screen became part
of the game.

## 4. The playtest that ended the first game

> **2 December 2026.** "我朋友全程都不知道自己要干啥
> 玩完也不知道这是什么意思你还是没有解决 现在的文字根本看不懂
> 而且设定太绕了 连你给我解释了一遍我自己都没看懂啥意思"
>
> *My friend had no idea what they were supposed to be doing the whole way
> through, and at the end didn't know what it meant. You still haven't fixed
> it. The text can't be understood, and the setting is too convoluted. Even
> after you explained it to me, I didn't understand it myself.*

The model's first answers were small fixes to wording. I pushed back:

> **2 December 2026.** "你改这么点没用啊 … 我的意思是我是因为看不懂才乱点的"
>
> *Changing this little is useless. … What I mean is, I clicked at random
> because I couldn't understand it.*

At this point the game had 299 passing tests. None of them could see this.

## 5. Deciding to start again

> **6 December 2026.** "我准备再开一个对话框，我用 Fable
> 让他帮我大改一下这个游戏。我觉得现在的剧情完全不行，我想换一个游戏，因为我觉得这个根本就不像一个游戏，因为根本不好玩。"
>
> *I'm going to open another session and have Fable rework this game. The
> story doesn't work at all. I want a different game, because this doesn't
> feel like a game. It isn't fun.*

I asked the old session to write a brief for the new one, and opened the new
one with it:

> **6 December 2026.** "你是一位资深游戏设计师 / 游戏制作人 … 先按顺序读三个文件：HANDOFF.md、BRIEF-新游戏.md、docs/PROJECT.md。…
> 不要跳过第一步：先诊断，再提案。"
>
> *You are a senior game designer and producer. … First read three files in
> order: HANDOFF.md, the brief, docs/PROJECT.md. … Do not skip the first
> step: diagnose first, then propose.*

Its first proposal was still a story game. I turned it down:

> "有没有其他游戏？我还是觉得这个太难懂了，你不一定要局限在这个故事，或者是这种游戏形式"
>
> *Is there another game? I still find this too hard to understand. You don't
> have to stay with this story, or this kind of game.*

The second proposal was a ladder of champions. That became Wordlings. The
reasoning is in [`REDESIGN-02.md`](REDESIGN-02.md); the rules landed in
`0532f1c`.

## 6. "Why did I lose?"

> **6 December 2026.** "我有点没懂为啥我输了，而且这个也没有什么玩的吧，就不是就一直点一下吗？然后就没了。然后那个打印机的作用是什么？"
>
> *I don't really understand why I lost. And there's nothing much to play, is
> there? You just keep clicking, and then it's over. And what is the printer
> for?*

Three complaints in one message, and each became a feature: the result slip
lists the reasons a fight was lost, counted from that fight; the champion
shows its next move so there is something to read; and the printer gives the
visitor a card to keep.

## 7. What the model should and should not do in the game

> **6 December 2026.** "我在想大模型，要不然，为啥大模型不能直接替擂主出招呀？或者大模型，就是每次帮我生成这个怪兽的样子呢？"
>
> *About the language model: why can't it just play the champion's moves? Or
> generate what each monster looks like?*

The answer came from measuring on the Pi, not from opinion. Asked for a whole
creature, the 2B model took 28 seconds and timed out on every word. Asked for
one sentence and then one element, it takes about 8. Everything else is plain
code. Commit `9edfa49`.

## 8. Pictures from ComfyUI

> **6 December 2026.** "我想我能不能用 ComfyUI 就是生几张，这样子我的作业还可以结合一下 ComfyUI 写上去。"
>
> *Could I use ComfyUI to generate a few pictures? Then the project also
> brings in ComfyUI.*

> **7 December 2026.** "我喜欢类似于这种像素风，你再帮我多生成几张那种卡通像素感的。"
> … "横幅用 G，奖杯用 J，放进游戏里给我看看"
>
> *I like this kind of pixel style. Generate a few more with that cartoon
> pixel feel. … Use G for the banner and J for the trophy, put them in the
> game and show me.*

The model wrote the prompts and the workflow files; I looked at lettered
candidates and chose. What survived, and what did not, is in
[`MAKING-OF.md`](MAKING-OF.md#pictures-from-comfyui). Commit `c280bcb`.

## 9. One agent builds, another checks

> **7 December 2026.** "你这种实际开发可以交给另一个窗口 …
> 你当总控负责和其他窗口沟通 和检验审查成功 然后和我反复沟通打磨"
>
> *Hand the actual development to another window. … You be the controller:
> talk to the other windows, check and review their work, and go back and
> forth with me to polish it.*

This is where the two-agent setup came from. One session writes code and
commits. The other writes its briefs, opens the game and plays it before
telling me anything is done.

## 10. Holding it to the standard of a finished game

> **8 December 2026.** "你怎么可能写一个 v0.1 呢？我说了，你要以一个成熟的游戏视角来 …
> 你不要我说什么做什么，我随便一来就检查出来很多问题。你要像我一样思考"
>
> *How could you write "v0.1" on it? I told you, look at it as a finished
> game. … Don't just do what I say. Every time I look, I find a lot of
> problems. Think the way I do.*

The model had put a version number on the title screen. A finished game does
not show one. Commit `2463bbc` removed it and added a test so it cannot come
back.

## 11. Telling the player too much

> **8 December 2026.** "如果完全手把手告诉你每一个的后果是什么，那岂不是就没有玩家思考的空间了？"
>
> *If you tell the player the consequence of every single choice, doesn't
> that leave them nothing to think about?*

The model had added a line under each move saying what would happen this
round. It was helpful and it removed the game. Commit `a51e514` took it out.
The rules now appear only when asked for: tap a label and it explains itself.

## 12. When my instruction was simpler than the model's solution

> **9 December 2026.** "你看它都飘到哪儿去了？哎呀，就直接放到下方，你不要管要不要会被挡住下面的，反正看的时候你又不在乎这些。"
>
> *Look where it has floated off to. Just put it directly underneath. Don't
> worry about what it covers. Nobody cares about that while they're reading
> it.*

The explanation bubble had gone through two rounds of placement logic that
tried to avoid covering anything, and kept landing far from what was tapped.
One sentence replaced all of it. Commit `5e1ec80` deleted the avoidance code.

## 13. Paper is not the screen

> **9 December 2026.** "输了之后，你那个创口贴了在那个纸上看不出来"
>
> *On the losing slip, the plaster can't be seen on the paper.*

The picture had been checked on a screen. On thermal paper its fine lines
turned to grey. It was redrawn with solid shapes at least three dots thick
(`740692c`). The same day a photo of a real card showed one line wrapping by
a single letter, which no test had caught (`bc03864`).

## What these have in common

The model was fast and wrong in ways it could not see: text nobody understood,
a picture that vanished on paper, a bubble far from its target, a version
number on a title screen. Almost every correction above came from playing the
game or holding the paper, and saying plainly what felt wrong.
