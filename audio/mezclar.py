"""Recreación sonora de la visita a Sarrià. Python 3 + NumPy, sin DAW.

Las tres tomas CC0 y sus páginas están documentadas en LEEME.md.
Se reconstruye la marcha paso a paso según el tiempo de la cámara.
"""
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
import wave

import numpy as np


HERE = Path(__file__).resolve().parent
CACHE = HERE.parent / 'work'
OUTPUT = HERE / 'Volver-a-Sarria.wav'
HZ = 48_000
N = 24 * HZ
TIME = np.arange(N) / HZ
SOURCES = {
    '0606': '0a1291ca97d6c63ea00777d20e27ff39cd48093c6a3a0da74dc47b21b9a56bf0',
    '0123': '734e428214cbb41a6d02140979f86e9e454735d67ddfc4b8ead31d8cbad3d918',
    '3574': '6767b028f0cf2d1d899d4ccacf7260fcb52d0497b35e031a8e121b81ff647952',
}
# (tiempos en el vídeo, ataques localizados en la toma 0606)
EXTERIOR = (
    [4.19, 4.76, 5.29, 5.84, 6.38, 6.94, 7.49, 8.05],
    [16.655, 17.245, 17.950, 18.410, 18.950, 19.470, 20.110, 20.695],
)
PASSAGE = (
    [8.57, 9.09, 9.63, 10.17],
    [21.290, 21.865, 22.475, 23.075],
)
STAIRS = (
    [10.68, 11.13, 11.54, 11.98, 12.39, 12.81, 13.21, 13.64, 14.04,
     14.46, 14.86, 15.28, 15.68, 16.10, 16.52, 16.97, 17.41, 17.88],
    [0.350, 0.690, 1.120, 1.515, 1.895, 2.285, 2.680, 3.060, 3.430,
     3.775, 5.945, 6.355, 6.750, 7.130, 7.540, 7.910, 8.280, 8.680],
)
TERRACE = (
    [18.36, 18.94, 19.57, 20.32],
    [23.670, 24.225, 24.835, 25.400],
)


def inputs(download):
    CACHE.mkdir(exist_ok=True)
    for code, checksum in SOURCES.items():
        file = CACHE / f'{code}.wav'
        if not file.exists() and download:
            tmp = file.with_suffix('.part')
            subprocess.run(['curl', '-fL', '-sS', '--max-time', '150',
                            f'https://bigsoundbank.com/UPLOAD/bwf-en/{code}.wav',
                            '-o', str(tmp)], check=True)
            if sha256(tmp.read_bytes()).hexdigest() != checksum:
                raise ValueError(f'Ha cambiado la descarga de {code}. Revisa la fuente.')
            tmp.replace(file)
        if not file.exists():
            raise FileNotFoundError(f'Falta {file}. Usa --descargar para obtener las tomas.')
        if sha256(file.read_bytes()).hexdigest() != checksum:
            raise ValueError(f'SHA-256 inesperado en {file}')


def sample(code, start, length):
    """Lee sólo el fragmento necesario de una toma PCM, en segundos."""
    with wave.open(str(CACHE / f'{code}.wav')) as file:
        hz = file.getframerate()
        file.setpos(round(start * hz))
        raw = file.readframes(round(length * hz))
        if file.getsampwidth() == 2:
            data = np.frombuffer(raw, '<i2') / 32768.
        else:
            triplets = np.frombuffer(raw, 'uint8').reshape(-1, 3)
            data = (triplets[:, 0] * 1. + triplets[:, 1] * 256.
                    + triplets[:, 2].view('int8') * 65536.) / 8388608.
        data = data.reshape(-1, file.getnchannels())
    if hz != HZ:  # 0123, mono a 44,1 kHz, se filtra después por debajo de 3 kHz.
        data = np.interp(np.arange(round(length * HZ)) * hz / HZ,
                         np.arange(len(data)), data[:, 0])[:, None]
    return data


def gain(db):
    return 10. ** (db / 20.)


def rms(x):
    return np.sqrt(np.mean(x * x))


def level(x, db):
    return x * (gain(db) / rms(x))


def band(x, low, high, order=2):
    """Pasa banda suave sin desfase, con margen para evitar uniones circulares."""
    n = len(x) + 4800
    f = np.fft.rfftfreq(n, 1. / HZ)
    shape = 1. / np.sqrt((1 + (low / np.maximum(f, .1)) ** 4) *
                         (1 + (f / high) ** (order * 2)))
    shape[0] = 0.
    return np.fft.irfft(np.fft.rfft(x, n) * shape, n)[:len(x)]


def ramp(a, b, t=TIME):
    x = np.clip((t - a) / (b - a), 0., 1.)
    return x * x * (3 - 2 * x)


def fade(x, attack, release):
    t = np.arange(len(x)) / HZ
    return x * ramp(0, attack, t) * ramp(t[-1], t[-1] - release, t)


