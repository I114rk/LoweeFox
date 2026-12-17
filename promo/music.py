"""Original 30-bar, 120 BPM instrumental for the LoweeFox trailer."""

import numpy as np
from scipy.io.wavfile import write
from scipy.signal import butter, sosfilt

RATE = 48000
TAU = np.pi * 2


def render(path):
    rng = np.random.default_rng(114)
    mix = np.zeros((60 * RATE, 2))

    def clock(seconds):
        return np.arange(round(seconds * RATE)) / RATE

    def play(start, sound, pan=0):
        dest = mix[round(start * RATE):round(start * RATE) + len(sound)]
        dest += sound[:len(dest), None] * np.sqrt([1 - pan, 1 + pan])

    def freq(midi):
        return 440 * 2 ** ((midi - 69) / 12)

    def noise(t, cutoff):
        filt = butter(2, cutoff, btype="high", fs=RATE, output="sos")
        return sosfilt(filt, rng.normal(size=len(t)))

    def chime(start, midi, level, pan):
        t = clock(1.7)
        p = TAU * freq(midi) * t
        lead = np.sin(p + 1.3 * np.exp(-14*t) * np.sin(2*p)) + .29*np.sin(p*2.005)
        lead *= level * np.exp(-4.9*t) * (1-np.exp(-300*t))
        play(start, lead, pan)
        play(start + .375, lead * .26, -pan)
        play(start + .75, lead * .11, pan)

    t = clock(.46)
    kick = .57 * np.sin(TAU*(49*t + 2.4*(1-np.exp(-48*t)))) * np.exp(-10*t)
    kick += .11 * noise(t, 5000) * np.exp(-260*t)
    t = clock(.25)
    snare = .105 * noise(t, 1800) * np.exp(-19*t)
    snare += .15 * np.sin(TAU*(180*t + .47*(1-np.exp(-60*t)))) * np.exp(-29*t)
    t = clock(.09)
    hat = .049 * noise(t, 8600) * np.exp(-62*t)

    progression = [(38, [57, 60, 64, 65]), (34, [57, 62, 65, 69]),
                   (41, [57, 60, 65, 67]), (36, [55, 60, 62, 64])]
    for bar in range(30):
        start = bar * 2
        root, chord = progression[bar % 4 if bar < 28 else 0]
        t = clock(2.61)
        envelope = np.minimum(1, t*4) * np.clip((2.61-t)/.8, 0, 1)
        envelope *= .61 + .39 * (1 - np.exp(-9 * (t % .5)))
        for i, note in enumerate(chord):
            p = TAU * freq(note) * t
            pad = np.sin(p) + .67*np.sin(p*1.004) + .3*np.sin(p*1.997)
            play(start, .041*pad*envelope, (i-1.5)*.49)

        groove = 3 <= bar < 26 and bar not in (11, 17)
        if groove or bar in (0, 1, 2, 11, 17, 26, 28):
            for step in ([0, 4, 8, 12] if groove else [0]):
                play(start + step/8, kick * (1 if groove else .75))
        if groove:
            for step in (4, 12):
                play(start + step/8, snare)
            for step in range(2, 16, 2):
                play(start + step/8, hat * (.48 if step % 4 == 0 else 1), rng.uniform(-.6,.6))
            if bar % 3 == 2:
                play(start + 1.875, hat*.6, .6)
        for step in ([0, 3, 6, 8, 11, 14] if groove else [0, 8]):
            t = clock(.34 if groove else .99)
            p = TAU * freq(root + (12 if step == 11 else 0)) * t
            env = (1-np.exp(-85*t)) * np.exp(-t*3) * np.clip((t[-1]-t)*24, 0, 1)
            play(start+step/8, .21 * np.tanh(np.sin(p)+.42*np.sin(p*2)) * env)

        order = [0, 2, 1, 3, 2, 1, 0, 2] if bar % 2 == 0 else [1, 3, 2, 1, 0, 2, 3, 1]
        for index, tone in enumerate(order):
            if (not groove and index not in (0, 3, 6)) or bar >= 28:
                continue
            if 6 <= bar < 12 and index in (1, 4, 7):
                continue
            octave = 12 if (bar < 6 or bar >= 18 or index in (2, 5)) else 0
            chime(start+index*.25, chord[tone]+octave, .084 if index % 3 == 0 else .045,
                  .36 if index % 2 else -.36)

    for cut in (6, 12, 18, 24, 30, 36, 42, 46, 52):
        t = clock(1.5)
        whoosh = noise(t, 3600) * np.exp(-abs(t-1)*5)*.027
        play(cut-1, whoosh, .37)
        chime(cut, 81, .065, -.4)
    for i, note in enumerate([69, 76, 77, 81]):
        chime(56 + i * .375, note, .105, i*.25-.4)
    mix *= np.clip((60-clock(60))[:, None]/2.4, 0, 1)
    mix[:1500] *= np.linspace(0, 1, 1500)[:, None]
    write(path, RATE, (np.tanh(mix * 1.65) * 29500).astype(np.int16))
