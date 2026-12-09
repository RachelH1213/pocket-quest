# 擂台的美术：哪些是 ComfyUI 生成的

擂台里的怪兽不是生成的图。每一只都由程序按零件画出来，零件是派上的文字模型
替那个词挑的，所以打什么词都有怪兽，印在纸上也是干净的黑白。

ComfyUI 做的是**舞台和包装**：屏幕上的两张背景和领奖台的塔，纸上的两张小图。它们是提前
生成、由作者挑好、放进仓库的，游戏运行时不联网、不调用任何出图模型。

这个文件做两件事：告诉作者每张图怎么生成，生成以后记下它是怎么来的。

## 要生成的五张图

| 文件 | 用在哪里 | 生成尺寸 | 颜色 |
|---|---|---|---|
| `arena_page/art/stage-lobby.png` | 屏幕：三位擂主站着的领奖台后面 | 1344 × 768 | 彩色 |
| `arena_page/art/stage-fight.png` | 屏幕：两只怪兽打架的台子 | 1344 × 768 | 彩色 |
| `arena_page/art/podium-1.png`、`-2`、`-3` | 屏幕：三位擂主脚下的塔，同一张图切成三种高度 | 1024 × 1024，再缩小 | 彩色 |
| `arena_page/art/print-header.pbm` | 纸：每张怪兽卡最上面的横幅 | 1536 × 640，再缩成 384 点宽 | 只有黑白 |
| `arena_page/art/print-trophy.pbm` | 纸：占住擂台时印的奖杯 | 1024 × 1024，再缩成 256 点宽 | 只有黑白 |

尺寸是 SDXL 一类模型出图最稳的几个。

### 用哪个模型、什么设置

2026-12-06 在作者的 Mac 上（Comfy Desktop，ComfyUI 0.47.0）两个模型都试过：

| 模型文件 | 结果 |
|---|---|
| `juggernautXL_ragnarokBy.safetensors`（SDXL） | 绘本风和像素风都画得出来。**用这个。** |
| `dreamshaper_8.safetensors`（SD 1.5） | 画出来像 3D 渲染的垫子。不用。 |

试出来能用的设置：28 步，CFG 5，采样器 `dpmpp_2m`，调度器 `karras`。在这台
Mac 上一张图大约两分钟。

### 在 ComfyUI 里怎么做

`docs/comfyui/` 里有五个工作流文件，一张图一个。提示词、尺寸、设置和保存的文
件名都已经填好，打开以后只要点 Run：

1. 打开 Comfy Desktop。把 `docs/comfyui/` 里的一个 `.json` 文件拖到中间的画布
   上。
2. 看一眼最左边的 Load Checkpoint 节点，里面应该是 `juggernautXL_ragnarokBy`。
3. 右上角蓝色 Run 按钮左边有一个数字，改成 4。它的意思是这张图做四个不同的版
   本。
4. 点 Run，等大约八分钟。
5. 图在 `文稿/ComfyUI/output/arena/` 里，名字以这张图的名字开头。

五个文件都这样做一遍。

没有图的时候游戏照样能跑：屏幕用程序画的天空和地板，纸上不印横幅。领奖台用程序画的
三个方块。所以这几张图哪张先做好就先放哪张。

### 每张图都要守的三条

1. **画面里不要有角色、不要有字。** 怪兽和文字都是程序放上去的。
2. **两张背景的上面五分之一和下面六分之一要空。** 上面压着血条，下面压着每
   回合的文字。地面占画面下面三分之一左右，怪兽站在那里。
3. **两张线稿只能有纯黑和纯白。** 热敏纸印不出灰色，灰的地方会变成一团脏点。

### 两张背景：卡通像素风

怪兽是程序画的像素画，所以背景也用像素风，画面才是一套东西。最早试的是粉彩
绘本风，放进游戏里和像素怪兽不搭，作者看了说丑，换掉了。