def place(dst, mono, at, pan=0.):
    start = round(at * HZ)
    for side in (0, 1):
        balance = pan * (side * 2 - 1)
        index = start + round(max(-balance, 0) * HZ * .00057)
        dst[index:index + len(mono), side] += mono * np.sqrt(1. + balance)


# Ganancias de perspectiva. La calle sigue oyéndose desde el interior.
CUT = ramp(3.974, 4.042)
DOOR = ramp(7.93, 8.95)
SKY = ramp(17.16, 18.69)
INSIDE = DOOR * (1 - SKY)


def ambience(rng):
    """Tráfico en profundidad, aire y dos vuelos breves de golondrinas."""
    stereo = np.zeros((N, 2))
    road = sample('0123', 4.2, 24.)[:, 0]
    side = sample('0123', 30.8, 24.)[:, 0]
    # Los dos tramos contienen vehículos distintos. Los graves quedan centrados.
    # Dos vehículos pasan cerca del micrófono en los originales. Aquí quedan
    # al otro lado de la fachada, por detrás de los pasos y de la última vista.
    street = CUT * (1 - DOOR)
    distance = gain(-3.6*street - 5.2*ramp(20.13, 21.66) + 1.2*ramp(22.56, 23.62))
    bed = level(band(road, 51, 415), -33.) * gain(-2 + 3*CUT - 8*DOOR + 3*SKY)
    tires = level(band(road, 370, 2540), -37.) * gain(-3 + 5*CUT - 15*DOOR + 6*SKY)
    offside = level(band(side, 145, 1730), -37.) * gain(1 - 2*CUT - 9*DOOR + 4*SKY)
    wind = level(band(rng.normal(size=N), 84, 530), -43.)
    for i, sign in enumerate((-1, 1)):
        # Un movimiento lateral suave al cortar de la vista aérea a la calle.
        stereo[:, i] = bed + tires * (1 - sign * (.12 + .21*CUT))
        stereo[:, i] += offside * (1 + sign * .63)
        stereo[:, i] *= distance
        gusts = np.interp(TIME, np.linspace(0, 24, 23), rng.uniform(-2.7, 2.7, 23))
        rustle = level(band(rng.normal(size=N), 480, 3200, 1), -49.)
        air = level(band(rng.normal(size=N), 135, 810), -46.)
        stereo[:, i] += (wind + air + rustle) * gain(gusts - 4*CUT - 7*DOOR + 13*SKY)
    # En la primera y última vista se oyen dos fragmentos distintos a lo lejos.
    for src, at, length, db, pan in ((9.08, .66, 1.89, -48., -.48),
                                     (31.83, 20.91, 2.0, -49., .46)):
        birds = sample('3574', src, length).mean(axis=1)
        birds = fade(band(birds, 1550, 5350, 3), .23, .34)
        place(stereo, level(birds, db), at, pan)
    return stereo


def steps(rng):
    """Foley de suelas, peso del pie y un leve roce al mover el cuerpo."""
    soles = np.zeros((N, 2))
    cloth = np.zeros_like(soles)
    for section, db, speed in ((EXTERIOR, -30.1, .956), (PASSAGE, -29.4, .945),
                               (STAIRS, -28.5, .927), (TERRACE, -30., .961)):
        for i, (at, src) in enumerate(zip(*section, strict=True)):
            sign = 1 if i % 2 else -1
            rate = speed + rng.uniform(-.028, .025)
            # El final del recorte precede al siguiente apoyo en el original.
            x = sample('0606', src - .035, .336)[:, 0]
            x = np.interp(np.arange(0, len(x) - 1, rate), np.arange(len(x)), x)
            x = fade(band(x, 85, rng.uniform(5150, 7750)), .020, .077)
            volume = db + rng.uniform(-1.6, 1.35) + .45 * sign
            if section is TERRACE:
                volume -= [.25, .70, 1.4, 3.2][i]
            x = level(x, volume)
            # El redondeo de los transitorios deja espacio a la reverberación.
            x = .29 * np.tanh(x / .29)
            t = np.arange(len(x)) / HZ - .035 / rate
            pressure = band(rng.normal(size=len(x)), 64, 164, 3)
            pressure *= ramp(-.004, .014, t) * np.exp(-np.abs(t) / .043)
            x += level(pressure, volume - rng.uniform(8., 12.))
            place(soles, x, at - .035 / rate, sign * rng.uniform(.095, .165))
            # Sin ruido periódico de fondo. Cada roce tiene un timbre y una cola.
            if i % 3 != 1 or rng.random() < .33:
                size = round(HZ * rng.uniform(.18, .32))
                cloth_noise = band(rng.normal(size=size), 390, rng.uniform(1060, 2210))
                cloth_noise = fade(cloth_noise, size / HZ * .68, size / HZ * .54)
                place(cloth, level(cloth_noise, rng.uniform(-55., -50.)),
                      at - rng.uniform(.20, .25), -sign * .28)
    return soles, cloth


