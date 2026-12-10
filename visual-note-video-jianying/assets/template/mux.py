"""把画面和混音合成成片：两遍 loudnorm 到 −14 LUFS，视频流直接 copy，不动画质。
用法：python mux.py <video.mp4> <mix.wav> <out.mp4>
ffmpeg 位置：环境变量 FFMPEG 优先，其次 PATH 里的 ffmpeg。
"""
import json, os, re, subprocess, sys

FF = os.environ.get('FFMPEG') or 'ffmpeg'

def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        sys.exit((p.stderr or '')[-1500:])
    return p.stderr

def main():
    if len(sys.argv) < 4:
        sys.exit('用法: python mux.py <video.mp4> <mix.wav> <out.mp4>')
    video, audio, out = sys.argv[1:4]
    target = 'loudnorm=I=-14:TP=-1.5:LRA=11'

    m = run([FF, '-hide_banner', '-i', audio, '-af', target + ':print_format=json', '-f', 'null', '-'])
    js = re.search(r'\{[^{}]*"input_i"[^{}]*\}', m, re.S)
    if not js:
        sys.exit('loudnorm 第一遍没有拿到测量值：\n' + m[-800:])
    d = json.loads(js.group(0))
    second = (target +
              f':measured_I={d["input_i"]}:measured_TP={d["input_tp"]}'
              f':measured_LRA={d["input_lra"]}:measured_thresh={d["input_thresh"]}'
              f':offset={d["target_offset"]}:linear=true:print_format=summary')

    run([FF, '-hide_banner', '-y', '-i', video, '-i', audio,
         '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy',
         '-af', second, '-c:a', 'aac', '-b:a', '192k',
         '-movflags', '+faststart', out])
    print('mux', out, os.path.getsize(out) // 1024, 'KB')

if __name__ == '__main__':
    main()
