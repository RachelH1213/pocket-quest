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

尺寸是 SDXL 一类模型出图最稳的几个。

### 用哪个模型、什么设置

2026-12-06 在作者的 Mac 上（Comfy Desktop，ComfyUI 0.47.0）两个模型都试过：

| 模型文件 | 结果 |
|---|---|
| `juggernautXL_ragnarokBy.safetensors`（SDXL） | 是要的那种绘本风格。**用这个。** |
| `dreamshaper_8.safetensors`（SD 1.5） | 画出来像 3D 渲染的垫子，不是绘本。不用。 |

试出来能用的设置：28 步，CFG 5，采样器 `dpmpp_2m`，调度器 `karras`。在这台
Mac 上一张图大约两分钟。

### 在 ComfyUI 里怎么做

`docs/comfyui/` 里有四个工作流文件，一张图一个。提示词、尺寸、设置和保存的文
件名都已经填好，打开以后只要点 Run：

1. 打开 Comfy Desktop。把 `docs/comfyui/` 里的一个 `.json` 文件拖到中间的画布
   上。
2. 看一眼最左边的 Load Checkpoint 节点，里面应该是 `juggernautXL_ragnarokBy`。
3. 右上角蓝色 Run 按钮左边有一个数字，改成 4。它的意思是这张图做四个不同的版
   本。
4. 点 Run，等大约八分钟。
5. 图在 `文稿/ComfyUI/output/arena/` 里，名字以这张图的名字开头。

四个文件都这样做一遍。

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
a wide empty wooden stage floor seen straight from the front at eye level, the floor fills the bottom third, a pale blue sky with two small fluffy clouds behind, one string of triangle bunting flags across the very top edge, a low row of round green bushes along the horizon, nothing standing on the stage, lots of empty space in the middle
```

这一张的反向提示词后面多加几个词：

```text
tent, house, building, curtain, poles, posts
```

要点：中间要空，领奖台是程序画在上面的。第一版提示词里写了“远处有一顶小帐
篷”，结果帐篷画在正中间而且很大，所以去掉了，还把它写进了反向提示词。

### 2. `stage-fight.png` 打架的台子

```text
a wide empty wooden stage floor seen straight from the front at eye level, one big flat pale sand-colored circle painted on the floor, the floor fills the bottom third, a pale mint sky with soft clouds behind, a string of small paper lanterns across the very top edge, nothing standing on the stage, lots of empty space in the middle
```

这一张的反向提示词后面多加几个词：

```text
ropes, fence, posts, poles, boxing ring, confetti
```

要点：左右各留一只怪兽的位置。第一版提示词里有“摔跤台”和“绳柱”，结果画面
正中间围了一圈绳子，怪兽没地方站，所以改成只说“地板上画着一个圆”。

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

每张先生成四张，没有满意的再点一次 Run。挑的时候只看三件事：中间空不空、有没有混进字或者脸、线稿
缩小以后还认不认得出来。线稿可以先在预览里缩到很小看一眼。

## 来源记录

每放进一张图，就在这里填一行。这是署名记录的一部分：课程要求写明用了哪个模
型，图片也一样。

| 文件 | 模型文件（checkpoint） | 生成日期 | 改过什么 |
|---|---|---|---|
| | | | |

**放进公开仓库之前要确认一件事**：所用模型的许可允许把生成的图公开发布。在模
型的下载页上能查到；查到的结论也记在上面的表里。
