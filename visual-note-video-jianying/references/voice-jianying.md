# 剪映配音手册（播客女 · 1.2 倍速）

这条片子的旁白只认一种声音：**剪映「文本朗读」里的「播客女」，语速 1.2 倍**。真人播客口吻、普通话口语化、不播音腔。
没有剪映，或剪映里找不到「播客女」时，停下来告诉用户，**不要用 edge-tts、其他音色或降速版冒充**。

## 1 参数

| 项 | 值 |
|---|---|
| 工具 | 剪映（本机客户端 / 剪映 MCP） |
| 音色 | 播客女 |
| 语速 | 1.2 倍 |
| 分段 | 一句旁白一条文本，句间留 0.25 s 左右 |
| 导出 | WAV，48 kHz / 16 bit，整轨一条 |
| 落盘 | `voice/jianying.wav` |

## 2 路径 A：剪映 MCP 自动配音（优先）

1. 先按 `jianying-create` 技能的环境检查：当前任务必须在「本地电脑」。云电脑上直接告诉用户切换，不要自己切。
2. 建工程：`create_and_submit_task({kind:"editor", requestId, hostConversationId, prompt, attachments:[]})`，
   prompt 写清楚：「把下面每句文案各建一条文本，用文本朗读，音色选播客女，语速 1.2 倍；句间停 0.25 秒；
   只保留音频，不要字幕特效和 BGM；完成后导出整轨音频 WAV。」
   逐句文案原样附在 prompt 里，一行一句，保留 id（v01…）。
3. 按回执 `heartbeat` 轮询 `get_task`，完成或需要确认时按剪映技能规则处理（音色/口播卡先给用户点）。
4. 导出音频：`export_video({projectId, requestId, confirmed:true, outputs:["audio"]})`，
   拿到 `artifacts` 里 `status=ready` 的音频，落到 `voice/jianying.wav`。
5. 交付前核对：时长和句数对得上；不是整段合成一句；没有背景音乐。

## 3 路径 B：手动配音（MCP 不可用时）

1. 打开剪映 → 新建草稿 → 把 `voice/lines.json` 里每句 `say`（没有就用 `text`）逐句粘成文本。
2. 每句文本 → 右键「文本朗读」→ 音色「播客女」→ 语速拉到 1.2 → 生成。
3. 全部生成后删掉文本层，只留音频；导出「音频」→ WAV 48 kHz → 存成 `voice/jianying.wav`。
4. 也可逐句导出成 `v01.wav…` 直接放进 `voice/out/`，跳过第 4 节切句。

## 4 切句：整轨 → 逐句

```sh
python <skill>/scripts/split_voice.py --wav voice/jianying.wav --lines voice/lines.json --out voice/out --timeline voice/timeline.json
```

- 输出 `voice/out/v01.wav…vNN.wav` 和 `voice/out/dur.json`，`timing.py`、`mix.py` 直接读。
- **配置要求**：剪映/ASR 对齐后先写 `voice/timeline.json`（`[{id,t0,t1}]` 或 `{id:{t0,t1}}`），再用 `--timeline` 精确切；静音切分只做没有时间轴时的兜底。默认按峰值 −38 dB 判静音；句子粘连就加大 `--min-gap 0.18`，切太碎就减小到 `0.06`。
- 段数对不上会打印提示：多数是某句漏读或两句连读，回去重配那一句再切。

## 5 听感验收（1.2 倍速必须逐句听）

- 不吞字、不改字、不把数字读错（2025 读「二零二五」）。
- 句尾不拖尾、不带气口噪音；句间停顿 0.2–0.4 s。
- 单句有问题只重配那一句，不要整轨重来。
- 语速偏快导致听不清时，允许把该句降到 1.15 倍，但全片不得超过 3 句。

## 6 对不上时

| 症状 | 处理 |
|---|---|
| 剪映没装 / 版本太低 | 按 `jianying-create` 的安装升级流程走，不自行换 TTS |
| 找不到「播客女」 | 告诉用户当前音色列表没有它，等用户确认替代音色，不擅自替换 |
| 导出只有 mp3 | 剪映导出面板选 WAV；拿到 mp3 先用 ffmpeg 转 48 kHz WAV 再切 |
| 整轨有明显 BGM | 回剪映删掉音乐轨重新导出，模板不做去音乐 |
| 切出来段数不对 | 见第 4 节；连续两句合成一段就重配其中一句 |