def space(rng, direct, times, rt60, high, db):
    """Convolución estéreo con primeras reflexiones y cola difusa generada."""
    mono = direct.mean(axis=1)
    result = np.zeros_like(direct)
    t = np.arange(round(HZ * rt60)) / HZ
    for i in range(2):
        response = rng.normal(size=len(t))
        response *= ramp(times[0] * .0014, times[-1] * .001, t) * np.exp(-6.91*t/rt60)
        response /= np.linalg.norm(response)
        for j, ms in enumerate(times):
            tap = round(HZ * (ms * .001 + rng.uniform(-.0017, .0017)))
            response[tap] += (.63 - j * .085) * (-1. if j == 3 else 1.)
        response = band(response, 115, high, 2)
        size = len(mono) + len(response)
        wet = np.fft.irfft(np.fft.rfft(mono, size) * np.fft.rfft(response, size), size)
        result[:, i] = wet[:N] * (gain(db) * rms(mono) / rms(wet[:N]))
    return result


def mix():
    rng = np.random.default_rng(19970621)
    track = ambience(rng)
    feet, cloth = steps(rng)
    track += feet + cloth
    # La envolvente actúa sobre el envío. Las colas permanecen tras salir al sol.
    for env, taps, decay, cutoff, db in (
        (1 - DOOR, [17, 29, 43, 70], .54, 3010, -16.),
        (INSIDE, [7, 12, 21, 27, 39, 48], 1.14, 3780, -6.2),
        (SKY, [29, 54, 91, 124, 159], 1.68, 2300, -15.5),
    ):
        track += space(rng, (feet + .5*cloth) * env[:, None], taps, decay, cutoff, db)
    track *= (ramp(0., .23) * ramp(23.999, 23.30))[:, None]
    return track


def loudness(x):
    """Sonoridad integrada BS.1770 para estéreo a 48 kHz, bloques de 400 ms."""
    size = len(x) + HZ
    z = np.exp(-2j * np.pi * np.fft.rfftfreq(size))
    # Filtro K en dos etapas. Un segundo de ceros separa el inicio de la cola.
    k = ((1.53512485958697 - 2.69169618940638*z + 1.19839281085285*z*z) /
         (1 - 1.69065929318241*z + .73248077421585*z*z))
    k *= (1 - 2*z + z*z) / (1 - 1.99004745483398*z + .99007225036621*z*z)
    power = np.zeros(len(x))
    for channel in x.T:
        power += np.fft.irfft(np.fft.rfft(channel, size) * k, size)[:len(x)] ** 2
    blocks = power.reshape(-1, HZ//10).mean(axis=1)
    blocks = np.convolve(blocks, np.ones(4)*.25, mode='valid')
    blocks = blocks[blocks > 10**((-70 + .691) / 10)]
    return -.691 + 10*np.log10(blocks[blocks > blocks.mean() * .1].mean())


def peak4(x):
    """Pico entre muestras, estimado mediante interpolación de Fourier 4x."""
    return max(np.abs(np.fft.irfft(np.fft.rfft(ch), len(ch)*4)).max()*4 for ch in x.T)


def verify(path):
    with wave.open(str(path)) as w:
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate(),
                w.getnframes()) == (2, 2, HZ, N)
        x = np.frombuffer(w.readframes(N), '<i2').reshape(-1, 2) / 32768.
    assert np.max(np.abs(x)) < .999 and np.all(x[[0, -1]] == 0.)
    print(f'{path.name} · {N:,} muestras por canal · 24.000 s · 48 kHz / PCM 16 bits')
    print(f'{loudness(x):.2f} LUFS-I · {20*np.log10(peak4(x)):.2f} dBTP (est. 4x)')
    print('RMS L/R (dBFS)', np.round([20*np.log10(rms(y)) for y in x.T], 2),
          '· correlación', round(np.corrcoef(x.T)[0, 1], 3))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--descargar', action='store_true', help='Obtener las fuentes CC0 con curl')
    parser.add_argument('--verificar', action='store_true', help='Medir sólo el WAV ya producido')
    args = parser.parse_args()
    if not args.verificar:
        inputs(args.descargar)
        x = mix()
        x *= min(gain(-23.5 - loudness(x)), gain(-3.5) / peak4(x))
        rng = np.random.default_rng(97)
        # Dither triangular de un bit de amplitud al convertir a PCM.
        pcm = np.rint(x * 32768 + rng.random(x.shape) - rng.random(x.shape)).astype('<i2')
        pcm[[0, -1]] = 0
        with wave.open(str(OUTPUT), 'wb') as w:
            w.setparams((2, 2, HZ, 0, 'NONE', 'not compressed'))
            w.writeframes(pcm.tobytes())
    verify(OUTPUT)
