"""The radio's lines: voices/lines.txt, said and put on the air, as assets/voice/*.lmus.

    python tools/make_voices.py [NAME ...]     only what is missing, or those

Said on this PC's graphics card by Higgs Audio v3 TTS 4B in F:/valenport-voice (or $VALENPORT_VOICE);
its license is for private, non-commercial use: a game that is sold needs others. The four voices
(voices/*.wav) were invented by it too, nobody real was copied. Then tools/radio.py, and the engine's
tools/packvoice (`lane build --target packvoice` in the engine's folder). Listen: .cache/voice/*.wav.
"""
import json, os, subprocess, sys, time, urllib.request
from multiprocessing import Pool
import radio
HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
V = os.environ.get('VALENPORT_VOICE', 'F:/valenport-voice'); SERVER = 'http://127.0.0.1:8094'
PACKER = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'lane-out', 'packvoice', 'packvoice.exe'))
HOW = {'flat': '<|prosody:expressive_low|>', 'fast': '<|prosody:speed_fast|>', 'determined': '<|emotion:determination|>'}
FAR = {'tower': 0.15, 'overlord': 0.35, 'wing': 0.22, 'pilot': 0.0}
DRY = os.path.join(HERE, '.cache', 'voice'); OUT = os.path.join(HERE, 'assets', 'voice')


def ask(path, body=None, t=5): return urllib.request.urlopen(urllib.request.Request(SERVER + path, json.dumps(body).encode() if body else None, {'Content-Type': 'application/json'}), timeout=t).read()


def serve():
    log = open(os.path.join(DRY, 'server.txt'), 'w')
    p = subprocess.Popen([V + '/portable/audiocpp_server.exe', '--host', '127.0.0.1', '--port', '8094', '--backend', 'vulkan', '--no-ui', '--model', V + '/models/higgs.gguf',
                          '--family', 'higgs_audio_tts', '--model-id', 'higgs', '--task', 'tts', '--session-option', 'reference_cache_slots=8'], stdout=log, stderr=log)
    for _ in range(80):
        time.sleep(1)
        if p.poll() is not None: sys.exit('the voice ended: ' + log.name)
        try: ask('/health'); return p
        except OSError: pass
    p.kill(); sys.exit('the voice does not answer')


def air(job):
    name, who = job; rate, x = radio.read(os.path.join(DRY, name + '-dry.wav'))
    y = radio.radio(rate, x, FAR[who], len(name) * 7 + ord(name[0])); radio.write(os.path.join(DRY, name + '.wav'), rate, y)
    return name, len(y) / rate


if __name__ == '__main__':
    os.makedirs(DRY, exist_ok=True); os.makedirs(OUT, exist_ok=True)
    lines = [[f.strip() for f in l.split('|')] for l in open(os.path.join(HERE, 'voices', 'lines.txt'), encoding='utf-8') if l.strip() and l[0] != '#']
    todo = [l for l in lines if (l[0] in sys.argv[1:] if sys.argv[1:] else not os.path.exists(os.path.join(OUT, l[0] + '.lmus')))]
    if not todo: sys.exit('nothing to say')
    said = open(os.path.join(HERE, 'voices', 'reference.txt'), encoding='utf-8').read().strip(); p = serve()
    try:
        for name, who, how, what in sorted(todo, key=lambda l: l[1]):
            body = dict(model='higgs', input=HOW[how] + what, seed=31, response_format='wav', reference_text=said, voice_ref={'type': 'path', 'path': os.path.join(HERE, 'voices', who + '.wav').replace(os.sep, '/')})
            open(os.path.join(DRY, name + '-dry.wav'), 'wb').write(ask('/v1/audio/speech', body, 120))
    finally: p.kill()
    with Pool(8) as pool:
        for name, seconds in pool.map(air, [(l[0], l[1]) for l in todo]): print(f'{name}: {seconds:.1f} s')
    if not os.path.exists(PACKER): sys.exit('no packer: ' + PACKER)
    text = ''.join(os.path.join(DRY, l[0] + '.wav').replace(os.sep, '/') + '\t' + os.path.join(OUT, l[0] + '.lmus').replace(os.sep, '/') + '\n' for l in todo)
    open(os.path.join(DRY, 'list.txt'), 'w', newline='\n').write(text); subprocess.run([PACKER, os.path.join(DRY, 'list.txt')], check=True)