每张背景的提示词是完整的一段，直接整段用。反向提示词两张相同：

```text
text, letters, logo, watermark, signature, people, person, crowd, animal, monster, creature, character, face, ropes, fence, boxing ring, frame, border, photo, realistic, 3d render, blurry, smooth gradients, dark, gloomy
```

### 1. `stage-lobby.png` 领奖台后面

```text
cute cartoon pixel art game background, 16-bit retro game backdrop, chunky crisp pixels, bold dark outlines, bright cheerful candy colors, simple rounded shapes, kawaii, clean, daytime, an empty plaza in front of a cute castle gate, seen straight from the front at eye level, a wide flat empty floor fills the bottom third of the picture, open sky fills the top, nothing standing in the middle, lots of empty space in the middle, no characters, a flat stone plaza floor with a red carpet stripe, a big arched gate with two round towers far behind, long banners hanging at the far left and right edges, fluffy clouds, confetti in the sky, wide shot, high quality
```

要点：中间要空，领奖台是程序画在上面的。

### 2. `stage-fight.png` 打架的台子

```text
cute cartoon pixel art game background, 16-bit retro game backdrop, chunky crisp pixels, bold dark outlines, bright cheerful candy colors, simple rounded shapes, kawaii, clean, daytime, an empty round stone battle arena in a toy castle courtyard, seen straight from the front at eye level, a wide flat empty floor fills the bottom third of the picture, open sky fills the top, nothing standing in the middle, lots of empty space in the middle, no characters, a painted ring on the floor, a small cute castle with round towers and red roofs far behind, green rolling hills, fluffy clouds, little pennant flags at the far left and right edges, wide shot, high quality
```

要点：左右各留一只怪兽的位置。提示词里不要出现“摔跤台”“绳子”一类的词，
试过，画面正中间会围一圈绳子。场景里的大东西（城堡、大门）要写“far
behind”，不然会画在怪兽站的地方。

### 两张纸上的图：黑白像素风

和屏幕一样用像素风，纸上印的怪兽本来也是像素画。提示词是完整的一段，反向提
示词两张相同：

```text
color, gray, grey, shading, gradient, halftone, dithering, texture, photo, realistic, 3d, text, letters, numbers, watermark, thin lines, sketchy lines, background scenery, people, face, character
```

### 3. `print-header.pbm` 怪兽卡的横幅

```text
1-bit pixel art, black and white only, monochrome retro handheld game sprite, chunky crisp pixels, thick black outlines, pure white background, flat, no shading, no gray, no dithering, centered, cute, simple bold shapes, a wide horizontal row of cute castle towers and walls as a decorative border, a big arched gate in the middle, little flags on the towers, small stars in the sky, high quality
```

要点：一排城堡，和屏幕上的城堡是一套。

### 4. `print-trophy.pbm` 占住擂台的奖杯

```text
1-bit pixel art, black and white only, monochrome retro handheld game sprite, chunky crisp pixels, thick black outlines, pure white background, flat, no shading, no gray, no dithering, centered, cute, simple bold shapes, a chunky trophy cup with two big round handles, a five-pointed star on the front, standing on a small square base, a few sparkles around it, high quality
```

### 5. `podium-1.png`、`podium-2.png`、`podium-3.png` 领奖台的塔

领奖台原来是程序画的三个平的方块，作者玩了一遍说丑，要像素风的。

让模型直接画「三个并排、中间最高」的领奖台，试了四次都不听话：画出来不是三
个一样高，就是一整座城堡。所以换了做法：只让它画**一座**砖塔，画在纯绿色的
底上，再由 `tools/art.py` 把绿色去掉、把同一座塔切成三种高度。这样三块的砖
和颜色一定是一套。

第一座塔的砖是一格一格对齐的方块，像瓷砖。作者看了说「太周正、很僵硬」，要
真的砖墙那种。所以提示词改成了大小不一、错缝砌的旧砖，并且在反向提示词里写
上了格子、瓷砖、正方形和尺子画的直线：

