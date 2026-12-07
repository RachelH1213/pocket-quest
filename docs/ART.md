# 擂台的美术：哪些是 ComfyUI 生成的

擂台里的怪兽不是生成的图。每一只都由程序按零件画出来，零件是派上的文字模型
替那个词挑的，所以打什么词都有怪兽，印在纸上也是干净的黑白。

ComfyUI 做的是**舞台和包装**：屏幕上的两张背景，纸上的两张小图。它们是提前
生成、由作者挑好、放进仓库的，游戏运行时不联网、不调用任何出图模型。

这个文件做两件事：告诉作者每张图怎么生成，生成以后记下它是怎么来的。

## 要生成的四张图

| 文件 | 用在哪里 | 生成尺寸 | 颜色 |
|---|---|---|---|
| `arena_page/art/stage-lobby.png` | 屏幕：三位擂主站着的领奖台后面 | 1344 × 768 | 彩色 |
| `arena_page/art/stage-fight.png` | 屏幕：两只怪兽打架的台子 | 1344 × 768 | 彩色 |
| `arena_page/art/print-header.png` | 纸：每张怪兽卡最上面的横幅 | 1536 × 640 | 纯黑白线稿 |
| `arena_page/art/print-trophy.png` | 纸：占住擂台时印的奖杯 | 1024 × 1024 | 纯黑白线稿 |

尺寸是 SDXL 一类模型出图最稳的几个。如果用的是 SD 1.5，两张背景改成
912 × 512，两张线稿改成 768 × 320 和 512 × 512。

没有图的时候游戏照样能跑：屏幕用程序画的天空和地板，纸上不印横幅。所以这四
张图哪张先做好就先放哪张。

### 每张图都要守的三条

1. **画面里不要有角色、不要有字。** 怪兽和文字都是程序放上去的。
2. **两张背景的上面五分之一和下面六分之一要空。** 上面压着血条，下面压着每
   回合的文字。地面占画面下面三分之一左右，怪兽站在那里。
3. **两张线稿只能有纯黑和纯白。** 热敏纸印不出灰色，灰的地方会变成一团脏点。

### 两张背景共用的风格词

放在每条提示词的后面：

```text
kawaii sticker illustration, children's picture book, thick dark brown outlines, flat pastel colors, cream and peach palette with mint green and sunny yellow accents, soft paper texture, simple rounded shapes, bright even lighting, wide shot, empty scene, no characters, no text
```

反向提示词（两张背景都用）：

```text
text, letters, logo, watermark, signature, people, person, animal, monster, creature, character, face, photo, realistic, 3d render, dark, night, heavy shadows, cluttered, busy background
```

### 1. `stage-lobby.png` 领奖台后面

```text
an empty outdoor festival stage seen from the front, a pale blue sky with two small fluffy clouds, strings of triangle bunting flags across the top corners, a warm wooden plank floor filling the bottom third, a low row of round bushes and a tiny striped tent far in the background, lots of empty space in the middle
```

要点：中间要空，领奖台是程序画在上面的。

### 2. `stage-fight.png` 打架的台子

```text
an empty round wrestling ring seen from the front, a sandy circular mat on a warm wooden floor filling the bottom third, soft rope posts at the far left and far right edges, a pale sky with a few confetti dots, small paper lanterns hanging in the top corners, lots of empty space in the middle
```

要点：左右各留一只怪兽的位置，绳柱要靠边。

### 两张线稿共用的风格词

```text
black and white line art, pure black ink on pure white background, thick uniform outlines, coloring book page, no shading, no gray, no gradients, no texture, simple bold shapes, centered, no text
```

反向提示词（两张线稿都用）：

```text
color, gray, grey, shading, gradient, halftone, texture, photo, realistic, 3d, text, letters, watermark, thin lines, sketchy lines, background scenery
```

### 3. `print-header.png` 怪兽卡的横幅

```text
a wide horizontal ribbon banner with an empty middle, a five-pointed star at each end, two crossed toy swords behind the ribbon, small sparkles around it
```

要点：横幅中间要空着。我会把它缩到 384 点宽、大约 100 点高，细线会断，所以
线越粗越好。

### 4. `print-trophy.png` 占住擂台的奖杯

```text
a chunky cartoon trophy cup with two big round handles, a five-pointed star on the front, standing on a small square base, a few sparkles around it
```

### 挑图的办法

每张生成八张左右，挑的时候只看三件事：中间空不空、有没有混进字或者脸、线稿
缩小以后还认不认得出来。线稿可以先在预览里缩到很小看一眼。

## 来源记录

每放进一张图，就在这里填一行。这是署名记录的一部分：课程要求写明用了哪个模
型，图片也一样。

| 文件 | 模型文件（checkpoint） | 生成日期 | 改过什么 |
|---|---|---|---|
| | | | |

**放进公开仓库之前要确认一件事**：所用模型的许可允许把生成的图公开发布。在模
型的下载页上能查到；查到的结论也记在上面的表里。