```text
pixel art game asset sprite, 16-bit retro game, chunky crisp pixels, bold dark outlines, flat colors, hand-drawn, flat front view, straight on, orthographic, centered, isolated on a plain solid bright green background, one single short stout castle tower with battlements on top, rough uneven stone bricks of different sizes laid in staggered rows like an old brick wall, chipped corners, a few cracks, some bricks lighter and some darker, pink and cream stones, slightly wider at the top and at the foot, nothing on top of it, high quality
```

反向提示词：

```text
text, letters, numbers, logo, watermark, people, person, animal, creature, character, face, trophy, cup, medal, statue, window, door, gate, flag, roof, photo, realistic, 3d render, blurry, smooth gradients, perspective, isometric, shadow on the ground, scenery, sky, floor, two, three, many, several, grid, tiles, perfect squares, straight ruler lines
```

### 从生成的图到屏幕上的像素图

模型画的「像素风」只是看起来像：放大了看，边缘是糊的，颜色有成千上万种。作
者说背景「不够像素」，所以每张彩色的图放进游戏之前都要真的变成像素图。这一步
由 `tools/art.py` 做，它只用 Python 自带的东西（读 PNG 借了 Mac 自带的
`sips`）：

1. 把图分成小方块，每一块变成一个点，颜色取这一块的平均。
2. 把所有颜色归并成几十种（背景 48 种，塔 32 种），画面才是平的，不是糊的。
3. 存成很小的 PNG（两张背景加起来 60 KB，原来是 4 MB）。网页把它放大显示，并
   且告诉浏览器不要抹平边缘（`image-rendering: pixelated`）。

两张背景缩到 448 × 256，这样背景的一个点和怪兽的一个点在屏幕上差不多大：

```
python3 tools/art.py pixel 生成的图.png arena_page/art/stage-fight.png --width 448 --colours 48
python3 tools/art.py pixel 生成的图.png arena_page/art/stage-lobby.png --width 448 --colours 48
```

塔多两步：先从四个角认出底色，从图的边缘往里把底色去掉（塔身上碰巧一样的颜
色不会被去掉）；再只留城垛、几排砖和塔脚。`--box` 是塔在原图里的位置（模型在
塔的后面还画了一道墙，不要它）。缩小以后最上面 39 行是城垛，最下面 25 行是塔
脚；中间先跳过 20 行（那里有一个黑窗洞），再留 `--bricks` 行。手画的砖每排
不一样高，所以这几个数是对着图数出来的，都停在一条砖缝上，接口就看不出来：

```
python3 tools/art.py tower 生成的图.png arena_page/art/podium-1.png --box 356,239,654,664 --cap 39 --base 25 --skip 20 --bricks 55
python3 tools/art.py tower 生成的图.png arena_page/art/podium-2.png --box 356,239,654,664 --cap 39 --base 25 --skip 20 --bricks 38
python3 tools/art.py tower 生成的图.png arena_page/art/podium-3.png --box 356,239,654,664 --cap 39 --base 25 --skip 20 --bricks 19
```

没有这三张图的时候，游戏照样画原来那三个方块；没有背景的时候也照样有画出来
的天和地。美术是加上去的，不是少了就不能玩的。

### 从生成的图到打印机能印的图

生成出来的是 PNG，打印机要的是只有黑白两种点的 PBM，所以中间要换算一次：

1. 把图缩小：横幅缩到 384 点宽（纸的整个宽度），奖杯缩到 256 点宽。
2. 每个点比中间灰度深就算黑，否则算白。
3. 去掉上下全白的行，纸不印空白。
4. 存成 `P4` 格式的 `.pbm`，放进 `arena_page/art/`。

`python3 tools/art.py paper 生成的图.png 输出.pbm --width 384` 做的就是这四步。
仓库里现在这两张是写这个工具之前做的，步骤一样，缩小用的是 `sips`，所以用工
具重做一遍会是同一张图，只有边缘上少数几个点不同。

### 挑图的办法

每张先生成四张，没有满意的再点一次 Run。挑的时候只看三件事：中间空不空、有没有混进字或者脸、线稿
缩小以后还认不认得出来。线稿可以先在预览里缩到很小看一眼。

## 来源记录

每放进一张图，就在这里填一行。这是署名记录的一部分：课程要求写明用了哪个模
型，图片也一样。

| 文件 | 模型文件（checkpoint） | 生成日期 | 种子 | 改过什么 |
|---|---|---|---|---|
| `arena_page/art/stage-lobby.png` | `juggernautXL_ragnarokBy.safetensors` | 2026-12-06 | 36 | 缩成 448 × 256 的像素图，48 种颜色 |
| `arena_page/art/stage-fight.png` | `juggernautXL_ragnarokBy.safetensors` | 2026-12-06 | 31 | 缩成 448 × 256 的像素图，48 种颜色 |
| `arena_page/art/podium-1.png`、`-2`、`-3` | `juggernautXL_ragnarokBy.safetensors` | 2026-12-06 | 91 | 只取图中间那座塔，去掉绿色的底，缩成 104 点宽、32 种颜色，同一座塔留 55、38、19 行砖 |
| `arena_page/art/print-header.pbm` | `juggernautXL_ragnarokBy.safetensors` | 2026-12-06 | 61 | 缩到 384 点宽，变成纯黑白，去掉上下的空行 |
| `arena_page/art/print-trophy.pbm` | `juggernautXL_ragnarokBy.safetensors` | 2026-12-06 | 60 | 缩到 256 点宽，变成纯黑白，去掉上下的空行 |

这两张是怎么来的：提示词是上面写的那两段，设置是 28 步、CFG 5、`dpmpp_2m`、
`karras`、1344 × 768。Claude 通过作者电脑上正在运行的 ComfyUI 排队生成了六张
像素风的候选图（城堡、天空岛、海边、蘑菇森林、小街、城堡大门），作者从里面挑
了城堡做打架的背景、城堡大门做领奖台的背景。候选图和挑选过程的截图在
`docs/screenshots/` 里。

两张背景一开始是原样放进去的（1344 × 768）。作者在树莓派上完整玩了一遍以后
说背景不够像素，才用上面的办法缩成了真正的像素图；画的内容没有变。

塔是 1024 × 1024，设置相同。先试了四张「三个并排的领奖台」（种子 71 到 74），
都不能用；又试了四张「一座底座」（种子 81 到 84：大理石、城堡砖、玩具积木、马
戏鼓），用了城堡砖那一张（种子 82），放进游戏给作者看。作者说砖太规整，于是
又生成了四张旧砖墙的（种子 91 到 94），现在用的是第一张（种子 91）。

纸上的两张也是同样的做法：28 步、CFG 5、`dpmpp_2m`、`karras`。横幅有三张候
选（城堡、双剑框、星星串），奖杯有三张（奖杯、皇冠、奖章），作者挑了城堡和奖
杯。

### 模型的许可

2026-12-06 查了 Juggernaut XL 在 Civitai 上的记录
（<https://civitai.com/models/133005>，作者 KandooAI，Ragnarok 是其中一个版
本）。上面写的是：

- 生成的图可以随意使用，包括公开发布和出售。
- **需要署名**：页面的设置是“不允许不署名”，作者的说明里写的是“只要提一句
  就行”。

所以用它生成的图可以放进这个公开仓库，条件是写明出处。署名写在这里，也要写
进 README 的署名部分：

> 背景图由 Juggernaut XL（KandooAI，Ragnarok 版本）在 ComfyUI 里生成。

这是照页面上的字读出来的结论，不是法律意见。换模型的话要重新查一次。
